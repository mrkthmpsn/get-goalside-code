"""validate() on synthetic folders of Parquet, one problem per file."""

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import goalside
from goalside.io.parquet import partition_path, write_parquet
from goalside.schemas import SchemaRegistry, SchemaValidationError, validate

FOOTER = {"source": "1925299_joints.csv", "match_id": 1925299, "credit": "Data: test provider"}


@pytest.fixture
def registry(make_schema):
    """``test.joints`` v1, and v2 with a ``y`` column after ``x``."""
    registry = SchemaRegistry()
    v1 = make_schema()
    registry.register(v1)
    registry.register(
        make_schema(
            version=2,
            columns=v1.columns.append(pa.field("y", pa.float32())),
            column_descriptions={**v1.column_descriptions, "y": "Position across the pitch."},
        )
    )
    return registry


@pytest.fixture
def table_dir(tmp_path):
    return tmp_path / "tables" / "joints"


def write_v1(registry, table, tmp_path, match_id=1925299, period=1):
    schema = registry.get("test.joints", 1)
    path = partition_path(tmp_path / "tables", schema, match_id=match_id, period=period)
    return write_parquet(table, path, schema, **FOOTER)


def write_raw(table, path, metadata=None, **kwargs):
    """Write ``table`` with ``pq.write_table`` and only ``metadata`` in the footer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table.replace_schema_metadata(metadata), path, **kwargs)


V1_FOOTER = {"goalside.schema": "test.joints", "goalside.schema_version": "1"}


def problems(report):
    """List each problem in ``report`` as (kind, file as a POSIX string or None, column)."""
    found = []
    for problem in report.problems:
        file = problem.file.as_posix() if problem.file else None
        found.append((problem.kind, file, problem.column))
    return found


def test_written_table_validates(registry, joints_table, table_dir, tmp_path):
    write_v1(registry, joints_table, tmp_path, period=1)
    write_v1(registry, joints_table, tmp_path, period=2)
    report = validate(table_dir, "test.joints", 1, registry=registry)
    assert report.ok and report.problems == []
    assert [file.as_posix() for file in report.files] == [
        "match_id=1925299/period=1/part-0.parquet",
        "match_id=1925299/period=2/part-0.parquet",
    ]
    assert set(report.writer_versions.values()) == {goalside.__version__}


def test_v1_file_fails_against_v2(registry, joints_table, table_dir, tmp_path):
    write_v1(registry, joints_table, tmp_path)
    report = validate(table_dir, "test.joints", 2, registry=registry, raise_on_error=False)
    file = "match_id=1925299/period=1/part-0.parquet"
    assert problems(report) == [("error", file, "y"), ("error", file, None)]
    assert "footer goalside.schema_version is '1', expected '2'" in str(report)


@pytest.mark.parametrize(
    "change, column, message",
    [
        (lambda table: table.drop_columns("x"), "x", "missing"),
        (
            lambda table: table.append_column("z", pa.array([0.0] * 3, pa.float32())),
            "z",
            "not in the schema",
        ),
        (lambda table: table.select(["joint", "frame", "x"]), "joint", "out of order"),
        (
            lambda table: table.set_column(2, "x", table["x"].cast(pa.float64())),
            "x",
            "type double, expected float",
        ),
        (
            lambda table: table.cast(
                table.schema.set(0, pa.field("frame", pa.int32(), nullable=False))
            ),
            "frame",
            "expected nullable",
        ),
    ],
)
def test_column_errors_name_file_and_column(
    registry, joints_table, table_dir, change, column, message
):
    path = table_dir / "match_id=1925299" / "period=1" / "part-0.parquet"
    write_raw(change(joints_table), path, V1_FOOTER)
    report = validate(table_dir, "test.joints", 1, registry=registry, raise_on_error=False)
    assert problems(report) == [("error", "match_id=1925299/period=1/part-0.parquet", column)]
    assert message in report.problems[0].message


@pytest.mark.parametrize(
    "footer, message",
    [
        ({**V1_FOOTER, "goalside.schema": "test.other"}, "footer goalside.schema is 'test.other'"),
        ({**V1_FOOTER, "goalside.schema_version": "3"}, "footer goalside.schema_version is '3'"),
    ],
)
def test_wrong_footer_keys_are_errors(registry, joints_table, table_dir, footer, message):
    write_raw(joints_table, table_dir / "match_id=1" / "period=1" / "part-0.parquet", footer)
    report = validate(table_dir, "test.joints", 1, registry=registry, raise_on_error=False)
    assert problems(report) == [("error", "match_id=1/period=1/part-0.parquet", None)]
    assert message in report.problems[0].message


@pytest.mark.parametrize(
    "levels, column, message",
    [
        (("game_id=1", "period=1"), "match_id", "'game_id=1' is not match_id=<value>"),
        (("match_id=1", "1"), "period", "'1' is not period=<value>"),
        (("match_id=abc", "period=1"), "match_id", "value 'abc' is not int32"),
        (("match_id=99999999999", "period=1"), "match_id", "value '99999999999' is not int32"),
        (
            ("match_id=1",),
            None,
            "directory levels ['match_id=1'], expected match_id=<int32>/period=<int32>",
        ),
    ],
)
def test_partition_errors(registry, joints_table, table_dir, levels, column, message):
    path = table_dir.joinpath(*levels, "part-0.parquet")
    write_raw(joints_table, path, V1_FOOTER)
    report = validate(table_dir, "test.joints", 1, registry=registry, raise_on_error=False)
    assert [(problem.kind, problem.column) for problem in report.problems] == [("error", column)]
    assert message in report.problems[0].message


def test_missing_footer_keys_are_warnings(registry, joints_table, table_dir):
    write_raw(joints_table, table_dir / "match_id=1" / "period=1" / "part-0.parquet")
    report = validate(table_dir, "test.joints", 1, registry=registry)
    assert report.ok
    assert [problem.message for problem in report.warnings] == [
        "no goalside.schema footer key",
        "no goalside.schema_version footer key",
    ]
    assert report.writer_versions == {}


def test_other_dictionary_index_type_is_a_warning(registry, joints_table, table_dir):
    uint32_joints = joints_table["joint"].cast(pa.dictionary(pa.uint32(), pa.string()))
    table = joints_table.set_column(1, "joint", uint32_joints)
    write_raw(table, table_dir / "match_id=1" / "period=1" / "part-0.parquet", V1_FOOTER)
    report = validate(table_dir, "test.joints", 1, registry=registry)
    assert report.ok
    assert [(problem.kind, problem.column) for problem in report.problems] == [("warning", "joint")]
    assert "encoded as dictionary<values=string, indices=uint32" in report.problems[0].message


def test_dictionary_stored_as_plain_strings_is_a_warning(registry, joints_table, table_dir):
    """``store_schema=False`` drops the footer's key-value metadata as well."""
    path = table_dir / "match_id=1" / "period=1" / "part-0.parquet"
    write_raw(joints_table, path, V1_FOOTER, store_schema=False)
    report = validate(table_dir, "test.joints", 1, registry=registry)
    assert report.ok
    assert [(problem.kind, problem.column) for problem in report.problems] == [
        ("warning", "joint"),
        ("warning", None),
        ("warning", None),
    ]
    assert "encoded as string" in report.problems[0].message


def test_empty_or_missing_folder_is_an_error(registry, tmp_path):
    (tmp_path / "empty").mkdir()
    for folder in (tmp_path / "empty", tmp_path / "absent"):
        report = validate(folder, "test.joints", 1, registry=registry, raise_on_error=False)
        assert problems(report) == [("error", None, None)]
        assert report.problems[0].message == "no Parquet files found"


def test_unreadable_file_is_an_error(registry, table_dir):
    path = table_dir / "match_id=1" / "period=1" / "part-0.parquet"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not parquet")
    report = validate(table_dir, "test.joints", 1, registry=registry, raise_on_error=False)
    assert [(problem.kind, problem.column) for problem in report.problems] == [("error", None)]
    assert report.problems[0].message.startswith("not readable")


def test_raise_on_error_lists_every_error(registry, joints_table, table_dir):
    write_raw(joints_table.drop_columns("x"), table_dir / "match_id=1" / "period=1" / "a.parquet")
    write_raw(joints_table, table_dir / "match_id=x" / "period=1" / "b.parquet", V1_FOOTER)
    with pytest.raises(SchemaValidationError) as error:
        validate(table_dir, "test.joints", 1, registry=registry)
    message = str(error.value)
    assert "2 files, 2 errors, 2 warnings" in message
    assert "error: match_id=1/period=1/a.parquet: x: missing" in message
    assert "error: match_id=x/period=1/b.parquet: match_id: value 'x' is not int32" in message
    assert not error.value.report.ok


def test_unknown_schema_raises_key_error(registry, tmp_path):
    with pytest.raises(KeyError, match="registered versions"):
        validate(tmp_path, "test.joints", 9, registry=registry)

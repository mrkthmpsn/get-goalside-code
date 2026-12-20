"""Writing Parquet with the footer keys, partition paths, and row group statistics."""

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import goalside
from goalside.io.parquet import ParquetTableWriter, partition_path, row_groups, write_parquet

FOOTER = {"source": "1925299_joints.csv", "match_id": 1925299, "credit": "Data: test provider"}

EXPECTED_FOOTER = {
    b"goalside.schema": b"test.joints",
    b"goalside.schema_version": b"1",
    b"goalside.version": goalside.__version__.encode(),
    b"source": b"1925299_joints.csv",
    b"match_id": b"1925299",
    b"credit": b"Data: test provider",
}


def footer(path) -> dict[bytes, bytes]:
    metadata = pq.read_schema(path).metadata
    return {key: value for key, value in metadata.items() if key != b"ARROW:schema"}


def test_write_parquet_writes_footer_keys(make_schema, joints_table, tmp_path):
    path = write_parquet(joints_table, tmp_path / "a" / "b.parquet", make_schema(), **FOOTER)
    assert footer(path) == EXPECTED_FOOTER
    assert pq.read_table(path).equals(joints_table)


def test_footer_without_a_match_id(make_schema, joints_table, tmp_path):
    many_matches = {key: value for key, value in FOOTER.items() if key != "match_id"}
    expected = {key: value for key, value in EXPECTED_FOOTER.items() if key != b"match_id"}
    path = write_parquet(joints_table, tmp_path / "b.parquet", make_schema(), **many_matches)
    assert footer(path) == expected
    with ParquetTableWriter(tmp_path / "c.parquet", make_schema(), **many_matches) as writer:
        writer.write(joints_table)
    assert footer(tmp_path / "c.parquet") == expected


def test_streaming_writer_writes_footer_keys_and_one_row_group_per_write(
    make_schema, joints_table, tmp_path
):
    path = tmp_path / "a" / "b.parquet"
    with ParquetTableWriter(path, make_schema(), **FOOTER) as writer:
        writer.write(joints_table.slice(0, 2))
        writer.write(joints_table.slice(2))
    assert footer(path) == EXPECTED_FOOTER
    groups = row_groups(path)
    assert [(group["rows"], group["min"], group["max"]) for group in groups] == [
        (2, 1, 2),
        (1, 3, 3),
    ]
    assert all(group["compressed_bytes"] > 0 for group in groups)


def test_streaming_writer_that_writes_nothing_leaves_no_file(make_schema, tmp_path):
    with ParquetTableWriter(tmp_path / "b.parquet", make_schema(), **FOOTER):
        pass
    assert not (tmp_path / "b.parquet").exists()


def test_existing_table_metadata_replaced(make_schema, joints_table, tmp_path):
    table = joints_table.replace_schema_metadata({"source": "other.csv", "stale": "yes"})
    path = write_parquet(table, tmp_path / "b.parquet", make_schema(), **FOOTER)
    assert footer(path) == EXPECTED_FOOTER


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda table: table.drop_columns("x"), "columns are ['frame', 'joint'], expected"),
        (
            lambda table: table.select(["joint", "frame", "x"]),
            "columns are ['joint', 'frame', 'x']",
        ),
        (
            lambda table: table.set_column(0, "frame", table["frame"].cast(pa.int64())),
            "'frame' is int64",
        ),
        (
            lambda table: table.cast(
                table.schema.set(2, pa.field("x", pa.float32(), nullable=False))
            ),
            "'x' is float, not null, expected float",
        ),
    ],
)
def test_mismatched_table_raises_and_writes_nothing(
    make_schema, joints_table, tmp_path, change, message
):
    table = change(joints_table)
    with pytest.raises(ValueError) as error:
        write_parquet(table, tmp_path / "a" / "b.parquet", make_schema(), **FOOTER)
    assert message in str(error.value)
    with pytest.raises(ValueError):
        with ParquetTableWriter(tmp_path / "a" / "c.parquet", make_schema(), **FOOTER) as writer:
            writer.write(table)
    assert not (tmp_path / "a").exists()


def test_partition_path_orders_levels_by_schema(make_schema, tmp_path):
    path = partition_path(tmp_path, make_schema(), period=2, match_id=1925299)
    assert path == tmp_path / "joints" / "match_id=1925299" / "period=2" / "part-0.parquet"


def test_partition_path_for_one_and_no_partitions(make_schema, tmp_path):
    descriptions = make_schema().column_descriptions
    file_columns = ("frame", "joint", "x")
    by_match = make_schema(
        partitions=(pa.field("match_id", pa.int32()),),
        column_descriptions={
            name: text for name, text in descriptions.items() if name != "period"
        },
    )
    unpartitioned = make_schema(
        partitions=(),
        column_descriptions={
            name: text for name, text in descriptions.items() if name in file_columns
        },
    )
    table_dir = tmp_path / "joints"
    by_match_path = partition_path(tmp_path, by_match, match_id=7)
    assert by_match_path == table_dir / "match_id=7" / "part-0.parquet"
    assert partition_path(tmp_path, unpartitioned) == table_dir / "part-0.parquet"


@pytest.mark.parametrize(
    "values, message",
    [
        ({"match_id": 1}, "missing ['period']"),
        ({"match_id": 1, "period": 1, "half": 1}, "unexpected ['half']"),
        ({"match_id": "1", "period": 1}, "'match_id' is int32, got '1'"),
        ({"match_id": 1, "period": True}, "'period' is int32, got True"),
    ],
)
def test_partition_path_errors(make_schema, tmp_path, values, message):
    with pytest.raises(ValueError) as error:
        partition_path(tmp_path, make_schema(), **values)
    assert message in str(error.value)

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
    return {k: v for k, v in metadata.items() if k != b"ARROW:schema"}


def test_write_parquet_writes_footer_keys(make_schema, joints_table, tmp_path):
    path = write_parquet(joints_table, tmp_path / "a" / "b.parquet", make_schema(), **FOOTER)
    assert footer(path) == EXPECTED_FOOTER
    assert pq.read_table(path).equals(joints_table)


def test_streaming_writer_writes_footer_keys_and_one_row_group_per_write(
    make_schema, joints_table, tmp_path
):
    path = tmp_path / "a" / "b.parquet"
    with ParquetTableWriter(path, make_schema(), **FOOTER) as writer:
        writer.write(joints_table.slice(0, 2))
        writer.write(joints_table.slice(2))
    assert footer(path) == EXPECTED_FOOTER
    assert [(g["rows"], g["min"], g["max"]) for g in row_groups(path)] == [(2, 1, 2), (1, 3, 3)]
    assert all(g["compressed_bytes"] > 0 for g in row_groups(path))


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
        (lambda t: t.drop_columns("x"), "columns are ['frame', 'joint'], expected"),
        (lambda t: t.select(["joint", "frame", "x"]), "columns are ['joint', 'frame', 'x']"),
        (lambda t: t.set_column(0, "frame", t["frame"].cast(pa.int64())), "'frame' is int64"),
        (
            lambda t: t.cast(t.schema.set(2, pa.field("x", pa.float32(), nullable=False))),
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
        with ParquetTableWriter(tmp_path / "a" / "c.parquet", make_schema(), **FOOTER) as w:
            w.write(table)
    assert not (tmp_path / "a").exists()


def test_partition_path_orders_levels_by_schema(make_schema, tmp_path):
    path = partition_path(tmp_path, make_schema(), period=2, match_id=1925299)
    assert path == tmp_path / "joints" / "match_id=1925299" / "period=2" / "part-0.parquet"


def test_partition_path_for_one_and_no_partitions(make_schema, tmp_path):
    descriptions = make_schema().column_descriptions
    one = make_schema(
        partitions=(pa.field("match_id", pa.int32()),),
        column_descriptions={k: v for k, v in descriptions.items() if k != "period"},
    )
    none = make_schema(
        partitions=(),
        column_descriptions={k: v for k, v in descriptions.items() if k in ("frame", "joint", "x")},
    )
    table_dir = tmp_path / "joints"
    assert partition_path(tmp_path, one, match_id=7) == table_dir / "match_id=7" / "part-0.parquet"
    assert partition_path(tmp_path, none) == table_dir / "part-0.parquet"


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

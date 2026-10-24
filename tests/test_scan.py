"""scan_table's partition columns and their declared types."""

import polars as pl

from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table

FOOTER = {"source": "joints.csv", "match_id": 1925299, "credit": "Data: test provider"}


def test_scan_reads_every_partition_with_declared_types(make_schema, joints_table, tmp_path):
    schema = make_schema()
    for match_id, period in ((1925299, 1), (1925299, 2), (1996435, 1)):
        path = partition_path(tmp_path, schema, match_id=match_id, period=period)
        write_parquet(joints_table, path, schema, **FOOTER)

    frame = scan_table(tmp_path, schema).collect()
    assert frame.columns == ["frame", "joint", "x", "match_id", "period"]
    assert frame.schema["match_id"] == pl.Int32
    assert frame.schema["period"] == pl.Int32
    assert frame.height == 9
    counts = frame.group_by("match_id").len().sort("match_id")
    assert counts.rows() == [(1925299, 6), (1996435, 3)]

"""Converting synthetic dynamic events CSVs with the published header."""

import csv

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from goalside.skillcorner.constants import CREDIT
from goalside.skillcorner.dynamic_events import convert_dynamic_events, scan_dynamic_events
from goalside.skillcorner.schemas import (
    BOOL,
    CLOCK,
    DYNAMIC_EVENTS,
    EVENT_REF,
    FLOAT,
    INT,
    LABEL,
)
from goalside.skillcorner.event_types import DYNAMIC_EVENTS_TYPE_COLUMNS, EndType

SAMPLE_VALUES = {INT: "3", FLOAT: "1.25", BOOL: "True", LABEL: "shot", EVENT_REF: "8_3"}

# Each enum column and its ``_id`` partner get the enum's first member.
TYPE_COLUMN_VALUES = {}
for type_column, enum in DYNAMIC_EVENTS_TYPE_COLUMNS.items():
    first_member = next(iter(enum))
    TYPE_COLUMN_VALUES[type_column] = first_member.label
    TYPE_COLUMN_VALUES[f"{type_column}_id"] = str(first_member.id)


def write_events_csv(path, rows, match_id=1, drop=()):
    """Write a dynamic events CSV with the published header and a value of each column's type.

    ``rows`` holds per-row overrides keyed by column name. Every other cell gets
    a value of its column's type, enum columns get a valid ID and label,
    and clocks get ``"00:01.0"``. ``match_id`` is third, as published.
    """
    columns = [column for column in DYNAMIC_EVENTS.columns if column.name not in drop]
    names = [column.name for column in columns]
    header = names[:2] + ["match_id"] + names[2:]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        for overrides in rows:
            cells = {
                column.name: "00:01.0" if column.type == CLOCK else SAMPLE_VALUES[column.type]
                for column in columns
            }
            type_column_cells = {
                name: value for name, value in TYPE_COLUMN_VALUES.items() if name in cells
            }
            cells.update(type_column_cells)
            cells.update(overrides)
            cells["match_id"] = str(match_id)
            writer.writerow([cells[name] for name in header])
    return path


def convert(tmp_path, source, match_id=1):
    return convert_dynamic_events(match_id, tmp_path, source=source)


def test_written_types_equal_the_schema(tmp_path):
    source = write_events_csv(tmp_path / "1_dynamic_events.csv", [{}, {"player_id": ""}])
    path = convert(tmp_path, source)

    schema = pq.read_schema(path)
    assert schema.remove_metadata().equals(DYNAMIC_EVENTS.columns)
    assert "match_id" not in schema.names
    assert schema.metadata[b"credit"] == CREDIT.encode()
    assert schema.metadata[b"source"] == b"1_dynamic_events.csv"
    assert pq.read_table(path).column("player_id").to_pylist() == [3, None]
    expected = tmp_path / "skillcorner" / "tables" / "dynamic_events" / "match_id=1"
    assert path == expected / "part-0.parquet"


def test_clock_past_sixty_minutes_becomes_milliseconds(tmp_path):
    source = write_events_csv(tmp_path / "e.csv", [{"time_start": "96:36.9", "time_end": ""}])
    table = pq.read_table(convert(tmp_path, source))
    assert table.column("time_start").cast(pa.int64()).to_pylist() == [5_796_900]
    assert table.column("time_end").to_pylist() == [None]


def test_rows_sorted_by_frame_then_index(tmp_path):
    rows = [
        {"frame_start": "20", "index": "0"},
        {"frame_start": "10", "index": "2"},
        {"frame_start": "10", "index": "1"},
    ]
    source = write_events_csv(tmp_path / "e.csv", rows)
    table = pq.read_table(convert(tmp_path, source))
    assert table.column("frame_start").to_pylist() == [10, 10, 20]
    assert table.column("index").to_pylist() == [1, 2, 0]


def test_other_match_id_raises(tmp_path):
    source = write_events_csv(tmp_path / "e.csv", [{}], match_id=2)
    with pytest.raises(ValueError, match="match_id"):
        convert(tmp_path, source)


def test_unparseable_integer_raises(tmp_path):
    source = write_events_csv(tmp_path / "e.csv", [{"frame_start": "12.5"}])
    with pytest.raises(pa.ArrowInvalid):
        convert(tmp_path, source)


def test_missing_column_raises(tmp_path):
    source = write_events_csv(tmp_path / "e.csv", [{}], drop=("is_header",))
    with pytest.raises(ValueError, match="is_header"):
        convert(tmp_path, source)


def test_rerun_replaces_the_partition_and_scan_reads_both_matches(tmp_path):
    for match_id in (1, 2):
        source = write_events_csv(tmp_path / f"{match_id}.csv", [{}, {}], match_id=match_id)
        convert(tmp_path, source, match_id)
    rerun_source = write_events_csv(tmp_path / "1.csv", [{}], match_id=1)
    convert(tmp_path, rerun_source, 1)

    events = scan_dynamic_events(tmp_path)
    counts = events.group_by("match_id").len().sort("match_id").collect()
    assert counts.rows() == [(1, 1), (2, 2)]
    assert counts.schema["match_id"] == pl.Int32


def test_label_outside_enum_raises(tmp_path):
    source = write_events_csv(tmp_path / "e.csv", [{"end_type": "goal"}])
    with pytest.raises(ValueError, match=r"end_type \(EndType\)"):
        convert(tmp_path, source)


def test_id_disagreeing_with_label_raises(tmp_path):
    rows = [{"end_type_id": str(EndType.SHOT.id), "end_type": EndType.PASS.label}]
    source = write_events_csv(tmp_path / "e.csv", rows)
    with pytest.raises(ValueError, match="end_type"):
        convert(tmp_path, source)


def test_label_without_id_raises_and_both_null_passes(tmp_path):
    missing_id = write_events_csv(tmp_path / "a.csv", [{"pass_outcome_id": ""}])
    both_null = write_events_csv(tmp_path / "b.csv", [{"pass_outcome_id": "", "pass_outcome": ""}])
    with pytest.raises(ValueError, match="pass_outcome"):
        convert(tmp_path, missing_id)
    table = pq.read_table(convert(tmp_path, both_null))
    assert table.column("pass_outcome").to_pylist() == [None]

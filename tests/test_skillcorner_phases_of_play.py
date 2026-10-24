"""Converting synthetic phases of play CSVs with the published header."""

import csv

import polars as pl
import pyarrow.parquet as pq
import pytest

from goalside.skillcorner.constants import CREDIT
from goalside.skillcorner.phases_of_play import convert_phases_of_play, scan_phases_of_play
from goalside.skillcorner.schemas import BOOL, CLOCK, FLOAT, INT, LABEL, PHASES_OF_PLAY
from goalside.skillcorner.event_types import PhaseType

SAMPLE_VALUES = {INT: "3", FLOAT: "1.25", BOOL: "False", LABEL: "center"}
PHASE_VALUES = {
    "team_in_possession_phase_type": PhaseType.BUILD_UP.label,
    "team_in_possession_phase_type_id": str(PhaseType.BUILD_UP.id),
    "team_out_of_possession_phase_type": PhaseType.HIGH_BLOCK.label,
    "team_out_of_possession_phase_type_id": str(PhaseType.HIGH_BLOCK.id),
}


def write_phases_csv(path, rows, match_id=1):
    """Write a phases of play CSV with the published header and a value of each column's type.

    ``rows`` holds per-row overrides. Phase types default to ``build_up`` against
    ``high_block``, and clocks to ``"00:01.0"``. ``match_id`` is second, as published.
    """
    names = PHASES_OF_PLAY.columns.names
    header = names[:1] + ["match_id"] + names[1:]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        for overrides in rows:
            cells = {
                column.name: "00:01.0" if column.type == CLOCK else SAMPLE_VALUES[column.type]
                for column in PHASES_OF_PLAY.columns
            }
            cells.update(PHASE_VALUES)
            cells.update(overrides)
            cells["match_id"] = str(match_id)
            writer.writerow([cells[name] for name in header])
    return path


def convert(tmp_path, source, match_id=1):
    return convert_phases_of_play(match_id, tmp_path, source=source)


def test_written_types_equal_the_schema(tmp_path):
    source = write_phases_csv(tmp_path / "1_phases_of_play.csv", [{}, {"x_start": ""}])
    path = convert(tmp_path, source)

    schema = pq.read_schema(path)
    assert schema.remove_metadata().equals(PHASES_OF_PLAY.columns)
    assert schema.metadata[b"credit"] == CREDIT.encode()
    assert pq.read_table(path).column("x_start").to_pylist() == [1.25, None]


def test_rows_sorted_by_period_then_frame_start(tmp_path):
    rows = [
        {"index": "2", "period": "2", "frame_start": "10"},
        {"index": "1", "period": "1", "frame_start": "50"},
        {"index": "0", "period": "1", "frame_start": "20"},
    ]
    source = write_phases_csv(tmp_path / "1_phases_of_play.csv", rows)
    convert(tmp_path, source)

    phases = scan_phases_of_play(tmp_path).collect()
    assert phases["index"].to_list() == [0, 1, 2]
    assert phases["match_id"].to_list() == [1, 1, 1]
    assert phases.schema["match_id"] == pl.Int32


def test_phase_type_outside_enum_raises(tmp_path):
    rows = [{"team_in_possession_phase_type": "counter"}]
    source = write_phases_csv(tmp_path / "1_phases_of_play.csv", rows)
    with pytest.raises(ValueError, match="team_in_possession_phase_type"):
        convert(tmp_path, source)


def test_other_match_id_raises(tmp_path):
    source = write_phases_csv(tmp_path / "1_phases_of_play.csv", [{}], match_id=2)
    with pytest.raises(ValueError, match="expected 1"):
        convert(tmp_path, source)


def test_clock_becomes_milliseconds(tmp_path):
    source = write_phases_csv(tmp_path / "1_phases_of_play.csv", [{"time_end": "96:36.9"}])
    end = pl.read_parquet(convert(tmp_path, source))["time_end"][0]
    assert end.total_seconds() == pytest.approx(96 * 60 + 36.9)

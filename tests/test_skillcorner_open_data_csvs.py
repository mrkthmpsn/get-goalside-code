"""Dynamic events and phases of play from SkillCorner's published files.

Match 1925299 runs on every test run; ``--run-large`` adds the other 19 matches
in ``opendata/data/matches/``, about 100 MB of dynamic events in all. Files are
downloaded once into the ``test_data_dir`` cache.
"""

import polars as pl
import pytest

from goalside.schemas import validate
from goalside.skillcorner._opendata import tables_dir
from goalside.skillcorner.dynamic_events import convert_dynamic_events, download_dynamic_events
from goalside.skillcorner.phases_of_play import convert_phases_of_play, download_phases_of_play
from goalside.skillcorner.schemas import DYNAMIC_EVENTS, PHASES_OF_PLAY

# Rows in each match's published CSVs, counted on 2026-10-24 with an independent converter.
DYNAMIC_EVENTS_ROWS = {
    1874553: 4_915, 1886347: 5_115, 1899585: 4_565, 1925299: 5_222, 1927964: 5_656,
    1953632: 4_776, 1959846: 4_669, 1986691: 4_434, 1996435: 5_171, 1996436: 3_923,
    2006229: 4_949, 2006363: 4_979, 2007448: 4_310, 2007721: 4_831, 2010085: 4_633,
    2011166: 4_034, 2013725: 4_706, 2015213: 4_613, 2016236: 4_718, 2017461: 4_142,
}
PHASES_OF_PLAY_ROWS = {
    1874553: 423, 1886347: 449, 1899585: 438, 1925299: 483, 1927964: 426,
    1953632: 418, 1959846: 468, 1986691: 420, 1996435: 442, 1996436: 383,
    2006229: 445, 2006363: 439, 2007448: 417, 2007721: 430, 2010085: 423,
    2011166: 441, 2013725: 481, 2015213: 490, 2016236: 485, 2017461: 433,
}

EVERY_RUN_MATCH = 1925299
MATCH_IDS = [
    pytest.param(match_id, marks=() if match_id == EVERY_RUN_MATCH else pytest.mark.large)
    for match_id in sorted(DYNAMIC_EVENTS_ROWS)
]


def read_header(path):
    with path.open(encoding="utf-8") as file:
        return file.readline().rstrip("\r\n").split(",")


@pytest.fixture(scope="module", params=MATCH_IDS)
def converted_match(request, test_data_dir):
    """Download and convert one match's two CSVs into the test data directory, once per match."""
    match_id = request.param
    events_csv = download_dynamic_events(match_id, test_data_dir)
    phases_csv = download_phases_of_play(match_id, test_data_dir)
    events_path = convert_dynamic_events(match_id, test_data_dir)
    phases_path = convert_phases_of_play(match_id, test_data_dir)
    return match_id, events_csv, phases_csv, events_path, phases_path


def test_headers_match_the_schemas(converted_match):
    _, events_csv, phases_csv, _, _ = converted_match
    event_names = DYNAMIC_EVENTS.columns.names
    phase_names = PHASES_OF_PLAY.columns.names
    assert read_header(events_csv) == event_names[:2] + ["match_id"] + event_names[2:]
    assert read_header(phases_csv) == phase_names[:1] + ["match_id"] + phase_names[1:]


def test_tables_validate_with_no_problems(converted_match, test_data_dir):
    match_id = converted_match[0]
    for schema in (DYNAMIC_EVENTS, PHASES_OF_PLAY):
        table_folder = tables_dir(test_data_dir) / schema.table / f"match_id={match_id}"
        report = validate(table_folder.parent, schema.name, schema.version, raise_on_error=False)
        match_problems = [
            problem for problem in report.problems
            if problem.file is None or problem.file.parts[0] == table_folder.name
        ]
        assert match_problems == []


def test_row_counts_and_phase_indexes(converted_match):
    match_id, _, _, events_path, phases_path = converted_match
    events = pl.read_parquet(events_path)
    phases = pl.read_parquet(phases_path)
    assert events.height == DYNAMIC_EVENTS_ROWS[match_id]
    assert events["event_id"].n_unique() == events.height
    assert phases.height == PHASES_OF_PLAY_ROWS[match_id]
    assert phases["index"].n_unique() == phases.height
    event_phases = set(events["phase_index"].drop_nulls().to_list())
    assert event_phases <= set(phases["index"].to_list())

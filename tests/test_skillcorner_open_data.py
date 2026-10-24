"""Dynamic events, phases of play and match information from SkillCorner's published files.

Match 1925299 runs on every test run; ``--run-large`` adds the other 19 matches
in ``opendata/data/matches/``, about 100 MB of dynamic events in all. Files are
downloaded once into the ``test_data_dir`` cache.
"""

from pathlib import Path
from typing import NamedTuple

import polars as pl
import pytest

from goalside.schemas import validate
from goalside.skillcorner._opendata import tables_dir
from goalside.skillcorner.dynamic_events import convert_dynamic_events, download_dynamic_events
from goalside.skillcorner.match import convert_match, download_match
from goalside.skillcorner.phases_of_play import convert_phases_of_play, download_phases_of_play
from goalside.skillcorner.schemas import (
    DYNAMIC_EVENTS,
    MATCH_PERIODS,
    MATCH_PLAYER_PERIODS,
    MATCH_PLAYERS,
    MATCHES,
    PHASES_OF_PLAY,
)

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

# Dynamic events player IDs missing from the match's match.json lineup, as published.
# In 1953632, M. Ghossaini is 972981 in match.json and 973077 in his 35 dynamic events.
KNOWN_UNLISTED_PLAYERS = {1953632: {973077}}

EVERY_RUN_MATCH = 1925299
MATCH_IDS = [
    pytest.param(match_id, marks=() if match_id == EVERY_RUN_MATCH else pytest.mark.large)
    for match_id in sorted(DYNAMIC_EVENTS_ROWS)
]
ALL_SCHEMAS = (
    DYNAMIC_EVENTS, PHASES_OF_PLAY, MATCHES, MATCH_PERIODS, MATCH_PLAYERS, MATCH_PLAYER_PERIODS,
)


class ConvertedMatch(NamedTuple):
    """One match's downloaded source files and converted tables."""

    match_id: int
    events_csv: Path
    phases_csv: Path
    tables: dict[str, Path]


def read_header(path):
    with path.open(encoding="utf-8") as file:
        return file.readline().rstrip("\r\n").split(",")


@pytest.fixture(scope="module", params=MATCH_IDS)
def converted_match(request, test_data_dir):
    """Download and convert one match's three files into the test data directory, once per match."""
    match_id = request.param
    events_csv = download_dynamic_events(match_id, test_data_dir)
    phases_csv = download_phases_of_play(match_id, test_data_dir)
    download_match(match_id, test_data_dir)
    tables = {
        DYNAMIC_EVENTS.name: convert_dynamic_events(match_id, test_data_dir),
        PHASES_OF_PLAY.name: convert_phases_of_play(match_id, test_data_dir),
        **convert_match(match_id, test_data_dir),
    }
    return ConvertedMatch(match_id, events_csv, phases_csv, tables)


def test_headers_match_the_schemas(converted_match):
    event_names = DYNAMIC_EVENTS.columns.names
    phase_names = PHASES_OF_PLAY.columns.names
    events_header = read_header(converted_match.events_csv)
    phases_header = read_header(converted_match.phases_csv)
    assert events_header == event_names[:2] + ["match_id"] + event_names[2:]
    assert phases_header == phase_names[:1] + ["match_id"] + phase_names[1:]


@pytest.mark.parametrize("schema", ALL_SCHEMAS, ids=lambda schema: schema.name)
def test_tables_validate_with_no_problems(converted_match, test_data_dir, schema):
    table_folder = tables_dir(test_data_dir) / schema.table
    partition = f"match_id={converted_match.match_id}"
    report = validate(table_folder, schema.name, schema.version, raise_on_error=False)
    match_problems = [
        problem for problem in report.problems
        if problem.file is None or problem.file.parts[0] == partition
    ]
    assert match_problems == []


def test_row_counts_and_phase_indexes(converted_match):
    events = pl.read_parquet(converted_match.tables[DYNAMIC_EVENTS.name])
    phases = pl.read_parquet(converted_match.tables[PHASES_OF_PLAY.name])
    assert events.height == DYNAMIC_EVENTS_ROWS[converted_match.match_id]
    assert events["event_id"].n_unique() == events.height
    assert phases.height == PHASES_OF_PLAY_ROWS[converted_match.match_id]
    assert phases["index"].n_unique() == phases.height
    event_phases = set(events["phase_index"].drop_nulls().to_list())
    assert event_phases <= set(phases["index"].to_list())


def test_event_players_and_teams_are_in_match_json(converted_match):
    events = pl.read_parquet(converted_match.tables[DYNAMIC_EVENTS.name])
    players = pl.read_parquet(converted_match.tables[MATCH_PLAYERS.name])
    match = pl.read_parquet(converted_match.tables[MATCHES.name]).row(0, named=True)
    unlisted = set(events["player_id"].drop_nulls().to_list()) - set(players["id"].to_list())
    assert unlisted == KNOWN_UNLISTED_PLAYERS.get(converted_match.match_id, set())
    teams = set(events["team_id"].drop_nulls().to_list())
    assert teams <= {match["home_team_id"], match["away_team_id"]}


def test_match_1925299_details(converted_match):
    if converted_match.match_id != EVERY_RUN_MATCH:
        pytest.skip("checks figures counted for 1925299")
    match = pl.read_parquet(converted_match.tables[MATCHES.name]).row(0, named=True)
    periods = pl.read_parquet(converted_match.tables[MATCH_PERIODS.name])
    players = pl.read_parquet(converted_match.tables[MATCH_PLAYERS.name])
    assert (match["pitch_length"], match["pitch_width"]) == (105, 68)
    assert periods.select("period", "start_frame", "end_frame").rows() == [
        (1, 10, 30240),
        (2, 30250, 61300),
    ]
    assert players.height == 36
    assert players["playing_time_total_minutes_played"].null_count() == 4

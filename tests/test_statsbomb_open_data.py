"""StatsBomb's tables, converted from the published files of five matches.

``competitions.json``, one matches file and match 3749079's events (3.1 MB, about
0.3 MB compressed) run on every test run; ``--run-large`` adds three matches
files and four matches' events (13 MB, 1.2 MB compressed). Files are downloaded
once into the ``test_data_dir`` cache.
"""

import polars as pl
import pyarrow.parquet as pq
import pytest

from goalside.schemas import validate
from goalside.statsbomb._open_data import read_records, source_path, tables_dir
from goalside.statsbomb.competitions import (
    convert_competitions,
    download_competitions,
    scan_competitions,
)
from goalside.statsbomb.constants import OPEN_DATA_COMMIT
from goalside.statsbomb.event_types import EventType, ShotOutcome
from goalside.statsbomb.events import convert_events, download_events
from goalside.statsbomb.matches import convert_matches, download_matches

EVERY_RUN_SEASON = (2, 44)
EVERY_RUN_MATCH = 3749079

# Matches in each competition-season's file: Premier League 2003/04, Women's Super League
# 2018/19, men's World Cup 2022 and Liga F 2023/24.
SEASON_MATCHES = {(2, 44): 38, (37, 4): 107, (43, 106): 64, (182, 281): 240}

# Events, shots and deflected shots in each match's file. 19714 follows data version 1.0.3,
# and 3869685, the World Cup final, has extra time and a penalty shootout.
MATCH_COUNTS = {
    3749079: (3_612, 23, 1),
    19714: (3_490, 31, 0),
    3857256: (3_210, 26, 1),
    3869685: (4_407, 38, 0),
    3910736: (2_996, 31, 3),
}

SEASONS = [
    pytest.param(season, marks=() if season == EVERY_RUN_SEASON else pytest.mark.large)
    for season in SEASON_MATCHES
]
MATCHES = [
    pytest.param(match_id, marks=() if match_id == EVERY_RUN_MATCH else pytest.mark.large)
    for match_id in MATCH_COUNTS
]
ON_TARGET = [
    outcome.label
    for outcome in (
        ShotOutcome.GOAL,
        ShotOutcome.SAVED,
        ShotOutcome.SAVED_TO_POST,
        ShotOutcome.SAVED_OFF_TARGET,
    )
]


def problems_in(folder, name, partition):
    """Validate a table and keep the problems in one partition or the table as a whole."""
    report = validate(folder, name, 1, raise_on_error=False)
    return [
        problem for problem in report.problems
        if problem.file is None or problem.file.as_posix().startswith(partition)
    ]


def test_competitions(test_data_dir):
    download_competitions(test_data_dir)
    convert_competitions(test_data_dir)
    folder = tables_dir(test_data_dir) / "competitions"
    assert validate(folder, "statsbomb.competitions", 1).problems == []
    competitions = scan_competitions(test_data_dir).collect()
    assert competitions.height == 80
    keys = competitions.select("competition_id", "season_id")
    assert keys.n_unique() == 80
    genders = competitions["competition_gender"].cast(pl.String).unique()
    assert set(genders) == {"male", "female"}


@pytest.mark.parametrize("season", SEASONS)
def test_matches(test_data_dir, season):
    competition_id, season_id = season
    download_matches(competition_id, season_id, test_data_dir)
    path = convert_matches(competition_id, season_id, test_data_dir)
    folder = tables_dir(test_data_dir) / "matches"
    partition = f"competition_id={competition_id}/season_id={season_id}/"
    assert problems_in(folder, "statsbomb.matches", partition) == []

    matches = pl.read_parquet(path, hive_partitioning=False)
    assert matches.height == SEASON_MATCHES[season]
    assert matches["match_id"].n_unique() == matches.height
    assert matches.select("home_score", "away_score", "kick_off").null_count().row(0) == (0, 0, 0)
    assert (matches["home_team_gender"] == matches["away_team_gender"]).all()


@pytest.fixture(scope="module", params=MATCHES)
def match(request, test_data_dir):
    """One match's ID, published events and converted tables, keyed by table name."""
    match_id = request.param
    download_events(match_id, test_data_dir)
    written = convert_events(match_id, test_data_dir)
    events_file = source_path(f"events/{match_id}.json", test_data_dir)
    published = read_records(events_file)
    tables = {
        name.removeprefix("statsbomb."): pl.read_parquet(path, hive_partitioning=False)
        for name, path in written.items()
    }
    return match_id, published, tables


def test_event_tables_validate(match, test_data_dir):
    match_id, _, tables = match
    for table in tables:
        folder = tables_dir(test_data_dir) / table
        assert problems_in(folder, f"statsbomb.{table}", f"match_id={match_id}/") == []


def test_counts_match_the_published_file(match):
    match_id, published, tables = match
    events = tables["events"]
    shots = events.filter(pl.col("type_id") == EventType.SHOT.id)
    counts = (events.height, shots.height, shots["shot_deflected"].sum())
    assert counts == MATCH_COUNTS[match_id]
    assert events["id"].to_list() == [event["id"] for event in published]
    assert events["index"].to_list() == list(range(1, events.height + 1))

    links = sum(len(event.get("related_events", [])) for event in published)
    players = sum(len(event.get("shot", {}).get("freeze_frame", [])) for event in published)
    assert tables["related_events"].height == links
    assert tables["shot_freeze_frames"].height == players


def significant_digits(number):
    """Count the significant figures a number is published with."""
    return max(len(repr(abs(float(number))).replace(".", "").lstrip("0")), 1)


def test_decimals_hold_every_published_digit(match):
    _, published, tables = match
    events = tables["events"]
    paths = {
        "duration": ("duration",),
        "pass_length": ("pass", "length"),
        "pass_angle": ("pass", "angle"),
        "shot_statsbomb_xg": ("shot", "statsbomb_xg"),
    }
    for column, keys in paths.items():
        for event, value in zip(published, events[column], strict=True):
            number = event
            for key in keys:
                number = (number or {}).get(key)
            if number is None:
                assert value is None
            else:
                assert float(f"{value:.{significant_digits(number)}g}") == number


def test_every_shot_links_to_one_keeper_event(match):
    _, _, tables = match
    events, links = tables["events"], tables["related_events"]
    shots = events.filter(pl.col("type_id") == EventType.SHOT.id)
    keepers = events.filter(pl.col("type_id") == EventType.GOALKEEPER.id)
    linked = (
        shots.select(
            pl.col("id").alias("event_id"), "period", "timestamp", "duration",
            "shot_outcome_name", "shot_deflected",
        )
        .join(links, on="event_id")
        .join(keepers, left_on="related_event_id", right_on="id", suffix="_keeper")
    )
    assert linked["event_id"].sort().to_list() == shots["id"].sort().to_list()
    assert (linked["period"] == linked["period_keeper"]).all()
    flight = linked["timestamp_keeper"] - linked["timestamp"]
    assert (flight.dt.total_milliseconds() >= 0).all()

    # On target and not deflected, the shot's duration runs to the keeper event.
    direct = linked.filter(
        pl.col("shot_outcome_name").cast(pl.String).is_in(ON_TARGET)
        & ~pl.col("shot_deflected").fill_null(False)
    )
    seconds = (direct["timestamp_keeper"] - direct["timestamp"]).dt.total_milliseconds() / 1000
    assert ((seconds - direct["duration"]).abs() < 0.02).all()


def test_footer_names_the_commit(test_data_dir):
    download_events(EVERY_RUN_MATCH, test_data_dir)
    path = convert_events(EVERY_RUN_MATCH, test_data_dir)["statsbomb.events"]
    source = pq.read_schema(path).metadata[b"source"].decode()
    assert source == f"hudl/open-data@{OPEN_DATA_COMMIT}/data/events/{EVERY_RUN_MATCH}.json"

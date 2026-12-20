"""Converting synthetic StatsBomb records, for shapes and errors the sample files lack."""

import copy
import datetime
import json

import polars as pl
import pyarrow.parquet as pq
import pytest

from goalside.statsbomb._rows import clock_to_ms, flatten
from goalside.statsbomb.competitions import convert_competitions, scan_competitions
from goalside.statsbomb.event_types import (
    EVENTS_CODED_COLUMNS,
    SHOT_FREEZE_FRAMES_CODED_COLUMNS,
    ShotOutcome,
)
from goalside.statsbomb.events import (
    convert_events,
    scan_events,
    scan_related_events,
    scan_shot_freeze_frames,
)
from goalside.statsbomb.matches import convert_matches, scan_matches
from goalside.statsbomb.schemas import EVENTS, SHOT_FREEZE_FRAMES

SHOT_ID = "00000000-0000-0000-0000-000000000001"
KEEPER_ID = "00000000-0000-0000-0000-000000000002"


def named(id_, name):
    return {"id": id_, "name": name}


def event(event_id, index, type_, **extra):
    """An event with the keys every event has, then ``extra``."""
    record = {
        "id": event_id, "index": index, "period": 1, "timestamp": "00:01:45.581",
        "minute": 1, "second": 45, "type": type_, "possession": 6,
        "possession_team": named(10, "Home FC"), "play_pattern": named(1, "Regular Play"),
        "team": named(10, "Home FC"),
    }
    record.update(extra)
    return record


def make_events():
    """A deflected shot with one player in its freeze frame, and the keeper event it lists."""
    shot = {
        "statsbomb_xg": 0.054283623, "end_location": [120.0, 43.2, 0.5], "deflected": True,
        "outcome": named(97, "Goal"), "type": named(87, "Open Play"),
        "technique": named(93, "Normal"), "body_part": named(38, "Left Foot"),
        "freeze_frame": [{
            "location": [118.5, 40.0], "player": named(7, "Ann Keeper"),
            "position": named(1, "Goalkeeper"), "teammate": False,
        }],
    }
    return [
        event(
            SHOT_ID, 1, named(16, "Shot"), player=named(5, "Bea Shooter"),
            position=named(23, "Center Forward"), location=[108.5, 33.5], duration=0.276113,
            related_events=[KEEPER_ID], shot=shot,
        ),
        event(
            KEEPER_ID, 2, named(23, "Goal Keeper"), timestamp="00:01:46.548",
            team=named(20, "Away FC"), goalkeeper={"type": named(26, "Goal Conceded")},
        ),
    ]


def make_matches():
    """One match with no referee, stadium or fidelity versions, and a manager."""
    country = named(68, "England")
    return [{
        "match_id": 1, "match_date": "2023-10-01", "kick_off": "14:00:00.000",
        "competition": {
            "competition_id": 37, "country_name": "England", "competition_name": "Women's League",
        },
        "season": {"season_id": 281, "season_name": "2023/2024"},
        "home_team": {
            "home_team_id": 10, "home_team_name": "Home FC", "home_team_gender": "female",
            "home_team_group": None, "country": country, "managers": [{"id": 1, "name": "Cat"}],
        },
        "away_team": {
            "away_team_id": 20, "away_team_name": "Away FC", "away_team_gender": "female",
            "away_team_group": None, "country": country,
        },
        "home_score": 1, "away_score": 0, "match_status": "available",
        "match_status_360": "scheduled", "last_updated": "2024-05-19T11:11",
        "last_updated_360": None, "metadata": {"data_version": "1.1.0"}, "match_week": 1,
        "competition_stage": named(1, "Regular Season"),
    }]


def write(tmp_path, records):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(records), encoding="utf-8")
    return source


def test_flatten_joins_keys_and_splits_locations():
    record = {
        "home_team": {"home_team_id": 10, "country": {"id": 68}},
        "shot": {"end_location": [120.0, 43.2, 0.5], "type": {"id": 87}},
        "location": [1.0, 2.0],
        "related_events": ["a"],
    }
    assert flatten(record) == {
        "home_team_id": 10, "home_team_country_id": 68,
        "shot_end_location_x": 120.0, "shot_end_location_y": 43.2, "shot_end_location_z": 0.5,
        "shot_type_id": 87, "location_x": 1.0, "location_y": 2.0, "related_events": ["a"],
    }


def test_flatten_raises_on_a_fourth_coordinate():
    with pytest.raises(ValueError):
        flatten({"location": [1.0, 2.0, 3.0, 4.0]})


@pytest.mark.parametrize(
    "clock, milliseconds",
    [("00:00:00.000", 0), ("00:01:45.581", 105_581), ("01:02:03.004", 3_723_004)],
)
def test_clock_to_ms(clock, milliseconds):
    assert clock_to_ms(clock) == milliseconds


def test_events_convert_into_three_tables(tmp_path):
    source = write(tmp_path, make_events())
    written = convert_events(1, tmp_path, source=source)
    assert list(written) == [
        "statsbomb.events", "statsbomb.related_events", "statsbomb.shot_freeze_frames",
    ]

    shot, keeper = scan_events(tmp_path).collect().rows(named=True)
    assert shot["match_id"] == 1
    assert ShotOutcome(shot["shot_outcome_id"]) is ShotOutcome.GOAL
    assert shot["shot_end_location_z"] == 0.5
    assert shot["shot_deflected"] is True
    assert shot["shot_first_time"] is None
    assert keeper["shot_outcome_name"] is None
    assert keeper["player_id"] is None
    assert keeper["timestamp"] - shot["timestamp"] == datetime.timedelta(milliseconds=967)

    links = scan_related_events(tmp_path).collect()
    assert links.rows() == [(SHOT_ID, KEEPER_ID, 1)]
    (player,) = scan_shot_freeze_frames(tmp_path).collect().rows(named=True)
    assert (player["event_id"], player["freeze_frame_index"]) == (SHOT_ID, 0)
    assert (player["location_x"], player["location_y"]) == (118.5, 40.0)
    assert player["teammate"] is False


def test_a_match_without_shots_or_links_writes_empty_tables(tmp_path):
    source = write(tmp_path, [event(SHOT_ID, 1, named(18, "Half Start"))])
    convert_events(1, tmp_path, source=source)
    assert scan_related_events(tmp_path).collect().height == 0
    assert scan_shot_freeze_frames(tmp_path).collect().height == 0


def test_converting_again_replaces_the_match(tmp_path):
    events = make_events()
    both_events = write(tmp_path, events)
    convert_events(1, tmp_path, source=both_events)
    keeper_event = write(tmp_path, events[1:])
    convert_events(1, tmp_path, source=keeper_event)
    assert scan_events(tmp_path).collect()["id"].to_list() == [KEEPER_ID]


def test_event_footer_names_the_source_and_match(tmp_path):
    source = write(tmp_path, make_events())
    written = convert_events(1, tmp_path, source=source)
    metadata = pq.read_schema(written["statsbomb.events"]).metadata
    assert metadata[b"source"] == b"source.json"
    assert metadata[b"match_id"] == b"1"
    assert metadata[b"credit"].startswith(b"Data: StatsBomb")


def set_value(record, keys, value):
    """Set a nested value, with ``keys`` as the path to it."""
    for key in keys[:-1]:
        record = record[key]
    record[keys[-1]] = value


@pytest.mark.parametrize(
    "keys, value, message",
    [
        ((0, "shot", "spin"), True, "keys outside statsbomb.events ['shot_spin']"),
        ((0, "shot", "outcome"), named(97, "Saved"), "shot_outcome (ShotOutcome): [(97, 'Saved')]"),
        ((0, "shot", "outcome"), named(999, "New"), "shot_outcome (ShotOutcome): [(999, 'New')]"),
        ((0, "location"), [1.0, 2.0, 3.0], "['location_z']"),
        (
            (0, "shot", "freeze_frame", 0, "position"), named(99, "Libero"),
            "position (Position): [(99, 'Libero')]",
        ),
        (
            (0, "shot", "freeze_frame", 0, "keeper"), True,
            "keys outside statsbomb.shot_freeze_frames ['keeper']",
        ),
    ],
)
def test_values_outside_the_schema_raise_and_write_nothing(tmp_path, keys, value, message):
    events = make_events()
    set_value(events, keys, value)
    source = write(tmp_path, events)
    with pytest.raises(ValueError) as error:
        convert_events(1, tmp_path, source=source)
    assert message in str(error.value)
    assert not (tmp_path / "statsbomb").exists()


def test_an_event_without_a_required_key_raises(tmp_path):
    events = make_events()
    del events[1]["timestamp"]
    source = write(tmp_path, events)
    with pytest.raises(ValueError, match=r"missing \['timestamp'\]"):
        convert_events(1, tmp_path, source=source)


def test_matches_convert_with_optional_objects_missing(tmp_path):
    source = write(tmp_path, make_matches())
    path = convert_matches(37, 281, tmp_path, source=source)
    assert b"match_id" not in pq.read_schema(path).metadata
    (match,) = scan_matches(tmp_path).collect().rows(named=True)
    assert (match["competition_id"], match["season_id"]) == (37, 281)
    assert (match["home_team_id"], match["home_team_gender"]) == (10, "female")
    assert match["home_team_country_name"] == "England"
    assert match["match_date"] == datetime.date(2023, 10, 1)
    assert match["kick_off"] == datetime.time(14)
    assert match["last_updated"] == datetime.datetime(2024, 5, 19, 11, 11)
    assert match["metadata_data_version"] == "1.1.0"
    assert match["metadata_shot_fidelity_version"] is None
    assert match["referee_id"] is None and match["stadium_id"] is None


def test_matches_of_another_season_raise(tmp_path):
    source = write(tmp_path, make_matches())
    with pytest.raises(ValueError, match=r"\[\(37, 281\)\], expected \(37, 90\)"):
        convert_matches(37, 90, tmp_path, source=source)


def test_a_match_with_an_unknown_key_raises(tmp_path):
    matches = copy.deepcopy(make_matches())
    matches[0]["attendance"] = 1000
    source = write(tmp_path, matches)
    with pytest.raises(ValueError, match="attendance"):
        convert_matches(37, 281, tmp_path, source=source)


def test_competitions_convert_into_one_unpartitioned_table(tmp_path):
    record = {
        "competition_id": 37, "season_id": 281, "country_name": "England",
        "competition_name": "Women's League", "competition_gender": "female",
        "competition_youth": False, "competition_international": False,
        "season_name": "2023/2024", "match_updated": "2024-09-28T20:46:38.893391",
        "match_updated_360": "2021-06-13T16:17:31.694", "match_available_360": None,
        "match_available": "2024-09-28T20:46:38.893391",
    }
    source = write(tmp_path, [record])
    path = convert_competitions(tmp_path, source=source)
    assert path.parent.name == "competitions"
    competitions = scan_competitions(tmp_path).collect()
    assert competitions["competition_gender"].cast(pl.String).to_list() == ["female"]
    assert competitions["match_available_360"].to_list() == [None]

    del record["competition_gender"]
    source = write(tmp_path, [record])
    with pytest.raises(ValueError, match=r"missing \['competition_gender'\]"):
        convert_competitions(tmp_path, source=source)


@pytest.mark.parametrize(
    "schema, coded_columns",
    [(EVENTS, EVENTS_CODED_COLUMNS), (SHOT_FREEZE_FRAMES, SHOT_FREEZE_FRAMES_CODED_COLUMNS)],
)
def test_coded_columns_are_in_the_schema(schema, coded_columns):
    names = set(schema.columns.names)
    for column in coded_columns:
        assert {f"{column}_id", f"{column}_name"} <= names


@pytest.mark.parametrize("enum", sorted(set(EVENTS_CODED_COLUMNS.values()), key=str))
def test_labels_are_unique_within_each_enum(enum):
    labels = enum.labels()
    assert len(labels) == len(set(labels))

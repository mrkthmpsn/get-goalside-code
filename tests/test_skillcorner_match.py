"""Converting synthetic match.json files into the four match tables."""

import copy
import datetime
import json

import polars as pl
import pyarrow.parquet as pq
import pytest

from goalside.skillcorner._csv import clock_to_ms
from goalside.skillcorner.match import (
    convert_match,
    flatten,
    scan_match_player_periods,
    scan_matches,
)
from goalside.skillcorner.schemas import (
    MATCH_PERIODS,
    MATCH_PLAYER_PERIODS,
    MATCH_PLAYERS,
    MATCHES,
)

MATCH_ID = 1


def team(team_id, name):
    return {"id": team_id, "name": name, "short_name": name[:6], "acronym": name[:3].upper()}


def kit(kit_id, team_id):
    season = {"id": 7, "start_year": 2020, "end_year": 2021, "name": "2020/2021"}
    return {
        "id": kit_id, "team_id": team_id, "season": season, "name": "Home",
        "jersey_color": "#ff8000", "number_color": "#ffffff",
    }


def by_period(period, start_frame, end_frame):
    return {
        "name": f"period_{period}", "minutes_tip": 10.5, "minutes_otip": 8.25,
        "start_frame": start_frame, "end_frame": end_frame, "minutes_played": 20.0,
    }


def player(player_id, start_time, end_time, periods, **extra):
    """A player whose playing time covers ``periods``, a list of ``by_period`` entries."""
    total = None
    if periods:
        total = {
            "minutes_tip": 21.0, "minutes_otip": 16.5,
            "start_frame": periods[0]["start_frame"], "end_frame": periods[-1]["end_frame"],
            "minutes_played": 40.0, "minutes_played_regular_time": 40.0,
        }
    record = {
        "player_role": {
            "id": 3, "position_group": "Central Defender", "name": "Left Center Back", "acronym": "LCB",
        },
        "start_time": start_time, "end_time": end_time, "number": player_id % 100,
        "yellow_card": 0, "red_card": 0, "injured": False, "goal": 0, "own_goal": 0,
        "playing_time": {"total": total, "by_period": periods},
        "team_player_id": player_id * 10, "team_id": 10, "id": player_id,
        "first_name": "Ann ", "last_name": "Example", "short_name": "A. Example",
        "birthday": "1996-09-04", "trackable_object": player_id + 5000, "gender": "male",
    }
    record.update(extra)
    return record


def make_match():
    """A match.json with a starter subbed off, a substitute and an unused substitute.

    The substitute's ``by_period`` lists period 2 first, as some published files do.
    """
    starter_periods = [by_period(1, 10, 100)]
    substitute_periods = [by_period(2, 300, 400), by_period(1, 150, 200)]
    return {
        "id": MATCH_ID, "home_team_score": 0, "away_team_score": 1,
        "date_time": "2024-12-21T06:00:00Z",
        "stadium": {"id": 2914, "name": "Kayo Stadium", "city": "Moreton Bay", "capacity": None},
        "home_team": team(10, "Home Team"), "home_team_kit": kit(1, 10),
        "away_team": team(20, "Away Team"), "away_team_kit": kit(2, 20),
        "home_team_coach": None, "away_team_coach": None,
        "home_team_playing_time": {"minutes_tip": 37.19, "minutes_otip": 22.84},
        "away_team_playing_time": {"minutes_tip": 22.84, "minutes_otip": 37.19},
        "competition_edition": {
            "id": 870,
            "competition": {
                "id": 61, "area": "AUS", "name": "A-League", "gender": "male", "age_group": "adult",
            },
            "season": {"id": 95, "start_year": 2024, "end_year": 2025, "name": "2024/2025"},
            "name": "AUS - A-League - 2024/2025",
        },
        "match_periods": [
            {
                "period": 1, "name": "period_1", "start_frame": 10, "end_frame": 200,
                "duration_frames": 190, "duration_minutes": 0.32,
            },
            {
                "period": 2, "name": "period_2", "start_frame": 210, "end_frame": 400,
                "duration_frames": 190, "duration_minutes": 0.32,
            },
        ],
        "competition_round": {
            "id": 614, "name": "Round 9", "round_number": 9, "potential_overtime": False,
        },
        "referees": [],
        "players": [
            player(
                101, "00:00:00", "00:33:06", starter_periods,
                last_modified="2026-04-01T13:19:03.072753Z",
            ),
            player(102, "01:26:57", None, substitute_periods),
            player(103, None, None, []),
        ],
        "status": "closed",
        "home_team_side": ["right_to_left", "left_to_right"],
        "ball": {"trackable_object": 55},
        "pitch_length": 105,
        "pitch_width": 68,
    }


def write_match(tmp_path, match):
    source = tmp_path / f"{match['id']}_match.json"
    source.write_text(json.dumps(match), encoding="utf-8")
    return source


@pytest.fixture
def match():
    """``make_match()``, with the starter also publishing ``sequences``."""
    record = make_match()
    record["players"][0]["playing_time"]["sequences"] = [
        {"period": "period_1", "start_frame": 10, "end_frame": 100}
    ]
    return record


def convert(tmp_path, match):
    return convert_match(match["id"], tmp_path, source=write_match(tmp_path, match))


def test_clock_to_ms_reads_both_published_forms():
    assert clock_to_ms("96:36.9") == 5_796_900
    assert clock_to_ms("01:26:57") == 5_217_000
    assert clock_to_ms(None) is None


def test_flatten_joins_nested_keys():
    nested = {"a": {"b": {"c": 1}, "d": None}, "e": [1]}
    assert flatten(nested) == {"a_b_c": 1, "a_d": None, "e": [1]}


def test_writes_four_tables_with_their_schemas(tmp_path, match):
    paths = convert(tmp_path, match)
    schemas = (MATCHES, MATCH_PERIODS, MATCH_PLAYERS, MATCH_PLAYER_PERIODS)
    assert list(paths) == [schema.name for schema in schemas]
    for schema in schemas:
        written = pq.read_schema(paths[schema.name])
        assert written.remove_metadata().equals(schema.columns)
        assert written.metadata[b"source"] == b"1_match.json"


def test_match_row_is_flattened(tmp_path, match):
    row = pl.read_parquet(convert(tmp_path, match)["skillcorner.matches"]).row(0, named=True)
    assert row["home_team_short_name"] == "Home T"
    assert row["competition_edition_competition_name"] == "A-League"
    assert row["stadium_capacity"] is None
    assert row["date_time"] == datetime.datetime(2024, 12, 21, 6, 0, tzinfo=datetime.UTC)
    assert (row["pitch_length"], row["pitch_width"]) == (105, 68)


def test_periods_carry_the_home_team_side(tmp_path, match):
    periods = pl.read_parquet(convert(tmp_path, match)["skillcorner.match_periods"])
    assert periods.select("period", "start_frame", "home_team_side").rows() == [
        (1, 10, "right_to_left"),
        (2, 210, "left_to_right"),
    ]


def test_players_keep_published_order_and_nulls(tmp_path, match):
    players = pl.read_parquet(convert(tmp_path, match)["skillcorner.match_players"])
    assert players["id"].to_list() == [101, 102, 103]
    assert players["start_time"].to_list() == [
        datetime.timedelta(0), datetime.timedelta(seconds=5217), None
    ]
    assert players["end_time"].to_list() == [datetime.timedelta(seconds=1986), None, None]
    assert players["playing_time_total_minutes_played"].to_list() == [40.0, 40.0, None]
    assert players["last_modified"].null_count() == 2
    assert players["birthday"][0] == datetime.date(1996, 9, 4)


def test_player_periods_sorted_with_period_parsed(tmp_path, match):
    periods = pl.read_parquet(convert(tmp_path, match)["skillcorner.match_player_periods"])
    assert periods.select("player_id", "period", "name", "start_frame").rows() == [
        (101, 1, "period_1", 10),
        (102, 1, "period_1", 150),
        (102, 2, "period_2", 300),
    ]


def test_sequences_in_another_order_are_accepted(tmp_path, match):
    match["players"][1]["playing_time"]["sequences"] = [
        {"period": "period_1", "start_frame": 150, "end_frame": 200},
        {"period": "period_2", "start_frame": 300, "end_frame": 400},
    ]
    convert(tmp_path, match)


def broken(match, change):
    record = copy.deepcopy(match)
    change(record)
    return record


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda record: record.update(id=2), "holds match 2, expected 1"),
        (
            lambda record: record.update(weather="rain"),
            r"keys outside skillcorner.matches \['weather'\]",
        ),
        (lambda record: record["stadium"].pop("city"), r"missing \['stadium_city'\]"),
        (lambda record: record["players"][0].update(nickname="Annie"), r"\['nickname'\]"),
        (lambda record: record["match_periods"][0].update(added_time=3), r"\['added_time'\]"),
        (lambda record: record.update(home_team_coach={"id": 1}), "home_team_coach is published"),
        (lambda record: record.update(referees=[{"id": 1}]), "referees are published"),
        (lambda record: record["home_team_side"].pop(), "1 home_team_side entries for 2 periods"),
        (
            lambda record: (
                record["players"][0]["playing_time"]["sequences"][0].update(end_frame=99)
            ),
            "sequences differ from by_period",
        ),
    ],
)
def test_conversion_errors(tmp_path, match, change, message):
    source = write_match(tmp_path, broken(match, change))
    with pytest.raises(ValueError, match=message):
        convert_match(MATCH_ID, tmp_path, source=source)


def test_scans_read_every_match_and_reruns_replace(tmp_path, match):
    convert(tmp_path, match)
    second = broken(match, lambda record: record.update(id=2))
    convert_match(2, tmp_path, source=write_match(tmp_path, second))
    convert(tmp_path, match)

    matches = scan_matches(tmp_path).collect()
    assert sorted(matches["match_id"].to_list()) == [1, 2]
    assert matches.schema["match_id"] == pl.Int32
    player_periods = scan_match_player_periods(tmp_path).collect()
    assert player_periods.group_by("match_id").len().sort("match_id").rows() == [(1, 3), (2, 3)]

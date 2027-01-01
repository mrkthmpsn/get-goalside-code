"""The DFL's tables, converted from the seven matches' published files.

The files come from ``GOALSIDE_DFL_SOURCE_DIR``, a folder of the figshare
files downloaded by hand, and the tests are skipped without it. The match
information tests run on every run that has the folder; the position tests
convert 349–419 MB per match, about 30 seconds each, and also need
``--run-large``. Tables are written into the ``test_data_dir`` cache.
"""

import polars as pl
import pytest

from goalside.dfl._source import POSITIONS as POSITIONS_KIND
from goalside.dfl._source import locate_source, tables_dir
from goalside.dfl.constants import BALL_TEAM_ID, REFEREE_TEAM_ID
from goalside.dfl.match_information import (
    convert_match_information,
    scan_match_players,
    scan_match_referees,
    scan_match_teams,
    scan_matches,
)
from goalside.dfl.positions import convert_positions, scan_positions
from goalside.schemas import validate

# Squad players and players who played (those with a PlayingPosition) in each match.
SQUADS = {
    "DFL-MAT-J03WMX": (40, 32),
    "DFL-MAT-J03WN1": (40, 29),
    "DFL-MAT-J03WOH": (39, 32),
    "DFL-MAT-J03WOY": (40, 32),
    "DFL-MAT-J03WPY": (40, 31),
    "DFL-MAT-J03WQQ": (40, 31),
    "DFL-MAT-J03WR9": (40, 31),
}

# Frame sets and Frame elements in each positions file, counted by a separate parser.
POSITION_COUNTS = {
    "DFL-MAT-J03WMX": (62, 3_795_142),
    "DFL-MAT-J03WN1": (58, 3_549_641),
    "DFL-MAT-J03WOH": (56, 3_155_922),
    "DFL-MAT-J03WOY": (55, 3_278_328),
    "DFL-MAT-J03WPY": (55, 3_362_853),
    "DFL-MAT-J03WQQ": (55, 3_220_946),
    "DFL-MAT-J03WR9": (53, 3_376_630),
}

# The referee and both assistants are tracked only in the two Bundesliga matches.
REFEREES_TRACKED = {"DFL-MAT-J03WMX", "DFL-MAT-J03WN1"}

# The guest team plays with ten after a red card in these two.
RED_CARDS = {"DFL-MAT-J03WN1", "DFL-MAT-J03WQQ"}

TABLES = ["matches", "match_teams", "match_players", "match_referees"]


def count_frames(path):
    """Count ``<Frame `` in a file's bytes, independently of the XML parser."""
    tag = b"<Frame "
    count, tail = 0, b""
    with open(path, "rb") as file:
        while chunk := file.read(1 << 24):
            block = tail + chunk
            count += block.count(tag)
            tail = block[-(len(tag) - 1):]
    return count


@pytest.mark.parametrize("match_id", SQUADS)
def test_match_information_converts_and_validates(match_id, dfl_source_dir, test_data_dir):
    data = test_data_dir / "dfl-open-data"
    convert_match_information(match_id, data, source=dfl_source_dir)
    for table in TABLES:
        report = validate(tables_dir(data) / table, f"dfl.{table}", 1)
        assert report.ok, str(report)

    def for_match(lazy):
        return lazy.filter(pl.col("match_id") == match_id).collect()

    squad, played = SQUADS[match_id]
    players = for_match(scan_match_players(data))
    assert players.height == squad
    assert players["PlayingPosition"].is_not_null().sum() == played
    assert players["Starting"].sum() == 22
    assert players.group_by("TeamId").agg(pl.col("TeamLeader").sum())["TeamLeader"].to_list() == [1, 1]
    teams = for_match(scan_match_teams(data))
    assert sorted(teams["Role"].to_list()) == ["guest", "home"]
    assert set(players["TeamId"]) == set(teams["TeamId"])
    assert for_match(scan_match_referees(data)).height == 5
    match = for_match(scan_matches(data)).row(0, named=True)
    assert (match["PitchX"], match["PitchY"]) == (105.0, 68.0)
    assert {match["HomeTeamId"], match["GuestTeamId"]} == set(teams["TeamId"])


@pytest.mark.large
@pytest.mark.parametrize("match_id", POSITION_COUNTS)
def test_positions_convert_every_frame(match_id, dfl_source_dir, test_data_dir):
    data = test_data_dir / "dfl-open-data"
    convert_match_information(match_id, data, source=dfl_source_dir)
    summary = convert_positions(match_id, data, source=dfl_source_dir)
    frame_sets, rows = POSITION_COUNTS[match_id]
    assert (summary.frame_sets, summary.rows) == (frame_sets, rows)
    assert count_frames(locate_source(POSITIONS_KIND, match_id, source=dfl_source_dir)) == rows
    assert summary.frame_sets_with_gaps == 0
    report = validate(tables_dir(data) / "positions", "dfl.positions", 1)
    assert report.ok, str(report)

    positions = scan_positions(data).filter(pl.col("match_id") == match_id)
    match = scan_matches(data).filter(pl.col("match_id") == match_id).collect().row(0, named=True)
    home, guest = match["HomeTeamId"], match["GuestTeamId"]
    per_frame = (
        positions.group_by("N")
        .agg(
            (pl.col("TeamId") == BALL_TEAM_ID).sum().alias("ball"),
            (pl.col("TeamId") == home).sum().alias("home"),
            (pl.col("TeamId") == guest).sum().alias("guest"),
            (pl.col("TeamId") == REFEREE_TEAM_ID).sum().alias("referees"),
        )
        .collect()
    )
    assert per_frame.height == sum(summary.ball_frames.values())
    assert set(per_frame["ball"]) == {1}
    assert set(per_frame["home"]) == {11}
    assert set(per_frame["guest"]) == ({10, 11} if match_id in RED_CARDS else {11})
    assert set(per_frame["referees"]) == ({3} if match_id in REFEREES_TRACKED else {0})

    # The players with a frame set are exactly those given a playing position.
    players = scan_match_players(data).filter(pl.col("match_id") == match_id).collect()
    played = set(players.filter(pl.col("PlayingPosition").is_not_null())["PersonId"])
    tracked = positions.filter(pl.col("TeamId").is_in([home, guest])).select("PersonId").unique()
    assert set(tracked.collect()["PersonId"]) == played

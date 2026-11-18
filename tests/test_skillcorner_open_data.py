"""Every SkillCorner table, converted from the published files of the opendata matches.

Match 1925299's CSVs and ``match.json`` run on every test run; ``--run-large``
adds the other 19 matches in ``opendata/data/matches/`` (about 100 MB of dynamic
events) and every match's tracking (about 1.8 GB). Files are downloaded once
into the ``test_data_dir`` cache.
"""

from pathlib import Path
from typing import NamedTuple

import numpy as np
import polars as pl
import pytest

from goalside.io.parquet import partition_path, row_groups
from goalside.schemas import validate
from goalside.skillcorner._opendata import tables_dir
from goalside.skillcorner.dynamic_events import (
    convert_dynamic_events,
    download_dynamic_events,
    scan_dynamic_events,
)
from goalside.skillcorner.movement import with_movement
from goalside.skillcorner.match import (
    convert_match,
    download_match,
    scan_matches,
    scan_match_periods,
    scan_match_players,
)
from goalside.skillcorner.phases_of_play import (
    convert_phases_of_play,
    download_phases_of_play,
    scan_phases_of_play,
)
from goalside.skillcorner.event_types import EventType
from goalside.skillcorner.facing import JOINT_INDEX, facing_angle, joint_arrays, to_facing_frame
from goalside.skillcorner.frames import (
    DYNAMIC_EVENTS_COORDINATES,
    PHASES_OF_PLAY_COORDINATES,
    pose_frame,
    pose_tracking_rows,
    to_pitch_frame,
)
from goalside.skillcorner.pose import (
    SAMPLE_MATCH_ID,
    convert_pose,
    download_pose_match,
    download_pose_sample,
    scan_pose,
    scan_pose_frames,
    scan_pose_players,
)
from goalside.skillcorner.schemas import (
    DYNAMIC_EVENTS,
    MATCH_PERIODS,
    MATCH_PLAYER_PERIODS,
    MATCH_PLAYERS,
    MATCHES,
    PHASES_OF_PLAY,
    POSE,
    POSE_FRAMES,
    POSE_PLAYERS,
    TRACKING,
    TRACKING_FRAMES,
)
from goalside.skillcorner.tracking import (
    convert_tracking,
    download_tracking,
    scan_tracking,
    scan_tracking_frames,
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

# Dynamic Events player IDs missing from the match's match.json lineup, as published.
# In 1953632, M. Ghossaini is 972981 in match.json and 973077 in his 35 Dynamic Events records.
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


def match_problems(test_data_dir, schema, match_id):
    """Validate a table and keep the problems in one match's partition or the table as a whole."""
    table_folder = tables_dir(test_data_dir) / schema.table
    partition = f"match_id={match_id}"
    report = validate(table_folder, schema.name, schema.version, raise_on_error=False)
    return [
        problem for problem in report.problems
        if problem.file is None or problem.file.parts[0] == partition
    ]


@pytest.mark.parametrize("schema", ALL_SCHEMAS, ids=lambda schema: schema.name)
def test_tables_validate_with_no_problems(converted_match, test_data_dir, schema):
    assert match_problems(test_data_dir, schema, converted_match.match_id) == []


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


# Counts from an independent converter, for the matches counted when it was written.
TRACKING_COUNTS = {
    1925299: {
        "frames_without_period": 19,
        "frames_without_players": 13_340,
        "player_frames": 1_054_724,
    },
    1996435: {"player_frames": 957_682},
}


@pytest.fixture(scope="module")
def converted_tracking(converted_match, test_data_dir):
    """Download and convert one match's tracking, about 90–100 MB, once per match."""
    download_tracking(converted_match.match_id, test_data_dir)
    return convert_tracking(converted_match.match_id, test_data_dir)


@pytest.mark.large
@pytest.mark.parametrize("schema", (TRACKING, TRACKING_FRAMES), ids=lambda schema: schema.name)
def test_tracking_validates_with_no_problems(
    converted_match, converted_tracking, test_data_dir, schema
):
    assert match_problems(test_data_dir, schema, converted_match.match_id) == []


@pytest.mark.large
def test_tracking_counts(converted_match, converted_tracking):
    expected = TRACKING_COUNTS.get(converted_match.match_id, {})
    counted = {name: getattr(converted_tracking, name) for name in expected}
    assert counted == expected


@pytest.mark.large
def test_null_period_records_are_the_frames_outside_the_periods(
    converted_match, converted_tracking
):
    """Records number every frame from 0, and those outside match.json's periods have no period."""
    records = converted_tracking.frames + converted_tracking.frames_without_period
    last_frame = records - 1
    periods = pl.read_parquet(converted_match.tables[MATCH_PERIODS.name])
    in_periods = sum(
        min(end_frame, last_frame) - start_frame + 1
        for start_frame, end_frame in periods.select("start_frame", "end_frame").rows()
    )
    assert converted_tracking.frames == in_periods


@pytest.mark.large
def test_tracking_players_are_in_the_lineup_and_number_22(
    converted_match, converted_tracking, test_data_dir
):
    match_id = converted_match.match_id
    tracking = scan_tracking(test_data_dir).filter(pl.col("match_id") == match_id)
    lineup = pl.read_parquet(converted_match.tables[MATCH_PLAYERS.name])["id"]
    tracked = tracking.select("player_id").unique().collect()["player_id"]
    assert set(tracked.to_list()) <= set(lineup.to_list())
    players_per_frame = tracking.group_by("period", "frame").len().collect()["len"]
    assert set(players_per_frame.to_list()) == {22}


@pytest.mark.large
def test_tracking_frames_lie_within_their_period(
    converted_match, converted_tracking, test_data_dir
):
    match_id = converted_match.match_id
    frames = scan_tracking_frames(test_data_dir).filter(pl.col("match_id") == match_id)
    ranges = frames.group_by("period").agg(
        pl.col("frame").min().alias("first"), pl.col("frame").max().alias("last")
    )
    periods = pl.read_parquet(converted_match.tables[MATCH_PERIODS.name])
    joined = ranges.collect().join(periods, on="period")
    assert joined.height == periods.height
    outside = joined.filter(
        (pl.col("first") < pl.col("start_frame")) | (pl.col("last") > pl.col("end_frame"))
    )
    assert outside.height == 0


# Body pose: the sample every run, the two full matches with --run-large.
SAMPLE_COUNTS = {
    "frames": 309,
    "frames_without_period": 0,
    "player_frames": 9_888,
    "off_pitch_player_frames": 3_090,
    "off_pitch_pose_rows": 0,
    "pose_rows": 143_637,
}
# Joint observations in each archive, counted independently of the converter.
POSE_ROWS = {1925299: 44_680_735, 1996435: 45_583_070}
POSE_MATCH_IDS = [pytest.param(match_id, marks=pytest.mark.large) for match_id in sorted(POSE_ROWS)]


@pytest.fixture(scope="module")
def converted_sample(test_data_dir):
    """Convert the pose sample into its own data directory, apart from match 1925299's tables."""
    match_json = download_match(SAMPLE_MATCH_ID, test_data_dir)
    sample = download_pose_sample(test_data_dir)
    sample_dir = test_data_dir / "pose-sample"
    convert_match(SAMPLE_MATCH_ID, sample_dir, source=match_json)
    summary = convert_pose(SAMPLE_MATCH_ID, sample_dir, source=sample)
    return sample_dir, summary


def test_pose_sample_converts_and_validates(converted_sample):
    sample_dir, summary = converted_sample
    counted = {name: getattr(summary, name) for name in SAMPLE_COUNTS}
    assert counted == SAMPLE_COUNTS
    for schema in (POSE, POSE_FRAMES, POSE_PLAYERS):
        assert match_problems(sample_dir, schema, SAMPLE_MATCH_ID) == []


def test_pose_sample_players_and_joints(converted_sample):
    sample_dir, _ = converted_sample
    pose = scan_pose(sample_dir).collect()
    players = scan_pose_players(sample_dir).collect()
    lineup = scan_match_players(sample_dir).collect()["id"].to_list()
    assert set(pose.group_by("frame", "player_id").len()["len"].to_list()) == {29}
    assert set(players.group_by("frame").len()["len"].to_list()) == {22}
    assert set(players["player_id"].to_list()) <= set(lineup)


@pytest.fixture(scope="module", params=POSE_MATCH_IDS)
def converted_pose(request, test_data_dir):
    """Download (or find cached), verify and convert one full match's pose, about 600 MB."""
    match_id = request.param
    match_json = download_match(match_id, test_data_dir)
    convert_match(match_id, test_data_dir, source=match_json)
    tracking_partition = tables_dir(test_data_dir) / TRACKING.table / f"match_id={match_id}"
    if not tracking_partition.exists():
        download_tracking(match_id, test_data_dir)
        convert_tracking(match_id, test_data_dir)
    archive = download_pose_match(match_id, test_data_dir)
    summary = convert_pose(match_id, test_data_dir, source=archive)
    return match_id, summary


POSE_SCHEMAS = (POSE, POSE_FRAMES, POSE_PLAYERS)


@pytest.mark.parametrize("schema", POSE_SCHEMAS, ids=lambda schema: schema.name)
def test_full_pose_validates(converted_pose, test_data_dir, schema):
    match_id, _ = converted_pose
    assert match_problems(test_data_dir, schema, match_id) == []


def test_full_pose_counts(converted_pose):
    """Joint rows kept and joint rows of off-pitch players add up to the published total."""
    match_id, summary = converted_pose
    assert summary.pose_rows + summary.off_pitch_pose_rows == POSE_ROWS[match_id]
    assert summary.frames_without_period == 47


def test_full_pose_frames_lie_within_their_period(converted_pose, test_data_dir):
    match_id, _ = converted_pose
    frames = scan_pose_frames(test_data_dir).filter(pl.col("match_id") == match_id)
    ranges = frames.group_by("period").agg(
        pl.col("frame").min().alias("first"), pl.col("frame").max().alias("last")
    )
    periods = scan_match_periods(test_data_dir).filter(pl.col("match_id") == match_id)
    joined = ranges.join(periods, on="period").collect()
    assert joined.height == 2
    outside = joined.filter(
        (pl.col("first") < pl.col("start_frame") * 2.5)
        | (pl.col("last") > pl.col("end_frame") * 2.5 + 2)
    )
    assert outside.height == 0


def test_full_pose_players_match_tracking_on_paired_frames(converted_pose, test_data_dir):
    """Pose frames divisible by 5 pair exactly with a tracking frame, 2 pose frames per 5."""
    match_id, _ = converted_pose
    players = (
        scan_pose_players(test_data_dir)
        .filter((pl.col("match_id") == match_id) & (pl.col("frame") % 5 == 0))
        .select("period", (pl.col("frame") * 2 // 5).alias("frame"), "player_id")
    )
    tracking = (
        scan_tracking(test_data_dir)
        .filter(pl.col("match_id") == match_id)
        .select("period", "frame", "player_id")
    )
    tracked_frames = tracking.select("period", "frame").unique()
    paired = players.join(tracked_frames, on=["period", "frame"])
    only_in_pose = paired.join(tracking, on=["period", "frame", "player_id"], how="anti").collect()
    only_in_tracking = tracking.join(paired, on=["period", "frame", "player_id"], how="anti")
    only_in_tracking = only_in_tracking.join(
        players.select("period", "frame").unique(), on=["period", "frame"]
    ).collect()
    assert only_in_pose.height == 0
    assert only_in_tracking.height == 0


def test_full_pose_window_reads_one_row_group(converted_pose, test_data_dir):
    match_id, _ = converted_pose
    path = partition_path(tables_dir(test_data_dir), POSE, match_id=match_id, period=1)
    groups = row_groups(path)
    first = groups[1]["min"]
    last = first + 12
    overlapping = [group for group in groups if group["min"] <= last and group["max"] >= first]
    assert len(overlapping) == 1


def test_full_pose_and_tracking_frames_pair_at_the_same_timestamps(converted_pose, test_data_dir):
    """Every coinciding tracking frame finds its pose frame, at the same clock time."""
    match_id, _ = converted_pose
    tracking_frames = (
        scan_tracking_frames(test_data_dir)
        .filter(pl.col("match_id") == match_id)
        .select("period", "frame", "timestamp")
    )
    pose_frames = (
        scan_pose_frames(test_data_dir)
        .filter(pl.col("match_id") == match_id)
        .select(
            "period",
            pl.col("frame").alias("pose_frame"),
            pl.col("timestamp").alias("pose_timestamp"),
        )
    )
    coinciding = pose_tracking_rows(tracking_frames)
    paired = coinciding.join(pose_frames, on=["period", "pose_frame"], how="left").collect()
    assert paired.height > 0
    assert paired["pose_timestamp"].null_count() == 0
    assert (paired["pose_timestamp"] == paired["timestamp"]).all()


def distance(x_column, y_column, other_x_column, other_y_column):
    """An expression for the distance between two (x, y) column pairs."""
    dx = pl.col(x_column) - pl.col(other_x_column)
    dy = pl.col(y_column) - pl.col(other_y_column)
    return (dx**2 + dy**2).sqrt()


def test_sample_events_in_the_pitch_frame_sit_on_the_players_mid_hip(
    converted_sample, test_data_dir
):
    """1925299's 5 events inside the sample's tracking frames, against the event player's midHip."""
    sample_dir, _ = converted_sample
    events_csv = download_dynamic_events(SAMPLE_MATCH_ID, test_data_dir)
    convert_dynamic_events(SAMPLE_MATCH_ID, sample_dir, source=events_csv)
    in_sample = pl.col("frame_start").is_between(49_795, 49_918)
    events = scan_dynamic_events(sample_dir).filter(in_sample)
    events = to_pitch_frame(events, DYNAMIC_EVENTS_COORDINATES)
    events = events.with_columns(pose_frame=pose_frame(pl.col("frame_start")))
    mid_hips = scan_pose(sample_dir).filter(pl.col("joint").cast(pl.String) == "midHip")
    joined = events.join(
        mid_hips, left_on=["pose_frame", "player_id"], right_on=["frame", "player_id"]
    )
    distances = joined.select(
        distance("x_start", "y_start", "x", "y").alias("distance"),
        pl.col("attacking_side").cast(pl.String),
    ).collect()
    assert distances.height == 5
    assert distances["attacking_side"].to_list().count("right_to_left") == 2
    assert distances["distance"].max() < 0.25


EVENT_POSITIONS = (
    ("frame_start", "player_id", "x_start", "y_start"),
    ("frame_end", "player_id", "x_end", "y_end"),
    (
        "frame_start",
        "player_in_possession_id",
        "player_in_possession_x_start",
        "player_in_possession_y_start",
    ),
)


@pytest.mark.large
@pytest.mark.parametrize("frame_column, player_column, x_column, y_column", EVENT_POSITIONS)
def test_events_in_the_pitch_frame_match_tracking(
    converted_match,
    converted_tracking,
    test_data_dir,
    frame_column,
    player_column,
    x_column,
    y_column,
):
    """Flipped event positions lie on the player's tracking position, and unflipped ones 50 m off.

    In the 10 matches whose match.json publishes playing_time.sequences the
    flipped positions equal tracking's; in the other 10 their medians are
    0.14-0.27 m. Unflipped, right_to_left rows lie at least 50 m away.
    """
    match_id = converted_match.match_id
    raw = scan_dynamic_events(test_data_dir).filter(pl.col("match_id") == match_id)
    raw = raw.with_columns(pl.col(x_column).alias("raw_x"), pl.col(y_column).alias("raw_y"))
    events = to_pitch_frame(raw, DYNAMIC_EVENTS_COORDINATES).drop_nulls([player_column, x_column])
    tracking = scan_tracking(test_data_dir).filter(pl.col("match_id") == match_id).select(
        "period",
        "frame",
        "player_id",
        pl.col("x").alias("tracking_x"),
        pl.col("y").alias("tracking_y"),
    )
    joined = events.join(
        tracking,
        left_on=["period", frame_column, player_column],
        right_on=["period", "frame", "player_id"],
    )
    distances = joined.select(
        distance(x_column, y_column, "tracking_x", "tracking_y").alias("flipped"),
        distance("raw_x", "raw_y", "tracking_x", "tracking_y").alias("unflipped"),
        pl.col("attacking_side").cast(pl.String),
    ).collect()
    right_to_left = distances.filter(pl.col("attacking_side") == "right_to_left")
    assert distances.height > 1_000
    assert distances["flipped"].median() < 0.5
    assert (distances["flipped"] > 5).mean() < 0.05
    assert right_to_left["unflipped"].median() > 20


@pytest.mark.large
def test_phases_in_the_pitch_frame_match_the_ball(
    converted_match, converted_tracking, test_data_dir
):
    match_id = converted_match.match_id
    phases = scan_phases_of_play(test_data_dir).filter(pl.col("match_id") == match_id)
    phases = to_pitch_frame(phases, PHASES_OF_PLAY_COORDINATES)
    ball = scan_tracking_frames(test_data_dir).filter(pl.col("match_id") == match_id)
    ball = ball.drop_nulls("ball_data_x")
    joined = phases.join(ball, left_on=["period", "frame_start"], right_on=["period", "frame"])
    ball_distance = distance("x_start", "y_start", "ball_data_x", "ball_data_y")
    distances = joined.select(ball_distance.alias("distance"))
    distances = distances.collect()["distance"]
    assert distances.len() > 100
    assert distances.median() < 0.5
    assert (distances > 5).mean() < 0.05


# The release of 10 matches whose match.json publishes playing_time.sequences.
RELEASE_WITH_SEQUENCES = {
    1874553, 1927964, 1959846, 1986691, 1996436, 2006363, 2007448, 2007721, 2010085, 2016236,
}


@pytest.mark.large
def test_speed_averaged_over_detected_frames_is_the_events_speed_avg(
    converted_match, converted_tracking, test_data_dir
):
    """Each event's speed_avg is the player's speed averaged over detected frames from start to end.

    The median difference per match is 0.003 km/h in the release with
    sequences, and 0.12-0.27 km/h in the other.
    """
    match_id = converted_match.match_id
    tracking = scan_tracking(test_data_dir).filter(pl.col("match_id") == match_id)
    speeds = with_movement(tracking).filter("is_detected").drop_nulls("speed")
    events = (
        scan_dynamic_events(test_data_dir)
        .filter(pl.col("match_id") == match_id)
        .drop_nulls(["speed_avg", "player_id"])
        .with_columns(window_start=pl.coalesce("frame_physical_start", "frame_start"))
    )
    in_window = pl.col("frame").is_between(pl.col("window_start"), pl.col("frame_end"))
    joined = events.join(speeds, on=["match_id", "period", "player_id"]).filter(in_window)
    averages = joined.group_by("event_id").agg(
        (pl.col("speed").mean() * 3.6).alias("speed_km_h"), pl.col("speed_avg").first()
    )
    differences = averages.select((pl.col("speed_km_h") - pl.col("speed_avg")).abs()).collect()
    median = differences.to_series().median()
    assert differences.height > 3_000
    assert median < (0.01 if match_id in RELEASE_WITH_SEQUENCES else 0.5)


def test_sample_poses_turn_into_the_facing_frame(converted_sample):
    """All 4,953 of the sample's player-frames with joints have all 29."""
    sample_dir, _ = converted_sample
    arrays = joint_arrays(scan_pose(sample_dir))
    assert arrays.points.shape == (4_953, 29, 3)
    assert arrays.dropped == 0
    angles = facing_angle(arrays.points)
    mid_hips = arrays.points[:, JOINT_INDEX["midHip"], :2]
    facing = to_facing_frame(arrays.points, mid_hips, angles)
    assert np.isfinite(angles).all()
    assert np.allclose(facing[:, JOINT_INDEX["midHip"], :2], 0, atol=1e-5)
    assert np.allclose(facing_angle(facing), 0, atol=1e-5)


def test_sample_pose_plots(converted_sample):
    """One player-frame of the pose sample as a snapshot, and five of their frames as a sequence."""
    plot = pytest.importorskip("goalside.skillcorner.plot")
    import matplotlib.pyplot as plt

    sample_dir, _ = converted_sample
    pose = scan_pose(sample_dir).collect()
    first = pose.select("frame", "player_id").row(0, named=True)
    player_rows = pose.filter(pl.col("player_id") == first["player_id"])
    joints = player_rows.filter(pl.col("frame") == first["frame"])
    joints = joints.with_columns(pl.col("joint").cast(pl.String))
    snapshot = plot.plot_snapshot(joints, title="1925299 sample")
    assert len(snapshot.axes) == 3

    arrays = joint_arrays(player_rows)
    window = arrays.points[:5]
    origins = np.broadcast_to(window[0, JOINT_INDEX["midHip"], :2], (5, 2))
    angles = np.full(5, facing_angle(window[0]))
    facing = to_facing_frame(window, origins, angles)
    labels = [str(frame) for frame in arrays.keys["frame"].to_list()[:5]]
    sequence = plot.plot_sequence(facing, labels)
    assert len(sequence.axes) == 10
    plt.close("all")


def test_events_drawn_on_an_mplsoccer_pitch(converted_match, test_data_dir):
    if converted_match.match_id != EVERY_RUN_MATCH:
        pytest.skip("draws 1925299's events")
    plot = pytest.importorskip("goalside.skillcorner.plot")
    mplsoccer = pytest.importorskip("mplsoccer")
    import matplotlib.pyplot as plt

    in_match = pl.col("match_id") == EVERY_RUN_MATCH
    match = scan_matches(test_data_dir).filter(in_match).collect().row(0, named=True)
    is_possession = pl.col("event_type").cast(pl.String) == EventType.PLAYER_POSSESSION.label
    events = scan_dynamic_events(test_data_dir).filter(
        (pl.col("match_id") == EVERY_RUN_MATCH) & is_possession
    )
    events = to_pitch_frame(events, DYNAMIC_EVENTS_COORDINATES).head(50).collect()
    pitch = mplsoccer.Pitch(
        pitch_type="skillcorner", pitch_length=match["pitch_length"], pitch_width=match["pitch_width"]
    )
    figure, axes = pitch.draw()
    artists = plot.plot_events(axes, events)
    assert len(artists) == 50
    plt.close(figure)


@pytest.mark.large
def test_tracking_frame_and_animation_on_an_mplsoccer_pitch(
    converted_match, converted_tracking, test_data_dir, tmp_path
):
    if converted_match.match_id != EVERY_RUN_MATCH:
        pytest.skip("draws 1925299's tracking")
    plot = pytest.importorskip("goalside.skillcorner.plot")
    mplsoccer = pytest.importorskip("mplsoccer")
    import matplotlib.pyplot as plt

    in_match = pl.col("match_id") == EVERY_RUN_MATCH
    match = scan_matches(test_data_dir).filter(in_match).collect().row(0, named=True)
    match_players = scan_match_players(test_data_dir).filter(in_match).collect()
    styles = plot.player_styles(match, match_players)
    in_clip = in_match & pl.col("frame").is_between(1000, 1019)
    frames = scan_tracking_frames(test_data_dir).filter(in_clip).collect()
    players = scan_tracking(test_data_dir).filter(in_clip).collect()
    pitch = mplsoccer.Pitch(
        pitch_type="skillcorner", pitch_length=match["pitch_length"], pitch_width=match["pitch_width"]
    )
    figure, axes = pitch.draw()
    first = players.filter(pl.col("frame") == 1000)
    artists = plot.plot_tracking_frame(axes, first, styles)
    assert len(artists.players.get_offsets()) == first.height == 22
    plt.close(figure)

    figure, axes = pitch.draw()
    animation = plot.animate_tracking(axes, frames, players, styles)
    path = tmp_path / "clip.gif"
    animation.save(path, writer="pillow", fps=10)
    assert path.stat().st_size > 0
    plt.close(figure)


def test_the_working_clean_up_runs_on_the_pose_sample(converted_sample):
    from goalside.skillcorner.clean import (
        WORKING_METHOD,
        BoneSource,
        JointStatus,
        clean_pose,
        player_poses,
        usual_bone_lengths,
    )

    sample_dir, _ = converted_sample
    poses = player_poses(scan_pose(sample_dir))
    assert len(poses) > 10
    statuses = []
    for pose in poses:
        lengths, frame_count = usual_bone_lengths(BoneSource("all"), [pose])
        if frame_count == 0:
            continue
        cleaned = clean_pose(pose, WORKING_METHOD, lengths=lengths)
        assert cleaned.points.shape == pose.points.shape
        statuses.append(cleaned.status.ravel())
    status = np.concatenate(statuses)
    # nearly every joint is smoothed, and the few dropped or filled are counted apart
    assert (status == JointStatus.SMOOTHED.id).mean() > 0.9
    assert set(np.unique(status)) <= {member.id for member in JointStatus}

"""Speed, direction, acceleration and turn rate on synthetic paths with known answers."""

import numpy as np
import polars as pl
import pytest

from goalside.skillcorner.movement import FRAME_TIME, MOVEMENT_COLUMNS, with_movement


def path(x, y, frames=None, player_id=7):
    """Tracking rows of one player at the given positions, on consecutive frames from 0 by default."""
    frames = list(range(len(x))) if frames is None else frames
    return pl.DataFrame({"frame": frames, "player_id": player_id, "x": x, "y": y})


def times(count):
    """The times in seconds of ``count`` consecutive tracking frames from 0."""
    return np.arange(count) * FRAME_TIME


def interior(series, step):
    """The values more than ``step`` rows from either end."""
    return np.array(series.to_list()[step:-step], dtype=float)


def test_constant_velocity():
    seconds = times(10)
    track = path(1 + 3 * seconds, -2 + 4 * seconds)
    rows = with_movement(track)
    assert np.allclose(interior(rows["speed"], 1), 5)
    # moving towards positive y turns anticlockwise from positive x, so the clockwise heading is negative
    assert np.allclose(interior(rows["direction"], 1), -np.arctan2(4, 3))
    assert np.allclose(interior(rows["acceleration"], 2), 0, atol=1e-4)
    assert np.allclose(interior(rows["turn_rate"], 2), 0, atol=1e-4)


@pytest.mark.parametrize("initial_speed, acceleration", [(0.0, 3.0), (2.0, 3.0), (6.0, -2.0)])
def test_constant_acceleration_along_a_line(initial_speed, acceleration):
    seconds = times(12)
    distance = initial_speed * seconds + 0.5 * acceleration * seconds**2
    heading = np.radians(30)
    track = path(distance * np.cos(heading), distance * np.sin(heading))
    rows = with_movement(track)
    speeds = np.abs(initial_speed + acceleration * seconds[1:-1])
    assert np.allclose(interior(rows["acceleration"], 2), acceleration, atol=1e-4)
    assert np.allclose(interior(rows["speed"], 1), speeds)


@pytest.mark.parametrize("turning", [1, -1], ids=["anticlockwise", "clockwise"])
def test_circle_at_constant_speed(turning):
    radius, speed = 10.0, 5.0
    angular_speed = speed / radius
    angle = turning * angular_speed * times(40)
    track = path(radius * np.cos(angle), radius * np.sin(angle))
    rows = with_movement(track)
    assert np.allclose(interior(rows["acceleration"], 2), 0, atol=1e-4)
    # turn_rate is positive clockwise, so the anticlockwise circle (turning = 1) gives a negative rate
    assert np.allclose(interior(rows["turn_rate"], 2), -turning * angular_speed, rtol=1e-3)
    assert np.allclose(interior(rows["speed"], 1), speed, rtol=1e-3)


def test_values_are_null_at_the_ends_of_a_run_and_around_a_missing_frame():
    frames = [0, 1, 2, 3, 4, 6, 7, 8, 9, 10]
    positions = [float(frame) for frame in frames]
    track = path(positions, [0.0] * len(frames), frames=frames)
    rows = with_movement(track)
    has_speed = dict(zip(frames, rows["speed"].is_not_null().to_list()))
    has_acceleration = dict(zip(frames, rows["acceleration"].is_not_null().to_list()))
    assert [frame for frame, present in has_speed.items() if not present] == [0, 4, 6, 10]
    assert [frame for frame, present in has_acceleration.items() if not present] == [
        0, 1, 3, 4, 6, 7, 9, 10,
    ]


def test_windows_stop_at_a_period_boundary():
    track = path([float(frame) for frame in range(10)], [0.0] * 10)
    track = track.with_columns(period=pl.when(pl.col("frame") < 5).then(1).otherwise(2))
    rows = with_movement(track)
    has_speed = rows["speed"].is_not_null().to_list()
    assert has_speed == [False, True, True, True, False, False, True, True, True, False]


def test_direction_and_turn_rate_are_null_below_min_speed():
    seconds = times(10)
    track = path(0.5 * seconds, 0 * seconds)
    slow = with_movement(track)
    assert slow["direction"].null_count() == 10
    assert slow["turn_rate"].null_count() == 10
    assert np.allclose(interior(slow["acceleration"], 2), 0, atol=1e-4)
    allowed = with_movement(track, min_speed=0.25)
    assert np.allclose(interior(allowed["direction"], 1), 0)


def test_acceleration_is_null_for_a_stationary_player():
    track = path([3.0] * 6, [1.0] * 6)
    rows = with_movement(track)
    assert interior(rows["speed"], 1).tolist() == [0, 0, 0, 0]
    assert rows["acceleration"].null_count() == 6


def test_shuffled_players_and_matches_keep_their_own_values_and_row_order():
    seconds = times(8)
    first = path(2 * seconds, 0 * seconds, player_id=1).with_columns(match_id=pl.lit(10))
    second = path(0 * seconds, -3 * seconds, player_id=1).with_columns(match_id=pl.lit(11))
    third = path(4 * seconds, 0 * seconds, player_id=2).with_columns(match_id=pl.lit(10))
    rows = pl.concat([first, second, third]).sample(fraction=1.0, shuffle=True, seed=1)
    added = with_movement(rows)
    keys = ["match_id", "player_id", "frame"]
    assert added.select(keys).equals(rows.select(keys))
    speeds = added.drop_nulls("speed").group_by("match_id", "player_id").agg(pl.col("speed").mean())
    expected = {(10, 1): 2.0, (11, 1): 3.0, (10, 2): 4.0}
    measured = {(match, player): speed for match, player, speed in speeds.rows()}
    assert measured == pytest.approx(expected)
    directions = added.filter(pl.col("match_id") == 11)["direction"].drop_nulls()
    assert np.allclose(directions.to_numpy(), np.pi / 2)


def test_lazy_frames_and_other_columns_are_kept():
    seconds = times(6)
    track = path(seconds, seconds)
    rows = track.with_columns(is_detected=pl.lit(True), x=pl.col("x").cast(pl.Float32))
    added = with_movement(rows.lazy())
    assert isinstance(added, pl.LazyFrame)
    schema = added.collect_schema()
    assert schema.names() == [*rows.columns, *MOVEMENT_COLUMNS]
    assert {schema[name] for name in MOVEMENT_COLUMNS} == {pl.Float32}


def test_position_columns_can_be_named():
    seconds = times(6)
    track = path(seconds, seconds).rename({"x": "smoothed_x", "y": "smoothed_y"})
    added = with_movement(track, x="smoothed_x", y="smoothed_y")
    assert np.allclose(interior(added["speed"], 1), np.sqrt(2))

"""Conversions between tracking and pose frames, and the pose-tracking pairing."""

import numpy as np
import polars as pl

from goalside.skillcorner.frames import (
    DYNAMIC_EVENTS_COORDINATES,
    PHASES_OF_PLAY_COORDINATES,
    POSE_STEP,
    TRACKING_STEP,
    CoordinateColumns,
    pose_frame,
    pose_tracking_rows,
    to_pitch_frame,
    tracking_frame,
)
from goalside.skillcorner.schemas import DYNAMIC_EVENTS, PHASES_OF_PLAY


def test_even_tracking_frames_convert_exactly_and_odd_round_half_up():
    assert pose_frame(49906) == 124765
    assert pose_frame(49907) == 124768  # 124767.5 rounded up
    assert pose_frame(np.array([0, 1, 2])).tolist() == [0, 3, 5]
    assert pose_frame(pl.Series([0, 1, 2])).to_list() == [0, 3, 5]


def test_pose_frames_fall_in_their_tracking_frame():
    assert [tracking_frame(frame) for frame in range(8)] == [0, 0, 0, 1, 1, 2, 2, 2]
    assert tracking_frame(pl.Series([124765, 124768])).to_list() == [49906, 49907]


def test_pose_frame_lies_within_its_tracking_frame():
    tracking_frames = np.arange(0, 1000)
    assert (tracking_frame(pose_frame(tracking_frames)) == tracking_frames).all()


def test_steps():
    assert (TRACKING_STEP, POSE_STEP) == (2, 5)


def test_pose_tracking_rows_keep_every_second_tracking_frame_with_its_pose_frame():
    frames = pl.DataFrame({"frame": list(range(7)), "value": list(range(7))})
    rows = pose_tracking_rows(frames)
    assert rows["frame"].to_list() == [0, 2, 4, 6]
    assert rows["pose_frame"].to_list() == [0, 5, 10, 15]
    assert rows["pose_frame"].dtype == pl.Int32


def test_pose_tracking_rows_agree_with_pose_frame_on_even_frames():
    frames = pl.DataFrame({"tracking": list(range(0, 40, 2))})
    rows = pose_tracking_rows(frames, column="tracking")
    assert rows["pose_frame"].to_list() == pose_frame(frames["tracking"]).to_list()


def test_pose_tracking_rows_work_on_lazy_frames():
    lazy = pl.LazyFrame({"frame": [0, 1, 2]})
    assert pose_tracking_rows(lazy).collect()["pose_frame"].to_list() == [0, 5]


EVENTS = pl.DataFrame(
    {
        "attacking_side": pl.Series(["left_to_right", "right_to_left", None]).cast(pl.Categorical),
        "x_start": pl.Series([10.0, 10.0, 10.0], dtype=pl.Float32),
        "y_start": pl.Series([-5.0, -5.0, -5.0], dtype=pl.Float32),
        "last_defensive_line_x_start": pl.Series([30.0, 30.0, 30.0], dtype=pl.Float32),
        "separation_start": pl.Series([2.0, 2.0, 2.0], dtype=pl.Float32),
    }
)


def test_to_pitch_frame_negates_right_to_left_rows_only():
    pitch = to_pitch_frame(EVENTS, DYNAMIC_EVENTS_COORDINATES)
    assert pitch["x_start"].to_list() == [10.0, -10.0, 10.0]
    assert pitch["y_start"].to_list() == [-5.0, 5.0, -5.0]
    assert pitch["last_defensive_line_x_start"].to_list() == [30.0, -30.0, 30.0]


def test_to_pitch_frame_keeps_other_columns_and_types():
    pitch = to_pitch_frame(EVENTS, DYNAMIC_EVENTS_COORDINATES)
    assert pitch["separation_start"].to_list() == [2.0, 2.0, 2.0]
    assert pitch.schema == EVENTS.schema


def test_to_pitch_frame_on_lazy_frames_with_a_string_side():
    lazy = EVENTS.lazy().with_columns(pl.col("attacking_side").cast(pl.String))
    columns = CoordinateColumns(x=("x_start",), y=())
    pitch = to_pitch_frame(lazy, columns).collect()
    assert pitch["x_start"].to_list() == [10.0, -10.0, 10.0]
    assert pitch["y_start"].to_list() == [-5.0, -5.0, -5.0]


def test_twice_returns_the_input():
    once = to_pitch_frame(EVENTS, PHASES_OF_PLAY_COORDINATES)
    assert to_pitch_frame(once, PHASES_OF_PLAY_COORDINATES).equals(EVENTS)


def test_coordinate_lists_name_every_x_and_y_column_of_the_schemas():
    for coordinates, schema in (
        (DYNAMIC_EVENTS_COORDINATES, DYNAMIC_EVENTS),
        (PHASES_OF_PLAY_COORDINATES, PHASES_OF_PLAY),
    ):
        listed = set(coordinates.x + coordinates.y)
        coordinate_names = {
            name for name in schema.columns.names
            if "_x_" in f"_{name}_" or "_y_" in f"_{name}_"
        }
        assert listed == coordinate_names

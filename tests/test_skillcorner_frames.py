"""Conversions between tracking and pose frames, and the pose-tracking pairing."""

import numpy as np
import polars as pl

from goalside.skillcorner.frames import (
    POSE_STEP,
    TRACKING_STEP,
    pose_frame,
    pose_tracking_rows,
    tracking_frame,
)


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

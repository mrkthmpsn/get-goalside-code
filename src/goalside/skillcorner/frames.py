"""Conversions between SkillCorner's tracking frames and body pose frames.

Tracking, dynamic events and phases of play number frames at 10 fps, and body
pose at 25 fps, from the same instant at frame 0, so pose frame = 2.5 ×
tracking frame. An even tracking frame lands on a pose frame, and an odd one
halfway between two.
"""

from math import gcd
from typing import TypeVar

import polars as pl

from goalside.skillcorner.constants import POSE_FPS, TRACKING_FPS

# The two clocks coincide every TRACKING_STEP tracking frames and POSE_STEP pose
# frames: every 2 and every 5, which is every 200 ms.
TRACKING_STEP = TRACKING_FPS // gcd(POSE_FPS, TRACKING_FPS)
POSE_STEP = POSE_FPS // gcd(POSE_FPS, TRACKING_FPS)

Frame = TypeVar("Frame", pl.DataFrame, pl.LazyFrame)


def pose_frame(tracking_frame):
    """Convert a 10 fps tracking or event frame to the 25 fps pose frame at the same moment.

    An odd tracking frame falls halfway between two pose frames and is rounded
    up, as ``floor(pose_frame × 0.4 + 0.5)`` in SkillCorner's
    ``pose_orientation.py`` rounds.

    Args:
        tracking_frame: A frame number, or an integer NumPy array, Polars
            Series or Polars expression of them.

    Returns:
        The pose frame or frames, of the same kind as ``tracking_frame``.
    """
    return (5 * tracking_frame + 1) // 2


def tracking_frame(pose_frame):
    """Convert a 25 fps pose frame to the 10 fps tracking frame it falls in.

    Tracking frame ``t`` covers pose frames from 2.5 × ``t`` up to 2.5 × (``t``
    + 1), so pose frames 0, 1 and 2 fall in tracking frame 0, and 3 and 4 in
    tracking frame 1.

    Args:
        pose_frame: A frame number, or an integer NumPy array, Polars Series or
            Polars expression of them.

    Returns:
        The tracking frame or frames, of the same kind as ``pose_frame``.
    """
    return (2 * pose_frame) // 5


def pose_tracking_rows(frame: Frame, column: str = "frame") -> Frame:
    """Keep the rows at tracking frames that coincide with a pose frame, with that pose frame.

    The two clocks coincide on every ``TRACKING_STEP``-th tracking frame, so a
    row is kept when its tracking frame is a multiple of 2, and gets a
    ``pose_frame`` column (``Int32``) for the pose frame of the same instant.

    Args:
        frame: A table with a column of tracking frames, such as ``skillcorner.tracking``.
        column: The name of that column.

    Returns:
        ``frame``'s kept rows with ``pose_frame`` added, as a ``DataFrame`` or
        ``LazyFrame`` like ``frame``.
    """
    coincides = pl.col(column) % TRACKING_STEP == 0
    paired_pose_frame = (pl.col(column) // TRACKING_STEP * POSE_STEP).cast(pl.Int32)
    return frame.filter(coincides).with_columns(pose_frame=paired_pose_frame)

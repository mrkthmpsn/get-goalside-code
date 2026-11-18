"""Filling short gaps in each joint by interpolation."""

from typing import Literal

import numpy as np
from scipy.interpolate import CubicSpline

from goalside.skillcorner.clean.poses import present_joints, runs


def fill_gaps(points: np.ndarray, max_gap: np.ndarray, kind: Literal["linear", "cubic"] = "linear",
              context: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """Get each joint interpolated across gaps of at most ``max_gap`` frames.

    A gap is filled when it has a present frame on both sides, so every filled position
    lies between measured ones. ``"linear"`` joins the frames either side of the gap, and
    ``"cubic"`` fits a cubic spline through up to ``context`` present frames on each side.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        max_gap: The longest gap to fill, in frames, per joint (29 values).
        kind: ``"linear"`` or ``"cubic"``.
        context: The present frames on each side the cubic spline is fitted to.

    Returns:
        The filled positions, and a boolean array shaped ``(frames, 29)`` of the joints filled.

    Raises:
        ValueError: If ``kind`` is unknown.
    """
    if kind not in ("linear", "cubic"):
        raise ValueError(f"unknown fill kind {kind!r}")
    filled_points = points.copy()
    filled = np.zeros(points.shape[:2], dtype=bool)
    for joint, present in enumerate(present_joints(points).T):
        for start, stop in runs(~present):
            if start == 0 or stop == len(present) or stop - start > max_gap[joint]:
                continue
            gap = np.arange(start, stop)
            if kind == "linear":
                ends = np.array([start - 1, stop])
                columns = [np.interp(gap, ends, points[ends, joint, axis]) for axis in range(3)]
                filled_points[gap, joint] = np.stack(columns, axis=1)
            else:
                low = start
                while low > 0 and present[low - 1] and start - low < context:
                    low -= 1
                high = stop
                while high < len(present) and present[high] and high - stop < context:
                    high += 1
                known = np.r_[low:start, stop:high]
                filled_points[gap, joint] = CubicSpline(known, points[known, joint])(gap)
            filled[gap, joint] = True
    return filled_points, filled

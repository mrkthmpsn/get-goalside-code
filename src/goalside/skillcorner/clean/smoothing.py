"""Savitzky–Golay smoothing of each joint within each run of frames where it is present."""

from functools import cache

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from goalside.skillcorner.clean.poses import joint_runs, present_joints


def smooth(points: np.ndarray, window: int = 7, order: int = 2) -> tuple[np.ndarray, np.ndarray]:
    """Get a Savitzky–Golay fit of each joint coordinate, within each run of frames where the joint is present.

    A frame with ``window // 2`` frames either side in its run takes the centre value of
    a polynomial of degree ``order`` fitted by least squares to those frames, and the
    frames nearer a run's ends take the polynomial fitted to the run's first or last
    ``window`` frames. Runs shorter than ``window`` keep their positions.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        window: The number of frames fitted, odd and greater than ``order``.
        order: The polynomial's degree.

    Returns:
        The smoothed positions, and a boolean array shaped ``(frames, 29)`` of the joints smoothed.

    Raises:
        ValueError: If ``window`` is even or no greater than ``order``.
    """
    if window % 2 == 0 or window <= order:
        raise ValueError(f"window must be odd and longer than order, got window={window}, order={order}")
    smoothed = points.copy()
    done = np.zeros(points.shape[:2], dtype=bool)
    centre, head, tail = savitzky_golay_weights(window, order)
    half = window // 2
    for (start, stop), joints in joint_runs(present_joints(points)).items():
        if stop - start < window:
            continue
        # every joint sharing this run is smoothed in one pass, each coordinate a column
        values = points[start:stop, joints].reshape(stop - start, -1)
        fitted = np.empty_like(values)
        fitted[half:len(values) - half] = sliding_window_view(values, window, axis=0) @ centre
        fitted[:half] = head @ values[:window]
        fitted[len(values) - half:] = tail @ values[-window:]
        smoothed[start:stop, joints] = fitted.reshape(stop - start, len(joints), 3)
        done[start:stop, joints] = True
    return smoothed, done


@cache
def savitzky_golay_weights(window: int, order: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Get the weights that turn ``window`` frames into Savitzky–Golay fitted values.

    A least-squares polynomial fit is linear in the values fitted, so each fitted value
    is a fixed weighted sum of the frames around it, and the weights depend only on
    ``window`` and ``order``.

    Args:
        window: The number of frames fitted, odd and greater than ``order``.
        order: The polynomial's degree.

    Returns:
        The centre frame's weights, shaped ``(window,)``; and the weights giving the first
        and the last ``window // 2`` frames of a run from its first or last ``window``
        frames, each shaped ``(window // 2, window)``.
    """
    half = window // 2
    positions = np.vander(np.arange(window), order + 1, increasing=True)
    weights = positions @ np.linalg.pinv(positions)  # values -> fitted values at each of the window's frames
    return weights[half], weights[:half], weights[window - half:]

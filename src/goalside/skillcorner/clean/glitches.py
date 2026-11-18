"""Glitches: joints whose movement between frames is far outside the normal range, and the thresholds that find them."""

import warnings
from dataclasses import dataclass, field

import numpy as np

from goalside.skillcorner.clean.poses import JOINT_INDEX, per_joint
from goalside.skillcorner.constants import POSE_FPS
from goalside.skillcorner.skeleton import ROOT

NORMAL_RANGE = {
    "zigzag_m": {"head": 0.318, "trunk": 0.237, "knees, elbows": 0.347, "ankles, wrists": 0.552, "feet, hands": 0.666},
    "jump_m_s": {"head": 4.97, "trunk": 3.69, "knees, elbows": 5.67, "ankles, wrists": 8.98, "feet, hands": 10.86},
    "error_ratio": {"head": 2.602, "trunk": 2.596, "knees, elbows": 2.581, "ankles, wrists": 2.389,
                    "feet, hands": 2.309},
}
"""The 99th percentile of each glitch check per body part, on uncleaned pose.

Measured over every on-screen frame of every outfield player in 394 random three-second
windows of open play in matches 1925299 and 1996435, together with the passer's pose
around 1,012 footed passes, so fast, sharp, crowded and kicking movement all count as
normal. The error ratio's range comes from the open-play windows alone.
"""

GLITCH_MULTIPLE = 3.5
"""How many times the normal range a joint's movement must be to count as a glitch.

At 3.5, none of 21 footed shots has its kicking foot or knee flagged around the kick,
and one of 1,012 passes does.
"""


@dataclass(frozen=True)
class GlitchThresholds:
    """Per body part, the values above which a joint in a frame is a glitch.

    The defaults are ``GLITCH_MULTIPLE`` times ``NORMAL_RANGE`` for the zigzag and the
    jump, with the error-ratio check switched off, because SkillCorner's error radius
    rises on few of the frames whose movement is out of range. A check set to ``None``
    is switched off.

    Attributes:
        zigzag_m: The second difference of the joint's position relative to ``midHip``, in metres.
        jump_m_s: The joint's speed relative to ``midHip`` since the previous frame, in metres per second.
        error_ratio: The joint's ``p90_mae_cm`` divided by the player's usual value for that joint.
    """

    zigzag_m: dict[str, float] | None = field(
        default_factory=lambda: {part: GLITCH_MULTIPLE * value for part, value in NORMAL_RANGE["zigzag_m"].items()})
    jump_m_s: dict[str, float] | None = field(
        default_factory=lambda: {part: GLITCH_MULTIPLE * value for part, value in NORMAL_RANGE["jump_m_s"].items()})
    error_ratio: dict[str, float] | None = None

    CHECKS = ("zigzag_m", "jump_m_s", "error_ratio")


def usual_error(error: np.ndarray) -> np.ndarray:
    """Get a player's usual ``p90_mae_cm`` per joint, the median over the frames given.

    Args:
        error: ``p90_mae_cm`` per joint, shaped ``(frames, 29)``.

    Returns:
        Array of 29 values, NaN for a joint never present.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # joints never present
        return np.nanmedian(error, axis=0)


def glitch_measures(points: np.ndarray, error: np.ndarray, player_error: np.ndarray) -> dict[str, np.ndarray]:
    """Get the three values ``glitch_flags`` compares with its thresholds, per joint and frame.

    Positions are taken relative to ``midHip``, so the player moving across the pitch
    adds nothing. The zigzag needs the frames either side and the jump the frame before,
    and each is NaN where those are missing.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        error: ``p90_mae_cm`` per joint, shaped ``(frames, 29)``.
        player_error: The player's usual ``p90_mae_cm`` per joint, from ``usual_error``.

    Returns:
        Dict of ``"zigzag_m"``, ``"jump_m_s"`` and ``"error_ratio"``, each shaped ``(frames, 29)``.
    """
    relative = points - points[:, [JOINT_INDEX[ROOT]]]
    zigzag = np.full(points.shape[:2], np.nan)
    zigzag[1:-1] = np.linalg.norm(relative[2:] - 2 * relative[1:-1] + relative[:-2], axis=2)
    jump = np.full(points.shape[:2], np.nan)
    jump[1:] = np.linalg.norm(relative[1:] - relative[:-1], axis=2) * POSE_FPS
    return {"zigzag_m": zigzag, "jump_m_s": jump, "error_ratio": error / player_error}


def glitch_flags(points: np.ndarray, error: np.ndarray, thresholds: GlitchThresholds,
                 player_error: np.ndarray) -> np.ndarray:
    """Get whether each joint in each frame is a glitch.

    A joint is a glitch when any switched-on check's value is above its body part's
    threshold. A NaN value counts as within the threshold.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        error: ``p90_mae_cm`` per joint, shaped ``(frames, 29)``.
        thresholds: The thresholds per body part.
        player_error: The player's usual ``p90_mae_cm`` per joint, from ``usual_error``.

    Returns:
        Boolean array shaped ``(frames, 29)``.
    """
    flags = np.zeros(points.shape[:2], dtype=bool)
    measures = glitch_measures(points, error, player_error)
    with np.errstate(invalid="ignore"):
        for check, values in measures.items():
            limits = getattr(thresholds, check)
            if limits is not None:
                flags |= values > per_joint(limits)
    return flags

"""One player's pose as arrays, and the frame and joint masks every clean-up step uses.

Arrays hold joints in ``skeleton.JOINTS`` order: positions shaped ``(frames, 29, 3)`` in
pitch metres, NaN where a joint is missing, one row per consecutive pose frame.
"""

import warnings
from dataclasses import dataclass, field
from enum import unique

import numpy as np
import polars as pl

from goalside.skillcorner.event_types import CodedEnum
from goalside.skillcorner.skeleton import BODY_PARTS, JOINTS, PARTS

JOINT_INDEX = {joint: i for i, joint in enumerate(JOINTS)}

COLLAPSED_M = 0.3


@unique
class JointStatus(CodedEnum):
    """Where a joint position in a cleaned pose came from, per joint and frame.

    A joint keeps its status through a bone-length fit, which moves almost every joint slightly.
    """

    MISSING = 0, "missing"  # no position in the source data
    DROPPED = 1, "dropped"  # removed by the clean-up and left empty
    RAW = 2, "raw"  # as published
    SMOOTHED = 3, "smoothed"  # as published, then smoothed
    FILLED = 4, "filled"  # interpolated across a gap, then smoothed where its run allowed


@dataclass(frozen=True, eq=False)
class PlayerPose:
    """One player's joints over consecutive pose frames of one period.

    Row ``i`` of each array is pose frame ``first_frame + i``, and column ``j`` is ``JOINTS[j]``.

    Attributes:
        match_id, period, player_id: Whose pose it is.
        first_frame: The pose frame of the first row.
        points: Joint positions, shaped ``(frames, 29, 3)``, in metres, NaN where missing.
        error: SkillCorner's ``p90_mae_cm`` per joint, shaped ``(frames, 29)``, NaN where missing.
        status: A ``JointStatus`` ID per joint, shaped ``(frames, 29)``, ``int8``. Built from
            the pose table, each joint is ``RAW`` where present and ``MISSING`` elsewhere.
    """

    match_id: int
    period: int
    player_id: int
    first_frame: int
    points: np.ndarray
    error: np.ndarray
    status: np.ndarray = field(default=None)

    def __post_init__(self) -> None:
        if self.points.shape[1:] != (len(JOINTS), 3):
            raise ValueError(f"points has shape {self.points.shape}; expected (frames, {len(JOINTS)}, 3)")
        if self.status is None:
            present = ~np.isnan(self.points).any(axis=2)
            status = np.where(present, JointStatus.RAW.id, JointStatus.MISSING.id).astype(np.int8)
            object.__setattr__(self, "status", status)

    @property
    def frames(self) -> np.ndarray:
        """The pose frame number of each row."""
        return np.arange(self.first_frame, self.first_frame + len(self.points))


def player_poses(pose: pl.DataFrame | pl.LazyFrame) -> list[PlayerPose]:
    """Get one ``PlayerPose`` per match, period and player from ``skillcorner.pose`` rows.

    Each spans that player's first to last frame in the rows, with NaN rows for the
    frames between that have no joints.

    Args:
        pose: Rows of ``skillcorner.pose`` (or a scan of it), with ``match_id``,
            ``period``, ``player_id``, ``frame``, ``joint``, ``x``, ``y``, ``z`` and
            ``p90_mae_cm``.

    Returns:
        List of ``PlayerPose``, sorted by match, period and player.
    """
    pose = pose.lazy() if isinstance(pose, pl.DataFrame) else pose
    joint_index = pl.col("joint").cast(pl.String).replace_strict(JOINT_INDEX, return_dtype=pl.Int32)
    rows = (
        pose.select("match_id", "period", "player_id", "frame", joint_index.alias("joint_index"),
                    "x", "y", "z", "p90_mae_cm")
        .sort("match_id", "period", "player_id", "frame", "joint_index")
        .collect()
    )
    players = []
    for (match_id, period, player_id), group in rows.group_by("match_id", "period", "player_id", maintain_order=True):
        first_frame = int(group["frame"].min())
        frame_count = int(group["frame"].max()) - first_frame + 1
        points = np.full((frame_count, len(JOINTS), 3), np.nan)
        error = np.full((frame_count, len(JOINTS)), np.nan)
        row = group["frame"].to_numpy() - first_frame
        column = group["joint_index"].to_numpy()
        points[row, column] = group.select("x", "y", "z").to_numpy()
        error[row, column] = group["p90_mae_cm"].to_numpy()
        players.append(PlayerPose(int(match_id), int(period), int(player_id), first_frame, points, error))
    return players


def per_joint(values: dict[str, float]) -> np.ndarray:
    """Get a value per joint, in ``JOINTS`` order, from a value per body part.

    Args:
        values: A value for each of ``skeleton.PARTS``.

    Returns:
        Array of 29 values.

    Raises:
        ValueError: If a body part has no value.
    """
    missing = [part for part in PARTS if part not in values]
    if missing:
        raise ValueError(f"no value for body parts {missing}")
    return np.array([values[BODY_PARTS[joint]] for joint in JOINTS], dtype=float)


def runs(present: np.ndarray) -> list[tuple[int, int]]:
    """Get the start and stop index of each run of ``True`` in a 1-D mask.

    Args:
        present: A boolean array.

    Returns:
        List of ``(start, stop)`` pairs, ``stop`` exclusive.
    """
    edges = np.diff(np.concatenate(([0], present.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)))


def joint_runs(present: np.ndarray) -> dict[tuple[int, int], list[int]]:
    """Get the joints present over each run of consecutive frames.

    Args:
        present: Booleans shaped ``(frames, joints)``.

    Returns:
        Dict from each ``(start, stop)`` run, ``stop`` exclusive, to the joints present
        over exactly that run, in joint order.
    """
    padded = np.zeros((present.shape[0] + 2, present.shape[1]), dtype=np.int8)
    padded[1:-1] = present
    # transposed, so the edges come out joint by joint and each joint's starts pair with its stops in order
    edges = np.diff(padded, axis=0).T
    start_joints, starts = np.nonzero(edges == 1)
    _, stops = np.nonzero(edges == -1)
    grouped: dict[tuple[int, int], list[int]] = {}
    for joint, start, stop in zip(start_joints.tolist(), starts.tolist(), stops.tolist()):
        grouped.setdefault((start, stop), []).append(joint)
    return grouped


def present_joints(points: np.ndarray) -> np.ndarray:
    """Get whether each joint in each frame has a position.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.

    Returns:
        Boolean array shaped ``(frames, 29)``.
    """
    return ~np.isnan(points).any(axis=2)


def collapsed(points: np.ndarray, radius: float = COLLAPSED_M) -> np.ndarray:
    """Get whether all of each frame's present joints lie within ``radius`` metres of each other.

    The pose model sometimes puts every joint at about one point, which leaves the frame
    with no meaningful bone lengths or angles. A frame with no joints counts as uncollapsed.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        radius: The largest spread, in metres, that counts as collapsed.

    Returns:
        Boolean array, one value per frame.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # frames with no joints
        spread = np.nanmax(points, axis=1) - np.nanmin(points, axis=1)
    return np.nan_to_num(spread, nan=np.inf).max(axis=1) < radius


def on_screen(points: np.ndarray) -> np.ndarray:
    """Get the frames with all 29 joints and an uncollapsed pose, the frames bone lengths are measured on.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.

    Returns:
        Boolean array, one value per frame.
    """
    complete = present_joints(points).all(axis=1)
    return complete & ~collapsed(points)

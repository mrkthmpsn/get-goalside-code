"""Bone lengths: measuring them, fitting a pose to a player's usual lengths, and choosing the frames those come from."""

from dataclasses import dataclass
from typing import Literal

import numpy as np

from goalside.skillcorner.clean.poses import JOINT_INDEX, PlayerPose, on_screen
from goalside.skillcorner.constants import POSE_FPS
from goalside.skillcorner.skeleton import TREE

TREE_INDEX = [(JOINT_INDEX[parent], JOINT_INDEX[child]) for parent, child in TREE]
BONE_NAMES = [f"{parent}-{child}" for parent, child in TREE]


def bone_lengths(points: np.ndarray) -> np.ndarray:
    """Get the length of each ``TREE`` bone in each frame.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.

    Returns:
        Lengths in metres, shaped ``(frames, 28)`` in ``TREE`` order, NaN where an end is missing.
    """
    lengths = [np.linalg.norm(points[:, child] - points[:, parent], axis=1) for parent, child in TREE_INDEX]
    return np.stack(lengths, axis=1)


def fit_bone_lengths(points: np.ndarray, lengths: np.ndarray) -> np.ndarray:
    """Get the joints moved along their bones so each bone takes its usual length.

    Walking ``TREE`` from ``midHip``, each child is placed at its fitted parent plus the
    bone's direction in ``points``, scaled to the bone's length. ``midHip`` stays where it
    is, and a child whose bone has a missing end stays where it is.

    Args:
        points: Joint positions, shaped ``(frames, 29, 3)``.
        lengths: The usual length of each ``TREE`` bone, in metres, in ``TREE`` order.

    Returns:
        The fitted positions, shaped like ``points``.
    """
    fitted = points.copy()
    for (parent, child), length in zip(TREE_INDEX, lengths):
        direction = points[:, child] - points[:, parent]
        norm = np.linalg.norm(direction, axis=1, keepdims=True)
        usable = ~np.isnan(fitted[:, parent]).any(axis=1) & ~np.isnan(norm[:, 0]) & (norm[:, 0] > 0)
        fitted[usable, child] = fitted[usable, parent] + direction[usable] / norm[usable] * length
    return fitted


@dataclass(frozen=True)
class BoneSource:
    """Which of a player's on-screen frames give their usual bone lengths.

    Every kind uses only frames with all 29 joints and an uncollapsed pose (``on_screen``):

    - ``"all"``: every on-screen frame of the poses given, normally a whole match.
    - ``"first"``: the player's first ``seconds`` of on-screen frames, in period then frame
      order, which can be measured as the pose is read.
    - ``"random"``: ``seconds`` of consecutive on-screen frames from a start drawn per
      player from ``seed``.
    - ``"marked"``: the on-screen frames the caller marks, such as frames of slow running
      from tracking; ``label`` names the marking in ``name``.

    ``seconds`` counts on-screen frames, so 10 seconds is 250 frames with pose even when the
    player leaves the camera's view in between.

    Attributes:
        kind: One of ``KINDS``.
        seconds: The stretch of on-screen frames for ``"first"`` and ``"random"``.
        seed: The random draw's seed for ``"random"``.
        label: The marking's name for ``"marked"``.
        statistic: ``"median"`` or ``"mean"`` of each bone's lengths over the frames.
    """

    kind: Literal["all", "first", "random", "marked"] = "all"
    seconds: float = 10.0
    seed: int = 0
    label: str = "marked"
    statistic: Literal["median", "mean"] = "median"

    KINDS = ("all", "first", "random", "marked")

    def __post_init__(self) -> None:
        if self.kind not in self.KINDS:
            raise ValueError(f"unknown bone source kind {self.kind!r}; expected one of {self.KINDS}")
        if self.statistic not in ("median", "mean"):
            raise ValueError(f"unknown statistic {self.statistic!r}")

    @property
    def frames(self) -> int:
        """``seconds`` as pose frames."""
        return round(self.seconds * POSE_FPS)

    @property
    def name(self) -> str:
        """A short label for the source, such as ``"all"``, ``"first10s"`` or ``"random10s-seed2"``."""
        if self.kind == "first":
            return f"first{self.seconds:g}s"
        if self.kind == "random":
            return f"random{self.seconds:g}s-seed{self.seed}"
        if self.kind == "marked":
            return self.label
        return self.kind


def select_bone_frames(source: BoneSource, poses: list[PlayerPose],
                       marked: list[np.ndarray] | None = None) -> list[np.ndarray]:
    """Get, for each of one player's poses, the frames ``source`` measures bone lengths on.

    Args:
        source: Which frames to use.
        poses: One player's poses, in period then frame order.
        marked: For ``"marked"``, a boolean per frame of each pose.

    Returns:
        List of boolean arrays, one per pose.

    Raises:
        ValueError: If ``source`` is ``"marked"`` and ``marked`` is missing.
    """
    screen = [on_screen(pose.points) for pose in poses]
    if source.kind == "all":
        return screen
    if source.kind == "marked":
        if marked is None:
            raise ValueError("a 'marked' bone source needs the marked frames")
        return [shown & mark for shown, mark in zip(screen, marked)]
    # "first" and "random": a stretch of consecutive on-screen frames, counted across the poses
    flat = np.concatenate(screen) if screen else np.zeros(0, dtype=bool)
    order = np.flatnonzero(flat)
    frame_count = source.frames
    if source.kind == "first" or len(order) <= frame_count:
        chosen = order[:frame_count]
    else:
        generator = np.random.default_rng([source.seed, poses[0].player_id])
        start = generator.integers(0, len(order) - frame_count + 1)
        chosen = order[start:start + frame_count]
    picked = np.zeros(len(flat), dtype=bool)
    picked[chosen] = True
    boundaries = np.cumsum([len(shown) for shown in screen])[:-1]
    return np.split(picked, boundaries)


def usual_bone_lengths(source: BoneSource, poses: list[PlayerPose],
                       marked: list[np.ndarray] | None = None) -> tuple[np.ndarray, int]:
    """Get one player's usual length of each ``TREE`` bone.

    Args:
        source: Which frames to measure on.
        poses: One player's poses, normally a whole match, in period then frame order.
        marked: For ``"marked"``, a boolean per frame of each pose.

    Returns:
        The lengths in metres in ``TREE`` order (NaN when no frame is selected), and the
        number of frames behind them.

    Raises:
        ValueError: If ``poses`` is empty.
    """
    if not poses:
        raise ValueError("no poses to measure bone lengths from")
    masks = select_bone_frames(source, poses, marked)
    lengths = np.concatenate([bone_lengths(pose.points[mask]) for pose, mask in zip(poses, masks)])
    if len(lengths) == 0:
        return np.full(len(TREE), np.nan), 0
    statistic = np.median if source.statistic == "median" else np.mean
    return statistic(lengths, axis=0), len(lengths)

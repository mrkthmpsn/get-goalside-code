"""Cleaning body pose: dropping errors, filling short gaps, fitting bone lengths and smoothing.

SkillCorner's body pose is estimated from broadcast video one frame at a time, so its
joints jitter from frame to frame, its bones change length, and a few joints in a few
frames are far from where the player is. ``clean_pose`` runs a fixed sequence on one
player's joints over consecutive frames:

1. drop collapsed frames, whose joints all lie within ``COLLAPSED_M`` of each other;
2. drop glitches, joints whose movement between frames is far outside the normal range;
3. fill short gaps by interpolation;
4. fit each bone to the player's usual length, before or after smoothing;
5. smooth each joint coordinate with a Savitzky–Golay fit.

Every choice in the sequence is a field of ``CleanMethod``, so a variant is a value and
an output can name the method that made it. ``WORKING_METHOD`` is the method the
settings were measured for. Each joint is cleaned as its own series, so a dropped knee
is refilled without moving the rest of the pose.

Arrays hold joints in ``skeleton.JOINTS`` order: positions shaped
``(frames, 29, 3)`` in pitch metres, NaN where a joint is missing, one row per
consecutive pose frame. ``player_poses`` builds them from ``skillcorner.pose`` rows.
"""

import hashlib
import json
import warnings
from dataclasses import asdict, dataclass, field, replace
from enum import unique
from typing import Literal

import numpy as np
import polars as pl
from scipy.interpolate import CubicSpline
from scipy.signal import savgol_filter

from goalside.skillcorner.constants import POSE_FPS
from goalside.skillcorner.event_types import CodedEnum
from goalside.skillcorner.skeleton import BODY_PARTS, JOINTS, PARTS, ROOT, TREE

JOINT_INDEX = {joint: i for i, joint in enumerate(JOINTS)}
TREE_INDEX = [(JOINT_INDEX[parent], JOINT_INDEX[child]) for parent, child in TREE]
BONE_NAMES = [f"{parent}-{child}" for parent, child in TREE]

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


# --- smoothing -----------------------------------------------------------------------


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
    for joint, present in enumerate(present_joints(points).T):
        for start, stop in runs(present):
            if stop - start >= window:
                smoothed[start:stop, joint] = savgol_filter(points[start:stop, joint], window, order, axis=0,
                                                            mode="interp")
                done[start:stop, joint] = True
    return smoothed, done


# --- bone lengths --------------------------------------------------------------------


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


# --- glitches ------------------------------------------------------------------------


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


# --- gaps ----------------------------------------------------------------------------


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


# --- the method and the sequence -----------------------------------------------------


def short_hash(value: object) -> str:
    """Get six hex characters identifying a JSON-serialisable value, the same on every run.

    Args:
        value: Any value ``json.dumps`` accepts.

    Returns:
        Six lowercase hex characters.
    """
    text = json.dumps(value, sort_keys=True)
    return hashlib.sha1(text.encode()).hexdigest()[:6]


@dataclass(frozen=True)
class CleanMethod:
    """Every setting of the clean-up sequence, so a variant is a value.

    The defaults are the sequence with smoothing only: collapsed frames dropped and a
    seven-frame quadratic Savitzky–Golay fit. ``WORKING_METHOD`` holds the measured settings.

    Attributes:
        window: The smoothing window in frames, odd; ``None`` switches smoothing off.
        order: The smoothing polynomial's degree.
        drop_collapsed: Drop frames whose joints all lie within ``COLLAPSED_M``.
        drop_glitches: Drop the joints ``glitch_flags`` flags, before filling.
        thresholds: The glitch thresholds.
        fill: Fill gaps of at most ``max_gap`` frames before smoothing.
        max_gap: The longest gap to fill, in frames, per body part.
        fill_kind: ``"linear"`` or ``"cubic"``.
        fit_bones: Fit each bone to the player's usual length from ``bone_source``.
        fit_order: ``"before"`` smoothing, so smoothing evens out the fit's frame-to-frame
            corrections and bones end close to their usual lengths; or ``"after"``, so
            bones end exactly at their usual lengths and keep those corrections.
        bone_source: Where the usual bone lengths come from, for the name.
        name: A label for outputs, derived from the settings when empty. A derived name
            names every setting that differs from the defaults and changes the result.
    """

    window: int | None = 7
    order: int = 2
    drop_collapsed: bool = True
    drop_glitches: bool = False
    thresholds: GlitchThresholds = field(default_factory=GlitchThresholds)
    fill: bool = False
    max_gap: dict[str, int] = field(default_factory=lambda: dict.fromkeys(PARTS, 2))
    fill_kind: Literal["linear", "cubic"] = "linear"
    fit_bones: bool = False
    fit_order: Literal["after", "before"] = "after"
    bone_source: BoneSource = field(default_factory=BoneSource)
    name: str = ""

    def __post_init__(self) -> None:
        if self.window is not None and (self.window % 2 == 0 or self.window <= self.order):
            raise ValueError(f"window must be odd and longer than order, got {self.window}, {self.order}")
        if self.fill_kind not in ("linear", "cubic"):
            raise ValueError(f"unknown fill kind {self.fill_kind!r}")
        if self.fit_order not in ("after", "before"):
            raise ValueError(f"unknown fit order {self.fit_order!r}")
        if not self.name:
            object.__setattr__(self, "name", self._derived_name())

    def _derived_name(self) -> str:
        parts = ["raw" if self.window is None else f"sg{self.window}o{self.order}"]
        if not self.drop_collapsed:
            parts.append("keepcollapsed")
        if self.drop_glitches:
            thresholds = asdict(self.thresholds)
            parts.append("drop" if self.thresholds == GlitchThresholds() else f"drop{short_hash(thresholds)}")
        if self.fill:
            gaps = sorted(set(self.max_gap.values()))
            if self.max_gap == dict.fromkeys(PARTS, 2):
                gap = ""
            elif len(gaps) == 1:
                gap = f"-gap{gaps[0]}"
            else:
                gap = f"-gap{short_hash(self.max_gap)}"
            parts.append(f"fill-{self.fill_kind}{gap}")
        if self.fit_bones:
            fit = "fit" if self.fit_order == "after" else "prefit"  # "prefit": fitted before smoothing
            parts.append(f"{fit}-{self.bone_source.name}")
        return "-".join(parts)

    def to_dict(self) -> dict:
        """Get the method as plain values, for writing beside outputs.

        Returns:
            Dict of every field, nested for the thresholds and bone source.
        """
        return asdict(self)

    @classmethod
    def from_dict(cls, values: dict) -> "CleanMethod":
        """Get a method back from ``to_dict`` output.

        Args:
            values: A dict from ``to_dict``.

        Returns:
            The method.
        """
        values = dict(values)
        values["thresholds"] = GlitchThresholds(**values["thresholds"])
        values["bone_source"] = BoneSource(**values["bone_source"])
        return cls(**values)


WORKING_METHOD = CleanMethod(window=5, drop_glitches=True, fill=True, fit_bones=True, fit_order="before",
                             bone_source=BoneSource("all"))
"""The clean-up the settings were measured for, ``sg5o2-drop-fill-linear-prefit-all``.

Collapsed frames and glitches are dropped, gaps of up to 2 frames filled linearly, bones
fitted to each player's median lengths over all on-screen frames, then each joint smoothed
over 5 frames (0.2 seconds) with a quadratic. A longer window puts more real shots' kicking
feet under a plausible speed.
"""


def clean_pose(pose: PlayerPose, method: CleanMethod, lengths: np.ndarray | None = None,
               player_error: np.ndarray | None = None) -> PlayerPose:
    """Get one player's pose cleaned by the sequence ``method`` sets.

    The steps run in order: drop collapsed frames, drop glitches on the uncleaned pose,
    fill short gaps, fit bone lengths if ``method.fit_order`` is ``"before"``, smooth, and
    fit bone lengths if it is ``"after"``. A step the method switches off is skipped.
    ``status`` records each joint's outcome.

    Args:
        pose: One player's pose over consecutive frames.
        method: The settings, such as ``WORKING_METHOD``.
        lengths: The player's usual bone lengths in ``TREE`` order, from ``usual_bone_lengths``
            over the whole match with ``method.bone_source``; needed when ``method.fit_bones``.
        player_error: The player's usual ``p90_mae_cm`` per joint, for dropping glitches;
            ``usual_error`` over ``pose`` when not given.

    Returns:
        The cleaned ``PlayerPose``.

    Raises:
        ValueError: If ``method.fit_bones`` and ``lengths`` is missing.
    """
    if method.fit_bones and lengths is None:
        raise ValueError(f"method {method.name!r} fits bone lengths, so it needs the player's usual lengths")
    points, status = pose.points.copy(), pose.status.copy()

    def drop(mask: np.ndarray) -> None:
        points[mask] = np.nan
        status[mask] = JointStatus.DROPPED.id

    if method.drop_collapsed:
        frames_collapsed = np.broadcast_to(collapsed(points)[:, None], status.shape)
        drop(frames_collapsed & present_joints(points))
    if method.drop_glitches:
        errors = usual_error(pose.error) if player_error is None else player_error
        flags = glitch_flags(points, pose.error, method.thresholds, errors)
        drop(flags & present_joints(points))
    if method.fill:
        max_gap = per_joint(method.max_gap).astype(int)
        points, filled = fill_gaps(points, max_gap, method.fill_kind)
        status[filled] = JointStatus.FILLED.id
    if method.fit_bones and method.fit_order == "before":
        points = fit_bone_lengths(points, lengths)
    if method.window is not None:
        points, smoothed = smooth(points, method.window, method.order)
        status[smoothed & (status == JointStatus.RAW.id)] = JointStatus.SMOOTHED.id
    if method.fit_bones and method.fit_order == "after":
        points = fit_bone_lengths(points, lengths)
    return replace(pose, points=points, status=status)

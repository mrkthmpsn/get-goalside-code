"""The clean-up's settings, ``CleanMethod``, and ``clean_pose``, which runs the steps in order."""

import hashlib
import json
from dataclasses import asdict, dataclass, field, replace
from typing import Literal

import numpy as np

from goalside.skillcorner.clean.bones import BoneSource, fit_bone_lengths
from goalside.skillcorner.clean.gaps import fill_gaps
from goalside.skillcorner.clean.glitches import GlitchThresholds, glitch_flags, usual_error
from goalside.skillcorner.clean.poses import JointStatus, PlayerPose, collapsed, per_joint, present_joints
from goalside.skillcorner.clean.smoothing import smooth
from goalside.skillcorner.skeleton import PARTS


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

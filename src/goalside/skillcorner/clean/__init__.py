"""Cleaning body pose: dropping errors, filling short gaps, fitting bone lengths and smoothing.

SkillCorner's body pose is estimated from broadcast video one frame at a time, so its
joints jitter from frame to frame, its bones change length, and a few joints in a few
frames are far from where the player is. ``clean_pose`` runs a fixed sequence on one
player's joints over consecutive frames, each step in its own module:

1. drop collapsed frames, whose joints all lie within ``COLLAPSED_M`` of each other (``poses``);
2. drop glitches, joints whose movement between frames is far outside the normal range (``glitches``);
3. fill short gaps by interpolation (``gaps``);
4. fit each bone to the player's usual length, before or after smoothing (``bones``);
5. smooth each joint coordinate with a Savitzky–Golay fit (``smoothing``).

Every choice in the sequence is a field of ``CleanMethod`` (``method``), so a variant is
a value and an output can name the method that made it. ``WORKING_METHOD`` is the method
the settings were measured for. Each joint is cleaned as its own series, so a dropped
knee is refilled without moving the rest of the pose.

Arrays hold joints in ``skeleton.JOINTS`` order: positions shaped ``(frames, 29, 3)`` in
pitch metres, NaN where a joint is missing, one row per consecutive pose frame.
``player_poses`` builds them from ``skillcorner.pose`` rows. Every public name is
importable from this package.
"""

from goalside.skillcorner.clean.bones import (
    BONE_NAMES,
    TREE_INDEX,
    BoneSource,
    bone_lengths,
    fit_bone_lengths,
    select_bone_frames,
    usual_bone_lengths,
)
from goalside.skillcorner.clean.gaps import fill_gaps
from goalside.skillcorner.clean.glitches import (
    GLITCH_MULTIPLE,
    NORMAL_RANGE,
    GlitchThresholds,
    glitch_flags,
    glitch_measures,
    usual_error,
)
from goalside.skillcorner.clean.method import WORKING_METHOD, CleanMethod, clean_pose, short_hash
from goalside.skillcorner.clean.poses import (
    COLLAPSED_M,
    JOINT_INDEX,
    JointStatus,
    PlayerPose,
    collapsed,
    joint_runs,
    on_screen,
    per_joint,
    player_poses,
    present_joints,
    runs,
)
from goalside.skillcorner.clean.smoothing import savitzky_golay_weights, smooth

__all__ = [
    "BONE_NAMES",
    "COLLAPSED_M",
    "GLITCH_MULTIPLE",
    "JOINT_INDEX",
    "NORMAL_RANGE",
    "TREE_INDEX",
    "WORKING_METHOD",
    "BoneSource",
    "CleanMethod",
    "GlitchThresholds",
    "JointStatus",
    "PlayerPose",
    "bone_lengths",
    "clean_pose",
    "collapsed",
    "fill_gaps",
    "fit_bone_lengths",
    "glitch_flags",
    "glitch_measures",
    "joint_runs",
    "on_screen",
    "per_joint",
    "player_poses",
    "present_joints",
    "runs",
    "savitzky_golay_weights",
    "select_bone_frames",
    "short_hash",
    "smooth",
    "usual_bone_lengths",
    "usual_error",
]

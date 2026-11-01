"""The facing frame and left–right mirroring of body poses, on NumPy arrays.

A pose array is shaped ``(..., 29, 3)``, with joints in ``skeleton.JOINTS``
order and ``x``, ``y``, ``z`` in pitch metres. In the facing frame a pose is
centred on its ``midHip`` in ``x`` and ``y`` and rotated about the vertical so
the player faces the positive x direction, which puts the player's left at
positive y; ``z`` is unchanged.
``joint_arrays`` builds these arrays from ``skillcorner.pose`` rows.
``angle_between`` gives the turn between two headings, such as between the way
a player faces and the way they move.

Headings are in radians clockwise from the positive x direction, seen from
above with positive y drawn upwards, in (−π, π].
"""

from typing import Literal, NamedTuple

import numpy as np
import polars as pl

from goalside.skillcorner.skeleton import JOINTS, joint_side

JOINT_INDEX = {joint: i for i, joint in enumerate(JOINTS)}

# For each joint, the index of its mirror image: lKnee and rKnee swap, centre joints stay.
MIRROR_INDEX = np.array(
    [
        JOINT_INDEX[("r" if joint_side(joint) == "left" else "l") + joint[1:]]
        if joint_side(joint) != "centre"
        else JOINT_INDEX[joint]
        for joint in JOINTS
    ]
)

KEY_COLUMNS = ("match_id", "period", "frame", "player_id")

# The left and right joints whose line gives each reference's heading.
REFERENCE_JOINTS = {
    "hips": ("lHip", "rHip"),
    "shoulders": ("lShoulder", "rShoulder"),
    "head": ("lEar", "rEar"),
}


class JointArrays(NamedTuple):
    """Poses from ``skillcorner.pose`` rows, one per player-frame with all 29 joints.

    Attributes:
        keys: One row per pose, with whichever of ``match_id``, ``period``,
            ``frame`` and ``player_id`` the input had, in ``points`` order.
        points: Shaped ``(n, 29, 3)``, joints in ``JOINTS`` order.
        dropped: Player-frames left out for lacking some of the 29 joints.
    """

    keys: pl.DataFrame
    points: np.ndarray
    dropped: int


def joint_arrays(pose: pl.DataFrame | pl.LazyFrame) -> JointArrays:
    """Get pose arrays from ``skillcorner.pose`` rows, one per player-frame.

    Args:
        pose: Rows of ``skillcorner.pose`` (or a scan of it), with ``frame``,
            ``player_id``, ``joint``, ``x``, ``y`` and ``z``, and optionally
            ``match_id`` and ``period``.

    Returns:
        The ``JointArrays`` of the player-frames with all 29 joints, sorted by their keys.
    """
    pose = pose.lazy() if isinstance(pose, pl.DataFrame) else pose
    keys = [name for name in KEY_COLUMNS if name in pose.collect_schema().names()]
    joint_name = pl.col("joint").cast(pl.String)
    joint_index = joint_name.replace_strict(JOINT_INDEX, return_dtype=pl.Int32)
    indexed = pose.select(*keys, joint_index.alias("joint_index"), "x", "y", "z")
    counts = indexed.group_by(keys).agg(pl.len().alias("joint_count"))
    complete = counts.filter(pl.col("joint_count") == len(JOINTS)).select(keys)
    rows = indexed.join(complete, on=keys, how="semi").sort([*keys, "joint_index"]).collect()
    total = counts.select(pl.len()).collect().item()
    points = rows.select("x", "y", "z").to_numpy().reshape(-1, len(JOINTS), 3)
    pose_keys = rows.select(keys).gather_every(len(JOINTS))
    dropped = total - len(pose_keys)
    return JointArrays(keys=pose_keys, points=points, dropped=dropped)


def facing_angle(
    points: np.ndarray, reference: Literal["hips", "shoulders", "head"] = "hips"
) -> np.ndarray:
    """Get the heading a player's hips, shoulders or head face, from the line across them.

    The facing direction is the line from the left joint to the right one
    (hips, shoulders, or ears for the head) turned 90° anticlockwise, as in
    SkillCorner's ``pose_orientation.py``.

    Args:
        points: Poses shaped ``(..., 29, 3)``.
        reference: The body part the heading comes from: ``"hips"``,
            ``"shoulders"`` or ``"head"``.

    Returns:
        Angles in radians clockwise from the positive x direction in the
        pitch's x–y plane, shaped ``(...)``.
    """
    left_joint, right_joint = REFERENCE_JOINTS[reference]
    left, right = JOINT_INDEX[left_joint], JOINT_INDEX[right_joint]
    across = points[..., right, :2] - points[..., left, :2]
    # the facing vector is (−across_y, across_x), and its y is negated for a clockwise angle
    return np.arctan2(-across[..., 0], -across[..., 1])


def angle_between(heading, reference):
    """Get the turn from ``reference`` to ``heading``, from −π up to π.

    Positive turns are clockwise, which is towards the player's own right when
    ``reference`` is the way they face. The arguments
    can be floats, NumPy arrays, or Polars expressions or Series, so it works
    inside ``with_columns``.

    Args:
        heading: Angles in radians clockwise from the positive x direction,
            such as ``direction`` from ``with_movement``.
        reference: Angles in radians to measure from, such as from ``facing_angle``.

    Returns:
        ``heading − reference`` in radians, wrapped to [−π, π), of the arguments' type.
    """
    return (heading - reference + np.pi) % (2 * np.pi) - np.pi


def to_facing_frame(points: np.ndarray, origin: np.ndarray, angle: np.ndarray) -> np.ndarray:
    """Move poses so ``origin`` is at (0, 0), then rotate them about z so ``angle`` points along positive x.

    Args:
        points: Poses shaped ``(..., 29, 3)``.
        origin: Points shaped ``(..., 2)``, one per pose, such as each pose's ``midHip``.
        angle: Headings shaped ``(...)``, one per pose, such as from ``facing_angle``.

    Returns:
        The poses in the facing frame, shaped as ``points``, as floats.
    """
    facing = np.array(points, dtype=float, copy=True)
    # a clockwise heading is brought round to positive x by rotating anticlockwise by it
    cosine = np.cos(np.asarray(angle))[..., None]
    sine = np.sin(np.asarray(angle))[..., None]
    origin = np.asarray(origin)
    x = facing[..., 0] - origin[..., None, 0]
    y = facing[..., 1] - origin[..., None, 1]
    facing[..., 0] = cosine * x - sine * y
    facing[..., 1] = sine * x + cosine * y
    return facing


def mirror(points: np.ndarray) -> np.ndarray:
    """Mirror poses in the facing frame, negating y and swapping every left and right joint.

    A left-footed pass becomes the equivalent right-footed one, still facing positive x.

    Args:
        points: Poses in the facing frame, shaped ``(..., 29, 3)``.

    Returns:
        The mirrored poses, shaped as ``points``, as floats.
    """
    mirrored = np.array(points, dtype=float, copy=True)[..., MIRROR_INDEX, :]
    mirrored[..., 1] *= -1
    return mirrored

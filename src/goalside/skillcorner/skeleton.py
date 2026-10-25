"""The body pose skeleton: SkillCorner's 29 joints and the bones between them.

``JOINTS`` is ``constants.POSE_JOINTS``. The first 28 bones are SkillCorner's
``SKELETON`` from ``src/data/pose_loading.py`` in the ``opendata`` repository
(MIT licence, Copyright (c) 2020 SkillCorner; ``NOTICE`` carries the notice),
whose torso is one neck-to-``midHip`` line. Two flank bones, shoulder to hip on
each side, are added, so the shoulders and hips form an outline in which trunk
twist shows.
"""

from typing import Literal

from goalside.skillcorner.constants import POSE_JOINTS

Side = Literal["left", "right", "centre"]

JOINTS: tuple[str, ...] = POSE_JOINTS

BONES: tuple[tuple[str, str], ...] = (
    # Head
    ("nose", "neck"), ("nose", "lEye"), ("nose", "rEye"),
    ("lEye", "lEar"), ("rEye", "rEar"),
    # Torso: shoulder line through the neck, hip line through midHip, spine, flanks
    ("neck", "lShoulder"), ("neck", "rShoulder"), ("neck", "midHip"),
    ("midHip", "lHip"), ("midHip", "rHip"),
    ("lShoulder", "lHip"), ("rShoulder", "rHip"),
    # Arms and hands
    ("lShoulder", "lElbow"), ("lElbow", "lWrist"),
    ("rShoulder", "rElbow"), ("rElbow", "rWrist"),
    ("lWrist", "lThumb"), ("lWrist", "lPinky"),
    ("rWrist", "rThumb"), ("rWrist", "rPinky"),
    # Legs and feet
    ("lHip", "lKnee"), ("lKnee", "lAnkle"),
    ("rHip", "rKnee"), ("rKnee", "rAnkle"),
    ("lAnkle", "lHeel"), ("lAnkle", "lBigToe"), ("lBigToe", "lSmallToe"),
    ("rAnkle", "rHeel"), ("rAnkle", "rBigToe"), ("rBigToe", "rSmallToe"),
)


def joint_side(joint: str) -> Side:
    """Get which side of the body a joint is on.

    Args:
        joint: A joint name from ``JOINTS``.

    Returns:
        ``"left"`` or ``"right"`` for ``l``- or ``r``-prefixed joints such as
        ``lKnee``, the player's own left and right, and ``"centre"`` otherwise.
    """
    if len(joint) > 1 and joint[1].isupper():
        if joint[0] == "l":
            return "left"
        if joint[0] == "r":
            return "right"
    return "centre"


def bone_side(bone: tuple[str, str]) -> Side:
    """Get which side of the body a bone is on.

    Args:
        bone: A pair of joint names from ``BONES``.

    Returns:
        The side of whichever end is off the centre line, or ``"centre"`` when both are on it.
    """
    sides = {joint_side(joint) for joint in bone} - {"centre"}
    return sides.pop() if sides else "centre"

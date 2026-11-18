"""The body pose skeleton: SkillCorner's 29 joints and the bones between them.

``JOINTS`` is ``constants.POSE_JOINTS``. The first 28 bones are SkillCorner's
``SKELETON`` from ``src/data/pose_loading.py`` in the ``opendata`` repository
(MIT licence, Copyright (c) 2020 SkillCorner; ``NOTICE`` carries the notice),
whose torso is one neck-to-``midHip`` line. Two flank bones, shoulder to hip on
each side, are added, so the shoulders and hips form an outline in which trunk
twist shows.

``TREE``, ``ROOT`` and ``BODY_PARTS`` describe the body for ``clean``: the bones as
a tree hanging from ``midHip``, and the body part each joint belongs to.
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


ROOT = "midHip"

TREE: tuple[tuple[str, str], ...] = (
    ("midHip", "neck"), ("neck", "nose"), ("nose", "lEye"), ("nose", "rEye"), ("lEye", "lEar"), ("rEye", "rEar"),
    ("neck", "lShoulder"), ("neck", "rShoulder"), ("lShoulder", "lElbow"), ("rShoulder", "rElbow"),
    ("lElbow", "lWrist"), ("rElbow", "rWrist"), ("lWrist", "lThumb"), ("rWrist", "rThumb"),
    ("lWrist", "lPinky"), ("rWrist", "rPinky"),
    ("midHip", "lHip"), ("midHip", "rHip"), ("lHip", "lKnee"), ("rHip", "rKnee"),
    ("lKnee", "lAnkle"), ("rKnee", "rAnkle"), ("lAnkle", "lHeel"), ("rAnkle", "rHeel"),
    ("lAnkle", "lBigToe"), ("rAnkle", "rBigToe"), ("lAnkle", "lSmallToe"), ("rAnkle", "rSmallToe"),
)
"""The 28 bones as (parent, child) pairs from ``ROOT`` outward, each parent listed before its children.

Each small toe hangs from its ankle, where ``BONES`` joins it to the big toe, so
that a foot's three points each have a length from the ankle.
"""

PARTS: tuple[str, ...] = ("head", "trunk", "knees, elbows", "ankles, wrists", "feet, hands")

BODY_PARTS: dict[str, str] = {
    **dict.fromkeys(("nose", "lEye", "rEye", "lEar", "rEar"), "head"),
    **dict.fromkeys(("neck", "lShoulder", "rShoulder", "midHip", "lHip", "rHip"), "trunk"),
    **dict.fromkeys(("lKnee", "rKnee", "lElbow", "rElbow"), "knees, elbows"),
    **dict.fromkeys(("lAnkle", "rAnkle", "lWrist", "rWrist"), "ankles, wrists"),
    **dict.fromkeys(
        ("lHeel", "rHeel", "lBigToe", "rBigToe", "lSmallToe", "rSmallToe", "lThumb", "rThumb", "lPinky", "rPinky"),
        "feet, hands",
    ),
}
"""Each joint's body part, one of ``PARTS``, the groups SkillCorner's error radius is reported for."""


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

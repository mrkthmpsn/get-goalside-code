"""The skeleton's joints and bones."""

from goalside.skillcorner.constants import POSE_JOINTS
from goalside.skillcorner.skeleton import BONES, JOINTS, bone_side, joint_side


def test_joints_are_the_pose_joints():
    assert JOINTS == POSE_JOINTS
    assert len(JOINTS) == 29


def test_every_bone_end_is_a_joint():
    assert {joint for bone in BONES for joint in bone} <= set(JOINTS)


def test_no_duplicate_bones():
    assert len({frozenset(bone) for bone in BONES}) == len(BONES) == 30


def test_bones_connect_every_joint_into_one_piece():
    neighbours = {joint: set() for joint in JOINTS}
    for start, end in BONES:
        neighbours[start].add(end)
        neighbours[end].add(start)
    reached, frontier = set(), ["neck"]
    while frontier:
        joint = frontier.pop()
        if joint not in reached:
            reached.add(joint)
            frontier.extend(neighbours[joint])
    assert reached == set(JOINTS)


def test_no_bone_joins_left_to_right():
    for bone in BONES:
        assert {joint_side(joint) for joint in bone} != {"left", "right"}, bone


def test_every_left_bone_has_a_right_mirror():
    def mirror(joint):
        return "r" + joint[1:] if joint_side(joint) == "left" else joint

    bones = {frozenset(bone) for bone in BONES}
    for bone in BONES:
        if bone_side(bone) == "left":
            assert frozenset(mirror(joint) for joint in bone) in bones, bone


def test_sides():
    assert joint_side("lKnee") == "left"
    assert joint_side("rSmallToe") == "right"
    assert joint_side("neck") == "centre"
    assert bone_side(("midHip", "lHip")) == "left"
    assert bone_side(("nose", "neck")) == "centre"

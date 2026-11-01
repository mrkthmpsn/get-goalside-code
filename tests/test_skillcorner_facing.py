"""The facing frame, mirroring, and pose arrays built from pose rows."""

import numpy as np
import polars as pl

from goalside.skillcorner.facing import (
    JOINT_INDEX,
    MIRROR_INDEX,
    angle_between,
    facing_angle,
    joint_arrays,
    mirror,
    to_facing_frame,
)
from goalside.skillcorner.skeleton import JOINTS, joint_side

SIDE_OFFSET = {"left": 0.2, "right": -0.2, "centre": 0.0}
MID_HIP = JOINT_INDEX["midHip"]


def pose_facing(heading_degrees, at=(10.0, 5.0)):
    """A pose facing ``heading_degrees`` clockwise from the positive x direction, its left joints on its left.

    Each left joint sits level with its right partner, so the hip and shoulder lines are square.
    """
    heading = np.radians(heading_degrees)
    forward = np.array([np.cos(heading), -np.sin(heading)])
    left = np.array([np.sin(heading), np.cos(heading)])
    points = np.zeros((len(JOINTS), 3))
    for i, joint in enumerate(JOINTS):
        side = SIDE_OFFSET[joint_side(joint)]
        pair = min(i, MIRROR_INDEX[i])
        points[i, :2] = np.array(at) + side * left + 0.01 * pair * forward
        points[i, 2] = 1.8 - 0.06 * pair
    points[MID_HIP, :2] = at
    return points


def test_pose_facing_positive_y_is_rotated_to_face_plus_x():
    points = pose_facing(-90)
    angle = facing_angle(points)
    assert np.isclose(angle, -np.pi / 2)
    facing = to_facing_frame(points, points[MID_HIP, :2], angle)
    assert np.isclose(facing_angle(facing), 0)
    assert np.allclose(facing[MID_HIP, :2], 0)
    assert facing[JOINT_INDEX["lHip"], 1] > 0 > facing[JOINT_INDEX["rHip"], 1]
    assert np.allclose(facing[:, 2], points[:, 2])


def test_hip_shoulder_and_head_references_agree_on_a_square_pose():
    points = pose_facing(30)
    assert np.isclose(facing_angle(points, "hips"), facing_angle(points, "shoulders"))
    assert np.isclose(facing_angle(points, "hips"), facing_angle(points, "head"))


def test_a_turned_head_faces_its_own_way():
    points = pose_facing(0)
    turned = pose_facing(60)
    for ear in ("lEar", "rEar"):
        points[JOINT_INDEX[ear]] = turned[JOINT_INDEX[ear]]
    assert np.isclose(facing_angle(points, "hips"), 0)
    assert np.isclose(facing_angle(points, "head"), np.radians(60))


def test_a_turn_towards_the_players_right_is_positive():
    points = pose_facing(0)
    facing = facing_angle(points)
    right_hip = points[JOINT_INDEX["rHip"], :2] - points[MID_HIP, :2]
    towards_right_hip = np.arctan2(-right_hip[1], right_hip[0])
    assert angle_between(towards_right_hip, facing) > 0
    assert np.isclose(angle_between(np.radians(20), facing), np.radians(20))


def test_angle_between_wraps_across_the_backwards_direction():
    assert np.isclose(angle_between(-3.0, 3.0), 2 * np.pi - 6.0)
    assert np.isclose(angle_between(3.0, -3.0), 6.0 - 2 * np.pi)
    assert np.isclose(angle_between(0.1, -0.1), 0.2)
    assert np.isclose(angle_between(np.pi, 0.0), -np.pi)


def test_angle_between_works_on_arrays_and_polars_columns():
    headings = np.array([-3.0, 0.5, 2.0])
    references = np.array([3.0, -0.5, -2.0])
    expected = np.array([2 * np.pi - 6.0, 1.0, 4.0 - 2 * np.pi])
    assert np.allclose(angle_between(headings, references), expected)
    table = pl.DataFrame({"heading": headings, "reference": references})
    turned = table.select(turn=angle_between(pl.col("heading"), pl.col("reference")))
    assert np.allclose(turned["turn"].to_numpy(), expected)


def test_mirroring_twice_returns_the_input():
    facing = to_facing_frame(pose_facing(0), np.array([10.0, 5.0]), 0.0)
    assert np.allclose(mirror(mirror(facing)), facing)


def test_mirroring_swaps_left_and_right_and_negates_y():
    facing = to_facing_frame(pose_facing(0), np.array([10.0, 5.0]), 0.0)
    facing[JOINT_INDEX["lKnee"]] = [0.3, 0.1, 0.5]
    mirrored = mirror(facing)
    assert np.allclose(mirrored[JOINT_INDEX["rKnee"]], [0.3, -0.1, 0.5])
    assert np.allclose(mirrored[JOINT_INDEX["nose"], 1], -facing[JOINT_INDEX["nose"], 1])


def test_mirrored_pose_still_faces_plus_x():
    facing = to_facing_frame(pose_facing(0), np.array([10.0, 5.0]), 0.0)
    assert np.isclose(facing_angle(mirror(facing)), 0)
    assert np.isclose(facing_angle(mirror(facing), "shoulders"), 0)


def test_works_on_stacks_of_poses():
    stack = np.stack([pose_facing(heading) for heading in (0, 90, 180)])[None]
    angles = facing_angle(stack)
    facing = to_facing_frame(stack, stack[..., MID_HIP, :2], angles)
    assert facing.shape == stack.shape
    assert np.allclose(facing_angle(facing), 0)


def pose_rows(frame, player_id, points, joints=JOINTS):
    """``skillcorner.pose``-shaped rows of one pose, in reverse joint order."""
    rows = [
        {"frame": frame, "player_id": player_id, "joint": joint,
         "x": points[JOINT_INDEX[joint], 0], "y": points[JOINT_INDEX[joint], 1],
         "z": points[JOINT_INDEX[joint], 2]}
        for joint in reversed(joints)
    ]
    return pl.DataFrame(rows).with_columns(pl.col("joint").cast(pl.Categorical))


def test_joint_arrays_put_joints_in_skeleton_order_and_drop_incomplete_poses():
    first, second = pose_facing(0), pose_facing(90)
    rows = pl.concat([
        pose_rows(2, 7, second),
        pose_rows(1, 7, first),
        pose_rows(1, 3, first, joints=JOINTS[:-1]),
    ])
    arrays = joint_arrays(rows)
    assert arrays.keys.rows() == [(1, 7), (2, 7)]
    assert arrays.points.shape == (2, len(JOINTS), 3)
    assert np.allclose(arrays.points[0], first)
    assert np.allclose(arrays.points[1], second)
    assert arrays.dropped == 1


def test_joint_arrays_from_a_lazy_frame_keep_match_and_period_keys():
    rows = pose_rows(1, 7, pose_facing(0)).with_columns(match_id=pl.lit(5), period=pl.lit(2))
    arrays = joint_arrays(rows.lazy())
    assert arrays.keys.columns == ["match_id", "period", "frame", "player_id"]
    assert arrays.keys.rows() == [(5, 2, 1, 7)]

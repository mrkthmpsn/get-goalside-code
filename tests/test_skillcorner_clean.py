"""Body pose clean-up, on synthetic poses."""

import numpy as np
import polars as pl
import pytest
from scipy.signal import savgol_filter

from goalside.skillcorner.clean import (
    JOINT_INDEX,
    TREE_INDEX,
    WORKING_METHOD,
    BoneSource,
    CleanMethod,
    GlitchThresholds,
    JointStatus,
    PlayerPose,
    bone_lengths,
    clean_pose,
    collapsed,
    fill_gaps,
    fit_bone_lengths,
    glitch_flags,
    on_screen,
    per_joint,
    player_poses,
    select_bone_frames,
    smooth,
    usual_bone_lengths,
)
from goalside.skillcorner.skeleton import BODY_PARTS, JOINTS, PARTS, ROOT, TREE

JOINT_COUNT = len(JOINTS)


def standing_pose():
    """A pose with each tree bone 0.1–0.4m long, spread over about a metre."""
    generator = np.random.default_rng(1)
    points = np.zeros((JOINT_COUNT, 3))
    points[JOINT_INDEX["midHip"]] = [0.0, 0.0, 1.0]
    for parent, child in TREE_INDEX:
        direction = generator.normal(size=3)
        points[child] = points[parent] + direction / np.linalg.norm(direction) * generator.uniform(0.1, 0.4)
    return points


def moving(frame_count, path=lambda time: np.stack([time, 0.5 * time**2, 0 * time], axis=1)):
    """The standing pose carried along ``path`` over ``frame_count`` frames at 25fps."""
    time = np.arange(frame_count, dtype=float) / 25
    return standing_pose()[None] + path(time)[:, None, :]


def player_pose(points, error=None, player_id=7, period=1, first_frame=0):
    error = np.full(points.shape[:2], 10.0) if error is None else error
    return PlayerPose(1, period, player_id, first_frame, points, error)


def test_the_tree_reaches_every_joint_once_from_the_root():
    reached = [ROOT]
    for parent, child in TREE:
        assert parent in reached and child not in reached
        reached.append(child)
    assert sorted(reached) == sorted(JOINTS)
    assert set(BODY_PARTS) == set(JOINTS) and set(BODY_PARTS.values()) == set(PARTS)


def test_player_poses_spans_each_players_frames_with_gaps_left_empty():
    rows = []
    for frame in (10, 11, 13):
        for joint in JOINTS:
            rows.append({"match_id": 1, "period": 2, "player_id": 9, "frame": frame, "joint": joint,
                         "x": float(frame), "y": 0.0, "z": 1.0, "p90_mae_cm": 5.0})
    rows = [row for row in rows if not (row["frame"] == 11 and row["joint"] == "lKnee")]
    (pose,) = player_poses(pl.DataFrame(rows))
    assert (pose.match_id, pose.period, pose.player_id, pose.first_frame) == (1, 2, 9, 10)
    assert pose.points.shape == (4, JOINT_COUNT, 3)
    assert np.isnan(pose.points[3 - 1]).all()  # frame 12 has no joints
    assert np.isnan(pose.points[1, JOINT_INDEX["lKnee"]]).all()
    assert pose.status[1, JOINT_INDEX["lKnee"]] == JointStatus.MISSING.id
    assert pose.status[0, JOINT_INDEX["lKnee"]] == JointStatus.RAW.id
    assert pose.frames.tolist() == [10, 11, 12, 13]


def test_per_joint_needs_every_body_part():
    assert per_joint(dict.fromkeys(PARTS, 2.0)).shape == (JOINT_COUNT,)
    with pytest.raises(ValueError, match="body parts"):
        per_joint({"head": 1.0})


# --- smoothing ---


def test_quadratic_paths_pass_through_unchanged():
    points = moving(30)
    smoothed, done = smooth(points)
    assert done.all()
    assert np.allclose(smoothed, points)


def test_centred_weights_are_savitzky_golays():
    half = 3
    weights = np.linalg.pinv(np.vander(np.arange(-half, half + 1), 3, increasing=True))[0]
    noise = np.random.default_rng(0).normal(size=(20, JOINT_COUNT, 3))
    smoothed, _ = smooth(noise, 7, 2)
    windows = np.stack([noise[i - half:i + half + 1] for i in range(half, 20 - half)], axis=1)
    centred = np.tensordot(weights, windows, axes=1)
    assert np.allclose(smoothed[half:20 - half], centred)


@pytest.mark.parametrize("window, order", [(5, 2), (7, 2), (11, 2), (7, 3), (9, 4)])
def test_smoothing_matches_scipys_savitzky_golay_filter_run_by_run(window, order):
    generator = np.random.default_rng(0)
    points = generator.normal(size=(60, JOINT_COUNT, 3))
    points[generator.random(points.shape[:2]) < 0.05] = np.nan  # scattered missing joints
    points[[20, 41]] = np.nan  # frames missing every joint
    smoothed, done = smooth(points, window, order)
    for joint in range(JOINT_COUNT):
        present = ~np.isnan(points[:, joint]).any(axis=1)
        edges = np.flatnonzero(np.diff(np.r_[0, present.astype(int), 0]))
        for start, stop in zip(edges[::2], edges[1::2]):
            if stop - start >= window:
                expected = savgol_filter(points[start:stop, joint], window, order, axis=0, mode="interp")
                assert np.allclose(smoothed[start:stop, joint], expected, atol=1e-10)
            assert done[start:stop, joint].all() == (stop - start >= window)


def test_jitter_is_reduced_and_more_so_by_a_longer_window():
    generator = np.random.default_rng(0)
    clean = moving(200, lambda time: np.stack([3 * time, 0 * time, 0 * time], axis=1))
    noisy = clean + generator.normal(scale=0.05, size=clean.shape)
    error = {window: np.abs(smooth(noisy, window)[0] - clean).mean() for window in (5, 7, 11)}
    assert error[11] < error[7] < error[5] < np.abs(noisy - clean).mean()


def test_gaps_split_runs_and_short_runs_stay_unsmoothed():
    generator = np.random.default_rng(0)
    points = generator.normal(size=(30, JOINT_COUNT, 3))
    points[10] = np.nan  # splits into runs of 10 and 19
    points[3:5, JOINT_INDEX["lKnee"]] = np.nan  # leaves lKnee runs of 3, 5 and 19
    smoothed, done = smooth(points)
    changed_after = points.copy()
    changed_after[11:] = 0.0  # changing frames after the gap leaves those before it as they were
    assert np.allclose(smooth(changed_after)[0][:10], smoothed[:10], equal_nan=True)
    knee = JOINT_INDEX["lKnee"]
    assert not done[:10, knee].any() and done[11:, knee].all()
    assert np.array_equal(smoothed[:10, knee], points[:10, knee], equal_nan=True)
    assert np.isnan(smoothed[10]).all() and not done[10].any()


def test_smoothing_rejects_even_or_short_windows():
    with pytest.raises(ValueError):
        smooth(np.zeros((10, JOINT_COUNT, 3)), 6)
    with pytest.raises(ValueError):
        CleanMethod(window=3, order=3)


# --- bone lengths ---


def test_bone_fit_gives_exact_lengths_and_keeps_directions():
    generator = np.random.default_rng(0)
    points = moving(5) + generator.normal(scale=0.03, size=(5, JOINT_COUNT, 3))
    target = np.linspace(0.1, 0.5, len(TREE_INDEX))
    fitted = fit_bone_lengths(points, target)
    assert np.allclose(bone_lengths(fitted), target)
    assert np.allclose(fitted[:, JOINT_INDEX["midHip"]], points[:, JOINT_INDEX["midHip"]])
    for parent, child in TREE_INDEX:
        before, after = points[:, child] - points[:, parent], fitted[:, child] - fitted[:, parent]
        cosine = np.sum(before * after, axis=1) / np.linalg.norm(before, axis=1) / np.linalg.norm(after, axis=1)
        assert np.allclose(cosine, 1)


def test_a_missing_parent_leaves_its_child_where_it_was():
    points = moving(3)
    points[:, JOINT_INDEX["lKnee"]] = np.nan
    fitted = fit_bone_lengths(points, np.full(len(TREE_INDEX), 0.3))
    assert np.allclose(fitted[:, JOINT_INDEX["lAnkle"]], points[:, JOINT_INDEX["lAnkle"]])
    shin = np.linalg.norm(fitted[:, JOINT_INDEX["rAnkle"]] - fitted[:, JOINT_INDEX["rKnee"]], axis=1)
    assert np.allclose(shin, 0.3)


def test_collapsed_and_on_screen():
    points = moving(4)
    points[1] = 0.1 * np.random.default_rng(0).random((JOINT_COUNT, 3))  # all joints within 0.1m
    points[2, JOINT_INDEX["nose"]] = np.nan
    points[3] = np.nan
    assert collapsed(points).tolist() == [False, True, False, False]
    assert on_screen(points).tolist() == [True, False, False, False]


def test_bone_sources_select_the_frames_they_should():
    first_half, second_half = moving(200), moving(200)
    first_half[:20] = np.nan  # off screen
    poses = [player_pose(first_half, period=1), player_pose(second_half, period=2)]
    first = select_bone_frames(BoneSource("first", seconds=10), poses)
    assert first[0].sum() == 180 and first[1].sum() == 70 and not first[0][:20].any()
    drawn = select_bone_frames(BoneSource("random", seed=3), poses)
    drawn_again = select_bone_frames(BoneSource("random", seed=3), poses)
    assert all(np.array_equal(left, right) for left, right in zip(drawn, drawn_again))
    assert sum(mask.sum() for mask in drawn) == 250
    flat = np.flatnonzero(np.concatenate(drawn))
    assert np.array_equal(flat, np.arange(flat[0], flat[0] + 250))  # consecutive in on-screen order
    marks = [np.arange(200) % 2 == 0, np.zeros(200, dtype=bool)]
    marked = select_bone_frames(BoneSource("marked", label="even"), poses, marked=marks)
    assert marked[0].sum() == 90 and not marked[1].any()
    assert BoneSource("marked", label="even").name == "even"
    with pytest.raises(ValueError, match="marked frames"):
        select_bone_frames(BoneSource("marked"), poses)
    with pytest.raises(ValueError):
        BoneSource("whenever")


def test_usual_bone_lengths_are_the_median_over_the_frames():
    points = moving(100)
    lengths, frame_count = usual_bone_lengths(BoneSource("all"), [player_pose(points)])
    assert frame_count == 100
    assert np.allclose(lengths, bone_lengths(points[:1])[0])
    empty, none = usual_bone_lengths(BoneSource("all"), [player_pose(np.full((5, JOINT_COUNT, 3), np.nan))])
    assert none == 0 and np.isnan(empty).all()


# --- glitches ---


def test_a_one_frame_spike_is_flagged_and_replaced_close_to_the_path():
    points = moving(40)
    spiked = points.copy()
    spiked[20, JOINT_INDEX["lAnkle"]] += [0.6, 0.0, 0.0]
    error = np.full(points.shape[:2], 10.0)
    player_error = np.full(JOINT_COUNT, 10.0)
    # the spike's second difference is 1.2m at frame 20 and 0.6m at each neighbour
    loose = GlitchThresholds(zigzag_m=dict.fromkeys(PARTS, 0.5), jump_m_s=None)
    assert glitch_flags(spiked, error, loose, player_error)[19:22, JOINT_INDEX["lAnkle"]].all()
    zigzag_only = GlitchThresholds(zigzag_m=dict.fromkeys(PARTS, 0.8), jump_m_s=None)
    flags = glitch_flags(spiked, error, zigzag_only, player_error)
    assert flags[20, JOINT_INDEX["lAnkle"]] and flags.sum() == 1
    method = CleanMethod(drop_glitches=True, thresholds=zigzag_only, fill=True)
    cleaned = clean_pose(player_pose(spiked, error), method)
    assert np.linalg.norm(cleaned.points[20, JOINT_INDEX["lAnkle"]] - points[20, JOINT_INDEX["lAnkle"]]) < 0.01
    assert cleaned.status[20, JOINT_INDEX["lAnkle"]] == JointStatus.FILLED.id
    assert cleaned.status[19, JOINT_INDEX["lAnkle"]] == JointStatus.SMOOTHED.id


def test_the_error_ratio_check_is_off_by_default():
    points = moving(10)
    error = np.full(points.shape[:2], 10.0)
    error[5, JOINT_INDEX["rKnee"]] = 30.0
    switched_on = GlitchThresholds(error_ratio=dict.fromkeys(PARTS, 2.5))
    flags = glitch_flags(points, error, switched_on, np.full(JOINT_COUNT, 10.0))
    assert flags[5, JOINT_INDEX["rKnee"]] and flags.sum() == 1
    assert not glitch_flags(points, error, GlitchThresholds(), np.full(JOINT_COUNT, 10.0)).any()


# --- gaps ---


@pytest.mark.parametrize("kind", ["linear", "cubic"])
def test_gaps_longer_than_the_limit_and_at_the_ends_stay_empty(kind):
    points = moving(30)
    points[10:12, JOINT_INDEX["lKnee"]] = np.nan  # 2 frames: filled
    points[20:23, JOINT_INDEX["lKnee"]] = np.nan  # 3 frames: too long
    points[:2, JOINT_INDEX["rKnee"]] = np.nan  # at the start: no frame before it
    filled_points, filled = fill_gaps(points, np.full(JOINT_COUNT, 2), kind)
    knee = JOINT_INDEX["lKnee"]
    assert filled[10:12, knee].all() and not filled[20:23, knee].any() and not filled[:2, JOINT_INDEX["rKnee"]].any()
    assert np.isnan(filled_points[20:23, knee]).all() and np.isnan(filled_points[:2, JOINT_INDEX["rKnee"]]).all()
    # x is linear in time and y quadratic, so a linear fill is exact in x and a cubic one in both
    assert np.allclose(filled_points[10:12, knee, 0], moving(30)[10:12, knee, 0])
    if kind == "cubic":
        assert np.allclose(filled_points[10:12, knee], moving(30)[10:12, knee])


# --- the method and the sequence ---


def test_clean_pose_records_where_each_joint_came_from():
    points = moving(30)
    points[5] = 0.05  # collapsed, so dropped
    points[15:17, JOINT_INDEX["lWrist"]] = np.nan  # missing, then filled
    points[25:, JOINT_INDEX["rWrist"]] = np.nan  # missing at the end, so it stays missing
    assert (clean_pose(player_pose(points), CleanMethod()).status[5] == JointStatus.DROPPED.id).all()
    status = clean_pose(player_pose(points), CleanMethod(fill=True)).status
    assert (status[5] == JointStatus.FILLED.id).all()  # the collapsed frame, refilled
    assert (status[15:17, JOINT_INDEX["lWrist"]] == JointStatus.FILLED.id).all()
    assert (status[25:, JOINT_INDEX["rWrist"]] == JointStatus.MISSING.id).all()
    assert status[20, JOINT_INDEX["nose"]] == JointStatus.SMOOTHED.id
    unsmoothed = clean_pose(player_pose(points), CleanMethod(window=None))
    assert unsmoothed.status[20, JOINT_INDEX["nose"]] == JointStatus.RAW.id
    assert np.allclose(unsmoothed.points[20], points[20])


def test_fitting_bones_needs_lengths():
    with pytest.raises(ValueError, match="usual lengths"):
        clean_pose(player_pose(moving(10)), CleanMethod(fit_bones=True))
    fitted = clean_pose(player_pose(moving(10)), CleanMethod(fit_bones=True), lengths=np.full(len(TREE_INDEX), 0.25))
    assert np.allclose(bone_lengths(fitted.points), 0.25)


def test_fitting_before_smoothing_leaves_bones_close_but_inexact():
    generator = np.random.default_rng(0)
    points = moving(40) + generator.normal(scale=0.03, size=(40, JOINT_COUNT, 3))
    target = bone_lengths(moving(1))[0]
    after = clean_pose(player_pose(points), CleanMethod(fit_bones=True), lengths=target)
    before = clean_pose(player_pose(points), CleanMethod(fit_bones=True, fit_order="before"), lengths=target)
    unfitted = clean_pose(player_pose(points), CleanMethod())

    def off(fitted_points):
        return np.nanmedian(np.abs(bone_lengths(fitted_points) / target - 1))

    assert off(after.points) == pytest.approx(0, abs=1e-9)
    assert 0 < off(before.points) < off(unfitted.points)


def test_methods_round_trip_and_name_themselves():
    method = CleanMethod(window=9, order=3, drop_glitches=True, fill=True, fill_kind="cubic", fit_bones=True,
                         bone_source=BoneSource("marked", label="slow"))
    assert CleanMethod.from_dict(method.to_dict()) == method
    assert method.name == "sg9o3-drop-fill-cubic-fit-slow"
    assert CleanMethod().name == "sg7o2"
    assert CleanMethod(window=None).name == "raw"
    assert WORKING_METHOD.name == "sg5o2-drop-fill-linear-prefit-all"
    assert CleanMethod(fit_bones=True, fit_order="before", bone_source=BoneSource("first")).name == "sg7o2-prefit-first10s"
    with pytest.raises(ValueError, match="fit order"):
        CleanMethod(fit_order="during")


def test_names_tell_apart_methods_that_differ_in_effect():
    three = CleanMethod(fill=True, max_gap=dict.fromkeys(PARTS, 3))
    mixed = CleanMethod(fill=True, max_gap={**dict.fromkeys(PARTS, 3), "trunk": 5})
    tight = CleanMethod(drop_glitches=True, thresholds=GlitchThresholds(zigzag_m=dict.fromkeys(PARTS, 0.5)))
    assert three.name == "sg7o2-fill-linear-gap3"
    assert mixed.name.startswith("sg7o2-fill-linear-gap") and mixed.name != three.name
    assert tight.name.startswith("sg7o2-drop") and tight.name != "sg7o2-drop"
    assert CleanMethod(drop_collapsed=False).name == "sg7o2-keepcollapsed"

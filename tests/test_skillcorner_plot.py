"""Body pose and tracking plots, on synthetic poses, frames and events."""

import subprocess
import sys
from datetime import timedelta

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402
import pytest  # noqa: E402

from goalside.skillcorner.facing import JOINT_INDEX  # noqa: E402
from goalside.skillcorner.plot import (  # noqa: E402
    DEFAULT_SHIRT,
    animate_tracking,
    player_styles,
    plot_events,
    plot_sequence,
    plot_snapshot,
    plot_tracking_frame,
)
from goalside.skillcorner.skeleton import BONES, JOINTS  # noqa: E402

# An animation stepped by hand in a test is never rendered, and matplotlib warns when it is collected.
pytestmark = pytest.mark.filterwarnings("ignore:Animation was deleted without rendering")


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def standing_pose():
    """Every joint at a distinct, roughly body-shaped position, as ``skillcorner.pose`` rows."""
    rows = []
    for i, joint in enumerate(JOINTS):
        offset = -0.2 if joint.startswith("l") else 0.2 if joint.startswith("r") else 0.0
        rows.append({"joint": joint, "x": 10.0, "y": 5.0 + offset, "z": 1.8 - i * 0.06})
    return pl.DataFrame(rows)


def test_snapshot_has_three_panels_with_one_line_per_bone():
    figure = plot_snapshot(standing_pose(), ball=(10.3, 5.0, 0.11))
    axes_3d, axes_xz, axes_yz = figure.axes
    assert len(axes_3d.lines) == len(axes_xz.lines) == len(axes_yz.lines) == len(BONES)


def test_snapshot_axes_leave_room_around_a_ball_at_the_edge():
    pose = standing_pose()
    centre_y = pose["y"].mean()
    figure = plot_snapshot(pose, ball=(10.0, centre_y - 2.0, 0.11))
    axes_3d, axes_xz, axes_yz = figure.axes
    low, high = axes_yz.get_xlim()
    assert low < centre_y - 2.0 < high and centre_y - 2.0 - low >= 0.2 - 1e-9


def test_snapshot_notes_a_far_ball_instead_of_drawing_it():
    figure = plot_snapshot(standing_pose(), ball=(30.0, 5.0, 0.11), title="test")
    assert "ball 20.0 m away, not drawn" in figure.get_suptitle()


def facing_window(frames=3):
    """A window of poses in a facing frame, stepping forward along x."""
    window = np.zeros((frames, len(JOINTS), 3))
    for i, joint in enumerate(JOINTS):
        side = 0.2 if joint.startswith("l") else -0.2 if joint.startswith("r") else 0.0
        window[:, i] = [0.0, side, 1.8 - i * 0.06]
    window[:, :, 0] += np.arange(frames)[:, None] * 0.1
    return window


def test_sequence_has_two_rows_one_column_per_frame_one_line_per_bone():
    figure = plot_sequence(facing_window(), ["−1", "0", "+1"])
    assert len(figure.axes) == 6
    assert all(len(axes.lines) == len(BONES) for axes in figure.axes)


def test_sequence_draws_the_ball_arrow_from_the_pass_frame_and_notes_mirroring():
    figure = plot_sequence(
        facing_window(), ["−1", "0", "+1"], ball_direction=0.0, ball_from=1, mirrored=True
    )
    top_views = figure.axes[3:]
    arrow_counts = [len(axes.texts) for axes in top_views]
    assert arrow_counts == [0, 1, 1]
    assert "mirrored" in figure.get_suptitle()


MATCH = {
    "home_team_id": 1, "home_team_kit_jersey_color": "#ff8000", "home_team_kit_number_color": "#ffffff",
    "away_team_id": 2, "away_team_kit_jersey_color": "#ffffff", "away_team_kit_number_color": None,
}
MATCH_PLAYERS = pl.DataFrame({"id": [10, 20, 30], "team_id": [1, 2, 2], "number": [7, 9, None]})


def test_player_styles_take_each_teams_kit():
    styles = player_styles(MATCH, MATCH_PLAYERS)
    assert styles[10].shirt == "#ff8000"
    assert styles[20].shirt == "#ffffff"
    assert styles[20].number_colour == "#1b211d"  # no number colour published, so dark on a white shirt
    assert styles[30].number is None


def frame_rows(frame=1, detected=(True, False, True)):
    return pl.DataFrame({
        "frame": [frame] * 3, "player_id": [10, 20, 30],
        "x": [0.0, 10.0, -20.0], "y": [0.0, 5.0, 3.0], "is_detected": list(detected),
    })


def test_tracking_frame_draws_a_marker_per_player_hollow_when_estimated():
    figure, axes = plt.subplots()
    styles = player_styles(MATCH, MATCH_PLAYERS)
    artists = plot_tracking_frame(axes, frame_rows(), styles, ball=(1.0, 2.0))
    assert artists.players.get_offsets().shape == (3, 2)
    faces = artists.players.get_facecolors()
    assert faces[0][3] == 1 and np.isclose(faces[1][3], 0.35)  # the estimated player is faded
    ring = artists.players.get_edgecolors()[1][:3]
    assert np.allclose(ring, matplotlib.colors.to_rgb("#1b211d"))  # white shirt, so the number colour
    dashes = [style[1] for style in artists.players.get_linestyles()]
    assert dashes[0] is None and dashes[1] is not None  # only the estimated player's edge is dashed
    assert artists.ball.get_offsets().tolist() == [[1.0, 2.0]]
    assert [text.get_text() for text in artists.numbers] == ["7", "9"]


def test_tracking_frame_draws_no_ball_without_a_position():
    figure, axes = plt.subplots()
    artists = plot_tracking_frame(axes, frame_rows(), {}, ball=(None, None), numbers=False)
    assert len(artists.ball.get_offsets()) == 0
    assert artists.numbers == []
    unstyled_fill = artists.players.get_facecolors()[0][:3]
    assert np.allclose(unstyled_fill, matplotlib.colors.to_rgb(DEFAULT_SHIRT))


def test_events_draw_an_arrow_per_event_and_a_marker_without_an_end():
    figure, axes = plt.subplots()
    events = pl.DataFrame({
        "x_start": [0.0, 5.0, None], "y_start": [0.0, 1.0, 2.0],
        "x_end": [10.0, None, 3.0], "y_end": [2.0, None, 4.0],
    })
    artists = plot_events(axes, events)
    assert len(artists) == 2
    assert len(axes.texts) == 1  # the arrow
    assert len(axes.collections) == 1  # the start-only marker


def clip_frames():
    return pl.DataFrame({
        "frame": [3, 1, 2], "period": [1, 1, 1],
        "timestamp": [timedelta(seconds=60.3), timedelta(seconds=60.1), timedelta(seconds=60.2)],
        "ball_data_x": [1.0, None, 3.0], "ball_data_y": [1.0, None, 3.0],
    })


def test_animation_moves_players_frame_by_frame_and_shows_empty_frames():
    figure, axes = plt.subplots()
    styles = player_styles(MATCH, MATCH_PLAYERS)
    players = pl.concat([frame_rows(1), frame_rows(3).with_columns(pl.col("x") + 1.0)])
    animation = animate_tracking(axes, clip_frames(), players, styles)
    update = animation._func
    update(1)  # frame 2 lists no players
    assert len(axes.collections[0].get_offsets()) == 0
    update(2)  # frame 3
    assert axes.collections[0].get_offsets()[:, 0].tolist() == [1.0, 11.0, -19.0]
    clock = [text.get_text() for text in axes.texts if text.get_text().startswith("period")]
    assert clock == ["period 1 · 1:00.3 · frame 3"]


def test_animation_saves_as_a_gif(tmp_path):
    figure, axes = plt.subplots()
    axes.set(xlim=(-30, 30), ylim=(-20, 20))
    animation = animate_tracking(axes, clip_frames(), frame_rows(1), player_styles(MATCH, MATCH_PLAYERS))
    path = tmp_path / "clip.gif"
    animation.save(path, writer="pillow", fps=10)
    assert path.stat().st_size > 0


def test_importing_the_plots_without_matplotlib_names_the_extra():
    script = "import sys; sys.modules['matplotlib'] = None; import goalside.skillcorner.plot"
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True)
    assert result.returncode != 0
    assert "goalside[plot]" in result.stderr


def test_the_rest_of_the_package_imports_without_matplotlib():
    modules = [
        "goalside", "goalside.schemas", "goalside.io.parquet", "goalside.io.scan",
        "goalside.skillcorner.tracking", "goalside.skillcorner.pose", "goalside.skillcorner.frames",
        "goalside.skillcorner.facing", "goalside.skillcorner.movement",
    ]
    script = (
        "import importlib, sys\n"
        f"for name in {modules!r}: importlib.import_module(name)\n"
        "print('matplotlib' in sys.modules)"
    )
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "False"

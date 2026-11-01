"""Plots of SkillCorner's body pose and tracking, drawn with matplotlib.

Needs the ``plot`` extra: ``pip install goalside[plot]``.

The pose plots draw the skeleton in ``skeleton.BONES``, with the player's left
side, right side and centre in three colours. The tracking and event plots
draw onto any matplotlib axes in SkillCorner's pitch coordinates, metres from
the centre spot, such as the axes of mplsoccer's
``Pitch(pitch_type="skillcorner", pitch_length=..., pitch_width=...)`` sized
from the match's row of ``skillcorner.matches``.
"""

import math
from typing import Any, NamedTuple

try:
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.axes import Axes
    from matplotlib.collections import PathCollection
    from matplotlib.colors import to_rgb, to_rgba
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D
    from matplotlib.text import Text
except ImportError as error:
    raise ImportError(
        "goalside.skillcorner.plot needs matplotlib; install it with goalside[plot]"
    ) from error

import numpy as np
import polars as pl

from goalside.skillcorner.facing import JOINT_INDEX
from goalside.skillcorner.skeleton import BONES, bone_side, joint_side

SIDE_COLOURS = {"left": "#2a78d6", "right": "#eb6834", "centre": "#52514e"}
BALL_COLOUR = "#0b0b0b"
EVENT_COLOUR = "#1b211d"
DEFAULT_SHIRT = "#9a9a96"
DEFAULT_NUMBER = "#ffffff"
PALE_SHIRT_NUMBER = "#1b211d"
TEXT_SECONDARY = "#52514e"
GRID_COLOUR = "#e4e3df"

# The ball is drawn in a snapshot only within this horizontal distance of the
# body, so the axes stay body-sized.
BALL_RADIUS_M = 3.0
# Half-width of a snapshot's axes around the body, before the ball is added.
BODY_HALF_WIDTH_M = 1.0
# Space between a snapshot's furthest point and the edge of its axes, so a
# point at the extreme, such as the ball, is drawn whole.
SNAPSHOT_MARGIN_M = 0.2

PLAYER_SIZE = 140
# Opacity of an estimated player's shirt colour, so detected players stand out whatever the kit.
ESTIMATED_ALPHA = 0.35
BALL_SIZE = 45


def plot_snapshot(
    joints: pl.DataFrame,
    ball: tuple[float, float, float] | None = None,
    title: str | None = None,
) -> Figure:
    """Plot one player-frame as a 3D skeleton beside its x–z and y–z projections.

    The projections look along the pitch's axes: x against height seen along
    y, and y against height seen along x. The ball is drawn when it is within
    3 m of the body horizontally; otherwise its distance is added to the title.

    Args:
        joints: One player-frame's rows of ``skillcorner.pose``, with ``joint``,
            ``x``, ``y`` and ``z``.
        ball: The ball's ``(x, y, z)`` at the same instant.
        title: The figure's title.

    Returns:
        The figure, with the 3D axes first and the two projections after it.
    """
    positions = {
        row["joint"]: (row["x"], row["y"], row["z"]) for row in joints.iter_rows(named=True)
    }
    centre_x = sum(position[0] for position in positions.values()) / len(positions)
    centre_y = sum(position[1] for position in positions.values()) / len(positions)

    ball_drawn = None
    notes = []
    if ball is not None and None not in ball:
        distance = math.hypot(ball[0] - centre_x, ball[1] - centre_y)
        if distance <= BALL_RADIUS_M:
            ball_drawn = ball
        else:
            notes.append(f"ball {distance:.1f} m away, not drawn")

    points = list(positions.values()) + ([ball_drawn] if ball_drawn else [])
    furthest = max(
        *(abs(point[0] - centre_x) for point in points),
        *(abs(point[1] - centre_y) for point in points),
    )
    half_width = max(BODY_HALF_WIDTH_M, furthest + SNAPSHOT_MARGIN_M)
    top = max(2.0, max(point[2] for point in points) + SNAPSHOT_MARGIN_M)
    bottom = min(0.0, min(point[2] for point in points) - SNAPSHOT_MARGIN_M)
    limits = {
        "x": (centre_x - half_width, centre_x + half_width),
        "y": (centre_y - half_width, centre_y + half_width),
        "z": (bottom, top),
    }

    figure = plt.figure(figsize=(12, 5), layout="constrained")
    grid = figure.add_gridspec(1, 3, width_ratios=[1.4, 1, 1])
    axes_3d = figure.add_subplot(grid[0], projection="3d")
    axes_xz = figure.add_subplot(grid[1])
    axes_yz = figure.add_subplot(grid[2])

    for start, end in BONES:
        if start not in positions or end not in positions:
            continue
        colour = SIDE_COLOURS[bone_side((start, end))]
        (x1, y1, z1), (x2, y2, z2) = positions[start], positions[end]
        axes_3d.plot([x1, x2], [y1, y2], [z1, z2], color=colour, linewidth=2)
        axes_xz.plot([x1, x2], [z1, z2], color=colour, linewidth=2)
        axes_yz.plot([y1, y2], [z1, z2], color=colour, linewidth=2)

    for joint, (x, y, z) in positions.items():
        colour = SIDE_COLOURS[joint_side(joint)]
        axes_3d.scatter([x], [y], [z], color=colour, s=10, depthshade=False)
        axes_xz.scatter([x], [z], color=colour, s=10, zorder=3)
        axes_yz.scatter([y], [z], color=colour, s=10, zorder=3)

    if ball_drawn:
        ball_x, ball_y, ball_z = ball_drawn
        style = dict(color=BALL_COLOUR, s=60, edgecolors="white", linewidths=1.5, zorder=4)
        axes_3d.scatter([ball_x], [ball_y], [ball_z], depthshade=False, **style)
        axes_xz.scatter([ball_x], [ball_z], **style)
        axes_yz.scatter([ball_y], [ball_z], **style)

    axes_3d.set(
        xlim=limits["x"], ylim=limits["y"], zlim=limits["z"],
        xlabel="x (m)", ylabel="y (m)", zlabel="z (m)",
    )
    box_aspect = tuple(high - low for low, high in (limits["x"], limits["y"], limits["z"]))
    axes_3d.set_box_aspect(box_aspect)
    projections = ((axes_xz, "x", "x (m), looking along y"), (axes_yz, "y", "y (m), looking along x"))
    for axes, horizontal, label in projections:
        axes.set(xlim=limits[horizontal], ylim=limits["z"], xlabel=label, ylabel="z (m)")
        axes.set_aspect("equal")
        axes.grid(color=GRID_COLOUR, linewidth=0.5)
        axes.tick_params(colors=TEXT_SECONDARY)

    handles = [
        Line2D([], [], color=colour, linewidth=2, label=side)
        for side, colour in SIDE_COLOURS.items()
    ]
    if ball_drawn:
        ball_handle = Line2D(
            [], [], marker="o", linestyle="", color=BALL_COLOUR,
            markeredgecolor="white", markersize=8, label="ball",
        )
        handles.append(ball_handle)
    figure.legend(handles=handles, loc="outside lower center", ncols=len(handles), frameon=False)
    if title or notes:
        heading = " — ".join([text for text in [title] if text] + notes)
        figure.suptitle(heading)
    return figure


def plot_sequence(
    window: np.ndarray,
    frame_labels: list[str],
    title: str | None = None,
    ball_direction: float | None = None,
    ball_from: int | None = None,
    mirrored: bool = False,
) -> Figure:
    """Plot a window of poses as small multiples, a side view above a top view per frame.

    The poses are expected in a facing frame, from ``facing.to_facing_frame``,
    with one origin and angle for the whole window so that movement between
    frames shows. The ball is drawn only as a direction arrow.

    Args:
        window: Poses shaped ``(frames, 29, 3)``, joints in ``JOINTS`` order.
        frame_labels: One column title per frame, such as ``"−2 (−0.08 s)"``.
        title: The figure's title.
        ball_direction: The ball's heading in the facing frame, in radians
            clockwise from positive x, drawn as an arrow from between the feet
            in the top views.
        ball_from: Index of the first frame to draw the arrow in, such as the pass frame.
        mirrored: Adds a note to the title that the poses are mirrored, from ``facing.mirror``.

    Returns:
        The figure, with its axes in row order: every side view, then every top view.
    """
    frame_count = len(window)
    present = window[~np.isnan(window).any(axis=2)]
    x_low = np.nanmin(present[:, 0]) - 0.3
    x_high = np.nanmax(present[:, 0]) + 0.3
    figure, axes = plt.subplots(
        2, frame_count, figsize=(1.9 * frame_count + 1, 6.2),
        layout="constrained", sharex=True, squeeze=False,
    )
    for column, pose in enumerate(window):
        for row, (horizontal, vertical) in enumerate(((0, 2), (0, 1))):
            panel = axes[row, column]
            for start, end in BONES:
                start_point, end_point = pose[JOINT_INDEX[start]], pose[JOINT_INDEX[end]]
                bone_colour = SIDE_COLOURS[bone_side((start, end))]
                panel.plot(
                    [start_point[horizontal], end_point[horizontal]],
                    [start_point[vertical], end_point[vertical]],
                    color=bone_colour, lw=2, solid_capstyle="round",
                )
            for joint, index in JOINT_INDEX.items():
                joint_colour = SIDE_COLOURS[joint_side(joint)]
                panel.scatter(
                    pose[index, horizontal], pose[index, vertical], color=joint_colour, s=7, zorder=3
                )
            arrow_shown = ball_direction is not None and ball_from is not None and column >= ball_from
            if row == 1 and arrow_shown:
                feet = pose[[JOINT_INDEX["lAnkle"], JOINT_INDEX["rAnkle"]], :2].mean(axis=0)
                heading = np.array([np.cos(ball_direction), -np.sin(ball_direction)])
                panel.annotate(
                    "", xy=feet + 0.8 * heading, xytext=feet,
                    arrowprops=dict(arrowstyle="-|>", color=BALL_COLOUR, lw=1.5),
                )
            panel.set_xlim(x_low, x_high)
            panel.set_ylim((-0.1, 2.0) if row == 0 else (-1.1, 1.1))
            panel.set_aspect("equal")
            panel.grid(color=GRID_COLOUR, lw=0.5)
            panel.tick_params(colors=TEXT_SECONDARY, labelsize=7)
        axes[0, column].set_title(frame_labels[column], fontsize=9)
        axes[1, column].set_xlabel("forward (m)", fontsize=8, color=TEXT_SECONDARY)
    axes[0, 0].set_ylabel("side view\nheight (m)", fontsize=9)
    axes[1, 0].set_ylabel("top view\n← player's right · player's left → (m)", fontsize=9)
    handles = [Line2D([], [], color=colour, lw=2, label=side) for side, colour in SIDE_COLOURS.items()]
    if ball_direction is not None:
        handles.append(Line2D([], [], color=BALL_COLOUR, lw=1.5, marker=">", label="ball direction"))
    figure.legend(handles=handles, loc="outside lower center", ncols=len(handles), frameon=False)
    notes = [title] if title else []
    if mirrored:
        notes.append("mirrored from a left-footed action")
    if notes:
        heading = " — ".join(notes)
        figure.suptitle(heading, fontsize=10)
    return figure


class PlayerStyle(NamedTuple):
    """How a player is drawn on the pitch.

    Attributes:
        team_id: The player's team.
        shirt: The team's shirt colour, as SkillCorner publishes it, such as ``"#ff8000"``.
        number_colour: The colour of the team's shirt numbers.
        number: The player's shirt number, or ``None`` if unpublished.
    """

    team_id: int
    shirt: str
    number_colour: str
    number: int | None


class TrackingArtists(NamedTuple):
    """What ``plot_tracking_frame`` drew, for an animation to move.

    Attributes:
        players: One marker per player.
        numbers: One shirt number per player who has one, refilled in place on
            each frame of ``animate_tracking``.
        ball: The ball's marker, empty when the ball has no position.
    """

    players: PathCollection
    numbers: list[Text]
    ball: PathCollection


def player_styles(match: dict[str, Any], match_players: pl.DataFrame) -> dict[int, PlayerStyle]:
    """Get each player's drawing style from their team's kit.

    Args:
        match: The match's row of ``skillcorner.matches`` as a dict, such as
            ``scan_matches().filter(...).collect().row(0, named=True)``.
        match_players: The match's rows of ``skillcorner.match_players``.

    Returns:
        Dict of player ID to ``PlayerStyle``.
    """
    kits = {}
    for side in ("home", "away"):
        shirt = match[f"{side}_team_kit_jersey_color"] or DEFAULT_SHIRT
        default_number = PALE_SHIRT_NUMBER if _is_pale(shirt) else DEFAULT_NUMBER
        number_colour = match[f"{side}_team_kit_number_color"] or default_number
        kits[match[f"{side}_team_id"]] = (shirt, number_colour)
    styles = {}
    for player in match_players.select("id", "team_id", "number").iter_rows(named=True):
        shirt, number_colour = kits.get(player["team_id"], (DEFAULT_SHIRT, DEFAULT_NUMBER))
        styles[player["id"]] = PlayerStyle(player["team_id"], shirt, number_colour, player["number"])
    return styles


def plot_tracking_frame(
    axes: Axes,
    players: pl.DataFrame,
    styles: dict[int, PlayerStyle],
    ball: tuple[float | None, float | None] | None = None,
    numbers: bool = True,
) -> TrackingArtists:
    """Draw one tracking frame's players and ball onto axes in SkillCorner's pitch coordinates.

    Detected players are filled with their shirt colour and edged in their
    number colour. Players whose position SkillCorner estimated
    (``is_detected`` false) are drawn faded, their shirt colour at 35%
    opacity, with a dashed edge in their shirt colour, or in their number
    colour where the shirt is white or pale.

    Args:
        axes: The axes to draw on, such as an mplsoccer SkillCorner pitch.
        players: One frame's rows of ``skillcorner.tracking``, with
            ``player_id``, ``x``, ``y`` and ``is_detected``.
        styles: Each player's style, from ``player_styles``.
        ball: The ball's ``(x, y)`` from ``tracking_frames``; ``None``, or a
            null coordinate, draws no ball.
        numbers: Write each player's shirt number on their marker.

    Returns:
        The ``TrackingArtists`` drawn.
    """
    marker_layout = _player_markers(players, styles)
    player_markers = axes.scatter(
        marker_layout.x, marker_layout.y, s=PLAYER_SIZE,
        facecolors=marker_layout.faces, edgecolors=marker_layout.edges,
        linestyles=marker_layout.edge_styles or "solid", linewidths=1.6, zorder=3,
    )
    ball_offsets = _ball_offsets(ball)
    ball_marker = axes.scatter(
        ball_offsets[:, 0], ball_offsets[:, 1], s=BALL_SIZE,
        color=BALL_COLOUR, edgecolors="white", linewidths=1.2, zorder=5,
    )
    number_texts = _draw_numbers(axes, marker_layout) if numbers else []
    return TrackingArtists(players=player_markers, numbers=number_texts, ball=ball_marker)


def plot_events(
    axes: Axes,
    events: pl.DataFrame,
    start: tuple[str, str] = ("x_start", "y_start"),
    end: tuple[str, str] = ("x_end", "y_end"),
    colour: str = EVENT_COLOUR,
) -> list[Any]:
    """Draw events as arrows from start to end onto axes in SkillCorner's pitch coordinates.

    Events are expected in tracking's pitch frame, from ``frames.to_pitch_frame``,
    so that they line up with tracking drawn on the same axes. An event with no
    end position is drawn as a marker at its start.

    Args:
        axes: The axes to draw on, such as an mplsoccer SkillCorner pitch.
        events: Rows of ``skillcorner.dynamic_events`` or ``phases_of_play``.
        start: The columns of the start position.
        end: The columns of the end position.
        colour: The arrows' colour.

    Returns:
        List of the artists drawn, one per event.
    """
    artists = []
    for row in events.select(*start, *end).iter_rows():
        x_start, y_start, x_end, y_end = row
        if x_start is None or y_start is None:
            continue
        if x_end is None or y_end is None:
            marker = axes.scatter([x_start], [y_start], s=18, color=colour, zorder=4)
            artists.append(marker)
            continue
        arrow = axes.annotate(
            "", xy=(x_end, y_end), xytext=(x_start, y_start),
            arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.4, shrinkA=0, shrinkB=0),
            zorder=4,
        )
        artists.append(arrow)
    return artists


def animate_tracking(
    axes: Axes,
    frames: pl.DataFrame,
    players: pl.DataFrame,
    styles: dict[int, PlayerStyle],
    numbers: bool = True,
    interval_ms: int = 100,
) -> FuncAnimation:
    """Animate players and the ball over a run of tracking frames, onto axes in pitch coordinates.

    Each animation frame is one row of ``frames``, in frame order, labelled
    with its period and match clock. A frame that lists no players shows only
    the ball, if it has one. Save the result with ``.save("clip.gif",
    writer="pillow", fps=10)``, or as ``.mp4`` where ffmpeg is installed.

    Args:
        axes: The axes to draw on, such as an mplsoccer SkillCorner pitch.
        frames: Rows of ``skillcorner.tracking_frames`` for the frames to show,
            with ``frame``, ``period``, ``timestamp``, ``ball_data_x`` and ``ball_data_y``.
        players: The same frames' rows of ``skillcorner.tracking``.
        styles: Each player's style, from ``player_styles``.
        numbers: Write each player's shirt number on their marker.
        interval_ms: Milliseconds between frames when shown; 100 is real time at 10 fps.

    Returns:
        The animation. Keep a reference to it until it is saved or shown.
    """
    timeline = frames.sort("frame").select("frame", "period", "timestamp", "ball_data_x", "ball_data_y")
    rows = timeline.rows(named=True)
    by_frame = players.partition_by("frame", as_dict=True)
    no_players = players.clear()

    def frame_players(frame: int) -> pl.DataFrame:
        """The tracking rows of one frame, empty when it lists no players."""
        return by_frame.get((frame,), no_players)

    first = rows[0]
    first_players = frame_players(first["frame"])
    first_ball = (first["ball_data_x"], first["ball_data_y"])
    artists = plot_tracking_frame(axes, first_players, styles, first_ball, numbers)
    first_label = _clock_label(first)
    clock = axes.text(
        0.01, 0.99, first_label, transform=axes.transAxes,
        ha="left", va="top", fontsize=9, color=TEXT_SECONDARY,
    )

    def update(index: int) -> list[Any]:
        row = rows[index]
        rows_shown = frame_players(row["frame"])
        marker_layout = _player_markers(rows_shown, styles)
        offsets = np.column_stack([marker_layout.x, marker_layout.y])
        artists.players.set_offsets(offsets)
        artists.players.set_facecolors(marker_layout.faces)
        artists.players.set_edgecolors(marker_layout.edges)
        artists.players.set_linestyles(marker_layout.edge_styles or "solid")
        ball_offsets = _ball_offsets((row["ball_data_x"], row["ball_data_y"]))
        artists.ball.set_offsets(ball_offsets)
        for text in artists.numbers:
            text.remove()
        artists.numbers.clear()
        if numbers:
            new_numbers = _draw_numbers(axes, marker_layout)
            artists.numbers.extend(new_numbers)
        label = _clock_label(row)
        clock.set_text(label)
        return [artists.players, artists.ball, clock, *artists.numbers]

    return FuncAnimation(axes.figure, update, frames=len(rows), interval=interval_ms)


class _MarkerLayout(NamedTuple):
    """The positions and colours of one frame's player markers and numbers."""

    x: np.ndarray
    y: np.ndarray
    faces: list[tuple[float, float, float, float]]
    edges: list[str]
    edge_styles: list[str]
    labels: list[tuple[float, float, str, str]]


def _player_markers(players: pl.DataFrame, styles: dict[int, PlayerStyle]) -> _MarkerLayout:
    """Work out each player's marker position, fill, edge and edge style, and their number's place and colour."""
    fallback = PlayerStyle(0, DEFAULT_SHIRT, DEFAULT_NUMBER, None)
    x_positions, y_positions, faces, edges, edge_styles, labels = [], [], [], [], [], []
    for row in players.select("player_id", "x", "y", "is_detected").iter_rows(named=True):
        style = styles.get(row["player_id"], fallback)
        detected = bool(row["is_detected"])
        # A faded marker edged in a white or pale shirt colour would vanish on a light pitch.
        ring = style.number_colour if _is_pale(style.shirt) else style.shirt
        x_positions.append(row["x"])
        y_positions.append(row["y"])
        fill = to_rgba(style.shirt, 1.0 if detected else ESTIMATED_ALPHA)
        faces.append(fill)
        edges.append(style.number_colour if detected else ring)
        edge_styles.append("solid" if detected else "dashed")
        if style.number is not None:
            text_colour = style.number_colour if detected else ring
            labels.append((row["x"], row["y"], str(style.number), text_colour))
    x = np.array(x_positions, dtype=float)
    y = np.array(y_positions, dtype=float)
    return _MarkerLayout(x, y, faces, edges, edge_styles, labels)


def _is_pale(colour: str) -> bool:
    """True for colours light enough to vanish on a white or pale background, such as white shirts."""
    red, green, blue = to_rgb(colour)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.8


def _draw_numbers(axes: Axes, marker_layout: _MarkerLayout) -> list[Text]:
    """Write each player's shirt number on their marker."""
    texts = [
        axes.text(x, y, number, ha="center", va="center", fontsize=6.5, color=colour, zorder=4)
        for x, y, number, colour in marker_layout.labels
    ]
    return texts


def _ball_offsets(ball: tuple[float | None, float | None] | None) -> np.ndarray:
    """The ball's position as a one-row array, or an empty one when it has none."""
    if ball is None or None in ball:
        return np.empty((0, 2))
    return np.array([ball], dtype=float)


def _clock_label(row: dict[str, Any]) -> str:
    """A frame's period and match clock, such as ``"period 1 · 23:45.6 · frame 14236"``."""
    timestamp = row["timestamp"]
    if timestamp is None:
        return f"period {row['period']} · frame {row['frame']}"
    seconds = timestamp.total_seconds()
    minutes = int(seconds // 60)
    return f"period {row['period']} · {minutes}:{seconds - 60 * minutes:04.1f} · frame {row['frame']}"

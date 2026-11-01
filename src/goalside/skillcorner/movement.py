"""Speed, direction of movement, acceleration and turn rate from SkillCorner's tracking.

Each measure comes from one player's positions ``p(f)`` (``x``, ``y`` in pitch
metres) at nearby tracking frames, as published, with Δt = 1 / ``TRACKING_FPS``
= 0.1 s:

- **Velocity** ``v = (p(f + 1) − p(f − 1)) / (2Δt)``, in m/s.
- **Acceleration vector** ``a = (p(f + 2) − 2p(f) + p(f − 2)) / (2Δt)²``, in
  m/s². Tracking positions are published to the nearest centimetre, and over
  two frames either side that rounding alone gives ``|a|`` a median of
  0.22 m/s², against 0.89 m/s² over one frame either side.
- ``speed = |v|``, in m/s; × 3.6 gives km/h, the unit of the Dynamic Events
  data's ``speed_avg``, which is this speed averaged over the player's detected frames.
- ``direction = atan2(−v_y, v_x)``, in radians clockwise from the positive x
  direction, seen from above with positive y drawn upwards, in (−π, π]: the
  convention of ``facing.facing_angle``.
- ``acceleration = v · a / |v|``, in m/s²: the rate of change of speed,
  negative when the player slows down, and 0 on a circle run at constant speed.
- ``turn_rate = (v_y a_x − v_x a_y) / |v|²``, in rad/s: the rate of change of
  ``direction``, positive when turning clockwise, which is towards the
  player's own right. On a circle of radius ``r`` run at speed ``s`` its
  size is ``s / r``.

Extrapolated positions (``is_detected`` false) are used like detected ones.
"""

import polars as pl

from goalside.skillcorner.constants import TRACKING_FPS
from goalside.skillcorner.frames import Frame

FRAME_TIME = 1 / TRACKING_FPS
DEFAULT_MIN_SPEED = 1.0
GROUP_COLUMNS = ("match_id", "period")
MOVEMENT_COLUMNS = ("speed", "direction", "acceleration", "turn_rate")


def with_movement(
    tracking: Frame,
    *,
    min_speed: float = DEFAULT_MIN_SPEED,
    x: str = "x",
    y: str = "y",
) -> Frame:
    """Add each player's ``speed``, ``direction``, ``acceleration`` and ``turn_rate`` to tracking rows.

    Rows are grouped by ``player_id``, and by ``match_id`` and ``period`` where
    the table has them, and ordered by ``frame`` within each group, so the
    input can be in any order. ``speed`` and ``direction`` are null unless the
    player has rows at frames ``f − 1`` and ``f + 1``, and ``acceleration`` and
    ``turn_rate`` unless they have rows at ``f − 2`` and ``f + 2``, so all four
    are null near the frames that list no players, a substitution and the
    ends of each period. ``direction`` and ``turn_rate`` are also null where
    ``speed`` is below ``min_speed``, and ``acceleration`` where it is 0.

    Args:
        tracking: Rows of ``skillcorner.tracking`` (or a scan of it), with
            ``frame``, ``player_id`` and the position columns, at most one row
            per player per frame.
        min_speed: The speed in m/s below which ``direction`` and ``turn_rate``
            are null, because a near-stationary player's heading is mostly
            tracking noise: in match 1925299 the median |turn rate| is 57°/s at
            0.5–1 m/s and 12°/s above 4 m/s.
        x: The column of x positions, in metres.
        y: The column of y positions, in metres.

    Returns:
        ``tracking`` with the four columns added as ``Float32`` and its rows in
        their input order, as a ``DataFrame`` or ``LazyFrame`` like ``tracking``.
    """
    present = tracking.collect_schema().names()
    group = [name for name in GROUP_COLUMNS if name in present] + ["player_id"]

    def at(column: str, offset: int) -> pl.Expr:
        """The player's value of ``column`` in the row ``offset`` rows along, by frame, as Float64."""
        value = pl.col(column).cast(pl.Float64)
        return value.shift(-offset).over(group, order_by="frame")

    def window_complete(step: int) -> pl.Expr:
        """Whether the player has rows at ``step`` frames before and after."""
        return at("frame", step) - at("frame", -step) == 2 * step

    one_frame_window = window_complete(1)
    two_frame_window = window_complete(2)
    velocity_x = pl.when(one_frame_window).then((at(x, 1) - at(x, -1)) / (2 * FRAME_TIME))
    velocity_y = pl.when(one_frame_window).then((at(y, 1) - at(y, -1)) / (2 * FRAME_TIME))
    second_difference_x = (at(x, 2) - 2 * at(x, 0) + at(x, -2)) / (2 * FRAME_TIME) ** 2
    second_difference_y = (at(y, 2) - 2 * at(y, 0) + at(y, -2)) / (2 * FRAME_TIME) ** 2
    acceleration_x = pl.when(two_frame_window).then(second_difference_x)
    acceleration_y = pl.when(two_frame_window).then(second_difference_y)

    speed = (velocity_x**2 + velocity_y**2).sqrt()
    moving = speed >= min_speed
    # y is negated so that headings and turns are positive clockwise
    heading = pl.arctan2(-velocity_y, velocity_x)
    along = (velocity_x * acceleration_x + velocity_y * acceleration_y) / speed
    across = (velocity_y * acceleration_x - velocity_x * acceleration_y) / speed**2
    measures = {
        "speed": speed,
        "direction": pl.when(moving).then(heading),
        "acceleration": pl.when(speed > 0).then(along),
        "turn_rate": pl.when(moving).then(across),
    }
    columns = [measure.cast(pl.Float32).alias(name) for name, measure in measures.items()]
    return tracking.with_columns(columns)

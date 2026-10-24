"""The frame-level fields of SkillCorner's tracking records, as ``tracking_frames`` columns.

Every tracking record carries a match clock, the ball, possession and the
camera's view projected onto the pitch, beside its per-player data. These are
appended to column lists keyed by ``TRACKING_FRAMES``' column names.
"""

from typing import Any

from goalside.skillcorner._csv import clock_to_ms
from goalside.skillcorner.schemas import IMAGE_CORNERS, TRACKING_FRAMES

FRAME_COLUMNS = TRACKING_FRAMES.columns.names


def empty_frame_columns() -> dict[str, list]:
    """Get one empty list per ``TRACKING_FRAMES`` column.

    Returns:
        Dict of column name to empty list, in the schema's order.
    """
    return {name: [] for name in FRAME_COLUMNS}


def append_frame_fields(columns: dict[str, list], record: dict[str, Any]) -> None:
    """Append one record's frame-level fields to the ``TRACKING_FRAMES`` column lists.

    Args:
        columns: One list per ``TRACKING_FRAMES`` column, from ``empty_frame_columns``.
        record: One parsed tracking record.
    """
    ball = record.get("ball_data") or {}
    possession = record.get("possession") or {}
    corners = record.get("image_corners_projection") or {}
    columns["frame"].append(record["frame"])
    columns["timestamp"].append(clock_to_ms(record.get("timestamp")))
    for key in ("x", "y", "z", "is_detected"):
        columns[f"ball_data_{key}"].append(ball.get(key))
    columns["possession_player_id"].append(possession.get("player_id"))
    columns["possession_group"].append(possession.get("group"))
    for corner, _ in IMAGE_CORNERS:
        columns[f"image_corners_projection_{corner}"].append(corners.get(corner))

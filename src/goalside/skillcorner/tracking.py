"""Downloading, converting and scanning SkillCorner's tracking.

A match's ``<id>_tracking_extrapolated.jsonl`` (about 90–100 MB, stored in Git
LFS) holds one record per tracking frame at 10 fps. It is converted in one
streaming pass into two tables, each at
``<data_dir>/skillcorner/tables/<table>/match_id=<id>/period=<n>/part-0.parquet``:
``skillcorner.tracking`` (one row per player per frame) and
``skillcorner.tracking_frames`` (one row per frame in a period). Frames are
numbered from 0, and the records of frames outside ``match.json``'s periods
(before kick-off, between the periods, and after the end in some files) have a
null ``period`` and no players. They are skipped and counted: 19 in match
1925299, and between 9 and 13,459 across the 20 published matches.
"""

import shutil
from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow as pa

from goalside.io.parquet import ParquetTableWriter, partition_path
from goalside.io.scan import scan_table
from goalside.skillcorner._frame_fields import append_frame_fields, empty_frame_columns
from goalside.skillcorner._opendata import download_match_file, match_file_path, tables_dir
from goalside.skillcorner.constants import CREDIT, OPENDATA_MEDIA_URL
from goalside.skillcorner.jsonl import iter_records
from goalside.skillcorner.schemas import TRACKING, TRACKING_FRAMES

FILE_NAME = "tracking_extrapolated.jsonl"
FRAMES_PER_MINUTE = 600


@dataclass
class TrackingSummary:
    """Counts from converting one match's tracking, for checking against an independent count.

    Attributes:
        frames: Records with a period, each one row of ``tracking_frames``.
        frames_without_period: Records with a null period, skipped.
        frames_without_players: Records with a period and no players.
        player_frames: Rows written to ``tracking``.
        detected_player_frames: Rows of ``tracking`` with ``is_detected`` true.
        files: Every Parquet file written.
    """

    frames: int = 0
    frames_without_period: int = 0
    frames_without_players: int = 0
    player_frames: int = 0
    detected_player_frames: int = 0
    files: list[Path] = field(default_factory=list)


def download_tracking(match_id: int, data_dir: str | PathLike[str] | None = None) -> Path:
    """Download a match's tracking JSONL from GitHub's LFS host, unless it is already there.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/matches/<id>/<id>_tracking_extrapolated.jsonl``.
    """
    return download_match_file(match_id, FILE_NAME, data_dir, base_url=OPENDATA_MEDIA_URL)


def convert_tracking(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    frames_per_batch: int = FRAMES_PER_MINUTE,
    compression: str = "zstd",
) -> TrackingSummary:
    """Convert a match's tracking JSONL into ``skillcorner.tracking`` and ``tracking_frames``.

    Records are read one at a time and collected for ``frames_per_batch``
    frames, then sorted by ``frame`` (and ``player_id`` in ``tracking``) and
    written as one row group, so memory is bounded by the batch. The match's
    existing partitions of both tables are replaced.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The JSONL to convert, plain, gzipped or zipped; ``None`` uses
            the file ``download_tracking`` writes.
        frames_per_batch: Frames per row group; 600 is one minute of play.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The ``TrackingSummary`` of what was read and written.

    Raises:
        ValueError: If a record with a null period lists players, or a frame
            does not increase within its period.
    """
    source = Path(source) if source is not None else match_file_path(match_id, FILE_NAME, data_dir)
    tables_root = tables_dir(data_dir)
    for schema in (TRACKING, TRACKING_FRAMES):
        shutil.rmtree(tables_root / schema.table / f"match_id={match_id}", ignore_errors=True)

    summary = TrackingSummary()
    batch = _Batch()
    writers: dict[tuple[str, int], ParquetTableWriter] = {}
    last_frame: dict[int, int] = {}

    def flush() -> None:
        for schema, columns in ((TRACKING, batch.tracking), (TRACKING_FRAMES, batch.frames)):
            if not columns["frame"]:
                continue
            sort_keys = [("frame", "ascending")]
            if schema is TRACKING:
                sort_keys.append(("player_id", "ascending"))
            table = pa.table(columns, schema=schema.columns).sort_by(sort_keys)
            key = (schema.name, batch.period)
            if key not in writers:
                path = partition_path(tables_root, schema, match_id=match_id, period=batch.period)
                writers[key] = ParquetTableWriter(
                    path,
                    schema,
                    source=source.name,
                    match_id=match_id,
                    credit=CREDIT,
                    compression=compression,
                )
                summary.files.append(path)
            writers[key].write(table)
        batch.clear()

    try:
        for record in iter_records(source):
            frame, period = record["frame"], record["period"]
            if period is None:
                if record.get("player_data"):
                    raise ValueError(f"{source.name}: frame {frame} has players but no period")
                summary.frames_without_period += 1
                continue
            if frame <= last_frame.get(period, -1):
                raise ValueError(
                    f"{source.name}: frame {frame} in period {period} follows frame "
                    f"{last_frame[period]}; frames must increase within a period"
                )
            last_frame[period] = frame

            batch_ends = period != batch.period or batch.frame_count >= frames_per_batch
            if batch.frame_count and batch_ends:
                flush()
            batch.period = period
            batch.add(record, summary)
        if batch.frame_count:
            flush()
    finally:
        for writer in writers.values():
            writer.close()
    return summary


def scan_tracking(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.tracking`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` and ``period`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, TRACKING)


def scan_tracking_frames(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.tracking_frames`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` and ``period`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, TRACKING_FRAMES)


class _Batch:
    """Column lists for both tables' rows, collected until the next row group is written."""

    def __init__(self) -> None:
        self.period: int | None = None
        self.clear()

    def clear(self) -> None:
        """Empty the column lists, after a row group is written."""
        self.frame_count = 0
        self.tracking: dict[str, list] = {name: [] for name in TRACKING.columns.names}
        self.frames = empty_frame_columns()

    def add(self, record: dict[str, Any], summary: TrackingSummary) -> None:
        """Append one record's frame and player rows, and count them in ``summary``."""
        self.frame_count += 1
        summary.frames += 1
        append_frame_fields(self.frames, record)
        players = record.get("player_data") or []
        if not players:
            summary.frames_without_players += 1
        for player in players:
            summary.player_frames += 1
            summary.detected_player_frames += bool(player.get("is_detected"))
            self.tracking["frame"].append(record["frame"])
            self.tracking["player_id"].append(player["player_id"])
            self.tracking["x"].append(player.get("x"))
            self.tracking["y"].append(player.get("y"))
            self.tracking["is_detected"].append(player.get("is_detected"))

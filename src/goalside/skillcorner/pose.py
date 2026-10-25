"""Downloading, converting and scanning SkillCorner's body pose.

Body pose comes as a 309-frame sample in the ``opendata`` repository and as one
zipped JSONL archive per full match (about 600 MB, 3.3 GB unzipped) on the
Hugging Face dataset that ``data/bodypose/MANIFEST.json`` names, with each
archive's size and SHA256. Both download into
``<data_dir>/skillcorner/source/bodypose/``.

A pose file holds one record per pose frame at 25 fps and is converted in one
streaming pass into three tables, each at
``<data_dir>/skillcorner/tables/<table>/match_id=<id>/period=<n>/part-0.parquet``:
``skillcorner.pose`` (one row per joint per player per frame),
``skillcorner.pose_frames`` (one row per frame) and ``skillcorner.pose_players``
(one row per player on the pitch per frame), with ``pose`` and ``pose_players``
holding only players on the pitch. The players on the pitch come from
the match's ``skillcorner.match_player_periods`` table, so ``convert_match``
runs before ``convert_pose``.
"""

import json
import shutil
from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path
from typing import Any

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq

from goalside.io.fetch import fetch, sha256
from goalside.io.parquet import ParquetTableWriter, partition_path
from goalside.io.scan import scan_table
from goalside.skillcorner._frame_fields import append_frame_fields, empty_frame_columns
from goalside.skillcorner._opendata import source_dir, tables_dir
from goalside.skillcorner.constants import CREDIT, OPENDATA_RAW_URL, POSE_JOINTS
from goalside.skillcorner.jsonl import iter_records
from goalside.skillcorner.schemas import MATCH_PLAYER_PERIODS, POSE, POSE_FRAMES, POSE_PLAYERS

SAMPLE_NAME = "sample_1925299_phase406.jsonl.gz"
SAMPLE_MATCH_ID = 1925299
SAMPLE_SIZE_BYTES = 1_926_895
MANIFEST_NAME = "MANIFEST.json"
FRAMES_PER_MINUTE = 1500
POSE_FRAMES_PER_TRACKING_FRAME = 2.5
KNOWN_JOINTS = frozenset(POSE_JOINTS)


@dataclass
class PoseSummary:
    """Counts from converting one pose file, for checking against an independent count.

    Attributes:
        frames: Records with a period, each one row of ``pose_frames``.
        frames_without_period: Records with a null period, skipped.
        player_frames: Players listed in records with a period.
        off_pitch_player_frames: Listed players off the pitch at their frame, skipped.
        off_pitch_pose_rows: Joints of off-pitch players, skipped, such as a
            substitute's before they come on.
        player_frames_without_joints: Players on the pitch whose ``joints`` are null.
        pose_rows: Rows written to ``pose``.
        files: Every Parquet file written.
    """

    frames: int = 0
    frames_without_period: int = 0
    player_frames: int = 0
    off_pitch_player_frames: int = 0
    off_pitch_pose_rows: int = 0
    player_frames_without_joints: int = 0
    pose_rows: int = 0
    files: list[Path] = field(default_factory=list)


def pose_source_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder body pose files download into.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/bodypose``, mirroring ``opendata``'s ``data/bodypose/``.
    """
    return source_dir(data_dir) / "bodypose"


def download_pose_sample(data_dir: str | PathLike[str] | None = None) -> Path:
    """Download the 309-frame body pose sample from the ``opendata`` repository.

    The download is skipped when a file of the published size is already there.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/bodypose/sample_1925299_phase406.jsonl.gz``.
    """
    path = pose_source_dir(data_dir) / SAMPLE_NAME
    if path.exists() and path.stat().st_size == SAMPLE_SIZE_BYTES:
        return path
    return fetch(f"{OPENDATA_RAW_URL}/data/bodypose/{SAMPLE_NAME}", path)


def load_pose_manifest(data_dir: str | PathLike[str] | None = None) -> dict[str, Any]:
    """Load SkillCorner's body pose manifest, downloading it once.

    The downloaded copy is used from then on; deleting it fetches the current one.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        The parsed ``MANIFEST.json``, with ``base_url``, ``matches`` and ``files``.
    """
    path = pose_source_dir(data_dir) / MANIFEST_NAME
    if not path.exists():
        fetch(f"{OPENDATA_RAW_URL}/data/bodypose/{MANIFEST_NAME}", path)
    return json.loads(path.read_bytes())


def download_pose_match(match_id: int, data_dir: str | PathLike[str] | None = None) -> Path:
    """Download one match's body pose archive from Hugging Face and verify its SHA256.

    The download is skipped when a file of the manifest's size is already there,
    and an interrupted download resumes from its ``.part`` file.

    Args:
        match_id: SkillCorner match ID, one of the manifest's ``matches``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/bodypose/<id>.jsonl.zip``.

    Raises:
        KeyError: If the manifest has no body pose for ``match_id``.
        ValueError: If the downloaded file's SHA256 differs from the manifest's.
            The file is removed.
    """
    manifest = load_pose_manifest(data_dir)
    if str(match_id) not in manifest["matches"]:
        available = list(manifest["matches"])
        raise KeyError(f"Match {match_id} has no body pose; available: {available}")
    repository_path = manifest["matches"][str(match_id)]["file"]
    expected = manifest["files"][repository_path]
    path = pose_source_dir(data_dir) / Path(repository_path).name
    if path.exists() and path.stat().st_size == expected["size_bytes"]:
        return path
    fetch(f"{manifest['base_url']}/{repository_path}", path)
    digest = sha256(path)
    if digest != expected["sha256"]:
        path.unlink()
        raise ValueError(
            f"{path.name} has SHA256 {digest}, and the manifest records {expected['sha256']}; "
            "the file has been removed"
        )
    return path


def convert_pose(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    frames_per_batch: int = FRAMES_PER_MINUTE,
    compression: str = "zstd",
) -> PoseSummary:
    """Convert a body pose file into ``skillcorner.pose``, ``pose_frames`` and ``pose_players``.

    Records are read one at a time and collected for ``frames_per_batch``
    frames, then sorted and written as one row group. A listed player is on
    the pitch at pose frame ``f`` when ``2.5 × start_frame ≤ f < 2.5 ×
    (end_frame + 1)`` for one of their ``match_player_periods`` rows in that
    period. Other listed players, and their joints, are skipped and counted.
    The match's existing partitions of the three tables are replaced.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``, which
            holds the match's converted ``match_player_periods``.
        source: The pose file, such as the sample from ``download_pose_sample``;
            ``None`` uses the archive ``download_pose_match`` writes.
        frames_per_batch: Frames per row group; 1,500 is one minute of play.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The ``PoseSummary`` of what was read and written.

    Raises:
        FileNotFoundError: If the match's ``match_player_periods`` partition is
            missing, which ``convert_match`` writes.
        ValueError: If a record with a null period lists players, a frame does
            not increase within its period, or a joint is outside ``POSE_JOINTS``
            or lacks three ``xyz`` values.
    """
    if source is None:
        source = pose_source_dir(data_dir) / f"{match_id}.jsonl.zip"
    source = Path(source)
    tables_root = tables_dir(data_dir)
    spans = _on_pitch_spans(tables_root, match_id)
    for schema in (POSE, POSE_FRAMES, POSE_PLAYERS):
        shutil.rmtree(tables_root / schema.table / f"match_id={match_id}", ignore_errors=True)

    summary = PoseSummary()
    batch = _Batch()
    writers: dict[tuple[str, int], ParquetTableWriter] = {}
    last_frame: dict[int, int] = {}

    def flush() -> None:
        tables = ((POSE, batch.pose), (POSE_FRAMES, batch.frames), (POSE_PLAYERS, batch.players))
        for schema, columns in tables:
            if not columns["frame"]:
                continue
            sort_keys = [("frame", "ascending")]
            if schema is not POSE_FRAMES:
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
            batch.add(record, spans, summary, source.name)
        if batch.frame_count:
            flush()
    finally:
        for writer in writers.values():
            writer.close()
    return summary


def scan_pose(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.pose`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` and ``period`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, POSE)


def scan_pose_frames(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.pose_frames`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` and ``period`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, POSE_FRAMES)


def scan_pose_players(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.pose_players`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` and ``period`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, POSE_PLAYERS)


def pose_window(
    match_id: int,
    player_id: int,
    frame_start: int,
    frame_end: int,
    data_dir: str | PathLike[str] | None = None,
) -> pl.DataFrame:
    """Get one player's joints for an inclusive range of pose frames.

    The filters on ``match_id`` and ``frame`` are applied to partition names and
    row group statistics, so a window of a few frames reads one row group.

    Args:
        match_id: SkillCorner match ID.
        player_id: The player's ID.
        frame_start: The first pose frame.
        frame_end: The last pose frame.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``pose`` rows of the player within the frames, in the table's columns.
    """
    in_window = (
        (pl.col("match_id") == match_id)
        & (pl.col("player_id") == player_id)
        & pl.col("frame").is_between(frame_start, frame_end)
    )
    pose = scan_pose(data_dir)
    return pose.filter(in_window).collect()


Spans = dict[tuple[int, int], list[tuple[float, float]]]


def _on_pitch_spans(tables_root: Path, match_id: int) -> Spans:
    """Read each player's pose-frame spans on the pitch, keyed by (player_id, period).

    Each span is ``(2.5 × start_frame, 2.5 × (end_frame + 1))``, half-open, from
    the match's ``match_player_periods`` rows.
    """
    path = partition_path(tables_root, MATCH_PLAYER_PERIODS, match_id=match_id)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing; run convert_match({match_id}) before convert_pose"
        )
    periods = pq.read_table(path, columns=["player_id", "period", "start_frame", "end_frame"])
    spans: Spans = {}
    for row in periods.to_pylist():
        start = row["start_frame"] * POSE_FRAMES_PER_TRACKING_FRAME
        end = (row["end_frame"] + 1) * POSE_FRAMES_PER_TRACKING_FRAME
        spans.setdefault((row["player_id"], row["period"]), []).append((start, end))
    return spans


def _is_on_pitch(spans: list[tuple[float, float]], frame: int) -> bool:
    """True when ``frame`` lies within one of the half-open ``spans``."""
    return any(start <= frame < end for start, end in spans)


class _Batch:
    """Column lists for the three tables' rows, collected until the next row group is written."""

    def __init__(self) -> None:
        self.period: int | None = None
        self.clear()

    def clear(self) -> None:
        """Empty the column lists, after a row group is written."""
        self.frame_count = 0
        self.pose: dict[str, list] = {name: [] for name in POSE.columns.names}
        self.players: dict[str, list] = {name: [] for name in POSE_PLAYERS.columns.names}
        self.frames = empty_frame_columns()

    def add(
        self,
        record: dict[str, Any],
        spans: Spans,
        summary: PoseSummary,
        source_name: str,
    ) -> None:
        """Append one record's frame, on-pitch player and joint rows, counted in ``summary``."""
        frame, period = record["frame"], record["period"]
        self.frame_count += 1
        summary.frames += 1
        append_frame_fields(self.frames, record)
        for player in record.get("player_data") or []:
            summary.player_frames += 1
            player_id = player["player_id"]
            joints = player.get("joints")
            if not _is_on_pitch(spans.get((player_id, period), []), frame):
                summary.off_pitch_player_frames += 1
                summary.off_pitch_pose_rows += len(joints or {})
                continue
            self.players["frame"].append(frame)
            self.players["player_id"].append(player_id)
            self.players["x"].append(player.get("x"))
            self.players["y"].append(player.get("y"))
            self.players["is_detected"].append(player.get("is_detected"))
            if not joints:
                summary.player_frames_without_joints += 1
                continue
            self._add_joints(frame, player_id, joints, summary, source_name)

    def _add_joints(
        self,
        frame: int,
        player_id: int,
        joints: dict[str, Any],
        summary: PoseSummary,
        source_name: str,
    ) -> None:
        """Append one player's joint rows, checking each joint's name and ``xyz``."""
        for name, joint in joints.items():
            xyz = joint.get("xyz")
            if name not in KNOWN_JOINTS or xyz is None or len(xyz) != 3:
                raise ValueError(
                    f"{source_name}: player {player_id} at frame {frame} has joint {name!r} "
                    f"with xyz {xyz}; joints are {', '.join(POSE_JOINTS)} with three values"
                )
            x, y, z = xyz
            self.pose["frame"].append(frame)
            self.pose["player_id"].append(player_id)
            self.pose["joint"].append(name)
            self.pose["x"].append(x)
            self.pose["y"].append(y)
            self.pose["z"].append(z)
            self.pose["p90_mae_cm"].append(joint.get("p90_mae_cm"))
            summary.pose_rows += 1

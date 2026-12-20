"""Downloading, converting and scanning StatsBomb's events.

A match's events are one JSON file of about 3 MB, stored compressed at about
0.3 MB and converted into three tables, each at
``<data_dir>/statsbomb/tables/<table>/match_id=<id>/part-0.parquet``:
``statsbomb.events`` (one row per event), ``statsbomb.related_events`` (one row
per link from one event to another) and ``statsbomb.shot_freeze_frames`` (one
row per player in a shot's freeze frame).

The line-ups inside Starting XI and Tactical Shift events are left out.
"""

import shutil
from os import PathLike
from pathlib import Path
from typing import Any

import polars as pl

from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table
from goalside.statsbomb._open_data import (
    download_source_file,
    locate_source,
    read_records,
    tables_dir,
)
from goalside.statsbomb._rows import check_keys, check_labels, flatten, to_table
from goalside.statsbomb.constants import CREDIT, OPEN_DATA_COMMIT
from goalside.statsbomb.event_types import EVENTS_CODED_COLUMNS, SHOT_FREEZE_FRAMES_CODED_COLUMNS
from goalside.statsbomb.schemas import EVENTS, RELATED_EVENTS, SHOT_FREEZE_FRAMES

REQUIRED_EVENT_KEYS = frozenset({
    "id", "index", "period", "timestamp", "minute", "second", "type_id", "type_name",
    "possession", "possession_team_id", "possession_team_name",
    "play_pattern_id", "play_pattern_name", "team_id", "team_name",
})
REQUIRED_FREEZE_FRAME_KEYS = frozenset(SHOT_FREEZE_FRAMES.columns.names)

RELATED_EVENTS_KEY = "related_events"
FREEZE_FRAME_KEY = "shot_freeze_frame"

# The first two lists have tables of their own, and the third is left out.
LIST_KEYS = frozenset({RELATED_EVENTS_KEY, FREEZE_FRAME_KEY, "tactics_lineup"})


def download_events(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    commit: str = OPEN_DATA_COMMIT,
) -> Path:
    """Download a match's events file, unless it is already there.

    Args:
        match_id: StatsBomb match ID, from the ``statsbomb.matches`` table.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full SHA of the ``open-data`` commit to download from.

    Returns:
        ``<data_dir>/statsbomb/source/<commit>/events/<match_id>.json.gz``.
    """
    name = _file_name(match_id)
    return download_source_file(name, data_dir, commit)


def convert_events(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    commit: str = OPEN_DATA_COMMIT,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> dict[str, Path]:
    """Convert a match's events file into the three event tables.

    Rows are in published order, and each table's existing partition for the
    match is replaced. An events file holds no match ID, so a file passed as
    ``source`` is taken to be ``match_id``'s.

    Args:
        match_id: StatsBomb match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The commit whose downloaded file is converted.
        source: The JSON file to convert, such as one in a local clone of
            ``open-data``; ``None`` uses the file ``download_events`` writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        Dict of each table's schema name and its written Parquet file.

    Raises:
        ValueError: If an event has a key outside the schemas, lacks a required
            key, or holds an ID and label pair outside its enum.
    """
    name = _file_name(match_id)
    path, footer_name = locate_source(name, data_dir, commit, source)
    events = [flatten(record) for record in read_records(path)]
    check_keys(events, EVENTS, path.name, required=REQUIRED_EVENT_KEYS, left_out=LIST_KEYS)
    check_labels(events, EVENTS_CODED_COLUMNS, path.name)

    freeze_frames = _freeze_frame_rows(events)
    check_keys(freeze_frames, SHOT_FREEZE_FRAMES, path.name, required=REQUIRED_FREEZE_FRAME_KEYS)
    check_labels(freeze_frames, SHOT_FREEZE_FRAMES_CODED_COLUMNS, path.name)
    related_events = _related_event_rows(events)

    rows_by_schema = [
        (EVENTS, events),
        (RELATED_EVENTS, related_events),
        (SHOT_FREEZE_FRAMES, freeze_frames),
    ]
    tables = [(schema, to_table(rows, schema)) for schema, rows in rows_by_schema]
    tables_root = tables_dir(data_dir)
    written = {}
    for schema, table in tables:
        table_path = partition_path(tables_root, schema, match_id=match_id)
        shutil.rmtree(table_path.parent, ignore_errors=True)
        written[schema.name] = write_parquet(
            table,
            table_path,
            schema,
            source=footer_name,
            match_id=match_id,
            credit=CREDIT,
            compression=compression,
        )
    return written


def scan_events(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``statsbomb.events`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, EVENTS)


def scan_related_events(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``statsbomb.related_events`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, RELATED_EVENTS)


def scan_shot_freeze_frames(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``statsbomb.shot_freeze_frames`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, SHOT_FREEZE_FRAMES)


def _file_name(match_id: int) -> str:
    """The path of a match's events file in the repository's ``data/`` folder."""
    return f"events/{match_id}.json"


def _related_event_rows(events: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Build ``statsbomb.related_events`` rows, in the order the events list them."""
    return [
        {"event_id": event["id"], "related_event_id": related_id}
        for event in events
        for related_id in event.get(RELATED_EVENTS_KEY, [])
    ]


def _freeze_frame_rows(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build ``statsbomb.shot_freeze_frames`` rows, in published order."""
    rows = []
    for event in events:
        for i, player in enumerate(event.get(FREEZE_FRAME_KEY, [])):
            player_columns = flatten(player)
            row = {"event_id": event["id"], "freeze_frame_index": i, **player_columns}
            rows.append(row)
    return rows

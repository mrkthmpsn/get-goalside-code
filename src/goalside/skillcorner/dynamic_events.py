"""Downloading, converting and scanning SkillCorner's dynamic events.

A match's dynamic events are one CSV of about 5 MB, with one row per event,
converted into the ``skillcorner.dynamic_events`` table at
``<data_dir>/skillcorner/tables/dynamic_events/match_id=<id>/part-0.parquet``.
"""

import shutil
from os import PathLike
from pathlib import Path

import polars as pl

from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table
from goalside.skillcorner._csv import check_event_types, read_typed_csv
from goalside.skillcorner._opendata import download_match_file, match_file_path, tables_dir
from goalside.skillcorner.constants import CREDIT
from goalside.skillcorner.schemas import DYNAMIC_EVENTS
from goalside.skillcorner.event_types import DYNAMIC_EVENTS_TYPE_COLUMNS

FILE_NAME = "dynamic_events.csv"


def download_dynamic_events(match_id: int, data_dir: str | PathLike[str] | None = None) -> Path:
    """Download a match's dynamic events CSV, unless it is already there.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/matches/<id>/<id>_dynamic_events.csv``.
    """
    return download_match_file(match_id, FILE_NAME, data_dir)


def convert_dynamic_events(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> Path:
    """Convert a match's dynamic events CSV into the ``skillcorner.dynamic_events`` table.

    Every column is parsed to its type in ``DYNAMIC_EVENTS``, and a value that
    does not parse raises an error. Each column in ``DYNAMIC_EVENTS_TYPE_COLUMNS``
    is checked against its enum. Rows are sorted by ``frame_start``, then
    ``index``, and the match's existing partition is replaced.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The CSV to convert, such as a file in a local clone of
            ``opendata``; ``None`` uses the file ``download_dynamic_events``
            writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The written Parquet file.

    Raises:
        ValueError: If the CSV's columns differ from the schema's, its
            ``match_id`` column holds another match, or a label column holds a
            value outside its enum.
    """
    source = Path(source) if source is not None else match_file_path(match_id, FILE_NAME, data_dir)
    table = read_typed_csv(source, DYNAMIC_EVENTS.columns, match_id)
    check_event_types(table, DYNAMIC_EVENTS_TYPE_COLUMNS, source.name)
    typed = table.cast(DYNAMIC_EVENTS.columns)
    sorted_events = typed.sort_by([("frame_start", "ascending"), ("index", "ascending")])

    path = partition_path(tables_dir(data_dir), DYNAMIC_EVENTS, match_id=match_id)
    shutil.rmtree(path.parent, ignore_errors=True)
    return write_parquet(
        sorted_events,
        path,
        DYNAMIC_EVENTS,
        source=source.name,
        match_id=match_id,
        credit=CREDIT,
        compression=compression,
    )


def scan_dynamic_events(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.dynamic_events`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, DYNAMIC_EVENTS)

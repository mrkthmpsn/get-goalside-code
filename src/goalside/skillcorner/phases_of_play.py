"""Downloading, converting and scanning SkillCorner's phases of play.

A match's phases of play are one CSV of about 130 KB, with one row per phase,
converted into the ``skillcorner.phases_of_play`` table at
``<data_dir>/skillcorner/tables/phases_of_play/match_id=<id>/part-0.parquet``.
The last phase of a period can end in frame numbers that belong to the next
period, so a join on a frame range also matches on ``period``.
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
from goalside.skillcorner.schemas import PHASES_OF_PLAY
from goalside.skillcorner.event_types import PHASES_OF_PLAY_TYPE_COLUMNS

FILE_NAME = "phases_of_play.csv"


def download_phases_of_play(match_id: int, data_dir: str | PathLike[str] | None = None) -> Path:
    """Download a match's phases of play CSV, unless it is already there.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/matches/<id>/<id>_phases_of_play.csv``.
    """
    return download_match_file(match_id, FILE_NAME, data_dir)


def convert_phases_of_play(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> Path:
    """Convert a match's phases of play CSV into the ``skillcorner.phases_of_play`` table.

    Every column is parsed to its type in ``PHASES_OF_PLAY``, and a value that
    does not parse raises an error. The phase type columns are checked against
    ``PhaseType``. Rows are sorted by ``period``, then ``frame_start``, and the
    match's existing partition is replaced.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The CSV to convert, such as a file in a local clone of
            ``opendata``; ``None`` uses the file ``download_phases_of_play``
            writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The written Parquet file.

    Raises:
        ValueError: If the CSV's columns differ from the schema's, its
            ``match_id`` column holds another match, or a phase type is outside
            ``PhaseType``.
    """
    source = Path(source) if source is not None else match_file_path(match_id, FILE_NAME, data_dir)
    table = read_typed_csv(source, PHASES_OF_PLAY.columns, match_id)
    check_event_types(table, PHASES_OF_PLAY_TYPE_COLUMNS, source.name)
    typed = table.cast(PHASES_OF_PLAY.columns)
    sorted_phases = typed.sort_by([("period", "ascending"), ("frame_start", "ascending")])

    path = partition_path(tables_dir(data_dir), PHASES_OF_PLAY, match_id=match_id)
    shutil.rmtree(path.parent, ignore_errors=True)
    return write_parquet(
        sorted_phases,
        path,
        PHASES_OF_PLAY,
        source=source.name,
        match_id=match_id,
        credit=CREDIT,
        compression=compression,
    )


def scan_phases_of_play(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.phases_of_play`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, PHASES_OF_PLAY)

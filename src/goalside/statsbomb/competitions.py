"""Downloading, converting and scanning the list of StatsBomb's open-data competitions.

``competitions.json`` (about 35 KB) has one entry per competition-season, and
converts into the ``statsbomb.competitions`` table at
``<data_dir>/statsbomb/tables/competitions/part-0.parquet``.
"""

import shutil
from os import PathLike
from pathlib import Path

import polars as pl

from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table
from goalside.statsbomb._open_data import (
    download_source_file,
    locate_source,
    read_records,
    tables_dir,
)
from goalside.statsbomb._rows import check_keys, flatten, to_table
from goalside.statsbomb.constants import CREDIT, OPEN_DATA_COMMIT
from goalside.statsbomb.schemas import COMPETITIONS

FILE_NAME = "competitions.json"
REQUIRED_KEYS = frozenset(COMPETITIONS.columns.names)


def download_competitions(
    data_dir: str | PathLike[str] | None = None, *, commit: str = OPEN_DATA_COMMIT
) -> Path:
    """Download ``competitions.json``, unless it is already there.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full SHA of the ``open-data`` commit to download from.

    Returns:
        ``<data_dir>/statsbomb/source/<commit>/competitions.json.gz``.
    """
    return download_source_file(FILE_NAME, data_dir, commit)


def convert_competitions(
    data_dir: str | PathLike[str] | None = None,
    *,
    commit: str = OPEN_DATA_COMMIT,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> Path:
    """Convert ``competitions.json`` into the ``statsbomb.competitions`` table.

    The existing table is replaced.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The commit whose downloaded file is converted.
        source: The JSON file to convert, such as one in a local clone of
            ``open-data``; ``None`` uses the file ``download_competitions`` writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The written Parquet file.

    Raises:
        ValueError: If an entry's keys differ from the schema's columns.
    """
    path, footer_name = locate_source(FILE_NAME, data_dir, commit, source)
    rows = [flatten(record) for record in read_records(path)]
    check_keys(rows, COMPETITIONS, path.name, required=REQUIRED_KEYS)
    table = to_table(rows, COMPETITIONS)

    tables_root = tables_dir(data_dir)
    table_path = partition_path(tables_root, COMPETITIONS)
    shutil.rmtree(table_path.parent, ignore_errors=True)
    return write_parquet(
        table, table_path, COMPETITIONS, source=footer_name, credit=CREDIT, compression=compression
    )


def scan_competitions(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``statsbomb.competitions`` table.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, COMPETITIONS)

"""Downloading, converting and scanning StatsBomb's match information.

Each competition-season has one JSON file listing its matches, up to about
700 KB, converted into the ``statsbomb.matches`` table at
``<data_dir>/statsbomb/tables/matches/competition_id=<id>/season_id=<id>/part-0.parquet``.
Each team's managers are left out.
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
from goalside.statsbomb.schemas import MATCHES

REQUIRED_KEYS = frozenset({
    "match_id", "match_date", "competition_id", "competition_name", "season_id", "season_name",
    "home_team_id", "home_team_name", "home_team_gender",
    "away_team_id", "away_team_name", "away_team_gender",
    "home_score", "away_score", "match_status",
})
LEFT_OUT_KEYS = frozenset({"home_team_managers", "away_team_managers"})


def download_matches(
    competition_id: int,
    season_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    commit: str = OPEN_DATA_COMMIT,
) -> Path:
    """Download a competition-season's matches file, unless it is already there.

    Args:
        competition_id: StatsBomb competition ID, such as 43 for the men's World Cup.
        season_id: StatsBomb season ID, such as 106 for 2022.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full SHA of the ``open-data`` commit to download from.

    Returns:
        ``<data_dir>/statsbomb/source/<commit>/matches/<competition_id>/<season_id>.json.gz``.
    """
    name = _file_name(competition_id, season_id)
    return download_source_file(name, data_dir, commit)


def convert_matches(
    competition_id: int,
    season_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    commit: str = OPEN_DATA_COMMIT,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> Path:
    """Convert a competition-season's matches file into the ``statsbomb.matches`` table.

    Rows are sorted by ``match_date``, ``kick_off`` and ``match_id``, and the
    competition-season's existing partition is replaced.

    Args:
        competition_id: StatsBomb competition ID.
        season_id: StatsBomb season ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The commit whose downloaded file is converted.
        source: The JSON file to convert, such as one in a local clone of
            ``open-data``; ``None`` uses the file ``download_matches`` writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The written Parquet file.

    Raises:
        ValueError: If the file holds a match of another competition-season, a
            match has a key outside the schema, or one lacks a required key.
    """
    name = _file_name(competition_id, season_id)
    path, footer_name = locate_source(name, data_dir, commit, source)
    rows = [flatten(record) for record in read_records(path)]
    check_keys(rows, MATCHES, path.name, required=REQUIRED_KEYS, left_out=LEFT_OUT_KEYS)
    found = {(row["competition_id"], row["season_id"]) for row in rows}
    if found != {(competition_id, season_id)}:
        raise ValueError(
            f"{path.name} holds matches of competition and season {sorted(found)}, "
            f"expected {(competition_id, season_id)}"
        )
    table = to_table(rows, MATCHES)
    sorted_matches = table.sort_by(
        [("match_date", "ascending"), ("kick_off", "ascending"), ("match_id", "ascending")]
    )

    tables_root = tables_dir(data_dir)
    table_path = partition_path(
        tables_root, MATCHES, competition_id=competition_id, season_id=season_id
    )
    shutil.rmtree(table_path.parent, ignore_errors=True)
    return write_parquet(
        sorted_matches,
        table_path,
        MATCHES,
        source=footer_name,
        credit=CREDIT,
        compression=compression,
    )


def scan_matches(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``statsbomb.matches`` table, every competition-season converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``competition_id`` and
        ``season_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, MATCHES)


def _file_name(competition_id: int, season_id: int) -> str:
    """The path of a competition-season's matches file in the repository's ``data/`` folder."""
    return f"matches/{competition_id}/{season_id}.json"

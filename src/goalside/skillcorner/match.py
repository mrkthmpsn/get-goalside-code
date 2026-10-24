"""Downloading, converting and scanning SkillCorner's match information.

A match's ``match.json`` (about 28 KB) is converted into four tables, each at
``<data_dir>/skillcorner/tables/<table>/match_id=<id>/part-0.parquet``:
``skillcorner.matches`` (one row), ``skillcorner.match_periods`` (one row per
period), ``skillcorner.match_players`` (one row per squad player) and
``skillcorner.match_player_periods`` (one row per player per period played).
Nested JSON keys become column names joined with ``_``.

The JSON's coaches and referees are left out, being null or empty in every
published file, and each player's ``playing_time.sequences``, which repeats
``playing_time.by_period``. The converter raises when any of them holds
something else, and when a key outside the four schemas appears.
"""

import json
import shutil
from datetime import date, datetime
from os import PathLike
from pathlib import Path
from typing import Any

import pyarrow as pa
import polars as pl

from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table
from goalside.schemas import TableSchema
from goalside.skillcorner._csv import clock_to_ms
from goalside.skillcorner._opendata import download_match_file, match_file_path, tables_dir
from goalside.skillcorner.constants import CREDIT
from goalside.skillcorner.schemas import (
    CLOCK,
    DATE,
    MATCH_PERIODS,
    MATCH_PLAYER_PERIODS,
    MATCH_PLAYERS,
    MATCHES,
    TIMESTAMP_UTC,
    TIMESTAMP_UTC_US,
)

FILE_NAME = "match.json"

# Top-level keys converted into their own tables or left out of every table.
MATCH_KEYS_ELSEWHERE = {
    "id", "match_periods", "home_team_side", "players",
    "home_team_coach", "away_team_coach", "referees",
}
PLAYER_KEYS_ELSEWHERE = {"playing_time_by_period", "playing_time_sequences"}
OPTIONAL_PLAYER_COLUMNS = {"last_modified"}
TOTAL_PREFIX = "playing_time_total_"
SEQUENCE_KEYS = {"period", "start_frame", "end_frame"}


def download_match(match_id: int, data_dir: str | PathLike[str] | None = None) -> Path:
    """Download a match's ``match.json``, unless it is already there.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/matches/<id>/<id>_match.json``.
    """
    return download_match_file(match_id, FILE_NAME, data_dir)


def convert_match(
    match_id: int,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> dict[str, Path]:
    """Convert a match's ``match.json`` into the four match tables.

    Each table's existing partition for the match is replaced.

    Args:
        match_id: SkillCorner match ID.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The JSON file to convert, such as one in a local clone of
            ``opendata``; ``None`` uses the file ``download_match`` writes.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        Dict of each table's schema name and its written Parquet file.

    Raises:
        ValueError: If the JSON's ``id`` is another match, a key outside the
            schemas appears, a coach or referee is published,
            ``home_team_side`` and ``match_periods`` differ in length, or a
            player's ``sequences`` differ from their ``by_period``.
    """
    source = Path(source) if source is not None else match_file_path(match_id, FILE_NAME, data_dir)
    match = json.loads(source.read_text(encoding="utf-8"))
    if match.get("id") != match_id:
        raise ValueError(f"{source.name} holds match {match.get('id')}, expected {match_id}")
    _check_left_out_fields(match, source.name)

    tables = [
        (MATCHES, _matches_table(match, source.name)),
        (MATCH_PERIODS, _match_periods_table(match, source.name)),
        (MATCH_PLAYERS, _match_players_table(match, source.name)),
        (MATCH_PLAYER_PERIODS, _match_player_periods_table(match, source.name)),
    ]
    tables_root = tables_dir(data_dir)
    written = {}
    for schema, table in tables:
        path = partition_path(tables_root, schema, match_id=match_id)
        shutil.rmtree(path.parent, ignore_errors=True)
        written[schema.name] = write_parquet(
            table,
            path,
            schema,
            source=source.name,
            match_id=match_id,
            credit=CREDIT,
            compression=compression,
        )
    return written


def scan_matches(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.matches`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, MATCHES)


def scan_match_periods(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.match_periods`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, MATCH_PERIODS)


def scan_match_players(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.match_players`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, MATCH_PLAYERS)


def scan_match_player_periods(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``skillcorner.match_player_periods`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns and ``match_id`` as ``Int32``.
    """
    tables_root = tables_dir(data_dir)
    return scan_table(tables_root, MATCH_PLAYER_PERIODS)


def flatten(record: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten nested dicts into one level, joining keys with ``_``.

    Lists and ``None`` values are kept as values under their joined key.

    Args:
        record: A JSON object.
        prefix: The joined key of ``record`` itself, empty at the top level.

    Returns:
        Dict of joined key to value, such as ``{"home_team_short_name": "Brisbane FC"}``.
    """
    flat = {}
    for key, value in record.items():
        name = f"{prefix}_{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(flatten(value, name))
        else:
            flat[name] = value
    return flat


def _check_left_out_fields(match: dict[str, Any], source_name: str) -> None:
    """Raise if a field the tables leave out holds data."""
    for key in ("home_team_coach", "away_team_coach"):
        if match.get(key) is not None:
            raise ValueError(f"{source_name}: {key} is published, and no table holds it")
    if match.get("referees"):
        raise ValueError(f"{source_name}: referees are published, and no table holds them")
    sides, periods = match.get("home_team_side", []), match.get("match_periods", [])
    if len(sides) != len(periods):
        raise ValueError(
            f"{source_name}: {len(sides)} home_team_side entries for {len(periods)} periods"
        )


def _check_keys(
    found: set[str],
    schema: TableSchema,
    source_name: str,
    where: str,
    optional: set[str] = frozenset(),
) -> None:
    """Raise if ``found`` holds a key outside the schema, or lacks a required one."""
    expected = set(schema.columns.names)
    unknown = sorted(found - expected)
    missing = sorted(expected - found - optional)
    if unknown or missing:
        raise ValueError(
            f"{source_name}: {where} keys outside {schema.name} {unknown}, missing {missing}"
        )


def _to_table(rows: list[dict[str, Any]], schema: TableSchema) -> pa.Table:
    """Build a table in ``schema.columns`` from rows, parsing clocks, timestamps and dates."""
    parsers = {
        CLOCK: clock_to_ms,
        TIMESTAMP_UTC: _parse_timestamp,
        TIMESTAMP_UTC_US: _parse_timestamp,
        DATE: lambda text: date.fromisoformat(text) if text is not None else None,
    }
    columns = {}
    for column in schema.columns:
        values = [row.get(column.name) for row in rows]
        parser = parsers.get(column.type)
        if parser is not None:
            values = [parser(value) for value in values]
        columns[column.name] = pa.array(values, type=column.type)
    return pa.table(columns, schema=schema.columns)


def _parse_timestamp(text: str | None) -> datetime | None:
    """Parse an ISO 8601 timestamp such as ``"2024-12-21T06:00:00Z"``, or pass ``None`` through."""
    return datetime.fromisoformat(text) if text is not None else None


def _matches_table(match: dict[str, Any], source_name: str) -> pa.Table:
    """Build the one-row ``skillcorner.matches`` table."""
    kept = {key: value for key, value in match.items() if key not in MATCH_KEYS_ELSEWHERE}
    row = flatten(kept)
    _check_keys(set(row), MATCHES, source_name, "match")
    return _to_table([row], MATCHES)


def _match_periods_table(match: dict[str, Any], source_name: str) -> pa.Table:
    """Build ``skillcorner.match_periods``, one row per period with the home team's side."""
    rows = []
    for period, side in zip(match["match_periods"], match["home_team_side"]):
        row = {**period, "home_team_side": side}
        _check_keys(set(row), MATCH_PERIODS, source_name, f"period {period.get('period')}")
        rows.append(row)
    return _to_table(rows, MATCH_PERIODS)


def _match_players_table(match: dict[str, Any], source_name: str) -> pa.Table:
    """Build ``skillcorner.match_players``, one row per player in published order."""
    total_columns = [name for name in MATCH_PLAYERS.columns.names if name.startswith(TOTAL_PREFIX)]
    rows = []
    for player in match["players"]:
        row = flatten(player)
        # An unused substitute's total is null, which flatten keeps as one key.
        if "playing_time_total" in row:
            del row["playing_time_total"]
            row.update({name: None for name in total_columns})
        _check_sequences(player, source_name)
        found = set(row) - PLAYER_KEYS_ELSEWHERE
        where = f"player {player.get('id')}"
        _check_keys(found, MATCH_PLAYERS, source_name, where, OPTIONAL_PLAYER_COLUMNS)
        rows.append(row)
    return _to_table(rows, MATCH_PLAYERS)


def _match_player_periods_table(match: dict[str, Any], source_name: str) -> pa.Table:
    """Build ``skillcorner.match_player_periods``, sorted by player then period."""
    rows = []
    for player in match["players"]:
        for by_period in player["playing_time"]["by_period"]:
            period = int(by_period["name"].removeprefix("period_"))
            row = {"player_id": player["id"], "period": period, **by_period}
            where = f"player {player['id']} by_period"
            _check_keys(set(row), MATCH_PLAYER_PERIODS, source_name, where)
            rows.append(row)
    rows.sort(key=lambda row: (row["player_id"], row["period"]))
    return _to_table(rows, MATCH_PLAYER_PERIODS)


def _check_sequences(player: dict[str, Any], source_name: str) -> None:
    """Raise if a player's ``sequences`` hold periods or frames their ``by_period`` does not."""
    sequences = player["playing_time"].get("sequences")
    if sequences is None:
        return
    by_period = player["playing_time"]["by_period"]
    period_frames = sorted(
        (entry["name"], entry["start_frame"], entry["end_frame"]) for entry in by_period
    )
    sequence_frames = []
    for sequence in sequences:
        if set(sequence) != SEQUENCE_KEYS:
            raise ValueError(
                f"{source_name}: player {player['id']} sequence keys {sorted(sequence)}"
            )
        sequence_frames.append((sequence["period"], sequence["start_frame"], sequence["end_frame"]))
    if sorted(sequence_frames) != period_frames:
        raise ValueError(
            f"{source_name}: player {player['id']} sequences differ from by_period"
        )

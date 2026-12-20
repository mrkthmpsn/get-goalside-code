"""Turning StatsBomb's nested JSON objects into rows of a table schema."""

from collections.abc import Iterable, Mapping
from datetime import date, datetime, time
from typing import Any

import pyarrow as pa

from goalside.coded_enum import CodedEnum
from goalside.schemas import TableSchema
from goalside.statsbomb.schemas import CLOCK, DATE, TIME_OF_DAY, TIMESTAMP

COORDINATES = ("x", "y", "z")


def flatten(record: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten a JSON object into one level, as column names and values.

    Nested keys are joined with ``_``, and a key that already starts with its
    parent's name keeps its own name, so ``home_team.home_team_id`` is
    ``home_team_id``. A list under a key ending in ``location`` becomes one
    value per coordinate, such as ``location_x`` and ``location_y``. Other
    lists are kept as values.

    Args:
        record: A JSON object.
        prefix: The joined key of ``record`` itself, empty at the top level.

    Returns:
        Dict of column name to value.

    Raises:
        ValueError: If a location holds more than three coordinates.
    """
    flat = {}
    for key, value in record.items():
        repeats_parent = not prefix or key.startswith(f"{prefix}_")
        name = key if repeats_parent else f"{prefix}_{key}"
        if isinstance(value, dict):
            nested = flatten(value, name)
            flat.update(nested)
        elif isinstance(value, list) and name.endswith("location"):
            for axis, coordinate in zip(COORDINATES[: len(value)], value, strict=True):
                flat[f"{name}_{axis}"] = coordinate
        else:
            flat[name] = value
    return flat


def check_keys(
    rows: Iterable[Mapping[str, Any]],
    schema: TableSchema,
    source_name: str,
    *,
    required: frozenset[str],
    left_out: frozenset[str] = frozenset(),
) -> None:
    """Check that flattened rows fit a schema.

    Args:
        rows: Rows from ``flatten``.
        schema: The table's schema.
        source_name: The source file's name, for the error message.
        required: Keys every row holds.
        left_out: Keys the source holds and the table leaves out.

    Raises:
        ValueError: If a row holds a key outside the schema and ``left_out``,
            or lacks a required one.
    """
    allowed = set(schema.reader_schema.names) | left_out
    unknown, missing = set(), set()
    for row in rows:
        unknown |= row.keys() - allowed
        missing |= required - row.keys()
    if unknown or missing:
        raise ValueError(
            f"{source_name}: keys outside {schema.name} {sorted(unknown)}, "
            f"missing {sorted(missing)}"
        )


def check_labels(
    rows: Iterable[Mapping[str, Any]],
    coded_columns: Mapping[str, type[CodedEnum]],
    source_name: str,
) -> None:
    """Check each ``<column>_id`` and ``<column>_name`` pair against the column's enum.

    Args:
        rows: Rows from ``flatten``.
        coded_columns: The enum of each column pair, keyed by the name before
            ``_id`` and ``_name``.
        source_name: The source file's name, for the error message.

    Raises:
        ValueError: Listing every pair outside its enum, by column.
    """
    problems = []
    for column, enum in coded_columns.items():
        id_key, name_key = f"{column}_id", f"{column}_name"
        pairs = {(row.get(id_key), row.get(name_key)) for row in rows}
        known = {(member.id, member.label) for member in enum}
        unknown = pairs - known - {(None, None)}
        if unknown:
            problems.append(f"{column} ({enum.__name__}): {sorted(unknown, key=str)}")
    if problems:
        raise ValueError(f"{source_name}: values outside their enum: " + "; ".join(problems))


def to_table(rows: list[Mapping[str, Any]], schema: TableSchema) -> pa.Table:
    """Build a table in ``schema.columns`` from flattened rows.

    Clocks, dates and times are parsed from their text, and a key a row lacks
    is null.

    Args:
        rows: Rows from ``flatten``.
        schema: The table's schema.

    Returns:
        The table, one row per entry of ``rows``, in order.
    """
    parsers = {
        CLOCK: clock_to_ms,
        DATE: date.fromisoformat,
        TIME_OF_DAY: time.fromisoformat,
        TIMESTAMP: datetime.fromisoformat,
    }
    columns = []
    for column in schema.columns:
        values = [row.get(column.name) for row in rows]
        parser = parsers.get(column.type)
        if parser is not None:
            values = [parser(value) if value is not None else None for value in values]
        columns.append(pa.array(values, type=column.type))
    return pa.table(columns, schema=schema.columns)


def clock_to_ms(clock: str) -> int:
    """Convert a clock such as ``"00:04:16.797"`` to milliseconds.

    Args:
        clock: Hours, minutes and seconds, with up to three decimals.

    Returns:
        The clock in milliseconds.
    """
    hours, minutes, seconds = clock.split(":")
    total_minutes = int(hours) * 60 + int(minutes)
    return round((total_minutes * 60 + float(seconds)) * 1000)

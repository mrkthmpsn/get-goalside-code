"""Reading SkillCorner's CSV files into typed Arrow tables, for the Dynamic Events
and phases of play converters.

Both data types are published as one CSV per match, with integer and float
columns, labels paired with an ``_id`` column from a fixed ``CodedEnum``, match
clocks as ``"MM:SS.s"`` strings with minutes past 60, and a ``match_id`` column
that the table's partition holds.
"""

from os import PathLike
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as pv

from goalside.skillcorner.schemas import CLOCK, INT
from goalside.skillcorner.event_types import CodedEnum


def read_typed_csv(source: str | PathLike[str], columns: pa.Schema, match_id: int) -> pa.Table:
    """Read a match's CSV with every column parsed to its type in ``columns``.

    A value that does not parse raises an error. Clock columns are read as
    strings and converted to milliseconds. The CSV's ``match_id`` column is
    checked against ``match_id`` and dropped.

    Args:
        source: The CSV file.
        columns: The table's file columns, without ``match_id``.
        match_id: The match the CSV should hold.

    Returns:
        Table of the CSV's columns other than ``match_id``, in the CSV's order,
        with clock columns as ``duration[ms]``.

    Raises:
        ValueError: If the CSV's columns differ from ``columns`` plus
            ``match_id``, or its ``match_id`` column holds another match.
    """
    source = Path(source)
    clock_columns = [column.name for column in columns if column.type == CLOCK]
    column_types = {column.name: column.type for column in columns}
    column_types.update({name: pa.string() for name in clock_columns})
    column_types["match_id"] = INT
    convert_options = pv.ConvertOptions(column_types=column_types, strings_can_be_null=True)
    table = pv.read_csv(source, convert_options=convert_options)

    header, expected = set(table.column_names), set(column_types)
    if header != expected:
        raise ValueError(
            f"{source.name}: columns missing {sorted(expected - header)}, "
            f"unexpected {sorted(header - expected)}"
        )
    match_ids = pc.unique(table["match_id"]).to_pylist()
    if match_ids != [match_id]:
        raise ValueError(f"{source.name} holds match_id {match_ids}, expected {match_id}")
    table = table.drop_columns("match_id")

    for name in clock_columns:
        milliseconds = [clock_to_ms(value) for value in table[name].to_pylist()]
        clock = pa.array(milliseconds, type=pa.int64()).cast(CLOCK)
        index = table.schema.get_field_index(name)
        table = table.set_column(index, name, clock)
    return table


def check_event_types(
    table: pa.Table, type_columns: dict[str, type[CodedEnum]], source_name: str
) -> None:
    """Check each label column and its ``_id`` partner against the column's enum.

    Each distinct ``(id, label)`` pair must be one member's, or both null.

    Args:
        table: The table holding the label columns and their ``_id`` partners.
        type_columns: The enum of each label column, keyed by column name.
        source_name: The source file's name, for the error message.

    Raises:
        ValueError: Listing every pair outside its enum, by column.
    """
    problems = []
    for column, enum in type_columns.items():
        ids = table[f"{column}_id"].to_pylist()
        labels = table[column].to_pylist()
        known = {(member.id, member.label) for member in enum}
        unknown = {pair for pair in zip(ids, labels) if pair not in known and pair != (None, None)}
        if unknown:
            shown = sorted(unknown, key=str)
            problems.append(f"{column} ({enum.__name__}): {shown}")
    if problems:
        raise ValueError(f"{source_name}: values outside their enum: " + "; ".join(problems))


def clock_to_ms(clock: str | None) -> int | None:
    """Convert a match clock to milliseconds.

    Args:
        clock: A clock as the CSVs publish it, ``"MM:SS.s"`` with minutes past
            60 such as ``"96:36.9"``, or as ``match.json`` does, ``"HH:MM:SS"``
            such as ``"01:26:57"``; or ``None``.

    Returns:
        The clock in milliseconds, or ``None`` for ``None``.
    """
    if clock is None:
        return None
    *hours, minutes, seconds = clock.split(":")
    total_minutes = int(hours[0]) * 60 + int(minutes) if hours else int(minutes)
    return round((total_minutes * 60 + float(seconds)) * 1000)

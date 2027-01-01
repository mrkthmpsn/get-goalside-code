"""Turning the DFL's XML attribute strings into typed Arrow arrays, and checking attribute names.

Every value in the DFL's XML is an attribute string, such as ``N="10000"``,
``T="2022-08-26T16:32:09.720+00:00"`` or ``Starting="true"``. Arrow's casts
parse each into the column's type and raise on a value that does not parse.
"""

from collections.abc import Iterable, Mapping

import pyarrow as pa


def typed_array(values: list[str | None], type_: pa.DataType) -> pa.Array:
    """Parse attribute strings into an Arrow array of one column's type.

    Args:
        values: The strings, with ``None`` where the attribute is absent.
        type_: The column's Arrow type: an integer, float, boolean,
            ``timestamp`` with a time zone, ``duration``, string or
            dictionary of strings.

    Returns:
        The array, null where ``values`` holds ``None``.

    Raises:
        pyarrow.ArrowInvalid: If a string does not parse as ``type_``.
    """
    strings = pa.array(values, pa.string())
    if pa.types.is_duration(type_):
        return strings.cast(pa.int64()).cast(type_)
    if pa.types.is_dictionary(type_):
        return strings.dictionary_encode().cast(type_)
    return strings.cast(type_)


def check_attributes(attributes: Iterable[str], allowed: Iterable[str], where: str) -> None:
    """Raise if an element carries an attribute outside the schema.

    Args:
        attributes: The element's attribute names.
        allowed: The names the schema has a column for or skips by name.
        where: The element and file, for the error message.

    Raises:
        ValueError: Naming the unknown attributes.
    """
    unknown = sorted(set(attributes) - set(allowed))
    if unknown:
        raise ValueError(f"{where}: attributes {unknown} are not in the schema")


def typed_table(rows: list[Mapping[str, str]], schema: pa.Schema) -> pa.Table:
    """Build a table from rows of attribute strings, one column per schema field.

    Args:
        rows: One mapping of attribute name to string per row; an attribute
            missing from a row is null.
        schema: The table's columns.

    Returns:
        The table, in ``schema``.
    """
    columns = [typed_array([row.get(field.name) for row in rows], field.type) for field in schema]
    return pa.Table.from_arrays(columns, schema=schema)

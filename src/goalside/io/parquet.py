"""Writing tables to Parquet with their schema, version and credit in the footer,
and reading row group statistics back from the footer.

Every file carries the footer keys ``goalside.schema``,
``goalside.schema_version`` and ``goalside.version``, which name the table
schema and the package version that wrote it, and ``source`` and ``credit``,
which name the source file and the data's required credit. A file that holds one
match also carries ``match_id``.
"""

from os import PathLike
from pathlib import Path
from types import TracebackType

import pyarrow as pa
import pyarrow.parquet as pq

import goalside
from goalside.schemas import TableSchema

PART_FILE = "part-0.parquet"


def footer_metadata(
    schema: TableSchema, *, source: str, match_id: int | str | None = None, credit: str
) -> dict[str, str]:
    """Build the footer keys for one file of a table.

    Args:
        schema: The table's schema, which gives ``goalside.schema`` and
            ``goalside.schema_version``.
        source: The source file name.
        match_id: The match the file holds, as an integer or string ID, or ``None``
            for a file that holds many matches, which leaves the key out.
        credit: The data credit the provider requires.

    Returns:
        Dict of footer key to string value, with ``goalside.version`` set to
        the installed package's version.
    """
    metadata = {
        "goalside.schema": schema.name,
        "goalside.schema_version": str(schema.version),
        "goalside.version": goalside.__version__,
        "source": source,
        "credit": credit,
    }
    if match_id is not None:
        metadata["match_id"] = str(match_id)
    return metadata


def write_parquet(
    table: pa.Table,
    path: str | PathLike[str],
    schema: TableSchema,
    *,
    source: str,
    match_id: int | str | None = None,
    credit: str,
    compression: str = "zstd",
) -> Path:
    """Write a whole table to one Parquet file, with the footer keys.

    Any schema metadata on ``table`` is replaced by the footer keys. Parent
    directories are created, and an existing file at ``path`` is replaced.

    Args:
        table: The table to write, in ``schema.columns``.
        path: The file to write, usually from ``partition_path``.
        schema: The table's schema.
        source: The source file name, for the footer.
        match_id: The match ID, for the footer, or ``None`` for a file of many matches.
        credit: The data credit, for the footer.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        ``path`` as a ``Path``.

    Raises:
        ValueError: If ``table``'s columns differ from ``schema.columns`` in
            name, order, type or nullability. Nothing is written.
    """
    check_columns(table.schema, schema)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = footer_metadata(schema, source=source, match_id=match_id, credit=credit)
    table_with_footer = table.replace_schema_metadata(metadata)
    pq.write_table(table_with_footer, path, compression=compression)
    return path


class ParquetTableWriter:
    """Write a Parquet file one row group at a time, with the footer keys.

    Used as a context manager. Each ``write`` call appends its table as one
    row group. The file is opened by the first ``write``, so a writer that
    writes nothing leaves no file, and closed on leaving the context.

    Args:
        path: The file to write. Parent directories are created, and an
            existing file is replaced.
        schema: The table schema every written table must match.
        source: The source file name, for the footer.
        match_id: The match ID, for the footer, or ``None`` for a file of many matches.
        credit: The data credit, for the footer.
        compression: Parquet compression codec, such as ``"zstd"``.
    """

    def __init__(
        self,
        path: str | PathLike[str],
        schema: TableSchema,
        *,
        source: str,
        match_id: int | str | None = None,
        credit: str,
        compression: str = "zstd",
    ) -> None:
        self.path = Path(path)
        self.schema = schema
        metadata = footer_metadata(schema, source=source, match_id=match_id, credit=credit)
        self._arrow_schema = schema.columns.with_metadata(metadata)
        self._compression = compression
        self._writer: pq.ParquetWriter | None = None

    def write(self, table: pa.Table) -> None:
        """Append a table to the file as one row group.

        Args:
            table: The rows to append, in the schema's columns.

        Raises:
            ValueError: If ``table``'s columns differ from the schema's in name,
                order, type or nullability. Nothing is written.
        """
        check_columns(table.schema, self.schema)
        if self._writer is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._writer = pq.ParquetWriter(
                self.path, self._arrow_schema, compression=self._compression
            )
        table_with_footer = table.replace_schema_metadata(self._arrow_schema.metadata)
        self._writer.write_table(table_with_footer)

    def close(self) -> None:
        """Close the file, if one was opened."""
        if self._writer is not None:
            self._writer.close()
            self._writer = None

    def __enter__(self) -> "ParquetTableWriter":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()


def check_columns(columns: pa.Schema, schema: TableSchema) -> None:
    """Check a table's columns against a schema's, ignoring metadata.

    Args:
        columns: The table's Arrow schema.
        schema: The table schema it should match.

    Raises:
        ValueError: Naming the column lists when names or order differ, or
            the first column whose type or nullability differs.
    """
    expected = schema.columns
    if columns.names != expected.names:
        raise ValueError(
            f"{schema.name} v{schema.version}: columns are {columns.names}, "
            f"expected {expected.names}"
        )
    for column, expected_column in zip(columns, expected):
        if column.type != expected_column.type or column.nullable != expected_column.nullable:
            raise ValueError(
                f"{schema.name} v{schema.version}: column {column.name!r} is "
                f"{_describe(column)}, expected {_describe(expected_column)}"
            )


def partition_path(
    tables_root: str | PathLike[str], schema: TableSchema, **values: int | str
) -> Path:
    """Build the path of one partition's file of a table.

    The path is ``<tables_root>/<table>/<partition>=<value>/.../part-0.parquet``,
    with one directory per partition in ``schema.partitions`` order.

    Args:
        tables_root: The provider's ``tables`` directory.
        schema: The table's schema.
        **values: One value per partition, keyed by partition name: an ``int``
            for an integer partition, a ``str`` for a string one.

    Returns:
        The ``part-0.parquet`` path inside the partition's directory.

    Raises:
        ValueError: If a partition has no value, a value names no partition,
            or a value has the wrong type.
    """
    names = [partition.name for partition in schema.partitions]
    missing = [name for name in names if name not in values]
    unexpected = sorted(set(values) - set(names))
    if missing or unexpected:
        raise ValueError(
            f"{schema.name}: partition values missing {missing}, unexpected {unexpected}"
        )
    path = Path(tables_root) / schema.table
    for partition in schema.partitions:
        value = values[partition.name]
        if pa.types.is_integer(partition.type):
            valid = isinstance(value, int) and not isinstance(value, bool)
        else:
            valid = isinstance(value, str)
        if not valid:
            raise ValueError(
                f"{schema.name}: partition {partition.name!r} is {partition.type}, "
                f"got {value!r}"
            )
        path /= f"{partition.name}={value}"
    return path / PART_FILE


def row_groups(path: str | PathLike[str], column: str = "frame") -> list[dict]:
    """Get each row group's size and range of one column from a Parquet file's footer.

    Args:
        path: The Parquet file.
        column: The column whose min and max statistics are reported.

    Returns:
        List of one dict per row group, with ``rows``, the ``min`` and ``max``
        of ``column``, and ``compressed_bytes`` across all its column chunks.
    """
    metadata = pq.ParquetFile(path).metadata
    arrow_schema = metadata.schema.to_arrow_schema()
    column_index = arrow_schema.get_field_index(column)
    groups = []
    for i in range(metadata.num_row_groups):
        group = metadata.row_group(i)
        statistics = group.column(column_index).statistics
        compressed_bytes = sum(
            group.column(j).total_compressed_size for j in range(group.num_columns)
        )
        groups.append(
            {
                "rows": group.num_rows,
                "min": statistics.min if statistics is not None else None,
                "max": statistics.max if statistics is not None else None,
                "compressed_bytes": compressed_bytes,
            }
        )
    return groups


def _describe(column: pa.Field) -> str:
    """A column's type, with ", not null" added for a non-nullable column."""
    return f"{column.type}" + ("" if column.nullable else ", not null")

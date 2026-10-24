"""Writing tables to Parquet with their schema, version and credit in the footer,
and reading row group statistics back from the footer.

Every file carries six footer keys: ``goalside.schema``,
``goalside.schema_version`` and ``goalside.version``, which name the table
schema and the package version that wrote it, and ``source``, ``match_id`` and
``credit``, which name the source file, the match and the data's required
credit.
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
    schema: TableSchema, *, source: str, match_id: int, credit: str
) -> dict[str, str]:
    """The six footer keys for a file of ``schema``'s table."""
    return {
        "goalside.schema": schema.name,
        "goalside.schema_version": str(schema.version),
        "goalside.version": goalside.__version__,
        "source": source,
        "match_id": str(match_id),
        "credit": credit,
    }


def write_parquet(
    table: pa.Table,
    path: str | PathLike[str],
    schema: TableSchema,
    *,
    source: str,
    match_id: int,
    credit: str,
    compression: str = "zstd",
) -> Path:
    """Write ``table`` to ``path`` as one Parquet file with the footer keys.

    Any schema metadata on ``table`` is replaced by the footer keys. Parent
    directories are created, and an existing file at ``path`` is replaced.

    Raises:
        ValueError: If ``table``'s columns differ from ``schema.columns`` in
            name, order, type or nullability. Nothing is written.
    """
    check_columns(table.schema, schema)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = footer_metadata(schema, source=source, match_id=match_id, credit=credit)
    pq.write_table(table.replace_schema_metadata(metadata), path, compression=compression)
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
        match_id: The match ID, for the footer.
        credit: The data credit, for the footer.
        compression: Parquet compression codec, such as ``"zstd"``.
    """

    def __init__(
        self,
        path: str | PathLike[str],
        schema: TableSchema,
        *,
        source: str,
        match_id: int,
        credit: str,
        compression: str = "zstd",
    ) -> None:
        self.path = Path(path)
        self.schema = schema
        self._arrow_schema = schema.columns.with_metadata(
            footer_metadata(schema, source=source, match_id=match_id, credit=credit)
        )
        self._compression = compression
        self._writer: pq.ParquetWriter | None = None

    def write(self, table: pa.Table) -> None:
        """Append ``table`` as one row group.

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
        self._writer.write_table(table.replace_schema_metadata(self._arrow_schema.metadata))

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
    """Raise if ``columns`` differ from ``schema.columns``, ignoring metadata.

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
    for got, want in zip(columns, expected):
        if got.type != want.type or got.nullable != want.nullable:
            raise ValueError(
                f"{schema.name} v{schema.version}: column {got.name!r} is "
                f"{_describe(got)}, expected {_describe(want)}"
            )


def partition_path(
    tables_root: str | PathLike[str], schema: TableSchema, **values: int | str
) -> Path:
    """Return the path of one partition's file of ``schema``'s table.

    The path is ``<tables_root>/<table>/<partition>=<value>/.../part-0.parquet``,
    with one directory per partition in ``schema.partitions`` order.

    Args:
        tables_root: The provider's ``tables`` directory.
        schema: The table's schema.
        **values: One value per partition, keyed by partition name: an ``int``
            for an integer partition, a ``str`` for a string one.

    Raises:
        ValueError: If a partition has no value, a value names no partition,
            or a value has the wrong type.
    """
    names = [p.name for p in schema.partitions]
    missing = [n for n in names if n not in values]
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
    """Describe each row group of a Parquet file from its footer alone.

    Args:
        path: Parquet file.
        column: Column whose min/max statistics to report.

    Returns:
        One dict per row group: ``rows``, ``min`` and ``max`` of ``column``, and
        ``compressed_bytes`` across all its column chunks.
    """
    metadata = pq.ParquetFile(path).metadata
    index = metadata.schema.to_arrow_schema().get_field_index(column)
    groups = []
    for i in range(metadata.num_row_groups):
        group = metadata.row_group(i)
        stats = group.column(index).statistics
        groups.append(
            {
                "rows": group.num_rows,
                "min": stats.min if stats is not None else None,
                "max": stats.max if stats is not None else None,
                "compressed_bytes": sum(
                    group.column(j).total_compressed_size for j in range(group.num_columns)
                ),
            }
        )
    return groups


def _describe(field: pa.Field) -> str:
    return f"{field.type}" + ("" if field.nullable else ", not null")

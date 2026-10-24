"""Scanning a partitioned Parquet table with Polars."""

from os import PathLike
from pathlib import Path

import polars as pl
import pyarrow as pa

from goalside.schemas import TableSchema


def scan_table(tables_root: str | PathLike[str], schema: TableSchema) -> pl.LazyFrame:
    """Lazily scan every Parquet file of one table, with its partition columns.

    The partition columns, such as ``match_id``, come from the directory names
    and have the types the schema declares for them, after the file columns.

    Args:
        tables_root: The provider's ``tables`` directory.
        schema: The table's schema.

    Returns:
        A ``LazyFrame`` over ``<tables_root>/<table>/**/*.parquet``.
    """
    pattern = Path(tables_root) / schema.table / "**" / "*.parquet"
    partitions = pa.schema(list(schema.partitions))
    empty_partitions = pl.from_arrow(partitions.empty_table())
    hive_schema = empty_partitions.schema
    return pl.scan_parquet(pattern, hive_partitioning=True, hive_schema=hive_schema)

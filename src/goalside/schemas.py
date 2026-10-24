"""Named, versioned table schemas and the registry that holds them.

A table schema is identified by its name, such as ``skillcorner.tracking``, and
an integer version. A released version is never edited or removed: a change to
a table's columns, types or meanings is registered as a new version beside it.

Each provider's schemas are defined in a module listed in
``PROVIDER_SCHEMA_MODULES``, which registers them into ``REGISTRY`` when
imported. ``REGISTRY`` imports those modules on its first lookup.
"""

import importlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

import pyarrow as pa

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")

PROVIDER_SCHEMA_MODULES: list[str] = []


@dataclass(frozen=True, kw_only=True)
class TableSchema:
    """One version of a table's schema.

    Attributes:
        name: ``"<provider>.<table>"``, in lower case with underscores.
        version: The schema version, 1 or more.
        columns: The columns written into each Parquet file, in file order.
        description: What one row of the table is.
        column_descriptions: One description per column and per partition.
        partitions: The table's directory levels, outermost first, each written
            as ``<name>=<value>``. Their values are not stored in the files.
            Partition types are integer or string.

    Raises:
        ValueError: On construction, if the name does not match
            ``NAME_PATTERN``, the version is below 1, a column name repeats
            within ``columns`` or between ``columns`` and ``partitions``, a
            partition type is neither integer nor string, or a column or
            partition has no description, or a description names neither.
    """

    name: str
    version: int
    columns: pa.Schema
    description: str
    column_descriptions: Mapping[str, str]
    partitions: tuple[pa.Field, ...] = field(default=())

    def __post_init__(self) -> None:
        object.__setattr__(self, "partitions", tuple(self.partitions))
        object.__setattr__(self, "column_descriptions", dict(self.column_descriptions))

        if not NAME_PATTERN.match(self.name):
            raise ValueError(
                f"Schema name {self.name!r} is not '<provider>.<table>' in lower case."
            )
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError(f"{self.name}: version must be an integer of 1 or more.")

        names = self.columns.names + [p.name for p in self.partitions]
        repeated = sorted({n for n in names if names.count(n) > 1})
        if repeated:
            raise ValueError(f"{self.name}: column names repeat: {repeated}")
        for partition in self.partitions:
            if not (pa.types.is_integer(partition.type) or pa.types.is_string(partition.type)):
                raise ValueError(
                    f"{self.name}: partition {partition.name!r} has type {partition.type}; "
                    "partitions are integer or string."
                )

        undescribed = [n for n in names if n not in self.column_descriptions]
        unknown = sorted(set(self.column_descriptions) - set(names))
        if undescribed or unknown:
            raise ValueError(
                f"{self.name}: columns without a description {undescribed}, "
                f"descriptions of no column {unknown}"
            )

    @property
    def provider(self) -> str:
        """The part of ``name`` before the dot."""
        return self.name.split(".")[0]

    @property
    def table(self) -> str:
        """The part of ``name`` after the dot, which is the table's directory name."""
        return self.name.split(".")[1]

    @property
    def reader_schema(self) -> pa.Schema:
        """``columns`` followed by ``partitions``: the table as a Hive-partitioned scan reads it."""
        return pa.schema(list(self.columns) + list(self.partitions))

    def to_markdown(self) -> str:
        """Render the schema as a Markdown section with one table row per column.

        Partitions follow the file columns and are marked as partitions.
        """
        lines = [
            f"## {self.name} v{self.version}",
            "",
            self.description,
            "",
            "| Column | Type | Description |",
            "| --- | --- | --- |",
        ]
        rows = [(f, "") for f in self.columns] + [(f, " (partition)") for f in self.partitions]
        for column, marker in rows:
            type_ = str(column.type) + ("" if column.nullable else ", not null")
            description = self.column_descriptions[column.name]
            lines.append(f"| `{column.name}`{marker} | `{type_}` | {description} |")
        return "\n".join(lines) + "\n"


class SchemaRegistry:
    """Table schemas keyed by (name, version).

    Args:
        load_providers: Import every module in ``PROVIDER_SCHEMA_MODULES`` before
            the first lookup.
    """

    def __init__(self, load_providers: bool = False) -> None:
        self._schemas: dict[tuple[str, int], TableSchema] = {}
        self._load_providers = load_providers
        self._loaded = False

    def register(self, schema: TableSchema) -> TableSchema:
        """Add ``schema`` and return it.

        Raises:
            ValueError: If its (name, version) is already registered.
        """
        key = (schema.name, schema.version)
        if key in self._schemas:
            raise ValueError(f"{schema.name} v{schema.version} is already registered.")
        self._schemas[key] = schema
        return schema

    def get(self, name: str, version: int | None = None) -> TableSchema:
        """Return version ``version`` of ``name``, or its newest version when ``None``.

        Raises:
            KeyError: If no schema has that name, or the name has no such version.
        """
        known = self.versions(name)
        if not known:
            raise KeyError(f"No schema named {name!r}; registered names: {self.names()}")
        if version is None:
            version = known[-1]
        if version not in known:
            raise KeyError(f"{name} has no version {version}; registered versions: {known}")
        return self._schemas[(name, version)]

    def versions(self, name: str) -> list[int]:
        """The registered versions of ``name``, in ascending order."""
        self._ensure_loaded()
        return sorted(v for n, v in self._schemas if n == name)

    def names(self) -> list[str]:
        """The registered schema names, in alphabetical order."""
        self._ensure_loaded()
        return sorted({n for n, _ in self._schemas})

    def _ensure_loaded(self) -> None:
        if not self._load_providers or self._loaded:
            return
        self._loaded = True
        try:
            for module in PROVIDER_SCHEMA_MODULES:
                importlib.import_module(module)
        except BaseException:
            self._loaded = False
            raise


REGISTRY = SchemaRegistry(load_providers=True)


def register(schema: TableSchema) -> TableSchema:
    """Add ``schema`` to ``REGISTRY`` and return it."""
    return REGISTRY.register(schema)


def get_schema(name: str, version: int | None = None) -> TableSchema:
    """Return a schema from ``REGISTRY``; see ``SchemaRegistry.get``."""
    return REGISTRY.get(name, version)


def newest(name: str) -> TableSchema:
    """Return the newest registered version of ``name`` from ``REGISTRY``."""
    return REGISTRY.get(name)

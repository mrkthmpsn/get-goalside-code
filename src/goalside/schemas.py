"""Named, versioned table schemas and the registry that holds them.

A table schema is identified by its name, such as ``skillcorner.tracking``, and
an integer version. A released version is never edited or removed: a change to
a table's columns, types or meanings is registered as a new version beside it.

Each provider's schemas are defined in a module listed in
``PROVIDER_SCHEMA_MODULES``, which registers them into ``REGISTRY`` when
imported. ``REGISTRY`` imports those modules on its first lookup.

``validate`` checks a folder of Parquet files against one registered version.
"""

import importlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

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


ERROR = "error"
WARNING = "warning"


@dataclass(frozen=True)
class Problem:
    """One finding of ``validate``.

    Attributes:
        file: The file, relative to the validated folder, or ``None`` for the
            folder as a whole.
        column: The column or partition concerned, or ``None`` for the file.
        kind: ``"error"``, which fails validation, or ``"warning"``, which
            does not.
        message: What differs from the schema.
    """

    file: Path | None
    column: str | None
    kind: str
    message: str

    def __str__(self) -> str:
        where = [self.file.as_posix() if self.file is not None else "(folder)"]
        if self.column is not None:
            where.append(self.column)
        return f"{self.kind}: {': '.join(where)}: {self.message}"


@dataclass
class ValidationReport:
    """The result of validating a folder against one schema version.

    Attributes:
        name: The schema name.
        version: The schema version.
        folder: The validated folder.
        files: Every Parquet file checked, relative to ``folder``.
        writer_versions: The ``goalside.version`` footer key of each file
            that has one, keyed by file.
        problems: Every error and warning, in file order.
    """

    name: str
    version: int
    folder: Path
    files: list[Path] = field(default_factory=list)
    writer_versions: dict[Path, str] = field(default_factory=dict)
    problems: list[Problem] = field(default_factory=list)

    @property
    def errors(self) -> list[Problem]:
        """The problems that fail validation."""
        return [p for p in self.problems if p.kind == ERROR]

    @property
    def warnings(self) -> list[Problem]:
        """The problems that do not fail validation."""
        return [p for p in self.problems if p.kind == WARNING]

    @property
    def ok(self) -> bool:
        """True when no problem is an error."""
        return not self.errors

    def __str__(self) -> str:
        head = (
            f"{self.name} v{self.version} at {self.folder}: {len(self.files)} files, "
            f"{len(self.errors)} errors, {len(self.warnings)} warnings"
        )
        return "\n".join([head, *(f"  {p}" for p in self.problems)])


class SchemaValidationError(ValueError):
    """Raised by ``validate`` when a folder has errors; ``report`` holds every problem."""

    def __init__(self, report: ValidationReport) -> None:
        super().__init__(str(report))
        self.report = report


def validate(
    folder: str | PathLike[str],
    name: str,
    version: int,
    *,
    raise_on_error: bool = True,
    registry: SchemaRegistry | None = None,
) -> ValidationReport:
    """Check every Parquet file under one table's folder against a schema version.

    Each ``*.parquet`` file under ``folder`` is checked for:

    - **partition directories**: one ``<partition>=<value>`` directory per
      partition of the schema, in order, each value parsing as the
      partition's type;
    - **columns**: the file's columns, read from its footer, in the schema's
      names, order, types and nullability. A difference only in how a column
      is encoded is a warning: a dictionary column with another index type,
      a dictionary column stored as plain values of its value type, or
      ``large_string`` for ``string``;
    - **footer keys**: ``goalside.schema`` and ``goalside.schema_version``,
      where present, naming this schema and version. A missing key is a
      warning.

    A folder with no Parquet files is an error.

    Args:
        folder: The table's directory, such as ``<data_dir>/skillcorner/tables/tracking``.
        name: The schema name.
        version: The schema version.
        raise_on_error: Raise when the report has errors, rather than return it.
        registry: The registry to look the schema up in; ``REGISTRY`` if ``None``.

    Returns:
        The report, listing every error and warning by file and column.

    Raises:
        KeyError: If the schema name and version are not registered.
        SchemaValidationError: If ``raise_on_error`` and any problem is an error.
    """
    schema = (registry or REGISTRY).get(name, version)
    folder = Path(folder)
    report = ValidationReport(name=name, version=version, folder=folder)

    paths = sorted(folder.rglob("*.parquet")) if folder.is_dir() else []
    if not paths:
        report.problems.append(Problem(None, None, ERROR, "no Parquet files found"))
    for path in paths:
        relative = path.relative_to(folder)
        report.files.append(relative)
        report.problems.extend(_check_partitions(relative, schema))
        try:
            columns = pq.read_schema(path)
        except (OSError, pa.ArrowException) as error:
            report.problems.append(Problem(relative, None, ERROR, f"not readable: {error}"))
            continue
        metadata = columns.metadata or {}
        report.problems.extend(_check_file_columns(relative, columns, schema))
        report.problems.extend(_check_footer(relative, metadata, schema))
        if b"goalside.version" in metadata:
            report.writer_versions[relative] = metadata[b"goalside.version"].decode()

    if raise_on_error and not report.ok:
        raise SchemaValidationError(report)
    return report


def _check_partitions(relative: Path, schema: TableSchema) -> list[Problem]:
    levels = relative.parts[:-1]
    if len(levels) != len(schema.partitions):
        expected = "/".join(f"{p.name}=<{p.type}>" for p in schema.partitions) or "none"
        message = f"directory levels {list(levels)}, expected {expected}"
        return [Problem(relative, None, ERROR, message)]
    problems = []
    for level, partition in zip(levels, schema.partitions):
        key, sep, value = level.partition("=")
        if not sep or key != partition.name:
            message = f"directory {level!r} is not {partition.name}=<value>"
            problems.append(Problem(relative, partition.name, ERROR, message))
        elif not _parses_as(value, partition.type):
            message = f"value {value!r} is not {partition.type}"
            problems.append(Problem(relative, partition.name, ERROR, message))
    return problems


def _parses_as(value: str, type_: pa.DataType) -> bool:
    if pa.types.is_string(type_):
        return value != ""
    try:
        pa.scalar(int(value), type_)
    except (ValueError, OverflowError, pa.ArrowException):
        return False
    return True


def _check_file_columns(
    relative: Path, columns: pa.Schema, schema: TableSchema
) -> list[Problem]:
    got_names, want_names = columns.names, schema.columns.names
    problems = [Problem(relative, n, ERROR, "missing") for n in want_names if n not in got_names]
    problems += [
        Problem(relative, n, ERROR, "not in the schema") for n in got_names if n not in want_names
    ]

    common_got = [n for n in got_names if n in want_names]
    common_want = [n for n in want_names if n in got_names]
    for got_name, want_name in zip(common_got, common_want):
        if got_name != want_name:
            message = f"out of order: columns are {got_names}, expected {want_names}"
            problems.append(Problem(relative, got_name, ERROR, message))
            break

    for column in common_want:
        got, want = columns.field(column), schema.columns.field(column)
        if got.type != want.type:
            if _value_type(got.type) == _value_type(want.type):
                message = f"encoded as {got.type}, schema has {want.type}"
                problems.append(Problem(relative, column, WARNING, message))
            else:
                message = f"type {got.type}, expected {want.type}"
                problems.append(Problem(relative, column, ERROR, message))
        if got.nullable != want.nullable:
            expected = "nullable" if want.nullable else "not nullable"
            problems.append(Problem(relative, column, ERROR, f"expected {expected}"))
    return problems


def _value_type(type_: pa.DataType) -> pa.DataType:
    if pa.types.is_dictionary(type_):
        type_ = type_.value_type
    if pa.types.is_large_string(type_):
        type_ = pa.string()
    return type_


def _check_footer(
    relative: Path, metadata: Mapping[bytes, bytes], schema: TableSchema
) -> list[Problem]:
    problems = []
    for key, expected in (
        ("goalside.schema", schema.name),
        ("goalside.schema_version", str(schema.version)),
    ):
        value = metadata.get(key.encode())
        if value is None:
            problems.append(Problem(relative, None, WARNING, f"no {key} footer key"))
        elif value.decode() != expected:
            message = f"footer {key} is {value.decode()!r}, expected {expected!r}"
            problems.append(Problem(relative, None, ERROR, message))
    return problems

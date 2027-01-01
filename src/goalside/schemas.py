"""Named, versioned table schemas, the registry that holds them, and validation of
Parquet files against them.

A table schema is identified by its name, such as ``skillcorner.tracking``, and
an integer version. New versions are registered when a change to a table's
columns, types or meanings is made, and earlier versions stay registered so
that data written to them still validates.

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

PROVIDER_SCHEMA_MODULES: list[str] = [
    "goalside.skillcorner.schemas",
    "goalside.statsbomb.schemas",
    "goalside.dfl.schemas",
]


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
            as ``<name>=<value>``. Each partition's value is held in its
            directory name. Partition types are integer or string.

    Raises:
        ValueError: On construction, if the name does not match
            ``NAME_PATTERN``, the version is below 1, a column name repeats
            within ``columns`` or between ``columns`` and ``partitions``, a
            partition type is neither integer nor string, a column or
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

        names = self.columns.names + [partition.name for partition in self.partitions]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f"{self.name}: column names repeat: {repeated}")
        for partition in self.partitions:
            if not (pa.types.is_integer(partition.type) or pa.types.is_string(partition.type)):
                raise ValueError(
                    f"{self.name}: partition {partition.name!r} has type {partition.type}; "
                    "partitions are integer or string."
                )

        undescribed = [name for name in names if name not in self.column_descriptions]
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
        reader_fields = list(self.columns) + list(self.partitions)
        return pa.schema(reader_fields)

    def to_markdown(self) -> str:
        """Render the schema as a Markdown section with one table row per column.

        Partitions follow the file columns and are marked as partitions.

        Returns:
            A level-two heading with the name and version, the description, and
            a table of each column's name, Arrow type and description.
        """
        lines = [
            f"## {self.name} v{self.version}",
            "",
            self.description,
            "",
            "| Column | Type | Description |",
            "| --- | --- | --- |",
        ]
        rows = [(column, "") for column in self.columns]
        rows += [(partition, " (partition)") for partition in self.partitions]
        for column, marker in rows:
            type_text = str(column.type) + ("" if column.nullable else ", not null")
            description = self.column_descriptions[column.name]
            lines.append(f"| `{column.name}`{marker} | `{type_text}` | {description} |")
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
        """Add a schema to the registry.

        Args:
            schema: The schema to add.

        Returns:
            ``schema``, so a provider module can register and assign in one line.

        Raises:
            ValueError: If its (name, version) is already registered.
        """
        key = (schema.name, schema.version)
        if key in self._schemas:
            raise ValueError(f"{schema.name} v{schema.version} is already registered.")
        self._schemas[key] = schema
        return schema

    def get(self, name: str, version: int | None = None) -> TableSchema:
        """Get one version of a schema.

        Args:
            name: The schema name.
            version: The version to get, or ``None`` for the newest.

        Returns:
            The registered ``TableSchema``.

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
        """Get the registered versions of a schema name.

        Args:
            name: The schema name.

        Returns:
            List of versions in ascending order, empty if the name is unknown.
        """
        self._ensure_loaded()
        return sorted(version for schema_name, version in self._schemas if schema_name == name)

    def names(self) -> list[str]:
        """Get the registered schema names.

        Returns:
            List of names in alphabetical order.
        """
        self._ensure_loaded()
        return sorted({schema_name for schema_name, _ in self._schemas})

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
    """Add a schema to ``REGISTRY``; see ``SchemaRegistry.register``."""
    return REGISTRY.register(schema)


def get_schema(name: str, version: int | None = None) -> TableSchema:
    """Get a schema from ``REGISTRY``; see ``SchemaRegistry.get``."""
    return REGISTRY.get(name, version)


def newest(name: str) -> TableSchema:
    """Get the newest registered version of a schema from ``REGISTRY``.

    Args:
        name: The schema name.

    Returns:
        The ``TableSchema`` with the highest version.
    """
    return REGISTRY.get(name)


def write_markdown(
    folder: str | PathLike[str], registry: SchemaRegistry | None = None
) -> list[Path]:
    """Write one Markdown page per registered schema version, from ``to_markdown``.

    Each page is ``<folder>/<name>.v<version>.md``, and an existing page is
    replaced.

    Args:
        folder: The folder to write the pages to, created if missing.
        registry: The registry whose schemas are written; ``REGISTRY`` if ``None``.

    Returns:
        List of the written pages, in name then version order.
    """
    registry = registry or REGISTRY
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pages = []
    for name in registry.names():
        for version in registry.versions(name):
            schema = registry.get(name, version)
            page = folder / f"{name}.v{version}.md"
            markdown = schema.to_markdown()
            page.write_text(markdown, encoding="utf-8", newline="\n")
            pages.append(page)
    return pages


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
            is reported and passes.
        message: What differs from the schema.
    """

    file: Path | None
    column: str | None
    kind: str
    message: str

    def __str__(self) -> str:
        location = [self.file.as_posix() if self.file is not None else "(folder)"]
        if self.column is not None:
            location.append(self.column)
        return f"{self.kind}: {': '.join(location)}: {self.message}"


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
        return [problem for problem in self.problems if problem.kind == ERROR]

    @property
    def warnings(self) -> list[Problem]:
        """The problems that are reported and pass."""
        return [problem for problem in self.problems if problem.kind == WARNING]

    @property
    def ok(self) -> bool:
        """True when no problem is an error."""
        return not self.errors

    def __str__(self) -> str:
        head = (
            f"{self.name} v{self.version} at {self.folder}: {len(self.files)} files, "
            f"{len(self.errors)} errors, {len(self.warnings)} warnings"
        )
        problem_lines = [f"  {problem}" for problem in self.problems]
        return "\n".join([head, *problem_lines])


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
        raise_on_error: Raise ``SchemaValidationError`` when the report has
            errors; with ``False``, return the report.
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

    found = folder.rglob("*.parquet") if folder.is_dir() else []
    paths = sorted(found)
    if not paths:
        report.problems.append(Problem(None, None, ERROR, "no Parquet files found"))
    for path in paths:
        relative = path.relative_to(folder)
        report.files.append(relative)
        partition_problems = _check_partitions(relative, schema)
        report.problems.extend(partition_problems)
        try:
            columns = pq.read_schema(path)
        except (OSError, pa.ArrowException) as error:
            report.problems.append(Problem(relative, None, ERROR, f"not readable: {error}"))
            continue
        metadata = columns.metadata or {}
        column_problems = _check_file_columns(relative, columns, schema)
        footer_problems = _check_footer(relative, metadata, schema)
        report.problems.extend(column_problems + footer_problems)
        if b"goalside.version" in metadata:
            report.writer_versions[relative] = metadata[b"goalside.version"].decode()

    if raise_on_error and not report.ok:
        raise SchemaValidationError(report)
    return report


def _check_partitions(relative: Path, schema: TableSchema) -> list[Problem]:
    """Check a file's directory levels against the schema's partitions.

    Returns:
        List of errors, one per wrong level, or one for a wrong number of levels.
    """
    levels = relative.parts[:-1]
    if len(levels) != len(schema.partitions):
        level_patterns = [f"{partition.name}=<{partition.type}>" for partition in schema.partitions]
        expected = "/".join(level_patterns) or "none"
        message = f"directory levels {list(levels)}, expected {expected}"
        return [Problem(relative, None, ERROR, message)]
    problems = []
    for level, partition in zip(levels, schema.partitions):
        key, separator, value = level.partition("=")
        if not separator or key != partition.name:
            message = f"directory {level!r} is not {partition.name}=<value>"
            problems.append(Problem(relative, partition.name, ERROR, message))
        elif not _parses_as(value, partition.type):
            message = f"value {value!r} is not {partition.type}"
            problems.append(Problem(relative, partition.name, ERROR, message))
    return problems


def _parses_as(value: str, partition_type: pa.DataType) -> bool:
    """True when a directory's value is a valid value of an integer or string partition type."""
    if pa.types.is_string(partition_type):
        return value != ""
    try:
        pa.scalar(int(value), partition_type)
    except (ValueError, OverflowError, pa.ArrowException):
        return False
    return True


def _check_file_columns(
    relative: Path, columns: pa.Schema, schema: TableSchema
) -> list[Problem]:
    """Check a file's columns against the schema's columns.

    Returns:
        List of errors and warnings: missing, unexpected and out-of-order
        columns, then type and nullability differences in schema order.
    """
    file_names, schema_names = columns.names, schema.columns.names
    problems = [
        Problem(relative, name, ERROR, "missing") for name in schema_names if name not in file_names
    ]
    problems += [
        Problem(relative, name, ERROR, "not in the schema")
        for name in file_names
        if name not in schema_names
    ]

    shared_in_file_order = [name for name in file_names if name in schema_names]
    shared_in_schema_order = [name for name in schema_names if name in file_names]
    for file_name, schema_name in zip(shared_in_file_order, shared_in_schema_order):
        if file_name != schema_name:
            message = f"out of order: columns are {file_names}, expected {schema_names}"
            problems.append(Problem(relative, file_name, ERROR, message))
            break

    for name in shared_in_schema_order:
        file_field, schema_field = columns.field(name), schema.columns.field(name)
        if file_field.type != schema_field.type:
            if _value_type(file_field.type) == _value_type(schema_field.type):
                message = f"encoded as {file_field.type}, schema has {schema_field.type}"
                problems.append(Problem(relative, name, WARNING, message))
            else:
                message = f"type {file_field.type}, expected {schema_field.type}"
                problems.append(Problem(relative, name, ERROR, message))
        if file_field.nullable != schema_field.nullable:
            expected = "nullable" if schema_field.nullable else "not nullable"
            problems.append(Problem(relative, name, ERROR, f"expected {expected}"))
    return problems


def _value_type(column_type: pa.DataType) -> pa.DataType:
    """The type of a column's values, with dictionary encoding and ``large_string`` removed."""
    if pa.types.is_dictionary(column_type):
        column_type = column_type.value_type
    if pa.types.is_large_string(column_type):
        column_type = pa.string()
    return column_type


def _check_footer(
    relative: Path, metadata: Mapping[bytes, bytes], schema: TableSchema
) -> list[Problem]:
    """Check a file's ``goalside.schema`` and ``goalside.schema_version`` footer keys.

    Returns:
        List of an error per key that names another schema or version, and a
        warning per missing key.
    """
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

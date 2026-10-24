# Changelog

All notable changes to `goalside` are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the package uses [semantic versioning](https://semver.org/spec/v2.0.0.html); before 1.0, a minor release may break the API.

Each release lists the table schema versions its converters write. A new schema version is listed with what changed in the table, and earlier versions stay valid for checking data written to them.

## [Unreleased]

### Added

- The `goalside` package, installable with `uv sync` from a clone, with `goalside.__version__`.
- `goalside.data_dir()`, which returns the directory loaders read from and write to: the path passed to it, otherwise `GOALSIDE_DATA_DIR`, otherwise `data/` under the current working directory.
- The `--run-large` test option, which runs the tests marked `large` that need a large download.
- `goalside.schemas.TableSchema`, a table schema with a name such as `skillcorner.tracking`, an integer version, the columns written into each file, the partition directories and a description of every column, and `to_markdown()` to render it.
- The schema registry: `register()`, `get_schema(name, version=None)` and `newest(name)`, which reject a second registration of the same name and version and return a given or the newest version.
- `goalside.schemas.validate(folder, name, version)`, which checks every Parquet file under a table's folder against a schema version (columns, types, nullability, partition directories and footer keys) and returns or raises a report listing each problem by file and column.
- `goalside.io.parquet.write_parquet()` and `ParquetTableWriter`, which write a table checked against its schema with six footer keys: `goalside.schema`, `goalside.schema_version`, `goalside.version`, `source`, `match_id` and `credit`. Also `partition_path()`, for the `match_id=<id>/period=<n>` layout, and `row_groups()`, for per-row-group statistics read from a file's footer.

### Dependencies

- `pyarrow` (26.0 or later).

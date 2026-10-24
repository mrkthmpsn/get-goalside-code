# Changelog

All notable changes to `goalside` are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the package uses [semantic versioning](https://semver.org/spec/v2.0.0.html); before 1.0, a minor release may break the API.

Each release lists the table schema versions its converters write. A new schema version is listed with what changed in the table, and earlier versions stay valid for checking data written to them.

## [Unreleased]

### Added

- The `goalside` package, installable with `uv sync` from a clone, with `goalside.__version__`.
- `goalside.data_dir()`, which returns the directory loaders read from and write to: the path passed to it, otherwise `GOALSIDE_DATA_DIR`, otherwise `data/` under the current working directory.
- The `--run-large` test option, which runs the tests marked `large` that need a large download.

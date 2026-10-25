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
- The first table schemas: `skillcorner.dynamic_events` v1 (321 columns) and `skillcorner.phases_of_play` v1 (43 columns), each partitioned by `match_id` and with column descriptions from SkillCorner's 2025-02-16 CSV specifications. Their pages are in `docs/schemas/`.
- `goalside.skillcorner.dynamic_events` and `goalside.skillcorner.phases_of_play`, each with a download, convert and scan function (`download_dynamic_events`, `convert_dynamic_events`, `scan_dynamic_events`, and the same for phases of play). The converters check the categorical columns against the `CodedEnum` event types in `goalside.skillcorner.event_types`.
- `goalside.io.fetch`, for downloads written through a `.part` file; `goalside.io.scan.scan_table`, which scans a table with its partition columns typed as the schema declares them; and `goalside.schemas.write_markdown`, which writes one page per schema version.
- Match information from `match.json`: the `skillcorner.matches` (56 columns), `skillcorner.match_periods` (7), `skillcorner.match_players` (28) and `skillcorner.match_player_periods` (8) v1 schemas, each partitioned by `match_id`, and `goalside.skillcorner.match` with `download_match`, `convert_match` and a scan function per table.
- Tracking: the `skillcorner.tracking` (5 columns) and `skillcorner.tracking_frames` (16) v1 schemas, partitioned by `match_id` and `period`, and `goalside.skillcorner.tracking` with `download_tracking` (from GitHub's LFS host), `convert_tracking`, `scan_tracking` and `scan_tracking_frames`.
- Body pose: the `skillcorner.pose` (7 columns), `skillcorner.pose_frames` (16) and `skillcorner.pose_players` (5) v1 schemas, partitioned by `match_id` and `period`, and `goalside.skillcorner.pose` with `download_pose_sample`, `download_pose_match` (checked against SkillCorner's manifest), `convert_pose`, a scan function per table and `pose_window`. The pose tables hold the players on the pitch, from `skillcorner.match_player_periods`, so `convert_match` runs first.
- Frame and coordinate functions:
  - `goalside.skillcorner.frames` with `pose_frame()` and `tracking_frame()` between 10 fps and 25 fps frames, `pose_tracking_rows()` for the frames where the two clocks coincide, and `to_pitch_frame()` with `DYNAMIC_EVENTS_COORDINATES` and `PHASES_OF_PLAY_COORDINATES`, which puts event and phase coordinates in tracking's pitch frame;
  - `goalside.skillcorner.skeleton` with the 29 `JOINTS` and 30 `BONES`;
  - `goalside.skillcorner.facing` with `facing_angle()`, `to_facing_frame()`, `mirror()` and `joint_arrays()`, which turns `skillcorner.pose` rows into pose arrays.
- `goalside.skillcorner.movement.with_movement`, which adds `speed`, `direction`, `acceleration` and `turn_rate` to `skillcorner.tracking` rows: velocity from the frames one either side, the acceleration vector from the frames two either side, both from the positions as published.
- `goalside.io.fetch.fetch` resumes an interrupted download from its `.part` file, and `goalside.io.fetch.sha256` hashes a file.
- `goalside.skillcorner.plot`, behind the `plot` extra: `plot_snapshot` and `plot_sequence` for body pose, `player_styles`, `plot_tracking_frame` and `plot_events` for drawing tracking and events onto matplotlib axes in SkillCorner's pitch coordinates, and `animate_tracking` for animating a run of tracking frames.
- `goalside.skillcorner.jsonl.iter_records`, which reads plain, gzipped and zipped JSONL one line at a time, adapted from SkillCorner's MIT-licensed code (see `NOTICE`).

### Dependencies

- `pyarrow` (26.0 or later).
- `polars` (2.0 or later).
- `orjson` (3.13 or later).
- `numpy` (2.5 or later).
- `tzdata`, on Windows only, so that UTC timestamps read back as Python values.
- `matplotlib` (3.11 or later), in the optional `plot` extra.

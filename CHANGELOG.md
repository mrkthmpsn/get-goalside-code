# Changelog

All notable changes to `goalside` are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the package uses [semantic versioning](https://semver.org/spec/v2.0.0.html); before 1.0, a minor release may break the API.

Each release lists the table schema versions its converters write. A new schema version is listed with what changed in the table, and earlier versions stay valid for checking data written to them.

## [Unreleased]

## [0.5.0] - 2027-01-01

The DFL's open data, as the third provider: position data and match information from the IDSSE dataset's seven Bundesliga and 2. Bundesliga matches.

### Tables

| Schema | Version | Columns | Partitions | One row per |
| --- | --- | --- | --- | --- |
| `dfl.positions` | 1 | 14 | `match_id` | object per frame: player, referee or ball |
| `dfl.matches` | 1 | 38 | `match_id` | match |
| `dfl.match_teams` | 1 | 8 | `match_id` | team in a match |
| `dfl.match_players` | 1 | 9 | `match_id` | player in a match's squad |
| `dfl.match_referees` | 1 | 5 | `match_id` | match official |

The SkillCorner and StatsBomb converters write the same schema versions as in 0.4.0.

### Added

- `goalside.dfl.positions` and `goalside.dfl.match_information`: convert and scan functions for the DFL's position data and match information. figshare's download host refuses scripts, so the files are downloaded by hand and read from `dfl/source/` under the data directory or from a folder passed as `source`. Columns keep the DFL's attribute names, and `match_id` partitions hold the DFL's string IDs, such as `match_id=DFL-MAT-J03WOH`.
- `docs/dfl-data.md`: properties of the DFL's published data that change what an analysis finds, and its licence.

### Changed

- `goalside.io.parquet`'s writers take a string `match_id` as well as an integer.

## [0.4.0] - 2026-12-24

An analysis module for a team's block, for any provider.

The converters write the same schema versions as in 0.3.0.

### Added

- `goalside.block`: a team's block at one moment from its players' positions, for any provider. `team_block` gives the defensive line, midpoint, front line and two sides as a `Block`, by the `"simple"` definition (halfway between the two outermost players at each end and side) or the `"outermost"` one (at the outermost player). `zone` places a point in one of four zones along the pitch and three across it, `distance_outside` gives its distance outside the convex hull of the players, and `scaled` moves it onto a reference block, with the pitch's half-length and half-width as arguments.

## [0.3.0] - 2026-12-20

StatsBomb's open data, as the second provider.

### Tables

| Schema | Version | Columns | Partitions | One row per |
| --- | --- | --- | --- | --- |
| `statsbomb.competitions` | 1 | 12 | none | competition-season |
| `statsbomb.matches` | 1 | 38 | `competition_id`, `season_id` | match |
| `statsbomb.events` | 1 | 153 | `match_id` | event, of every type |
| `statsbomb.related_events` | 1 | 2 | `match_id` | link from one event to another |
| `statsbomb.shot_freeze_frames` | 1 | 9 | `match_id` | player in a shot's freeze frame |

The SkillCorner converters write the same schema versions as in 0.2.0.

### Added

- `goalside.statsbomb.competitions`, `goalside.statsbomb.matches` and `goalside.statsbomb.events`: download, convert and scan functions for StatsBomb's competitions, match information and events. Files come from one fixed commit of StatsBomb's `open-data` repository, `OPEN_DATA_COMMIT`, or another passed as `commit`.
- `goalside.statsbomb.event_types`: an enum for each coded column of the event tables, which the converter checks every ID and label against.
- `docs/statsbomb-data.md`: properties of StatsBomb's published data that change what an analysis finds, and its terms of use.
- `goalside.io.fetch.fetch` takes `compressed=True`, which requests a gzip-compressed response and writes a gzip file.

### Changed

- `match_id` is optional in `write_parquet`, `ParquetTableWriter` and `footer_metadata`, and is left out of the footer of a file that holds many matches.
- `CodedEnum` is defined in `goalside.coded_enum`, and still imports from `goalside.skillcorner.event_types`.

### Fixed

- The README's pose clean-up example downloads and converts the pose sample it reads ([PROBLEMS.md](PROBLEMS.md)).
- `fetch` raises a `ConnectionError` when a connection closes before the whole file has arrived. It saved the shortened file as complete ([PROBLEMS.md](PROBLEMS.md)).

## [0.2.0] - 2026-11-19

A clean-up for body pose. No table schema changes: every converter writes the same schema versions as in 0.1.0.

### Added

- `goalside.skillcorner.clean`: `clean_pose` runs one player's pose through dropping collapsed frames and glitches, filling short gaps, fitting bone lengths and Savitzky–Golay smoothing, with every setting in `CleanMethod` and the measured settings in `WORKING_METHOD`. `player_poses` builds the per-player arrays from `skillcorner.pose` rows, `usual_bone_lengths` gives a player's bone lengths from a `BoneSource`, and `JointStatus` records where each cleaned joint came from. Each step is a module of the subpackage (`poses`, `glitches`, `gaps`, `bones`, `smoothing`, `method`), and every public name imports from `goalside.skillcorner.clean`.
- `goalside.skillcorner.skeleton`: `TREE` and `ROOT`, the bones as a tree hanging from `midHip`, and `BODY_PARTS` and `PARTS`, each joint's body part.

### Dependencies

- `scipy` (>=1.16.3), for the cubic gap fill.

## [0.1.0] - 2026-11-03

The first release: SkillCorner's open data for 20 A-League matches, loaded into eleven versioned table schemas, with functions on the tables, plotting and recipes.

### Tables

Every table is partitioned into one folder per match, and tracking and pose also per period. Each schema's columns, types and descriptions are on its page in `docs/schemas/`.

| Schema | Version | Columns | Partitions | One row per |
| --- | --- | --- | --- | --- |
| `skillcorner.dynamic_events` | 1 | 321 | `match_id` | Dynamic Events record |
| `skillcorner.phases_of_play` | 1 | 43 | `match_id` | phase of play |
| `skillcorner.matches` | 1 | 56 | `match_id` | match |
| `skillcorner.match_periods` | 1 | 7 | `match_id` | period |
| `skillcorner.match_players` | 1 | 28 | `match_id` | squad player |
| `skillcorner.match_player_periods` | 1 | 8 | `match_id` | player per period played |
| `skillcorner.tracking` | 1 | 5 | `match_id`, `period` | player per tracking frame (10 fps) |
| `skillcorner.tracking_frames` | 1 | 16 | `match_id`, `period` | tracking frame |
| `skillcorner.pose` | 1 | 7 | `match_id`, `period` | joint per player per pose frame (25 fps) |
| `skillcorner.pose_frames` | 1 | 16 | `match_id`, `period` | pose frame |
| `skillcorner.pose_players` | 1 | 5 | `match_id`, `period` | player on the pitch per pose frame |

### Added

- **Loading SkillCorner's open data:** a download, convert and scan function per data type in the `goalside.skillcorner.dynamic_events`, `phases_of_play`, `match`, `tracking` and `pose` modules. Downloads resume an interrupted transfer and reject Git LFS pointers; full pose archives are checked against SkillCorner's manifest. Converters parse every value to its declared type and raise on anything the schema doesn't expect, and the pose tables hold only the players on the pitch. The `pose_window` function reads one player's joints over a range of frames.
- **Categorical values** as enums in `goalside.skillcorner.event_types` (`EventType`, `EndType`, `PhaseType` and others), checked at conversion.
- **Functions on the tables:**
  - `goalside.skillcorner.frames`: `pose_frame` and `tracking_frame` between the 10 fps and 25 fps clocks, `pose_tracking_rows` for the instants they share, and `to_pitch_frame`, which puts event and phase coordinates into tracking's pitch frame;
  - `goalside.skillcorner.skeleton`: the 29 `JOINTS` and 30 `BONES`;
  - `goalside.skillcorner.facing`: `joint_arrays`, `facing_angle` (the way a player's hips, shoulders or head face), `angle_between` (the turn from one heading to another, such as from facing to movement), `to_facing_frame` and `mirror`;
  - `goalside.skillcorner.movement`: `with_movement`, each player's speed, direction, acceleration and turn rate from tracking positions.
  - Every angle, from `facing_angle`, `angle_between` and `with_movement`, is in radians clockwise from the positive x direction, and a positive turn is towards the player's own right.
- **Plotting**, in `goalside.skillcorner.plot` behind the `plot` extra: `plot_snapshot` and `plot_sequence` for body pose, and `player_styles`, `plot_tracking_frame`, `plot_events` and `animate_tracking` for drawing tracking and events onto any matplotlib axes in SkillCorner's pitch coordinates, such as an mplsoccer pitch, with players whose positions SkillCorner estimated drawn faded with a dashed edge.
- **The schema core**, in `goalside.schemas` and `goalside.io`: `TableSchema` and the schema registry; the `validate()` function, which checks any folder of Parquet against a schema version; writers that put six footer keys in every file (`goalside.schema`, `goalside.schema_version`, `goalside.version`, `source`, `match_id` and SkillCorner's `credit`); `scan_table` with typed partition columns; the `fetch` and `sha256` functions; and the `goalside.data_dir()` function, which resolves the data directory from an argument, `GOALSIDE_DATA_DIR`, or `data/` under the working directory.
- **Documentation:** a page per schema version in `docs/schemas/`, properties of SkillCorner's published data in `docs/skillcorner-data.md`, and recipes in `docs/recipes/`, whose code runs in the tests.
- The `iter_records` function in `goalside.skillcorner.jsonl`, which reads plain, gzipped and zipped JSONL one line at a time, adapted from SkillCorner's MIT-licensed code (see `NOTICE`).

### Dependencies

- `pyarrow` (26.0 or later), `polars` (2.0 or later), `orjson` (3.13 or later) and `numpy` (2.5 or later).
- `tzdata`, on Windows only, so that UTC timestamps read back as Python values.
- `matplotlib` (3.11 or later), in the optional `plot` extra.

[Unreleased]: https://github.com/mrkthmpsn/get-goalside-code/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/mrkthmpsn/get-goalside-code/releases/tag/v0.5.0
[0.4.0]: https://github.com/mrkthmpsn/get-goalside-code/releases/tag/v0.4.0
[0.3.0]: https://github.com/mrkthmpsn/get-goalside-code/releases/tag/v0.3.0
[0.2.0]: https://github.com/mrkthmpsn/get-goalside-code/releases/tag/v0.2.0
[0.1.0]: https://github.com/mrkthmpsn/get-goalside-code/releases/tag/v0.1.0

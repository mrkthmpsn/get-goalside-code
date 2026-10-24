# Problem log

Problems found in `goalside`'s code, documentation and data, and in the providers' published files, with how each was found and what was done about it. `CHANGELOG.md` records every change; this log records only the problems, so that recurring kinds of problem are visible across releases.

Each entry has a short title and the date it was found, then:

- **Found:** how the problem came to light: a test, a review, a user report.
- **Problem:** what was wrong, and where.
- **Cause:** why it happened, where that is known.
- **Fix:** what was changed and in which commit, or "Open".

Entries are grouped by the release they were fixed in, under the same version headings as `CHANGELOG.md`, and a problem in a provider's data stays under the release that first handled it.

## [Unreleased]

### Package description named only the loading half of the toolkit (2026-10-24)

- **Found:** review of `pyproject.toml` and `README.md` after the package skeleton was written.
- **Problem:** the package description and the README's opening said `goalside` turns open data into provider-shaped tables, leaving out the functions that analyse them.
- **Cause:** the description was written from the first release's loaders alone.
- **Fix:** the description became "Load and analyse football providers' open data", with the README opening to match. The commits were rewritten so that no commit carries the earlier wording.

### Partition values too large for their type escaped validation (2026-10-24)

- **Found:** a `validate()` test with a `match_id=99999999999` directory, before the code was committed.
- **Problem:** the partition check caught `ValueError` and `ArrowInvalid`, but pyarrow raises `OverflowError` for an integer outside `int32`, so the test stopped with that exception and the report never listed the bad directory.
- **Cause:** the exceptions caught were chosen without checking what `pa.scalar` raises for each kind of bad value.
- **Fix:** `OverflowError` is caught as well, in the commit that added `validate()`.

### Docstrings described code by contrast, and names were abbreviated (2026-10-24)

- **Found:** a style review of every committed file after the schema registry and Parquet writer were committed.
- **Problem:** docstrings stated what code does not do before what it does (for example, a released schema version "is never edited or removed: a change … is registered as a new version"), public functions lacked `Args` and `Returns` sections, variables had single-letter names such as `p` and `n`, and helper calls were nested inside `return` statements.
- **Cause:** the code was written before the house style for docstrings and names was set down.
- **Fix:** every docstring, name and nested call was rewritten, in "Rewrite docstrings, names and guides in the house style", and `CONTRIBUTING.md` now states the docstring shape and the naming and return conventions.

### Helper calls nested in the scan functions were committed (2026-10-24)

- **Found:** a style check over the dynamic events and phases of play work, after it was committed.
- **Problem:** `scan_dynamic_events` and `scan_phases_of_play` returned `scan_table(tables_dir(data_dir), …)`, a helper call nested in the call being returned.
- **Cause:** the style check that runs before each commit was skipped for that commit.
- **Fix:** the tables folder is assigned to a variable first. The fix was folded into "Add SkillCorner dynamic events and phases of play" by rewriting the commits.

### Unclear name for the categorical column enums (2026-10-24)

- **Found:** review of the SkillCorner package.
- **Problem:** the `CodedEnum` classes for categorical columns (`EventType`, `EndType`, `PhaseType` and the others), their column maps and the function that checks them were named with a term the reviewer found unclear for enums of SkillCorner's categorical columns.
- **Fix:** they are in `goalside.skillcorner.event_types`, with `DYNAMIC_EVENTS_TYPE_COLUMNS`, `PHASES_OF_PLAY_TYPE_COLUMNS` and `check_event_types`. The commits were rewritten so that no commit uses the earlier names.

### SkillCorner: 29 dynamic events columns absent from the specification (2026-10-24)

- **Found:** writing column descriptions from SkillCorner's *Dynamic Events CSV Specifications* (2025-02-16).
- **Problem:** 29 of the 321 columns in every published dynamic events CSV are not in the specification: the five-level ratings `reception_difficulty_start`, `time_to_impact_start`/`_end`, `space_constraint_start`, `passing_option_ease_start`/`_end` and `overall_pressure_start`/`_end` with their `_id` columns, `n_opponents_ahead_player_in_possession_pass_moment`, and twelve expected possession value (`*_epv_*`) columns.
- **Fix:** their descriptions in `skillcorner.dynamic_events` v1 are written from the column names and the values across the 20 published matches, and end "Not in the 2025-02-16 specification." Open until SkillCorner documents them.

### SkillCorner: the opendata README gives the wrong number of matches (2026-10-24)

- **Found:** listing `data/matches/` in SkillCorner's `opendata` repository.
- **Problem:** the README says the repository holds 10 matches, and `data/matches/` holds 20.
- **Fix:** the tests and documentation here use the 20 in `data/matches/`. Open in SkillCorner's repository.

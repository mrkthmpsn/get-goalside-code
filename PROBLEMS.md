# Problem log

Problems found in `goalside`'s code and documentation, with how each was found and what was done about it. `CHANGELOG.md` records every change; this log records only the problems, so that recurring kinds of problem are visible across releases. Properties of a provider's published data are in `docs/`, such as [docs/skillcorner-data.md](docs/skillcorner-data.md).

Each entry has a short title and the date it was found, then:

- **Found:** how the problem came to light: a test, a review, a user report.
- **Problem:** what was wrong, and where.
- **Cause:** why it happened, where that is known.
- **Fix:** what was changed and in which commit, or "Open".

Entries are grouped by the release they were fixed in, under the same version headings as `CHANGELOG.md`.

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

### UTC timestamps could not be read back on Windows (2026-10-24)

- **Found:** reading the converted `skillcorner.matches` table into Python values, before the match tables were committed.
- **Problem:** turning a UTC `date_time` or `last_modified` value into a Python `datetime` raised `ZoneInfoNotFoundError` on Windows.
- **Cause:** Python's `zoneinfo` reads time zones from the operating system, and Windows has no time zone database, so it needs the `tzdata` package.
- **Fix:** `tzdata` is a dependency on Windows, in "Add SkillCorner match info tables".

### A match_players description misstated when end_time is null (2026-10-24)

- **Found:** checking the converted values of all 20 matches before the match tables were committed.
- **Problem:** `end_time` was described as null only for unused substitutes, and it is also null for the 440 of 623 players in the 20 matches who were on the pitch at the end.
- **Cause:** the description assumed that `end_time` is set for every player who played, without checking the values.
- **Fix:** the description names both cases, in "Add SkillCorner match info tables".

### A docstring line broken by a history rewrite (2026-10-24)

- **Found:** editing `src/goalside/skillcorner/schemas.py`'s module docstring.
- **Problem:** the scripted rewrite that added the specification links split one sentence across lines at the wrong place (a line ending "This module imports", the next holding only "only ``pyarrow`` and").
- **Cause:** the rewrite replaced the start of a wrapped sentence without rewrapping its end, and no style check ran on the rewritten commits.
- **Fix:** the docstring is rewrapped in "Add SkillCorner match info tables".

### A tracking test assumed every match has 19 null-period records (2026-10-24)

- **Found:** the first `--run-large` run over all 20 matches' tracking, before the tracking tables were committed.
- **Problem:** the test asserted 19 records with a null `period` per match, and 8 of the 20 matches have between 9 and 13,459.
- **Cause:** the figure was taken from 1925299 and 1953632, the two files whose null-period records had been counted, and assumed for the rest. The null-period records are the frames outside `match.json`'s periods, so their number follows the periods' start and end frames, which vary between matches.
- **Fix:** the test checks that the records with a period are exactly the frames inside `skillcorner.match_periods`, which holds for all 20, in "Add SkillCorner tracking".

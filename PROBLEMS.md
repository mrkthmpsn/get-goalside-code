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

### SkillCorner: 29 dynamic events columns absent from the specification (2026-10-24)

- **Found:** writing column descriptions from SkillCorner's *Dynamic Events CSV Specifications* (2025-02-16).
- **Problem:** 29 of the 321 columns in every published dynamic events CSV are not in the specification: the five-level ratings `reception_difficulty_start`, `time_to_impact_start`/`_end`, `space_constraint_start`, `passing_option_ease_start`/`_end` and `overall_pressure_start`/`_end` with their `_id` columns, `n_opponents_ahead_player_in_possession_pass_moment`, and twelve expected possession value (`*_epv_*`) columns.
- **Fix:** their descriptions in `skillcorner.dynamic_events` v1 are written from the column names and the values across the 20 published matches, and end "Not in the 2025-02-16 specification." Open until SkillCorner documents them.

### SkillCorner: the opendata README gives the wrong number of matches (2026-10-24)

- **Found:** listing `data/matches/` in SkillCorner's `opendata` repository.
- **Problem:** the README says the repository holds 10 matches, and `data/matches/` holds 20.
- **Fix:** the tests and documentation here use the 20 in `data/matches/`. The matches were released in two groups of 10, at different times, so the README's count is that of one group (see the event-position entry below). Open in SkillCorner's repository.

### SkillCorner: match 1953632's match.json disagrees with its dynamic events (2026-10-24)

- **Found:** checking every dynamic events `player_id` against `match.json`'s lineup, in all 20 matches.
- **Problem:** M. Ghossaini (Melbourne City, number 50, on from 01:26:57) is `id` 972981 in `match.json` and `player_id` 973077 in all 35 of his dynamic events, and the file's `status` is `not_started` although the match was played. The other 19 matches' event players are all in their lineups.
- **Fix:** the tests allow exactly this one unlisted player, and `skillcorner.matches.status` says the value is as published. Its tracking uses 972981, as `match.json` does, so the dynamic events are the file that differs. Open in SkillCorner's data.

### SkillCorner: match.json has no published specification (2026-10-24)

- **Found:** writing the match tables' column descriptions.
- **Problem:** SkillCorner's `opendata` README describes `match.json` in one line, and no specification lists its fields; half of the 20 files also carry `last_modified` and `playing_time.sequences` for every player, and the other half carry neither.
- **Fix:** the descriptions are written from the field names and the 20 files' values, and each match table's description says so. Open until SkillCorner documents the file.

### SkillCorner: six matches' tracking ends a frame before match.json's last period (2026-10-24)

- **Found:** comparing every match's tracking frames with `skillcorner.match_periods`.
- **Problem:** in 1899585, 1927964, 1953632, 1986691, 1996436 and 2006229, `match.json` ends period 2 one frame after the tracking's last record, such as frame 59,250 against 59,249 in 1953632. The other 14 matches' tracking holds every frame of both periods, and every match's period 1 is covered exactly.
- **Fix:** none needed in the tables, whose frames stay within the periods; a frame count derived from `match_periods` is one higher than the tracking's for these six. Open in SkillCorner's data.

### SkillCorner: half the matches' event positions are offset from the published tracking (2026-10-25)

- **Found:** comparing dynamic events' positions, in tracking's pitch frame, with the event player's tracking position at the same frame, match by match.
- **Problem:** in the 10 matches whose `match.json` publishes `playing_time.sequences` and `last_modified`, `x_start`/`y_start` equal tracking's positions (a median distance of 0.000 m). In the other 10 (1886347, 1899585, 1925299, 1953632, 1996435, 2006229, 2011166, 2013725, 2015213 and 2017461) the median is 0.14 to 0.27 m, and phases of play's ball positions differ from tracking's ball by up to 0.31 m at the median. The two groups are the two releases of 10 matches, produced at different times; in the 10 without `sequences`, the events appear to have been computed from a different version of the tracking than the one published.
- **Fix:** the large tests allow a median of 0.5 m and check that unflipped `right_to_left` rows lie over 20 m away (at least 51.8 m in every match), so the flip is tested in both groups. Open in SkillCorner's data.

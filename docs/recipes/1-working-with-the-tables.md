<!-- needs: small -->
# 1. Working with the tables

These recipes load one match's small files and work with the tables they produce: joining them, reading part of a table, and checking Parquet against a schema version. They use match 1925299 (Brisbane Roar v Perth Glory, 2024-12-21), whose `match.json`, Dynamic Events data and phases of play come to about 5 MB.

## Load a match

Each data type has a download function and a convert function. The download function copies SkillCorner's file into the data directory, skipping files already there, and the convert function writes the match's partition of each table under `<data_dir>/skillcorner/tables/`. `validate()` then checks every file of a table against a schema version, and raises if it finds an error.

```python
from goalside import data_dir
from goalside.schemas import validate
from goalside.skillcorner.dynamic_events import convert_dynamic_events, download_dynamic_events
from goalside.skillcorner.match import convert_match, download_match
from goalside.skillcorner.phases_of_play import convert_phases_of_play, download_phases_of_play

match_id = 1925299
download_match(match_id)
convert_match(match_id)
download_dynamic_events(match_id)
convert_dynamic_events(match_id)
download_phases_of_play(match_id)
convert_phases_of_play(match_id)

tables = data_dir() / "skillcorner" / "tables"
for table in ("matches", "match_players", "dynamic_events", "phases_of_play"):
    report = validate(tables / table, f"skillcorner.{table}", 1)
    print(report)
```

Each report gives the table, the number of files checked and the number of errors and warnings, such as `skillcorner.dynamic_events v1 at .../dynamic_events: 1 files, 0 errors, 0 warnings`. The other recipes in this file read the tables converted here.

## Players and their events

A player possession is SkillCorner's Dynamic Events record of one player having the ball, from receiving it to releasing or losing it, and its `end_type` says how it ended, such as `pass` or `shot`. This recipe counts the possessions that end in a shot and those that end in a pass for each player, joined to `skillcorner.match_players` for the player's shirt number and role. The filters compare against the enums in `goalside.skillcorner.event_types`, such as `EndType.SHOT.label`, which raise an `AttributeError` if a name is misspelt.

```python
import polars as pl

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.event_types import EndType, EventType, PassOutcome
from goalside.skillcorner.match import scan_match_players

in_match = pl.col("match_id") == 1925299
is_possession = pl.col("event_type").cast(pl.String) == EventType.PLAYER_POSSESSION.label
possessions = scan_dynamic_events().filter(in_match & is_possession)
squad = scan_match_players().filter(in_match).select(
    pl.col("id").alias("player_id"), "short_name", "number", "player_role_name"
)

ended_in_shot = pl.col("end_type").cast(pl.String) == EndType.SHOT.label
shots = (
    possessions.filter(ended_in_shot)
    .join(squad, on="player_id")
    .group_by("short_name", "number", "player_role_name")
    .agg(shots=pl.len())
    .sort("shots", descending=True)
    .collect()
)
print(shots.head(5))

ended_in_pass = pl.col("end_type").cast(pl.String) == EndType.PASS.label
completed = pl.col("pass_outcome").cast(pl.String) == PassOutcome.SUCCESSFUL.label
passers = (
    possessions.filter(ended_in_pass)
    .join(squad, on="player_id")
    .group_by("short_name", "player_role_name")
    .agg(passes=pl.len(), completed=completed.sum())
    .with_columns(completion=pl.col("completed") / pl.col("passes"))
    .sort("passes", descending=True)
    .collect()
)
print(passers.head(5))
```

In match 1925299, 30 of the 1,054 player possessions end in a shot and 912 in a pass. A. Zimarino took the most shots, four, and L. Herrington, the right centre back, made the most passes, 85, of which 76 were completed.

## Reading only what you need

A scan function such as `scan_dynamic_events()` returns a lazy query over every converted match, and Polars reads the files when `.collect()` is called. A filter or `select` added before `.collect()` becomes part of that read: a filter on `match_id` or `period` limits it to those folders, because both columns come from the folder names, and `select` limits it to the named columns in each file.

```python
import polars as pl

from goalside.skillcorner.dynamic_events import scan_dynamic_events

second_half = (
    scan_dynamic_events()
    .filter((pl.col("match_id") == 1925299) & (pl.col("period") == 2))
    .select("event_id", "frame_start", "player_name", "event_type", "end_type")
    .collect()
)
print(second_half.shape)

query = (
    scan_dynamic_events()
    .filter(pl.col("match_id") == 1925299)
    .select("event_id", "player_name")
)
print(query.explain())
```

`second_half` holds the 2,595 second-half events in five of the table's 322 columns, read from match 1925299's file only. Polars' `explain()` method prints the query Polars will run, which lists only `match_id=1925299/part-0.parquet`, reads three columns (`PROJECT 3/322 COLUMNS`: the two selected and `match_id`, for the filter) and applies the filter as the file is read (`SELECTION`). The same filter placed after `.collect()` would run on every converted match, already read into memory. For body pose, at about 45 million rows a match, the `pose_window` function uses this to read one player's joints over a few frames, as [recipe 5](5-body-pose.md) shows.

## Checking Parquet

This recipe covers Parquet that `goalside`'s converter functions did not write, such as tables another pipeline produces in a `goalside` schema, or a copy of the tables that someone has passed on after working on them. The `validate()` function checks whether such a folder matches a published schema version, which is what code written against that version, such as a paper's, relies on to read it. Here Polars writes a copy of match 1925299's Dynamic Events data to a folder of its own, laid out as the package lays out its tables, and `validate()` checks the copy against `skillcorner.dynamic_events` v1.

The recipe then reads the footer of the package's own file for the same match. Every file the package writes records there the table, the schema version and the package version that wrote it, so a paper can cite the exact versions behind its data.

```python
from pathlib import Path

import polars as pl
import pyarrow.parquet as pq

from goalside import data_dir
from goalside.schemas import validate
from goalside.skillcorner.dynamic_events import scan_dynamic_events

events = scan_dynamic_events().filter(pl.col("match_id") == 1925299).collect()
folder = Path("my_events") / "match_id=1925299"
folder.mkdir(parents=True, exist_ok=True)
events.drop("match_id").write_parquet(folder / "part-0.parquet")

report = validate("my_events", "skillcorner.dynamic_events", 1, raise_on_error=False)
print(report.ok, len(report.errors), len(report.warnings))
print(report.warnings[0])

tables = data_dir() / "skillcorner" / "tables"
path = tables / "dynamic_events" / "match_id=1925299" / "part-0.parquet"
footer = pq.read_metadata(path).metadata
keys = {
    key.decode(): value.decode() for key, value in footer.items() if not key.startswith(b"ARROW")
}
print(keys)
```

The copy passes: `report.ok` is true, with no errors and 70 warnings. Errors are differences in what the table holds, such as a missing, extra or retyped column, and make `validate()` fail; warnings are differences only in how the same values are stored, and leave it passing. Here 63 warnings are categorical columns that Polars stores with `uint32` dictionary indices where the schema declares `int32`, five are text columns it stores as `large_string` where the schema declares `string`, and two are the `goalside.schema` and `goalside.schema_version` footer keys, which Polars does not write. The package's own file has six footer keys, `goalside.schema`, `goalside.schema_version`, `goalside.version`, `source`, `match_id` and `credit`, which together identify the table, its schema version, the package version, the source file and match, and SkillCorner's credit line.

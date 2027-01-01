<!-- needs: pose-sample -->
# get-goalside-code

`goalside` is a Python toolkit for loading and analysing football providers' open data. Loaded data is stored as Parquet tables with named, versioned schemas, so an analysis can state the `goalside` version and schemas it used and be reproduced from the same open data. It covers SkillCorner's open data, StatsBomb's and the DFL's.

## Status

The latest release is `goalside v0.5.0`. The package covers:

- **SkillCorner's open data** for 20 A-League matches (the Dynamic Events data, phases of play, match information, tracking, and body pose for two matches), in eleven table schemas, with functions for frames, coordinates, body orientation and movement, a clean-up for body pose, and plotting.
- **StatsBomb's open data** (competitions, match information and events), in five table schemas, added in `v0.3.0`.
- **A team's block** at one moment from its players' positions, for any provider, with a point's zone, its distance outside the players' convex hull and its position scaled onto a reference block, added in `v0.4.0`.
- **The DFL's open data** for seven Bundesliga and 2. Bundesliga matches (position data and match information), in five table schemas, added in `v0.5.0`.

Every schema is at version 1. Before 1.0, a minor release may change the Python API; a table's columns, types and meanings change only by adding a new schema version, listed in [CHANGELOG.md](CHANGELOG.md).

## Installing

`goalside` needs Python 3.12 or later. Install it from a clone of this repository with [uv](https://docs.astral.sh/uv/), a Python package and project manager:

```bash
git clone https://github.com/mrkthmpsn/get-goalside-code.git
cd get-goalside-code
uv sync
```

`uv sync` creates a virtual environment in `.venv/` with `goalside` and its development dependencies installed, and `uv run python` runs Python inside it. Plotting needs matplotlib, which `uv sync` installs as a development dependency; in another project, install the `plot` extra, `goalside[plot]`.

## The data directory

The loaders download each provider's files into a data directory and write the converted tables beside them, and the repository holds code only. The `goalside.data_dir()` function returns that directory, which is, in order of precedence:

1. a path passed to it, as `goalside.data_dir("path/to/data")`;
2. the `GOALSIDE_DATA_DIR` environment variable, if set and not empty;
3. `data/` under the current working directory.

Because of the last step, running from two different working directories downloads everything twice, which setting `GOALSIDE_DATA_DIR` to one fixed path avoids.

## Quick start

Load one match's information and Dynamic Events data, check them against their schema versions, and list the match's shots with the shooters' shirt numbers:

```python
import polars as pl

from goalside import data_dir
from goalside.schemas import validate
from goalside.skillcorner.dynamic_events import (
    convert_dynamic_events,
    download_dynamic_events,
    scan_dynamic_events,
)
from goalside.skillcorner.event_types import EndType
from goalside.skillcorner.match import convert_match, download_match, scan_match_players

download_match(1925299)
convert_match(1925299)
download_dynamic_events(1925299)
convert_dynamic_events(1925299)

tables = data_dir() / "skillcorner" / "tables"
print(validate(tables / "dynamic_events", "skillcorner.dynamic_events", 1))
print(validate(tables / "match_players", "skillcorner.match_players", 1))

in_match = pl.col("match_id") == 1925299
squad = scan_match_players().filter(in_match).select(pl.col("id").alias("player_id"), "number")
shots = (
    scan_dynamic_events()
    .filter(in_match & (pl.col("end_type").cast(pl.String) == EndType.SHOT.label))
    .join(squad, on="player_id")
    .select("frame_end", "player_name", "number", "team_shortname")
    .sort("frame_end")
    .collect()
)
print(shots)
```

The files download into the data directory, the tables are written beside them, and the `validate()` function raises if a table breaks its schema. [docs/recipes/](docs/recipes/README.md) has worked recipes, from joining the tables to sprints, team shape, body pose and animated clips.

## SkillCorner open data

Each data type has a download, a convert and a scan function, and the download is skipped when the file is already in the data directory. 

The `goalside.skillcorner.dynamic_events` and `goalside.skillcorner.phases_of_play` modules load the two CSVs, SkillCorner's Dynamic Events data and phases of play. The `goalside.skillcorner.match` module converts a match's `match.json` into four tables through its `download_match` and `convert_match` functions: 
- `skillcorner.matches` (score, teams, pitch size), 
- `skillcorner.match_periods` (each period's frames and the home team's direction of attack), 
- `skillcorner.match_players` (the squad), 
- `skillcorner.match_player_periods` (each player's time in each period).

Each of the four has a scan function.

The `goalside.skillcorner.tracking` module downloads a match's tracking (about 90–100 MB, from GitHub's LFS host) and streams it into `skillcorner.tracking`, one row per player per frame at 10 fps, and `skillcorner.tracking_frames`, one row per frame with the ball and possession, both partitioned by period. 

The `goalside.skillcorner.pose` module downloads the 309-frame body pose sample or a full match's archive (about 600 MB, from Hugging Face, checked against SkillCorner's manifest) and converts it, once the match's `match.json` is converted, into `skillcorner.pose` (one row per joint at 25 fps), `skillcorner.pose_frames` and `skillcorner.pose_players`, holding the players on the pitch. 

The convert functions write each table as Parquet files under the data directory, in `skillcorner/tables/<table>/`, with one folder per match (`match_id=1925299/`) and, for the tracking and pose tables, one per period inside it (`period=1/`); the scan functions read every match's files there as one table. Each table's columns are documented in [docs/schemas/](docs/schemas/), one page per schema version. [docs/skillcorner-data.md](docs/skillcorner-data.md) lists properties of SkillCorner's published data that change what an analysis of the tables finds, such as the 20 matches coming from two releases of 10 whose event positions agree with tracking to different degrees.

To convert a file from a local clone of SkillCorner's `opendata` repository, pass its path as `source`, as in `convert_dynamic_events(1925299, source="opendata/data/matches/1925299/1925299_dynamic_events.csv")`.

## StatsBomb open data

The `goalside.statsbomb` package loads StatsBomb's competitions, match information and events from its [`open-data`](https://github.com/hudl/open-data) repository. Each data type has a module with download, convert and scan functions:

- `goalside.statsbomb.competitions`: one file for the whole repository, converted into `statsbomb.competitions`, with one row per competition-season and the IDs that the matches functions take.
- `goalside.statsbomb.matches`: one file per competition-season, converted into `statsbomb.matches`.
- `goalside.statsbomb.events`: one file per match (about 3 MB, stored compressed at about 0.3 MB), converted into `statsbomb.events` (one row per event, of every type), `statsbomb.related_events` (the links between events) and `statsbomb.shot_freeze_frames` (players' positions at each shot).

This loads one match, joins each shot to the goalkeeper event it is linked to, and gives the time between the two:

```python
import polars as pl

from goalside.statsbomb.event_types import EventType
from goalside.statsbomb.events import (
    convert_events,
    download_events,
    scan_events,
    scan_related_events,
)

download_events(3749079)
convert_events(3749079)

in_match = pl.col("match_id") == 3749079
events = scan_events().filter(in_match)
shots = events.filter(pl.col("type_id") == EventType.SHOT.id).select(
    pl.col("id").alias("event_id"), "player_name", "shot_outcome_name", "shot_end_location_z", "timestamp"
)
keeper_events = events.filter(pl.col("type_id") == EventType.GOALKEEPER.id).select(
    pl.col("id").alias("related_event_id"), pl.col("timestamp").alias("keeper_timestamp")
)
shots_to_keeper = (
    shots.join(scan_related_events().filter(in_match), on="event_id")
    .join(keeper_events, on="related_event_id")
    .with_columns((pl.col("keeper_timestamp") - pl.col("timestamp")).alias("time_to_keeper"))
    .collect()
)
print(shots_to_keeper)
```

StatsBomb updates its published files, so `goalside` downloads from one fixed commit of the repository, `OPEN_DATA_COMMIT` in `goalside.statsbomb.constants`, and a `goalside` version therefore fixes the data as well as the code. Pass another commit's full SHA as `commit` to use that one. The files go into `statsbomb/source/<commit>/` under the data directory, the tables into `statsbomb/tables/`, and each table's Parquet footer names the commit. [docs/statsbomb-data.md](docs/statsbomb-data.md) lists properties of the published data that change what an analysis finds, such as a deflected shot's `duration` usually stopping at the block.

Line-ups, managers and StatsBomb 360 data are not loaded.

## DFL open data

The `goalside.dfl` package converts the IDSSE dataset, the Deutsche Fußball Liga's official position data and match information for seven matches of the 2022/23 Bundesliga and 2. Bundesliga, published on [figshare](https://doi.org/10.6084/m9.figshare.28196177) with the data descriptor Bassek et al. (2025). figshare's download host refuses scripts, so there is no download function: download the 21 files from the figshare page by hand and put them, under their published names, in `dfl/source/` under the data directory, or pass their folder to a converter as `source`. Match IDs are the DFL's, such as `"DFL-MAT-J03WOH"`.

- `goalside.dfl.match_information`: a match's match information XML (about 12 KB), converted into `dfl.matches` (competition, kick-off, result, stadium, weather and each half's gross and net time), `dfl.match_teams`, `dfl.match_players` (the squad, with each player's `PlayingPosition`) and `dfl.match_referees`.
- `goalside.dfl.positions`: a match's positions XML (349–419 MB), streamed into `dfl.positions`, one row per object per frame at 25 fps for every player on the pitch, the ball, and in the two Bundesliga matches the referee and both assistants. It takes about 30 seconds per match and writes about 30 MB.

Columns keep the DFL's attribute names as published (`N` the frame, `T` its time, `X`, `Y`, `D`, `S`, `A`, `M`, `BallPossession`), and the ball's `Z`, `BallPossession` and `BallStatus` are null on other objects' rows. This converts one match and gives each player's first and last frame in each half, which is when they came on and when they went off, were sent off or the half ended:

```py
import polars as pl

from goalside.dfl.match_information import convert_match_information, scan_match_players
from goalside.dfl.positions import convert_positions, scan_positions

match_id = "DFL-MAT-J03WOH"
convert_match_information(match_id)
convert_positions(match_id)  # about 30 seconds

in_match = pl.col("match_id") == match_id
squad = scan_match_players().filter(in_match).select("PersonId", "Shortname", "TeamId")
time_on_pitch = (
    scan_positions()
    .filter(in_match)
    .group_by("GameSection", "PersonId")
    .agg(pl.col("N").min().alias("first_N"), pl.col("N").max().alias("last_N"))
    .join(squad, on="PersonId")
    .sort("GameSection", "TeamId", "first_N")
    .collect()
)
print(time_on_pitch)
```

The events files are left for a later version. [docs/dfl-data.md](docs/dfl-data.md) lists properties of the published data that change what an analysis finds, such as players' positions jumping tens of metres in a frame in the five 2. Bundesliga matches.

## Frames and coordinates

This section and the two after it cover SkillCorner's tables. SkillCorner numbers tracking, Dynamic Events and phases of play frames at 10 fps and body pose frames at 25 fps. The `pose_frame` and `tracking_frame` functions in `goalside.skillcorner.frames` convert between the two, and its `pose_tracking_rows` function keeps the rows of a tracking table at the instants that have a pose frame, every 200 ms. 

Positions are in metres from the centre spot, with x along the length of the pitch and y across it, as SkillCorner's [opendata README](https://github.com/SkillCorner/opendata) describes in its Tracking Data Description. The Dynamic Events and phases of play data give positions as if the acting team always attacks towards positive x, while tracking and pose use one set of coordinates for the whole match; the `to_pitch_frame` function converts a scan of `skillcorner.dynamic_events` into tracking's frame, as `to_pitch_frame(events, DYNAMIC_EVENTS_COORDINATES)`, and with `PHASES_OF_PLAY_COORDINATES` it does the same for phases. The stored tables keep SkillCorner's own frames. 

The `goalside.skillcorner.facing` module gives the way a player's hips, shoulders or head face and the angle between two directions (`angle_between`), turns body poses into a frame centred on the player's hips, with the player facing the positive x direction, and mirrors them left to right. The `with_movement(tracking)` function in `goalside.skillcorner.movement` adds each player's `speed` (m/s), `direction` (radians from the positive x direction), `acceleration` (the rate of change of speed, m/s²) and `turn_rate` (rad/s, positive towards the player's right) to tracking rows, with the definitions in the module's docstring. Every angle in the package is measured clockwise from the positive x direction, as seen with positive y drawn upwards, as mplsoccer draws SkillCorner's pitch, and a positive turn is clockwise, towards the player's own right.

## Cleaning body pose

SkillCorner's body pose is estimated from broadcast video one frame at a time, so joints jitter between frames, bones change length, and a few joints are far out. The `goalside.skillcorner.clean` module cleans one player's pose at a time, in a fixed order: it drops collapsed frames and glitches (joints whose movement between frames is far outside the normal range), fills gaps of up to 2 frames, fits each bone to the player's usual length, and smooths each joint with a Savitzky–Golay fit over 5 frames. `WORKING_METHOD` holds those settings, and `CleanMethod` holds every setting for variants. This cleans the 309-frame pose sample (about 2 MB) from match 1925299, whose `match.json` the quick start converts:

```python
import polars as pl

from goalside.skillcorner.clean import WORKING_METHOD, BoneSource, clean_pose, player_poses, usual_bone_lengths
from goalside.skillcorner.pose import convert_pose, download_pose_sample, scan_pose

sample = download_pose_sample()
convert_pose(1925299, source=sample)

poses = player_poses(scan_pose().filter(pl.col("match_id") == 1925299))
for player_id in {pose.player_id for pose in poses}:
    match_poses = [pose for pose in poses if pose.player_id == player_id]
    lengths, _ = usual_bone_lengths(BoneSource("all"), match_poses)
    cleaned = [clean_pose(pose, WORKING_METHOD, lengths=lengths) for pose in match_poses]
```

The example takes each player's usual bone lengths from the sample. For a full match, take them from the whole match: download its pose with `download_pose_match(1925299)` (about 600 MB) and convert it with `convert_pose(1925299)`. Both write to the match's partition of the pose tables, so converting one replaces the other. A match's pose is about 45 million rows, so filter the scan to the players and frames needed first. Each cleaned pose's `status` array says, per joint and frame, whether the position is as published, smoothed, filled across a gap, dropped or missing.

## Plotting

The `goalside.skillcorner.plot` module draws with matplotlib, which the `plot` extra installs: `pip install goalside[plot]`, or `uv sync --extra plot` from a clone.

- `plot_snapshot(joints)` draws one player-frame of `skillcorner.pose` as a 3D skeleton beside two projections, with the player's left and right sides in different colours.
- `plot_sequence(window, labels)` draws a window of poses in the facing frame as small multiples, a side view above a top view per frame.
- `plot_tracking_frame(ax, players, styles)` draws one frame's players and ball in each team's kit colours, with players whose positions SkillCorner estimated drawn faded with a dashed edge; `player_styles(match, match_players)` takes the colours and shirt numbers from the match tables.
- `plot_events(ax, events)` draws events as arrows, once `to_pitch_frame` has put them in tracking's frame.
- `animate_tracking(ax, frames, players, styles)` animates a run of tracking frames, saved with `.save("clip.gif", writer="pillow", fps=10)`, or as `.mp4` where ffmpeg is installed.

The tracking and event plots draw onto any matplotlib axes in SkillCorner's pitch coordinates, metres from the centre spot. [mplsoccer](https://mplsoccer.readthedocs.io/) draws a pitch in those coordinates, sized from the match's row of `skillcorner.matches`, and is installed separately (`pip install mplsoccer`):

```python
import polars as pl
from mplsoccer import Pitch

from goalside.skillcorner.match import scan_matches

match = scan_matches().filter(pl.col("match_id") == 1925299).collect().row(0, named=True)
pitch = Pitch(
    pitch_type="skillcorner",
    pitch_length=match["pitch_length"],
    pitch_width=match["pitch_width"],
)
figure, ax = pitch.draw()
```

## A team's block

The `goalside.block` module draws a team's block at one moment from its players' positions, and places a point, such as where an event happened, against it. Positions are x and y in metres from the centre spot with the team's own goal at negative x, so any provider's positions can be used once they are turned that way; SkillCorner's tracking positions are turned by negating both x and y in the periods in which the team attacks right to left.

The `team_block` function gives the block's defensive line, midpoint and front line along the pitch and its right and left sides across it. By default (`definition="simple"`) the defensive line is halfway between the two deepest players, the front line halfway between the two furthest forward, the midpoint halfway between those two lines, and each side halfway between the two widest players on that side; `definition="outermost"` puts the lines and sides at the single deepest, furthest forward and widest players. The `zone` function says which of four zones along the pitch and three across it a point is in, `distance_outside` gives its distance in metres outside the convex hull of the players, 0 inside it, and `scaled` moves it onto a reference block, such as the median block over many moments, keeping its share of the way between the markers either side of it (the goal lines, the block's lines and sides, and the touchlines of a 105 by 68 m pitch unless another size is given). This places a point against a team in a 4-4-2:

```python
import numpy as np

from goalside.block import ACROSS_ZONES, ALONG_ZONES, Block, distance_outside, scaled, team_block, zone

positions = np.array([
    [-30.0, -25.0], [-32.0, -8.0], [-31.0, 8.0], [-29.0, 24.0],
    [-15.0, -20.0], [-17.0, -6.0], [-16.0, 6.0], [-14.0, 21.0],
    [0.0, -5.0], [2.0, 6.0],
])
block = team_block(positions)
print(block)  # lines at -31.5, -15.25 and 1.0, sides at -22.5 and 22.5

event_zone = zone(-22.0, 28.0, block)
print(ALONG_ZONES[event_zone.along], ACROSS_ZONES[event_zone.across])  # back half, left of the block
print(distance_outside(-22.0, 28.0, positions))  # about 5.3 m
print(scaled(-22.0, 28.0, block, Block(-35.0, -20.0, -5.0, -24.0, 24.0)))  # about (-26.2, 28.8)
```

## Crediting the data

SkillCorner's open data belongs to SkillCorner, and SkillCorner must be credited in anything published from it, such as a chart, a paper or a post.

StatsBomb's open data belongs to StatsBomb, and its [user agreement](https://github.com/hudl/open-data/blob/master/LICENSE.pdf) requires published analysis to credit StatsBomb and use its logo, which is in the media pack linked from the `open-data` README. It also bars passing the data on to others, which includes converted tables, and commercial use of the data or analysis derived from it.

The DFL's open data is published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with the DFL's authorisation, which requires anything shared or published from it, converted tables included, to credit the DFL and the dataset and to say what was changed. The dataset's authors ask for its data descriptor to be cited: Bassek et al., "An integrated dataset of spatiotemporal and event data in elite soccer", *Scientific Data* 12, 195 (2025), [doi:10.1038/s41597-025-04505-y](https://doi.org/10.1038/s41597-025-04505-y).

This repository's licence covers its code only.

## Licence

The code is released under the MIT licence; see [LICENSE](LICENSE). [NOTICE](NOTICE) says what the licence covers.

## Contributing

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers setting up, running the tests, what counts as a breaking change to a table, and the code conventions.

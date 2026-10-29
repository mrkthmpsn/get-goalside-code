<!-- needs: tracking -->
# 4. Team shape by phase

This recipe measures how wide and how long each team in match 1925299 is during its build-up phases, from its players' positions in tracking. Phases of play (`skillcorner.phases_of_play`) are SkillCorner's division of a match into stretches of one team's possession, each with a type such as `build_up` or `create`. The recipe needs the match's tracking, about 100 MB, converted as in [recipe 2](2-on-the-pitch.md).

The recipe joins every tracking row to the build-up phase it falls in, by frame, keeping the players of the team in possession. A team's width at a frame is the distance between its two players furthest apart across the pitch (`y`), and its length the same along the pitch (`x`), both in metres. The tracking includes the players outside the camera's view at their estimated positions, and frames that list no players drop out of the join.

```python
import polars as pl

from goalside.skillcorner.event_types import PhaseType
from goalside.skillcorner.match import scan_match_players, scan_matches
from goalside.skillcorner.phases_of_play import scan_phases_of_play
from goalside.skillcorner.tracking import scan_tracking

in_match = pl.col("match_id") == 1925299
is_build_up = pl.col("team_in_possession_phase_type").cast(pl.String) == PhaseType.BUILD_UP.label
build_ups = (
    scan_phases_of_play().filter(in_match & is_build_up)
    .select(
        "index", "frame_start", "frame_end", "team_in_possession_id",
        "team_in_possession_width_start", "team_in_possession_length_start",
    )
    .collect()
)
teams = scan_match_players().filter(in_match).select(pl.col("id").alias("player_id"), "team_id")
teams = teams.collect()
tracking = scan_tracking().filter(in_match).collect().join(teams, on="player_id")

in_build_up = tracking.join_where(
    build_ups,
    pl.col("frame").is_between(pl.col("frame_start"), pl.col("frame_end")),
    pl.col("team_id") == pl.col("team_in_possession_id"),
)
shape = in_build_up.group_by("index", "team_id", "frame").agg(
    width=pl.col("y").max() - pl.col("y").min(),
    length=pl.col("x").max() - pl.col("x").min(),
)

match = scan_matches().filter(in_match).collect().row(0, named=True)
names = pl.DataFrame({
    "team_id": [match["home_team_id"], match["away_team_id"]],
    "team": [match["home_team_short_name"], match["away_team_short_name"]],
})
by_team = (
    shape.group_by("team_id")
    .agg(
        phases=pl.col("index").n_unique(),
        width_m=pl.col("width").median(),
        length_m=pl.col("length").median(),
    )
    .join(names, on="team_id")
)
print(by_team)

at_start = shape.sort("frame").group_by("index").first().join(build_ups, on="index")
differences = at_start.select(
    width=(pl.col("width") - pl.col("team_in_possession_width_start")).abs().median(),
    length=(pl.col("length") - pl.col("team_in_possession_length_start")).abs().median(),
)
print(differences)
```

In match 1925299 Brisbane built up wider than Perth, with a median width of 55 m across their 28 build-up phases against Perth's 45 m across 38, at similar median lengths of 50 m and 47 m.

The second table compares the measure with SkillCorner's own, `team_in_possession_width_start` and `team_in_possession_length_start`, at the first frame of each build-up phase. The median differences are 0.31 m in width and 0.35 m in length. The two agree only when the goalkeeper is included, so SkillCorner's measure includes the goalkeeper; without the goalkeeper, the length is 13.6 m shorter at the median.

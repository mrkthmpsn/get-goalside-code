<!-- needs: tracking -->
# 3. Top speed and sprints

These recipes measure how fast the players in match 1925299 ran, from `with_movement`, which adds each player's speed at every tracking frame from their positions one frame either side. Speeds are in metres per second, and multiplying by 3.6 converts them to kilometres per hour, since an hour has 3,600 seconds and a kilometre 1,000 metres. They need the match's tracking, about 100 MB, converted as in [recipe 2](2-on-the-pitch.md), and use only the frames at which the camera detected the player (`is_detected` true), because the positions outside the camera's view are SkillCorner's estimates. A detected frame's speed can still come from an estimated position one frame either side, where the player was at the edge of the view.

## Top speed

Each frame's speed comes from two positions 0.2 s apart, and each position carries a few centimetres of error, which the division by 0.2 s turns into an error of a few tenths of a metre per second in the speed. Over a match a player has tens of thousands of frames, and the single highest speed among them is the frame where that error happened to add the most, so the maximum sits above the player's real top speed. Averaging over a second, ten consecutive frames, averages the errors out. This recipe takes each player's fastest one-second average over detected frames, kept only where the ten rows are ten consecutive frames of the tracking (`frames_spanned == 9`). SkillCorner's own physical data uses a related measure, PSV99, the 99th percentile of a player's speed, which also sets the highest values aside.

```python
import polars as pl

from goalside.skillcorner.match import scan_match_players
from goalside.skillcorner.movement import with_movement
from goalside.skillcorner.tracking import scan_tracking

in_match = pl.col("match_id") == 1925299
squad = scan_match_players().filter(in_match).select(
    pl.col("id").alias("player_id"), "short_name", "player_role_name"
).collect()

speeds = (
    with_movement(scan_tracking().filter(in_match))
    .sort("player_id", "frame")
    .with_columns(detected_speed=pl.when("is_detected").then("speed"))
    .with_columns(
        one_second=pl.col("detected_speed").rolling_mean(10).over("player_id"),
        frames_spanned=(pl.col("frame") - pl.col("frame").shift(9)).over("player_id"),
    )
    .with_columns(one_second=pl.when(pl.col("frames_spanned") == 9).then("one_second"))
    .collect()
)
top = (
    speeds.group_by("player_id")
    .agg(
        single_frame_km_h=pl.col("detected_speed").max() * 3.6,
        one_second_km_h=pl.col("one_second").max() * 3.6,
    )
    .join(squad, on="player_id")
    .sort("one_second_km_h", descending=True)
)
print(top.head(5))
```

The fastest single frame in the match reaches 43 km/h, for J. Risdon, a right back, whose fastest second is 32 km/h. By fastest second, A. Burke-Gilroy is quickest at 34.3 km/h, ahead of Walid Shour at 33.8 km/h.

## Sprints

A sprint here is a run of at least ten consecutive detected frames, one second at 10 fps, every one of them above 25 km/h. Research on team sports has no single definition of a sprint ([Sweeting and colleagues' 2017 review](https://doi.org/10.3389/fphys.2017.00432) found none even within one sport), and this recipe takes the most common minimum duration among the studies that set one, 1 s, which Dwyer and Gabbett's 2012 definition for GPS data and Wyscout's physical metrics also use. The 25 km/h threshold is where SkillCorner's Dynamic Events data start their `sprinting` speed band; football research mostly uses 25.2 km/h (7 m/s). SkillCorner's own physical data counts a sprint from 0.7 s above 25 km/h, so its counts run higher than this recipe's. The minimum duration leaves out single frames whose speed crosses the threshold through position error alone. Because every frame must be above 25 km/h, a sprint with a dip below it counts as two runs, or as none if neither part lasts a second. The recipe numbers each player's runs of fast frames, starting a new run wherever the player switches between fast and not fast or a frame is missing, and keeps the runs of ten frames or more.

```python
import polars as pl

from goalside.skillcorner.match import scan_match_players
from goalside.skillcorner.movement import with_movement
from goalside.skillcorner.tracking import scan_tracking

SPRINT_KM_H = 25
# 1 s at 10 fps.
SPRINT_MIN_FRAMES = 10
in_match = pl.col("match_id") == 1925299
squad = scan_match_players().filter(in_match).select(pl.col("id").alias("player_id"), "short_name")
squad = squad.collect()

fast = (
    with_movement(scan_tracking().filter(in_match))
    .sort("player_id", "frame")
    .with_columns(fast=pl.col("is_detected") & (pl.col("speed") * 3.6 > SPRINT_KM_H))
    .with_columns(
        new_run=(pl.col("fast") != pl.col("fast").shift(1)).over("player_id")
        | (pl.col("frame").diff().over("player_id") != 1),
    )
    .with_columns(run=pl.col("new_run").fill_null(True).cum_sum().over("player_id"))
    .collect()
)
sprints = (
    fast.filter("fast")
    .group_by("player_id", "run")
    .agg(frames=pl.len(), top_km_h=pl.col("speed").max() * 3.6)
    .filter(pl.col("frames") >= SPRINT_MIN_FRAMES)
)
counts = sprints.group_by("player_id").agg(sprints=pl.len()).join(squad, on="player_id")
print(counts.sort("sprints", descending=True).head(5))
```

R. Warland, a left back, made the most sprints in match 1925299, nine, followed by K. Jelacic, a winger, with eight.

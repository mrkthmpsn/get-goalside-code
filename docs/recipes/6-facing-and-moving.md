<!-- needs: pose -->
# 6. Facing and moving

These recipes compare the way players in match 1925299 face with the way they move. The `with_movement` function gives the direction a player's position is moving (`direction`), and the `facing_angle` function gives the direction a player faces, from body pose, taken from one of three parts of the body: the hips, from the line between the two hip joints; the shoulders, from the line between the shoulders; or the head, from the line between the ears. A player's hips, shoulders and head can each face a different way, since a player can run one way with their shoulders turned or look over a shoulder. All of these are angles measured clockwise from the positive x direction, along the length of the pitch, so the difference between two of them is how far one is turned from the other: between `direction` and the hips, about 0° when running forwards, 90° when side-stepping and 180° when backpedalling.

The recipes need the match's tracking (about 100 MB) and its full body pose (a 600 MB archive, about 45 million joint rows once converted), converted with `download_tracking` and `convert_tracking`, then `download_pose_match` and `convert_pose`, after the steps in [Load a match](1-working-with-the-tables.md#load-a-match).

## Moving against the way you face

Pose and tracking are compared at the instants they share, every fifth pose frame. The `joint_arrays` function turns those pose frames into arrays for `facing_angle`, and the `pose_tracking_rows` function gives each tracking row the pose frame at the same instant, which the two tables are joined on. The `angle_between` function returns the difference from one direction to another in radians (e.g. direction of travel from hip direction), from −π up to π, and `.abs().degrees()` turns it into degrees.

NB: `direction` is null below 1 m/s, where a slow player's direction of movement is mostly noise, so this recipe compares only moving players.

```python
import polars as pl

from goalside.skillcorner.facing import angle_between, facing_angle, joint_arrays
from goalside.skillcorner.frames import pose_tracking_rows
from goalside.skillcorner.movement import with_movement
from goalside.skillcorner.pose import scan_pose
from goalside.skillcorner.tracking import scan_tracking

in_match = pl.col("match_id") == 1925299

# Pose frames that coincide with a tracking frame: every fifth, every 200 ms.
paired_pose = scan_pose().filter(in_match & (pl.col("frame") % 5 == 0))
arrays = joint_arrays(paired_pose)
facing = arrays.keys.with_columns(
    hips=facing_angle(arrays.points, "hips"),
    shoulders=facing_angle(arrays.points, "shoulders"),
    head=facing_angle(arrays.points, "head"),
)

movement = (
    pose_tracking_rows(with_movement(scan_tracking().filter(in_match)))
    .filter("is_detected")
    .select(
        "period",
        pl.col("frame").alias("tracking_frame"),
        pl.col("pose_frame").alias("frame"),
        "player_id",
        "speed",
        "direction",
    )
    .collect()
)
paired = facing.join(movement, on=["period", "frame", "player_id"]).with_columns(
    hips_turn=angle_between(pl.col("direction"), pl.col("hips")).abs().degrees(),
    shoulders_turn=angle_between(pl.col("direction"), pl.col("shoulders")).abs().degrees(),
    head_turn=angle_between(pl.col("direction"), pl.col("head")).abs().degrees(),
)

band = (
    pl.when(pl.col("speed") < 2).then(pl.lit("1-2 m/s"))
    .when(pl.col("speed") < 4).then(pl.lit("2-4 m/s"))
    .when(pl.col("speed") < 6).then(pl.lit("4-6 m/s"))
    .otherwise(pl.lit("6+ m/s"))
)
by_speed = (
    paired.drop_nulls("direction")
    .group_by(band.alias("speed"))
    .agg(
        frames=pl.len(),
        hips_backwards=(pl.col("hips_turn") > 90).mean(),
        shoulders_backwards=(pl.col("shoulders_turn") > 90).mean(),
        head_backwards=(pl.col("head_turn") > 90).mean(),
    )
    .sort("speed")
)
print(by_speed)
```

Each `_backwards` column is the share of frames in which the player's movement is more than 90° different from the way that part of the body is facing. 

Unsurprisingly, players move backwards less often at high speeds, by any of the three metrics: judged based on hip direction, 16% of frames at 1–2 m/s and 0.2% above 6 m/s. The shoulders give almost the same shares as the hips, and the head gives more at every speed, 19% at 1–2 m/s and 1.1% above 6 m/s, since a player can look away from the way they run.

## Sideways and backwards

This recipe continues from the one above and measures how far each player moved sideways and backwards, taking the way they move relative to their hips: forwards within 45° of the way the hips face, backwards more than 135° from it, and sideways in between. We can also work out the distance covered in each state.

Because players spend a different amount of time being detected by the body pose data, the recipe compares players by metres per minute of that coverage, among those with at least ten minutes of it. It then pulls out the backpedals, the runs of consecutive instants in which a player moves backwards, with their length in metres and the tracking frame each starts at, which [an animated clip](2-on-the-pitch.md#an-animated-clip) can draw.

```python
from goalside.skillcorner.match import scan_match_players

squad = scan_match_players().filter(in_match).select(
    pl.col("id").alias("player_id"), "short_name", "player_role_name"
).collect()

# The time from one paired instant to the next, five pose frames on.
INSTANT_S = 0.2
way = (
    pl.when(pl.col("hips_turn") < 45).then(pl.lit("forwards"))
    .when(pl.col("hips_turn") > 135).then(pl.lit("backwards"))
    .when(pl.col("hips_turn").is_not_null()).then(pl.lit("sideways"))
)
ways = paired.with_columns(way=way, metres=pl.col("speed") * INSTANT_S)

by_way = (
    ways.drop_nulls("way")
    .group_by("way")
    .agg(metres=pl.col("metres").sum())
    .with_columns(share=pl.col("metres") / pl.col("metres").sum())
    .sort("way")
)
print(by_way)

is_sideways = pl.col("way") == "sideways"
is_backwards = pl.col("way") == "backwards"
by_player = (
    ways.group_by("player_id")
    .agg(
        minutes=pl.len() * INSTANT_S / 60,
        sideways_m=pl.col("metres").filter(is_sideways).sum(),
        backwards_m=pl.col("metres").filter(is_backwards).sum(),
    )
    .filter(pl.col("minutes") >= 10)
    .with_columns(
        sideways_m_per_minute=pl.col("sideways_m") / pl.col("minutes"),
        backwards_m_per_minute=pl.col("backwards_m") / pl.col("minutes"),
    )
    .join(squad, on="player_id")
    .sort("backwards_m_per_minute", descending=True)
)
print(by_player.head(8))

# A new run starts where a player starts or stops moving backwards, or after a gap in their pose.
backwards = ways.sort("player_id", "frame").with_columns(backwards=is_backwards.fill_null(False))
changed = (pl.col("backwards") != pl.col("backwards").shift(1)).over("player_id")
gap = pl.col("frame").diff().over("player_id") != 5
backpedals = (
    backwards.with_columns(run=(changed | gap).fill_null(True).cum_sum().over("player_id"))
    .filter("backwards")
    .group_by("player_id", "run")
    .agg(
        period=pl.col("period").first(),
        tracking_frame=pl.col("tracking_frame").min(),
        seconds=pl.len() * INSTANT_S,
        metres=pl.col("metres").sum(),
    )
    .join(squad, on="player_id")
    .sort("metres", descending=True)
)
print(backpedals.select("short_name", "player_role_name", "period", "tracking_frame", "seconds", "metres").head(5))
```

Of the distance players covered at 1 m/s or more with a resolved pose, 85% was forwards, 10% sideways and 4% backwards. 

The centre-backs covered the most ground backwards: L. Herrington 17.8 m per minute of coverage, H. Bility 15.6 and A. Lebib 15.2. Sideways distances are larger, 9 to 28 m per minute among these eight players, and J. Risdon, a right back, is the one of them who moves as far backwards as sideways, about 9 m per minute of each. The longest backpedal is R. Warland's: 35 m over 8.6 s in the second half (from tracking frame 32,028) and the five longest are all by defenders, between 24m and 35m in length. 
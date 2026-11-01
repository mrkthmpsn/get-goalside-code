<!-- needs: pose -->
# 7. Similar moments

This recipe searches match 1925299's body pose for the moments when a player's body was shaped most like J. Brazete's as he shot, event `8_871`, and checks the Dynamic Events data for what those players were doing. The Dynamic Events data record what happened with the ball, and body pose records the shape of every player's body 25 times a second, so a search of the pose finds moments by how players moved, such as the times players shaped to strike the ball as in a chosen shot, or examples of one movement across many players to compare. Whether the closest poses fall on passes and shots shows whether the search finds kicks at all.

The recipe needs the match's full body pose (a 600 MB archive, about 45 million joint rows once converted) and its Dynamic Events data, converted with `download_pose_match` and `convert_pose` after the steps in [Load a match](1-working-with-the-tables.md#load-a-match).

Two poses are compared once each is in its own facing frame, with the point between the hips at the origin and the hips facing the positive x direction, so where each player stood and which way they faced make no difference. The distance between two poses is the mean distance between their matching joints, in metres. The `mirror` function swaps a pose's left and right sides, so each pose is also compared mirrored, which pairs its left knee with the shooter's right, and the closer of the two counts. The search runs over every fifth pose frame, five a second, and skips the shooter's own frames within two seconds of the shot. A moment lasts several frames, so each moment's closest frame is kept and any frame of the same player's within five seconds of it is dropped.

```python
import numpy as np
import polars as pl

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.event_types import EventType
from goalside.skillcorner.facing import (
    JOINT_INDEX,
    facing_angle,
    joint_arrays,
    mirror,
    to_facing_frame,
)
from goalside.skillcorner.frames import pose_frame, tracking_frame
from goalside.skillcorner.match import scan_match_players
from goalside.skillcorner.pose import scan_pose

in_match = pl.col("match_id") == 1925299
is_shot = in_match & (pl.col("event_id") == "8_871")
shot = scan_dynamic_events().filter(is_shot).collect().row(0, named=True)
shot_frame = pose_frame(shot["frame_end"])


def in_facing_frame(points):
    """Poses centred on their midHip and turned so their hips face positive x."""
    origins = points[..., JOINT_INDEX["midHip"], :2]
    return to_facing_frame(points, origins, facing_angle(points))


is_shooter = pl.col("player_id") == shot["player_id"]
shooter_rows = scan_pose().filter(in_match & (pl.col("frame") == shot_frame) & is_shooter)
shooter = in_facing_frame(joint_arrays(shooter_rows).points[0])

# 306,569 poses, each array of them about 210 MB.
arrays = joint_arrays(scan_pose().filter(in_match & (pl.col("frame") % 5 == 0)))
poses = in_facing_frame(arrays.points)
as_is = np.linalg.norm(poses - shooter, axis=-1).mean(axis=-1)
mirrored = np.linalg.norm(mirror(poses) - shooter, axis=-1).mean(axis=-1)

# Each player's tracking frames within 0.3 s of the end of one of their possessions.
possessions = scan_dynamic_events().filter(
    in_match & (pl.col("event_type") == EventType.PLAYER_POSSESSION.label)
)
possession_ends = (
    possessions.select(
        "player_id",
        "event_id",
        "end_type",
        tracking_frame=pl.int_ranges(pl.col("frame_end") - 3, pl.col("frame_end") + 4),
    )
    .explode("tracking_frame")
    .unique(["player_id", "tracking_frame"])
    .collect()
)

near_shot = is_shooter & ((pl.col("frame") - shot_frame).abs() < 50)
candidates = (
    arrays.keys.with_columns(
        distance=np.minimum(as_is, mirrored),
        mirrored=mirrored < as_is,
        tracking_frame=tracking_frame(pl.col("frame")),
    )
    .filter(~near_shot)
    .join(possession_ends, on=["player_id", "tracking_frame"], how="left")
    .sort("distance")
)

closest = []
for candidate in candidates.head(2000).iter_rows(named=True):
    same_moment = any(
        candidate["player_id"] == moment["player_id"]
        and abs(candidate["frame"] - moment["frame"]) <= 125
        for moment in closest
    )
    if not same_moment:
        closest.append(candidate)
    if len(closest) == 15:
        break

squad = scan_match_players().filter(in_match).select(
    pl.col("id").alias("player_id"), "short_name"
).collect()
moments = pl.DataFrame(closest).join(squad, on="player_id", how="left", maintain_order="left")
pl.Config.set_tbl_rows(len(moments))
print(moments.select("short_name", "period", "frame", "distance", "mirrored", "event_id", "end_type"))
print(
    candidates.select(
        median_distance=pl.col("distance").median(),
        at_possession_end=pl.col("event_id").is_not_null().mean(),
    )
)
```

The 15 closest moments are 0.11 to 0.17 m from the shooter's pose per joint, against a median of 0.35 m over every player-frame searched. Five of them fall within 0.3 s of the end of the player's own possession: passes by C. Cook, L. Herrington and K. Jelacic, and shots by A. Zimarino and D. Williams, whose pose matches only once mirrored, with his left and right sides swapped relative to the shooter's. Of all the player-frames searched, 1.1% fall that close to a possession's end, so the share of the closest poses that fall at a possession's end, a third, is about thirty times the share among all of them. The other ten moments fall at no possession's end, and [An animated clip](2-on-the-pitch.md#an-animated-clip) and [A shot in body pose](5-body-pose.md#a-shot-in-body-pose) draw any of them, from its `tracking_frame` or pose `frame`, to see what the player was doing.

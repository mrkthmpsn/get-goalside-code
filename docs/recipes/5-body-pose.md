<!-- needs: pose-sample -->
# 5. Body pose

These recipes use SkillCorner's body pose, which gives 29 joints for each player on the pitch 25 times a second, each with `x`, `y` and `z` in metres. They run on the 309-frame pose sample from match 1925299, about 2 MB, which covers 12 seconds of the second half including a shot. Drawing needs the `plot` extra (`pip install goalside[plot]`).

SkillCorner's pose files list every player who has played in the match at every frame, including substitutes before they come on. The `convert_pose` function keeps only the players on the pitch at each frame, using the periods each player played from `match.json`, so `match.json` is converted before the pose. The recipes below also look at one Dynamic Events record, a shot, so the Dynamic Events data are converted too.

```python
from goalside.skillcorner.dynamic_events import convert_dynamic_events, download_dynamic_events
from goalside.skillcorner.match import convert_match, download_match
from goalside.skillcorner.pose import convert_pose, download_pose_sample

download_match(1925299)
convert_match(1925299)
download_dynamic_events(1925299)
convert_dynamic_events(1925299)
sample = download_pose_sample()
convert_pose(1925299, source=sample)
```

The full match's pose, about 600 MB, is downloaded with `download_pose_match(1925299)` and converted the same way, replacing the sample's partition.

## A shot in body pose

J. Brazete's possession, event `8_871`, ends in a shot at tracking frame 49,907, which falls inside the sample. The `pose_frame` function converts that tracking frame to the pose frame at the same instant, and the `pose_window` function reads his joints for six pose frames either side. The snapshot draws him at the moment of the shot, with the ball. The sequence draws every frame from one fixed viewpoint, set by his body at the moment of the shot: the point between his hips is the origin, and the direction his hips faced is drawn as forwards, to the right. Because the viewpoint stays fixed, his movement from frame to frame shows as movement across the panels.

```python
import numpy as np
import polars as pl

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.facing import JOINT_INDEX, facing_angle, joint_arrays, to_facing_frame
from goalside.skillcorner.frames import pose_frame
from goalside.skillcorner.plot import plot_sequence, plot_snapshot
from goalside.skillcorner.pose import pose_window, scan_pose_frames

in_match = pl.col("match_id") == 1925299
is_shot = in_match & (pl.col("event_id") == "8_871")
shot = scan_dynamic_events().filter(is_shot).collect().row(0, named=True)
shot_frame = pose_frame(shot["frame_end"])
window = pose_window(1925299, shot["player_id"], shot_frame - 6, shot_frame + 6)

at_shot = window.filter(pl.col("frame") == shot_frame).with_columns(pl.col("joint").cast(pl.String))
ball_columns = ("ball_data_x", "ball_data_y", "ball_data_z")
ball_rows = scan_pose_frames().filter(in_match & (pl.col("frame") == shot_frame)).select(ball_columns)
ball = ball_rows.collect().row(0)
snapshot = plot_snapshot(at_shot, ball=ball, title=f"{shot['player_name']} shooting")
snapshot.savefig("shot-snapshot.png", dpi=120)

arrays = joint_arrays(window)
frames = arrays.keys["frame"].to_list()
shown = list(range(0, len(frames), 2))
at_shot_index = frames.index(shot_frame)
origin = arrays.points[at_shot_index, JOINT_INDEX["midHip"], :2]
heading = facing_angle(arrays.points[at_shot_index])
origins = np.broadcast_to(origin, (len(shown), 2))
headings = np.full(len(shown), heading)
facing = to_facing_frame(arrays.points[shown], origins, headings)
labels = [f"{(frames[i] - shot_frame) * 0.04:+.2f} s" for i in shown]
title = f"{shot['player_name']}'s shot, seen from his facing at the shot"
sequence = plot_sequence(facing, labels, title=title)
sequence.savefig("shot-sequence.png", dpi=120)
```

![J. Brazete at the moment of the shot, as a 3D skeleton beside two projections, with the ball](images/shot-snapshot.png)

![J. Brazete's shot, from 0.24 s before to 0.24 s after, side and top views](images/shot-sequence.png)

*Data: SkillCorner open data.*

In the sequence, his right leg (orange) is behind him at −0.16 s and in front of him by +0.08 s, and his hips travel 2.7 m across the half second shown. Pose frames are 0.04 s apart, and the sequence shows every second one. The snapshot keeps the pitch's own axes, so its two projections look along the pitch's length and width.

## Who has pose in a frame

`skillcorner.pose_players` has a row for every player on the pitch at each frame, and `skillcorner.pose` has joint rows only for the players whose pose SkillCorner resolved, which needs the broadcast camera to show them. This recipe compares the two at the moment of the shot to find the players on the pitch without joints.

```python
import polars as pl

from goalside.skillcorner.dynamic_events import scan_dynamic_events
from goalside.skillcorner.frames import pose_frame
from goalside.skillcorner.pose import scan_pose, scan_pose_players

in_match = pl.col("match_id") == 1925299
is_shot = in_match & (pl.col("event_id") == "8_871")
shot = scan_dynamic_events().filter(is_shot).collect().row(0, named=True)
shot_frame = pose_frame(shot["frame_end"])

at_shot = in_match & (pl.col("frame") == shot_frame)
on_pitch = scan_pose_players().filter(at_shot).collect()
joint_rows = scan_pose().filter(at_shot)
with_joints = joint_rows.select("player_id").unique().collect()
without_joints = on_pitch.join(with_joints, on="player_id", how="anti")
print(on_pitch.height, with_joints.height)
print(without_joints.select("player_id", "x", "y", "is_detected"))
```

At the shot, 22 players are on the pitch and 16 have joints. All six without joints have `is_detected` false, meaning SkillCorner estimated their positions outside the camera's view, away from the ball. The share of players with pose is therefore measured against the players the camera shows, from `is_detected`.

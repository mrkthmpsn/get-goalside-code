## skillcorner.pose_players v1

One row per player on the pitch per pose frame, with the position and detection the pose file gives. The pose file also lists squad players while they are off the pitch; the converter keeps a player at pose frames 2.5 × start_frame up to 2.5 × (end_frame + 1) of their match_player_periods rows. The column descriptions come from data/bodypose/README.md in the opendata repository and from the values of the sample and the two full matches. Nested JSON keys are joined with _. Pose frames are numbered at 25 fps, so pose frame = 2.5 × tracking frame.

| Column | Type | Description |
| --- | --- | --- |
| `frame` | `int32` | Pose frame, at 25 fps. |
| `player_id` | `int32` | ID of the player, as match_players.id. |
| `x` | `float` | x coordinate (m) of the player, interpolated to 25 fps; generated separately from tracking's x. |
| `y` | `float` | y coordinate (m) of the player, interpolated to 25 fps; generated separately from tracking's y. |
| `is_detected` | `bool` | Whether the player is detected in the video at the frame. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |
| `period` (partition) | `int32` | Period of the match, 1 or 2 in the published files, held in the partition directory name. |

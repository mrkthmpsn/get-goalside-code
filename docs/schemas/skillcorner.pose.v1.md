## skillcorner.pose v1

One row per joint per player on the pitch per pose frame, for the players whose pose SkillCorner resolved; a player whose joints are null at a frame has no rows. Joints the file gives for squad players off the pitch, such as a substitute at the touchline before coming on, are left out, using the same match_player_periods spans as pose_players. Pose is given only for detected players, and pose and XY tracking are generated separately, so the two can be slightly misaligned. The column descriptions come from data/bodypose/README.md in the opendata repository and from the values of the sample and the two full matches. Nested JSON keys are joined with _. Pose frames are numbered at 25 fps, so pose frame = 2.5 × tracking frame.

| Column | Type | Description |
| --- | --- | --- |
| `frame` | `int32` | Pose frame, at 25 fps. |
| `player_id` | `int32` | ID of the player, as match_players.id. |
| `joint` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the joint, one of the 29 the README lists, such as lShoulder; l and r are the player's own left and right. |
| `x` | `float` | x coordinate (m) of the joint, on the pitch. |
| `y` | `float` | y coordinate (m) of the joint, on the pitch. |
| `z` | `float` | Height (m) of the joint relative to the player's centroid, which is accurate for the player's pose and may not share a ground level with the pitch. |
| `p90_mae_cm` | `float` | Predicted error (cm): 90% of joint estimates lie within this radius of the true position, relative to the player's pose. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |
| `period` (partition) | `int32` | Period of the match, 1 or 2 in the published files, held in the partition directory name. |

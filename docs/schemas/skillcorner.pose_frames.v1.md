## skillcorner.pose_frames v1

One row per pose frame within a period, with the match clock, the ball at 25 fps, possession and the camera's view projected onto the pitch, in the same columns as skillcorner.tracking_frames. The column descriptions come from data/bodypose/README.md in the opendata repository and from the values of the sample and the two full matches. Nested JSON keys are joined with _. Pose frames are numbered at 25 fps, so pose frame = 2.5 × tracking frame.

| Column | Type | Description |
| --- | --- | --- |
| `frame` | `int32` | Pose frame, at 25 fps. |
| `timestamp` | `duration[ms]` | Match clock of the frame, to a hundredth of a second; the second period starts at 45:00. |
| `ball_data_x` | `float` | x coordinate (m) of the ball; null on frames where the broadcast shows no play. |
| `ball_data_y` | `float` | y coordinate (m) of the ball. |
| `ball_data_z` | `float` | Height (m) of the ball. |
| `ball_data_is_detected` | `bool` | Whether the ball is detected in the video. |
| `possession_player_id` | `int32` | ID of the player in possession; null when no player has the ball. |
| `possession_group` | `dictionary<values=string, indices=int32, ordered=0>` | Team in possession, home team or away team; null when neither has the ball. |
| `image_corners_projection_x_top_left` | `float` | x coordinate (m) of the top-left corner of the camera's view projected onto the pitch. |
| `image_corners_projection_y_top_left` | `float` | y coordinate (m) of the top-left corner of the camera's view projected onto the pitch. |
| `image_corners_projection_x_bottom_left` | `float` | x coordinate (m) of the bottom-left corner of the camera's view projected onto the pitch. |
| `image_corners_projection_y_bottom_left` | `float` | y coordinate (m) of the bottom-left corner of the camera's view projected onto the pitch. |
| `image_corners_projection_x_bottom_right` | `float` | x coordinate (m) of the bottom-right corner of the camera's view projected onto the pitch. |
| `image_corners_projection_y_bottom_right` | `float` | y coordinate (m) of the bottom-right corner of the camera's view projected onto the pitch. |
| `image_corners_projection_x_top_right` | `float` | x coordinate (m) of the top-right corner of the camera's view projected onto the pitch. |
| `image_corners_projection_y_top_right` | `float` | y coordinate (m) of the top-right corner of the camera's view projected onto the pitch. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |
| `period` (partition) | `int32` | Period of the match, 1 or 2 in the published files, held in the partition directory name. |

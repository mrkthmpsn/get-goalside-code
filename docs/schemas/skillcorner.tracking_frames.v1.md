## skillcorner.tracking_frames v1

One row per tracking frame within a period, with the match clock, the ball, possession and the camera's view projected onto the pitch, including frames without play. The column descriptions come from the Tracking Data Description section of the opendata README, the published description of the tracking JSONL, and from its values. Nested JSON keys are joined with _. Coordinates are metres from the centre of the pitch, x along the long side and y along the short side; which end each team attacks is in match_periods.home_team_side.

| Column | Type | Description |
| --- | --- | --- |
| `frame` | `int32` | Tracking frame, at 10 fps. |
| `timestamp` | `duration[ms]` | Match clock of the frame, to a tenth of a second; the second period starts at 45:00. |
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

## skillcorner.tracking v1

One row per player per tracking frame, from the extrapolated tracking JSONL, which lists all 22 players in every frame where the broadcast shows play; frames without play have no rows. The column descriptions come from the Tracking Data Description section of the opendata README, the published description of the tracking JSONL, and from its values. Nested JSON keys are joined with _. Coordinates are metres from the centre of the pitch, x along the long side and y along the short side; which end each team attacks is in match_periods.home_team_side.

| Column | Type | Description |
| --- | --- | --- |
| `frame` | `int32` | Tracking frame, at 10 fps. |
| `player_id` | `int32` | ID of the player, as match_players.id. |
| `x` | `float` | x coordinate (m) of the player. |
| `y` | `float` | y coordinate (m) of the player. |
| `is_detected` | `bool` | Whether the player is detected in the video; false where SkillCorner's model extrapolated the position of a player outside the camera's view. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |
| `period` (partition) | `int32` | Period of the match, 1 or 2 in the published files, held in the partition directory name. |

## skillcorner.match_periods v1

One row per period of a match, with its frames and the home team's direction of attack, from match.json's match_periods and home_team_side. SkillCorner publishes no specification for match.json, so the column descriptions are written from its field names and the values in the 20 matches of opendata/data/matches/. Nested JSON keys are joined with _, so home_team.short_name is home_team_short_name.

| Column | Type | Description |
| --- | --- | --- |
| `period` | `int32` | Period of the match: 1 and 2 for the halves, 3 and 4 for extra time. |
| `name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the period, such as period_1. |
| `start_frame` | `int32` | Tracking frame at which the period starts. |
| `end_frame` | `int32` | Tracking frame at which the period ends. |
| `duration_frames` | `int32` | end_frame minus start_frame. |
| `duration_minutes` | `float` | Length of the period, in minutes. |
| `home_team_side` | `dictionary<values=string, indices=int32, ordered=0>` | Direction the home team attacks in the period, left_to_right or right_to_left, from match.json's home_team_side list. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

## skillcorner.match_player_periods v1

One row per player per period they played, from match.json's players[].playing_time.by_period. SkillCorner publishes no specification for match.json, so the column descriptions are written from its field names and the values in the 20 matches of opendata/data/matches/. Nested JSON keys are joined with _, so home_team.short_name is home_team_short_name.

| Column | Type | Description |
| --- | --- | --- |
| `player_id` | `int32` | ID of the player, as match_players.id. |
| `period` | `int32` | Period of the match, parsed from name (period_2 is 2). |
| `name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the period, such as period_1, as published. |
| `minutes_tip` | `float` | Minutes on the pitch in the period with their team in possession. |
| `minutes_otip` | `float` | Minutes on the pitch in the period with their team out of possession. |
| `start_frame` | `int32` | Tracking frame at which the player's time in the period starts. |
| `end_frame` | `int32` | Tracking frame at which the player's time in the period ends. |
| `minutes_played` | `float` | Minutes played in the period. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

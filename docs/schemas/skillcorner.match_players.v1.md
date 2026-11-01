## skillcorner.match_players v1

One row per player in a match's squad, unused substitutes included, from match.json's players. SkillCorner publishes no specification for match.json, so the column descriptions are written from its field names and the values in the 20 matches of opendata/data/matches/. Nested JSON keys are joined with _, so home_team.short_name is home_team_short_name.

| Column | Type | Description |
| --- | --- | --- |
| `player_role_id` | `int32` | ID of the player's role in match.json's numbering (0 GK, 17 SUB), which differs from player_position_id in the dynamic_events table. |
| `player_role_position_group` | `dictionary<values=string, indices=int32, ordered=0>` | Group of the player's role, such as Central Defender or Midfield. |
| `player_role_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the player's role, such as Left Center Back. |
| `player_role_acronym` | `dictionary<values=string, indices=int32, ordered=0>` | Acronym of the player's role, such as LCB or SUB. |
| `start_time` | `duration[ms]` | Match clock when the player came on, 0 for a starter; null for an unused substitute. |
| `end_time` | `duration[ms]` | Match clock when the player went off; null for a player on the pitch at the end of the match and for an unused substitute. |
| `number` | `int32` | Shirt number. |
| `yellow_card` | `int32` | Yellow cards received. |
| `red_card` | `int32` | Red cards received. |
| `injured` | `bool` | Whether the player is marked as injured. |
| `goal` | `int32` | Goals scored. |
| `own_goal` | `int32` | Own goals scored. |
| `playing_time_total_minutes_tip` | `float` | Minutes on the pitch with their team in possession; null for an unused substitute. |
| `playing_time_total_minutes_otip` | `float` | Minutes on the pitch with their team out of possession; null for an unused substitute. |
| `playing_time_total_start_frame` | `int32` | Tracking frame at which the player came on; null for an unused substitute. |
| `playing_time_total_end_frame` | `int32` | Tracking frame at which the player went off; null for an unused substitute. |
| `playing_time_total_minutes_played` | `float` | Minutes played; null for an unused substitute. |
| `playing_time_total_minutes_played_regular_time` | `float` | Minutes played in regular time; null for an unused substitute. |
| `team_player_id` | `int32` | ID of the player's membership of the team. |
| `team_id` | `int32` | ID of the player's team. |
| `id` | `int32` | ID of the player, as player_id in the tracking, dynamic_events and match_player_periods tables. |
| `first_name` | `string` | First name as published, which can end with a space. |
| `last_name` | `string` | Last name. |
| `short_name` | `string` | Short name, such as B. Warland, as player_name in the dynamic_events table. |
| `birthday` | `date32[day]` | Date of birth; null where not published. |
| `trackable_object` | `int32` | ID of the player as a tracked object. |
| `gender` | `dictionary<values=string, indices=int32, ordered=0>` | Gender of the player, such as male. |
| `last_modified` | `timestamp[us, tz=UTC]` | When SkillCorner last modified the player's record, in UTC; null in the 10 files that do not publish it. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

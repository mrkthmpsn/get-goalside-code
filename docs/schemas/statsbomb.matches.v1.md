## statsbomb.matches v1

One row per match of a competition-season, from its file in matches/. Column descriptions come from StatsBomb's Open Data Matches specification (v3.0.0). Nested JSON keys are joined with _, and a key that already starts with its parent's name is kept, so home_team.home_team_id is home_team_id. Managers are left out.

| Column | Type | Description |
| --- | --- | --- |
| `match_id` | `int32` | ID of the match, which names its events file. |
| `match_date` | `date32[day]` | Date of the match. |
| `kick_off` | `time32[ms]` | Kick-off time. StatsBomb's specification gives no time zone. |
| `competition_country_name` | `string` | Country the competition belongs to, or the region for an international one. |
| `competition_name` | `string` | Name of the competition. |
| `season_name` | `string` | Name of the season. |
| `home_team_id` | `int32` | ID of the home team. |
| `home_team_name` | `string` | Name of the home team. |
| `home_team_gender` | `dictionary<values=string, indices=int32, ordered=0>` | Gender of the home team: male or female. |
| `home_team_group` | `string` | Group or conference of the home team, or null. |
| `home_team_country_id` | `int32` | ID of home_team_country_name. |
| `home_team_country_name` | `string` | Country of the home team. |
| `away_team_id` | `int32` | ID of the away team. |
| `away_team_name` | `string` | Name of the away team. |
| `away_team_gender` | `dictionary<values=string, indices=int32, ordered=0>` | Gender of the away team: male or female. |
| `away_team_group` | `string` | Group or conference of the away team, or null. |
| `away_team_country_id` | `int32` | ID of away_team_country_name. |
| `away_team_country_name` | `string` | Country of the away team. |
| `home_score` | `int32` | Final score of the home team. |
| `away_score` | `int32` | Final score of the away team. |
| `match_status` | `dictionary<values=string, indices=int32, ordered=0>` | Collection status of the events, such as available. |
| `match_status_360` | `dictionary<values=string, indices=int32, ordered=0>` | Collection status of the StatsBomb 360 data: available, processing, scheduled or unscheduled. Not in the specification. |
| `last_updated` | `timestamp[us]` | When the match was last updated. |
| `last_updated_360` | `timestamp[us]` | When the match's StatsBomb 360 data was last updated, or null. Not in the specification. |
| `metadata_data_version` | `dictionary<values=string, indices=int32, ordered=0>` | Version of StatsBomb's collection the events follow, such as 1.1.0, or null. |
| `metadata_shot_fidelity_version` | `dictionary<values=string, indices=int32, ordered=0>` | Precision of shot, freeze frame and paired event locations: 2 is high, 1 is standard, or null. |
| `metadata_xy_fidelity_version` | `dictionary<values=string, indices=int32, ordered=0>` | Precision of the other locations, such as 2, or null. Not in the specification. |
| `match_week` | `int32` | Week of the competition the match belongs to. |
| `competition_stage_id` | `int32` | ID of competition_stage_name. |
| `competition_stage_name` | `dictionary<values=string, indices=int32, ordered=0>` | Stage of the competition, such as Regular Season or Final. |
| `stadium_id` | `int32` | ID of the stadium, or null. |
| `stadium_name` | `string` | Name of the stadium, or null. |
| `stadium_country_id` | `int32` | ID of stadium_country_name. |
| `stadium_country_name` | `string` | Country of the stadium. |
| `referee_id` | `int32` | ID of the referee, or null. |
| `referee_name` | `string` | Name of the referee, or null. |
| `referee_country_id` | `int32` | ID of referee_country_name. |
| `referee_country_name` | `string` | Country of the referee. |
| `competition_id` (partition) | `int32` | ID of the competition, held in the partition directory name. |
| `season_id` (partition) | `int32` | ID of the season, held in the partition directory name. |

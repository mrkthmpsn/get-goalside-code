## skillcorner.matches v1

One row per match: score, kick-off, stadium, teams and kits, competition, round and pitch size, from match.json. SkillCorner publishes no specification for match.json, so the column descriptions are written from its field names and the values in the 20 matches of opendata/data/matches/. Nested JSON keys are joined with _, so home_team.short_name is home_team_short_name.

| Column | Type | Description |
| --- | --- | --- |
| `home_team_score` | `int32` | Goals scored by the home team. |
| `away_team_score` | `int32` | Goals scored by the away team. |
| `date_time` | `timestamp[ms, tz=UTC]` | Kick-off date and time, in UTC. |
| `stadium_id` | `int32` | ID of the stadium. |
| `stadium_name` | `string` | Name of the stadium. |
| `stadium_city` | `string` | City of the stadium. |
| `stadium_capacity` | `int32` | Capacity of the stadium; null where not published. |
| `home_team_id` | `int32` | ID of the home team, as team_id in the dynamic_events and match_players tables. |
| `home_team_name` | `string` | Full name of the home team. |
| `home_team_short_name` | `string` | Short name of the home team, as team_shortname in the dynamic_events table. |
| `home_team_acronym` | `string` | Three-letter acronym of the home team. |
| `home_team_kit_id` | `int32` | ID of the kit the home team wore. |
| `home_team_kit_team_id` | `int32` | Team the home team's kit belongs to. |
| `home_team_kit_season_id` | `int32` | ID of the season the home team's kit is registered to, which can differ from the match's season. |
| `home_team_kit_season_start_year` | `int32` | First year of that kit season. |
| `home_team_kit_season_end_year` | `int32` | Last year of that kit season. |
| `home_team_kit_season_name` | `string` | Name of that kit season, such as 2020/2021. |
| `home_team_kit_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the home team's kit, such as Home or Away, as published (case varies). |
| `home_team_kit_jersey_color` | `string` | Shirt colour of the home team's kit, as a hex code. |
| `home_team_kit_number_color` | `string` | Shirt number colour of the home team's kit, as a hex code. |
| `away_team_id` | `int32` | ID of the away team, as team_id in the dynamic_events and match_players tables. |
| `away_team_name` | `string` | Full name of the away team. |
| `away_team_short_name` | `string` | Short name of the away team, as team_shortname in the dynamic_events table. |
| `away_team_acronym` | `string` | Three-letter acronym of the away team. |
| `away_team_kit_id` | `int32` | ID of the kit the away team wore. |
| `away_team_kit_team_id` | `int32` | Team the away team's kit belongs to. |
| `away_team_kit_season_id` | `int32` | ID of the season the away team's kit is registered to, which can differ from the match's season. |
| `away_team_kit_season_start_year` | `int32` | First year of that kit season. |
| `away_team_kit_season_end_year` | `int32` | Last year of that kit season. |
| `away_team_kit_season_name` | `string` | Name of that kit season, such as 2020/2021. |
| `away_team_kit_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the away team's kit, such as Home or Away, as published (case varies). |
| `away_team_kit_jersey_color` | `string` | Shirt colour of the away team's kit, as a hex code. |
| `away_team_kit_number_color` | `string` | Shirt number colour of the away team's kit, as a hex code. |
| `home_team_playing_time_minutes_tip` | `float` | Minutes of play with the home team in possession. |
| `home_team_playing_time_minutes_otip` | `float` | Minutes of play with the home team out of possession. |
| `away_team_playing_time_minutes_tip` | `float` | Minutes of play with the away team in possession. |
| `away_team_playing_time_minutes_otip` | `float` | Minutes of play with the away team out of possession. |
| `competition_edition_id` | `int32` | ID of the competition edition, a competition in one season. |
| `competition_edition_competition_id` | `int32` | ID of the competition. |
| `competition_edition_competition_area` | `string` | Country or area code of the competition, such as AUS. |
| `competition_edition_competition_name` | `string` | Name of the competition, such as A-League. |
| `competition_edition_competition_gender` | `dictionary<values=string, indices=int32, ordered=0>` | Gender of the competition, such as male. |
| `competition_edition_competition_age_group` | `dictionary<values=string, indices=int32, ordered=0>` | Age group of the competition, such as adult. |
| `competition_edition_season_id` | `int32` | ID of the season. |
| `competition_edition_season_start_year` | `int32` | First year of the season. |
| `competition_edition_season_end_year` | `int32` | Last year of the season. |
| `competition_edition_season_name` | `string` | Name of the season, such as 2024/2025. |
| `competition_edition_name` | `string` | Name of the competition edition, such as AUS - A-League - 2024/2025. |
| `competition_round_id` | `int32` | ID of the competition round. |
| `competition_round_name` | `string` | Name of the round, such as Round 9. |
| `competition_round_round_number` | `int32` | Number of the round. |
| `competition_round_potential_overtime` | `bool` | Whether the round's matches can go to extra time. |
| `status` | `dictionary<values=string, indices=int32, ordered=0>` | Status of the match record, such as closed; 1953632 is published as not_started although it was played. |
| `ball_trackable_object` | `int32` | ID of the ball in the tracking data. |
| `pitch_length` | `int32` | Length of the pitch, in metres. |
| `pitch_width` | `int32` | Width of the pitch, in metres. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

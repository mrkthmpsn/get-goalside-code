## statsbomb.competitions v1

One row per competition-season in StatsBomb's open data, from competitions.json. Column descriptions come from StatsBomb's Open Data Competitions specification (v2.0.0).

| Column | Type | Description |
| --- | --- | --- |
| `competition_id` | `int32` | ID of the competition. |
| `season_id` | `int32` | ID of the season, shared by competitions with the same season name. |
| `country_name` | `string` | Country the competition belongs to, or the region for an international one. |
| `competition_name` | `string` | Name of the competition. |
| `competition_gender` | `dictionary<values=string, indices=int32, ordered=0>` | Gender of the players competing: male or female. |
| `competition_youth` | `bool` | Whether it is a youth competition. Not in the specification. |
| `competition_international` | `bool` | Whether it is an international competition. Not in the specification. |
| `season_name` | `string` | Name of the season, such as 2023/2024 or 2022. |
| `match_updated` | `timestamp[us]` | When a match in the competition-season was last updated. |
| `match_updated_360` | `timestamp[us]` | When StatsBomb 360 data for a match was last updated, or null. Not in the specification. |
| `match_available_360` | `timestamp[us]` | When StatsBomb 360 data was made available, or null for a competition-season without any. Not in the specification. |
| `match_available` | `timestamp[us]` | When an available match was last updated or made available, whichever is later. |

## dfl.match_teams v1

One row per team in a match, with its kit and formation, from the Team elements. Column descriptions are written from the attribute names and the values in the seven published match information files (DFL_02_01_matchinformation), which the data descriptor (Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025)) describes in outline only.

| Column | Type | Description |
| --- | --- | --- |
| `TeamId` | `string` | ID of the team, such as DFL-CLU-00000P. |
| `TeamName` | `string` | Name of the team. |
| `Role` | `dictionary<values=string, indices=int32, ordered=0>` | home or guest. |
| `PlayerShirtType` | `dictionary<values=string, indices=int32, ordered=0>` | Kit the team wore, in German: Heimtrikot (home), Auswärtstrikot (away) or Ausweichtrikot (alternative). |
| `PlayerShirtMainColor` | `string` | Main colour of the shirt, as a hex code. |
| `PlayerShirtSecondaryColor` | `string` | Secondary colour of the shirt, as a hex code. |
| `PlayerShirtNumberColor` | `string` | Colour of the shirt number, as a hex code. |
| `LineUp` | `dictionary<values=string, indices=int32, ordered=0>` | Formation, chosen by an operator from the DFL's templates, such as 4-2-3-1. |
| `match_id` (partition) | `string` | DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of the XML's MatchId attributes. |

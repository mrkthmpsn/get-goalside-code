## dfl.match_players v1

One row per player in a match's squad, unused substitutes included, from the Player elements. The file publishes no birth dates. Column descriptions are written from the attribute names and the values in the seven published match information files (DFL_02_01_matchinformation), which the data descriptor (Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025)) describes in outline only.

| Column | Type | Description |
| --- | --- | --- |
| `TeamId` | `string` | ID of the player's team, from the Team element the player is listed in. |
| `PersonId` | `string` | ID of the player, as dfl.positions.PersonId. |
| `ShirtNumber` | `int32` | Shirt number. |
| `FirstName` | `string` | First name. |
| `LastName` | `string` | Last name. |
| `Shortname` | `string` | Name as usually shown, such as F. Klaus. |
| `Starting` | `bool` | Whether the player started the match. |
| `PlayingPosition` | `dictionary<values=string, indices=int32, ordered=0>` | Position as a German abbreviation, such as TW (Torwart, goalkeeper), LV (Linksverteidiger, left back) or IVL (left centre back); published exactly for the players who played, so null for an unused substitute. |
| `TeamLeader` | `bool` | Whether the player is the team's captain. |
| `match_id` (partition) | `string` | DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of the XML's MatchId attributes. |

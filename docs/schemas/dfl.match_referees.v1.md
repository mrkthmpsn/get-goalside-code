## dfl.match_referees v1

One row per match official, from the Referee elements. Column descriptions are written from the attribute names and the values in the seven published match information files (DFL_02_01_matchinformation), which the data descriptor (Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025)) describes in outline only.

| Column | Type | Description |
| --- | --- | --- |
| `PersonId` | `string` | ID of the referee, as dfl.positions.PersonId where they are tracked. |
| `Role` | `dictionary<values=string, indices=int32, ordered=0>` | Role: referee, firstAssistant, secondAssistant, fourthOfficial or videoReferee. |
| `FirstName` | `string` | First name. |
| `LastName` | `string` | Last name. |
| `Shortname` | `string` | Name as usually shown. |
| `match_id` (partition) | `string` | DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of the XML's MatchId attributes. |

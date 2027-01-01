## dfl.matches v1

One row per match: competition, kick-off, teams, result, stadium, weather, pitch size and each half's gross and net time, from the General, Environment and OtherGameInformation elements' attributes. Column descriptions are written from the attribute names and the values in the seven published match information files (DFL_02_01_matchinformation), which the data descriptor (Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025)) describes in outline only.

| Column | Type | Description |
| --- | --- | --- |
| `TypeOfSport` | `dictionary<values=string, indices=int32, ordered=0>` | Sport, in German: Fußball. |
| `CompetitionName` | `string` | Name of the competition: Bundesliga or 2. Bundesliga. |
| `CompetitionId` | `string` | ID of the competition, such as DFL-COM-000001. |
| `Host` | `string` | Body hosting the competition, in German. |
| `Type` | `dictionary<values=string, indices=int32, ordered=0>` | Kind of competition, in German, such as Ligabetrieb (league play). |
| `MatchDay` | `int32` | Matchday of the season. |
| `Season` | `string` | Season, such as 2022/2023. |
| `SeasonId` | `string` | ID of the season. |
| `PlannedKickoffTime` | `timestamp[ms, tz=UTC]` | Scheduled kick-off, in UTC. |
| `KickoffTime` | `timestamp[ms, tz=UTC]` | Kick-off, in UTC; from 2.24 s after to 1.62 s before the first position frame's T in the published files. |
| `DlProviderId` | `string` | Another ID of the match, published as digits. |
| `MatchTitle` | `string` | Home and guest team names joined by a colon. |
| `HomeTeamName` | `string` | Name of the home team. |
| `HomeTeamId` | `string` | ID of the home team, as dfl.match_teams.TeamId. |
| `GuestTeamName` | `string` | Name of the guest (away) team. |
| `GuestTeamId` | `string` | ID of the guest team, as dfl.match_teams.TeamId. |
| `Result` | `string` | Final score, home goals first, such as 1:2. |
| `Country` | `string` | Country of the stadium, in German. |
| `StadiumId` | `string` | ID of the stadium. |
| `StadiumName` | `string` | Name of the stadium. |
| `StadiumAddress` | `string` | Address of the stadium. |
| `NeutralVenue` | `bool` | Whether the match is played at a neutral venue. |
| `Roof` | `dictionary<values=string, indices=int32, ordered=0>` | State of the stadium roof, such as open. |
| `Floodlight` | `dictionary<values=string, indices=int32, ordered=0>` | Floodlight use: on, off or required. |
| `Temperature` | `int32` | Temperature (°C). |
| `AirHumidity` | `int32` | Air humidity (%). |
| `AirPressure` | `int32` | Air pressure (hPa). |
| `PitchErosion` | `dictionary<values=string, indices=int32, ordered=0>` | Wear of the pitch: none, low or medium in the published files. |
| `NumberOfSpectators` | `int32` | Number of spectators. |
| `StadiumCapacity` | `int32` | Capacity of the stadium. |
| `Precipitation` | `dictionary<values=string, indices=int32, ordered=0>` | Precipitation, such as none or lightRain. |
| `SoldOut` | `bool` | Whether the match is sold out. |
| `PitchX` | `float` | Length of the pitch (m). |
| `PitchY` | `float` | Width of the pitch (m). |
| `TotalTimeFirstHalf` | `duration[ms]` | Gross length of the first half, published in milliseconds: its last position frame's T minus its first. |
| `TotalTimeSecondHalf` | `duration[ms]` | Gross length of the second half, published in milliseconds. |
| `PlayingTimeFirstHalf` | `duration[ms]` | Net playing time of the first half, published in milliseconds: 40 ms per position frame with BallStatus 1, to within 40 ms. |
| `PlayingTimeSecondHalf` | `duration[ms]` | Net playing time of the second half, published in milliseconds. |
| `match_id` (partition) | `string` | DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of the XML's MatchId attributes. |

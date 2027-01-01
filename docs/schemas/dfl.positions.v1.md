## dfl.positions v1

One row per object per frame, from the positions XML (DFL_04_03_positions_raw_observed), which holds one frame set per object per half: every player while on the pitch, the ball, and in the two Bundesliga matches the referee and both assistants. A player's frame set starts when they come on and ends when they go off or are sent off. Rows are ordered by N, then TeamId and PersonId. Coordinates are metres from the centre spot, fixed to the pitch, so teams switch ends at half-time. Column descriptions come from the data descriptor (Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, Scientific Data 12, 195 (2025)) and the values of the seven published files.

| Column | Type | Description |
| --- | --- | --- |
| `GameSection` | `dictionary<values=string, indices=int32, ordered=0>` | Half the frame set belongs to: firstHalf or secondHalf. |
| `TeamId` | `string` | ID of the object's team, as dfl.match_teams.TeamId; BALL for the ball and referee for the referee and assistants. |
| `PersonId` | `string` | ID of the player or referee, as dfl.match_players.PersonId or dfl.match_referees.PersonId; the ball has an ID of its own. |
| `N` | `int32` | Frame number, at 25 fps: from 10000 in the first half and from 100000 in the second. |
| `T` | `timestamp[ms, tz=UTC]` | Time of the frame, in UTC; each frame is 40 ms after the one before, and every object has the same T at the same N. |
| `X` | `float` | x coordinate (m) from the centre spot, along the pitch's length. |
| `Y` | `float` | y coordinate (m) from the centre spot, along the pitch's width. |
| `Z` | `float` | Height (m) of the ball; null on rows of other objects. |
| `D` | `float` | Distance (cm) covered since the preceding frame; 0 on the first frame of a frame set. |
| `S` | `float` | Speed (km/h). |
| `A` | `float` | Acceleration (m/s²), from −7.99 to 7.99 in the published files; 0 on every ball frame. |
| `M` | `int32` | Minute of play: 1 plus the whole minutes since the half's first frame, counting from 46 in the second half. |
| `BallPossession` | `int32` | Team in possession: 1 home, 2 away, set on every ball frame, including when the ball is dead; null on rows of other objects. |
| `BallStatus` | `int32` | Whether the ball is in play: 0 dead, as when the referee has stopped play, 1 live; null on rows of other objects. |
| `match_id` (partition) | `string` | DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of the XML's MatchId attributes. |

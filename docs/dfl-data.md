# Notes on the DFL's open data

Properties of the IDSSE dataset's files that change what an analysis of the `dfl.*` tables finds, each with what it means for using the tables. The dataset holds the Deutsche Fußball Liga's official match information, events and position data for seven matches of the 2022/23 season: J03WMX and J03WN1 from the Bundesliga, and J03WOH, J03WOY, J03WPY, J03WQQ and J03WR9 from the 2. Bundesliga. Its data descriptor is Bassek et al., "An integrated dataset of spatiotemporal and event data in elite soccer", *Scientific Data* 12, 195 (2025), [doi:10.1038/s41597-025-04505-y](https://doi.org/10.1038/s41597-025-04505-y), which defines each position attribute and its unit. The figures below come from all seven matches.

## Licence and credit

The dataset is published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) with the DFL's authorisation, at [doi:10.6084/m9.figshare.28196177](https://doi.org/10.6084/m9.figshare.28196177).

**For the tables:** anything published from them credits the DFL and cites the descriptor, as the `credit` key in every Parquet footer does, and says what was changed. The licence allows passing on the converted tables with that credit.

## Downloading the files

figshare's download host answers scripts with HTTP 403, so `goalside` has no download function. The 21 files, three per match, are downloaded by hand from the dataset's figshare page and keep their published names, such as `DFL_04_03_positions_raw_observed_DFL-COM-000002_DFL-MAT-J03WOH.xml`. The positions files are 349–419 MB each.

**For the tables:** put the files in `dfl/source/` under the data directory, or pass their folder to a converter as `source`. The converters find a match's file by its kind and match ID.

## Frames and time

Position frames are at 25 fps. `N` counts from 10,000 in the first half and from 100,000 in the second, and `T` steps by exactly 40 ms from each frame to the next, with every object given the same `T` at the same `N`. The first frame's `T` is between 2.24 s after and 1.62 s before match information's `KickoffTime`. `M`, the minute of play, is one plus the whole minutes since the half's first frame, counting from 46 in the second half, so the second half's minutes run to 91–98.

Match information's `TotalTimeFirstHalf` and `TotalTimeSecondHalf` are the half's last frame's `T` minus its first, and `PlayingTimeFirstHalf` and `PlayingTimeSecondHalf` are 40 ms for each ball frame with `BallStatus` 1, to within 40 ms. All four are published in milliseconds, where the descriptor says seconds.

**For the tables:** a half's frames are `N` from its first to its last, all present. `M` restarts at 46 when the second half starts, whatever the first half's stoppage time, so it counts minutes from the start of each half.

## Who is tracked

Each object has one frame set per half. A player's frame set starts when they come on and ends when they go off, are sent off, or the half ends, and at a substitution the incoming player's first `N` is one after the outgoing player's last. Each team therefore has 11 players on every frame, except after the two red cards: in J03WN1 the guest team has 10 players for 58,672 of the first half's 69,288 frames and all of the second half, and in J03WQQ the guest team has 10 for the last 52,989 of the second half's 73,141. The ball has a frame set in each half, with `TeamId` `BALL`.

In the two Bundesliga matches the referee and both assistants are tracked too, with `TeamId` `referee` and the `PersonId`s of the match information's referees; the five 2. Bundesliga matches have no referee frame sets.

Match information lists every squad player, and `PlayingPosition` is published for exactly the 218 players who have a frame set, the 154 starters and 64 substitutes who came on. The other 61 never played.

**For the tables:** a player's time on the pitch is from the first to the last `N` of their rows in each half; a last `N` before the half's end is a substitution or a sending-off, which the position data does not distinguish. Filter `TeamId` to the two clubs' IDs to leave out the ball and referees.

## Coordinates

`X` and `Y` are metres from the centre spot, `X` along the pitch's 105 m length and `Y` along its 68 m width, fixed to the pitch, so each team attacks the other end after half-time. Either team can start at either end: in J03WR9 the home team's goalkeeper is at negative `X` in the first half, and in the other six at positive `X`.

**For the tables:** to compare a team's positions across halves, or across matches, turn them so that it attacks one way, for example by negating `X` and `Y` in the halves where its goalkeeper's mean `X` is positive.

## Distance, speed and acceleration

`D` is the distance in centimetres covered since the preceding frame, and 0 on a frame set's first frame. It is computed from positions other than the published ones: over a player's frame set it sums to 0.77–0.99 (median 0.98) of the distance between consecutive published positions, and on about half of frames the two are within 0.6 cm. `S` is speed in km/h, a median 0.18 km/h from the central-difference speed of the published positions, and players reach 36.3 km/h. `A` is acceleration in m/s², from −7.99 to 7.99 in the published files, and 0 on every ball frame.

**For the tables:** `D`, `S` and `A` are the DFL's own measures and need not match a measure derived from `X` and `Y`. The descriptor recommends smoothing, such as a low-pass filter, before deriving velocity or acceleration from positions.

## Position jumps in the 2. Bundesliga matches

In the five 2. Bundesliga matches a player's published position moves more than 2 m from one frame to the next (over 50 m/s) 75–97 times per match, by up to 64.09 m in J03WR9. `D` exceeds 200 cm 47–98 times per match in the same five, up to 4,546 cm, and 17–72 of those per match are on frames where the position moves less than 1 m, so the two do not always jump on the same frames. In the two Bundesliga matches no position step exceeds 1.49 m and `D` reaches at most 200.53 cm.

**For the tables:** distances, speeds and accelerations summed or maximised over a player's frames in those five matches include the jumps, whether taken from `D` or from `X` and `Y`. Drop or interpolate frames whose step exceeds a plausible running speed before such measures.

## Ball possession and status

`BallPossession` is 1 when the home team is in possession and 2 when the guest team is, and it is set on every ball frame, including when the ball is dead. On live frames with possession 1 the nearest player to the ball is a home player 66–86% of the time, and with possession 2 only 17–29% of the time. `BallStatus` is 1 while the ball is in play and 0 when play is stopped.

**For the tables:** filter `BallStatus == 1` before counting possession, since dead-ball frames carry a possession value too. Both columns, and the ball's height `Z`, are null on every row but the ball's.

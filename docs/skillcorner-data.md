# Notes on SkillCorner's open data

Properties of the files in SkillCorner's [`opendata`](https://github.com/SkillCorner/opendata) repository that change what an analysis of the `skillcorner.*` tables finds, each with what it means for an analysis. Figures come from the 20 matches in `data/matches/` and the two body pose matches, as published in October 2026.

## Two releases of 10 matches

The 20 matches came out as two releases of 10, produced at different times. In 10 of them, `match.json` gives every player `playing_time.sequences` and `last_modified`; in the other 10 it gives neither. The `opendata` README says the repository holds 10 matches, the count of one release.

| Release | Matches |
|---|---|
| With `sequences` | 1874553, 1927964, 1959846, 1986691, 1996436, 2006363, 2007448, 2007721, 2010085, 2016236 |
| Without `sequences` | 1886347, 1899585, 1925299, 1953632, 1996435, 2006229, 2011166, 2013725, 2015213, 2017461 |

**For the tables:** `skillcorner.match_players.last_modified` is null for every player in the second group. `playing_time.sequences` holds the same periods and frames as `by_period` wherever it is published, so it has no column.

## Event and phase positions against tracking

The Dynamic Events and phases of play data give `x` and `y` as if the acting team always attacks towards positive x, along the length of the pitch, and the `to_pitch_frame` function in `goalside.skillcorner.frames` converts them into tracking's frame. Once converted, the event player's `x_start`/`y_start` equals their tracking position at `frame_start` in the release with `sequences`, a median distance of 0.000 m. In the release without, the median is 0.14 to 0.27 m per match, and phases of play's `x_start`/`y_start` lie a median of up to 0.31 m from tracking's ball. Those events appear to have been computed from a different version of the tracking than the one published.

**For the tables:** a join between events and tracking by position, such as finding the nearest player to an event, needs a tolerance of about half a metre in the second release, and any measure of how closely events and tracking agree differs between the releases.

## Tracking positions are rounded to 1 cm

Every tracking `x` and `y` lies on a whole centimetre, and the positions are otherwise smooth from frame to frame. In every one of the 20 matches, the second difference `(p(f + 1) − 2p(f) + p(f − 1)) / (0.1 s)²`, an estimate of acceleration from three positions a frame apart, has a median length of 1.41 m/s² for detected positions, little more than the 0.89 m/s² that rounding alone gives a player moving at a steady velocity, and it exceeds 10 m/s² in 0.047% of player-frames across the 20 (0.022–0.087% by match). Extrapolated positions are smoother still, with a median of 1.00 m/s², and there is no jump where `is_detected` switches. The Dynamic Events data's `speed_avg` (km/h) is the central-difference speed `|p(f + 1) − p(f − 1)| / 0.2 s` averaged over the player's detected frames from `frame_start` (`frame_physical_start` on on-ball engagements) to `frame_end`: the median difference per match is 0.003 km/h in the release with `sequences` and 0.12–0.27 km/h in the other.

**For the tables:** an acceleration over one frame either side is close to what rounding alone produces in an ordinary frame, so the `goalside.skillcorner.movement` module takes its acceleration over two frames either side, where rounding alone gives a median of 0.22 m/s² against 1.06 m/s² measured across the 20 matches.

## Match 1953632

- M. Ghossaini (Melbourne City, number 50, on from 01:26:57) is `id` 972981 in `match.json` and in tracking, and `player_id` 973077 in all 35 of his Dynamic Events records. In the other 19 matches every event player is in the lineup.
- `match.json`'s `status` is `not_started`, although the match was played and has 4,776 Dynamic Events records.

**For the tables:** joining `skillcorner.dynamic_events` to `skillcorner.match_players` or `skillcorner.tracking` on `player_id` drops his 35 events, and filtering `skillcorner.matches` on `status == "closed"` drops the match.

## Tracking that ends a frame early

In 1899585, 1927964, 1953632, 1986691, 1996436 and 2006229, `match.json` ends period 2 one frame after the tracking's last record, such as 59,250 against 59,249 in 1953632. Every other period of every match is covered frame for frame.

**For the tables:** a frame count taken from `skillcorner.match_periods` is one higher than the tracking's in those six matches, so per-frame counts and rates come from the tracking tables.

## Frames outside the periods

Tracking and pose files number every frame from 0, including those before kick-off, between the periods and, in some tracking files, after the end. Those records have a null `period` and no players, and the converters skip them: 19 in 1925299's tracking, between 9 and 13,459 across the 20 matches' tracking (the five matches whose first period starts after frame 1,000 have over 11,000), and 47 in each full pose match.

**For the tables:** frame numbers are continuous across a match, and each table's frames lie within its `match_periods` row.

## Documentation SkillCorner publishes

- **The Dynamic Events data** follow the *Dynamic Events CSV Specifications* (2025-02-16), except for 29 columns that document leaves out:
  - the five-level ratings `reception_difficulty_start`, `time_to_impact_start`/`_end`, `space_constraint_start`, `passing_option_ease_start`/`_end` and `overall_pressure_start`/`_end`, with their `_id` columns;
  - `n_opponents_ahead_player_in_possession_pass_moment`;
  - twelve expected possession value (`*_epv_*`) columns.

  Their descriptions in `skillcorner.dynamic_events` v1 are inferred from names and values, and end "Not in the 2025-02-16 specification."
- **Phases of play** follow the *Phases of Play CSV Specifications* (2025-02-16).
- **`match.json`** is described in one line of the README and has no specification, so the match tables' descriptions are inferred from field names and values.
- **Tracking** is described by the README's "Tracking Data Description" section, and body pose by `data/bodypose/README.md`.

**For the tables:** an analysis resting on an inferred column, such as an `*_epv_*` value, carries that uncertainty about its meaning.

## Body pose

- Every pose frame lists each player who has played in the match: 32 in 1925299, the 22 on the pitch and 10 others, undetected and given pitch positions. 1996435's pose gives joints to players off the pitch in 278 player-frames, 8,062 joint rows, including R. White (962802) in 139 frames before he comes on at tracking frame 51,840.
- Pose `x`/`y` are generated separately from tracking's: on the sample's frames that pair with tracking, on-pitch players' positions differ by a median of 0.45 m and up to 4.18 m.
- `z` is relative to the player's centroid, and may not share a ground level with the pitch.

**For the tables:** `skillcorner.pose` and `skillcorner.pose_players` keep a player only within their `skillcorner.match_player_periods` spans, which give exactly tracking's players on every pose frame that pairs with a tracking frame in both full matches. Positions for a tracking analysis come from `skillcorner.tracking`.

## Collapsed poses

In 884 pose player-frames of 1925299 and 497 of 1996435, all 29 joints lie within 0.3 m of each other, and some put several joints on exactly the same point, such as player 560989 at pose frame 1792 of 1925299, whose hip, knee, ankle, `midHip` and neck share one position.

**For the tables:** these rows are in `skillcorner.pose` as published. Bone lengths and joint angles from them have no physical meaning, and an angle at a joint that shares a point with its neighbour is undefined, so an analysis of lengths or angles leaves these frames out, for example by the spread of a frame's joints.

## The ball in the body pose files

The ball in `skillcorner.pose_frames` has a position at every pose frame, 25 per second, but changes speed or direction only at the pose frames at or next to a tracking frame (pose frames 5000, 5002 and 5003, around tracking frames 2000 and 2001), and moves in a straight line at a steady speed between them. Where both files flag the ball as detected, it is a median of 0.24 m (1925299) and 0.20 m (1996435) from the `skillcorner.tracking_frames` ball at the frames they share, and metres from it where only one does.

**For the tables:** the `pose_frames` ball times a touch no more finely than tracking's 0.1 s steps, and the two balls differ, so an analysis takes its ball from one table throughout.

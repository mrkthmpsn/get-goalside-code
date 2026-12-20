## statsbomb.shot_freeze_frames v1

One row per player in a shot's freeze frame, which gives players' positions when the shot was taken. The shooter's is the shot's own location in the events table. Locations are on a pitch 120 long and 80 wide, whatever the ground's size, with (0, 0) at the top left. Every player's location is given as if the shooter's team attacks towards x = 120.

| Column | Type | Description |
| --- | --- | --- |
| `event_id` | `string` | id of the shot, as in the events table. |
| `freeze_frame_index` | `int32` | Place of the player in the shot's published list, from 0. |
| `player_id` | `int32` | ID of player_name. |
| `player_name` | `dictionary<values=string, indices=int32, ordered=0>` | The player. |
| `position_id` | `int32` | ID of position_name. |
| `position_name` | `dictionary<values=string, indices=int32, ordered=0>` | Position of the player when the shot was taken. |
| `teammate` | `bool` | Whether the player is on the shooter's team. |
| `location_x` | `float` | x coordinate of the player, in the shooting team's direction, from 0 to 120. |
| `location_y` | `float` | y coordinate of the player, in the shooting team's direction, from 0 to 80. |
| `match_id` (partition) | `int32` | StatsBomb match ID, held in the partition directory name. |

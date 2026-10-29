## skillcorner.phases_of_play v1

One row per phase of play, giving the phase types of the team in possession and of the team out of possession. Column descriptions come from SkillCorner's Phases of Play CSV Specifications (2025-02-16). Frames are tracking frames at 10 fps; some frames of a period fall between phases. x and y are in metres from the centre of the pitch, x along its length, given as if the team in possession attacks towards positive x.

| Column | Type | Description |
| --- | --- | --- |
| `index` | `int32` | Order of the phase within the match; dynamic_events.phase_index refers to it. |
| `frame_start` | `int32` | Tracking frame at which the phase starts, equal to the previous phase's frame_end where they are consecutive. |
| `frame_end` | `int32` | Tracking frame at which the phase ends. |
| `time_start` | `duration[ms]` | Match clock when the phase starts; the second period starts at 45:00. |
| `time_end` | `duration[ms]` | Match clock when the phase ends. |
| `minute_start` | `int32` | Minutes on the clock when the phase starts; 45 at the start of the second period. |
| `second_start` | `int32` | Seconds part of the clock when the phase starts. |
| `duration` | `float` | Length of the phase, in seconds. |
| `period` | `int32` | Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout. |
| `attacking_side_id` | `int32` | ID of attacking_side: 1 left_to_right, 2 right_to_left. |
| `team_in_possession_id` | `int32` | ID of the team in possession. |
| `attacking_side` | `dictionary<values=string, indices=int32, ordered=0>` | Direction the team in possession attacks in this period, left_to_right or right_to_left. |
| `team_in_possession_shortname` | `dictionary<values=string, indices=int32, ordered=0>` | Short name of the team in possession. |
| `n_player_possessions_in_phase` | `int32` | Number of distinct player possessions in the phase. |
| `team_possession_loss_in_phase` | `bool` | Whether the team in possession loses the ball at the end of the phase. |
| `team_possession_lead_to_goal` | `bool` | Whether the team possession ends with a goal. |
| `team_possession_lead_to_shot` | `bool` | Whether at least one shot occurs during or at the end of the team possession. |
| `team_in_possession_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Phase of the team in possession: build_up, create, finish, quick_break, transition, chaotic, direct or set_play. |
| `team_in_possession_phase_type_id` | `int32` | ID of team_in_possession_phase_type, in the PhaseType numbering. |
| `team_out_of_possession_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Phase of the team out of possession, such as low_block, high_block or defending_set_play. |
| `team_out_of_possession_phase_type_id` | `int32` | ID of team_out_of_possession_phase_type, in the PhaseType numbering. |
| `x_start` | `float` | x coordinate (m) of the ball at the start of the phase. |
| `y_start` | `float` | y coordinate (m) of the ball at the start of the phase. |
| `channel_id_start` | `int32` | ID of channel_start: 1 wide_left, 2 half_space_left, 3 center, 4 half_space_right, 5 wide_right. |
| `channel_start` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the ball at the start of the phase. |
| `third_id_start` | `int32` | ID of third_start: 1 defensive_third, 2 middle_third, 3 attacking_third. |
| `third_start` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pitch where the ball is at the start of the phase. |
| `penalty_area_start` | `bool` | Whether the phase starts in the out-of-possession team's penalty area. |
| `x_end` | `float` | x coordinate (m) of the ball at the end of the phase. |
| `y_end` | `float` | y coordinate (m) of the ball at the end of the phase. |
| `channel_id_end` | `int32` | ID of channel_end, numbered as channel_id_start. |
| `channel_end` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the ball at the end of the phase. |
| `third_id_end` | `int32` | ID of third_end, numbered as third_id_start. |
| `third_end` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pitch where the ball is at the end of the phase. |
| `penalty_area_end` | `bool` | Whether the phase ends in the out-of-possession team's penalty area. |
| `team_in_possession_width_start` | `float` | Width (m) of the team in possession at the start of the phase. |
| `team_in_possession_width_end` | `float` | Width (m) of the team in possession at the end of the phase. |
| `team_in_possession_length_start` | `float` | Length (m) of the team in possession at the start of the phase. |
| `team_in_possession_length_end` | `float` | Length (m) of the team in possession at the end of the phase. |
| `team_out_of_possession_width_start` | `float` | Width (m) of the team out of possession at the start of the phase. |
| `team_out_of_possession_width_end` | `float` | Width (m) of the team out of possession at the end of the phase. |
| `team_out_of_possession_length_start` | `float` | Length (m) of the team out of possession at the start of the phase. |
| `team_out_of_possession_length_end` | `float` | Length (m) of the team out of possession at the end of the phase. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

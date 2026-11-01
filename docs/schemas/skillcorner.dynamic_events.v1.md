## skillcorner.dynamic_events v1

One row per Dynamic Events record: player possessions, passing options, off-ball runs and on-ball engagements. Column descriptions come from SkillCorner's Dynamic Events CSV Specifications (2025-02-16), except for the 29 columns marked as absent from it, which are described from their names and published values. Frames are tracking frames at 10 fps. x and y are in metres from the centre of the pitch, x along its length, given as if the event's team attacks towards positive x, so on rows whose attacking_side is right_to_left both are negated relative to tracking.

| Column | Type | Description |
| --- | --- | --- |
| `event_id` | `string` | ID of the event, unique within the match. |
| `index` | `int32` | Order of the event within the match; events at the same time are ordered by ID. |
| `frame_start` | `int32` | Tracking frame at which the event starts. |
| `frame_end` | `int32` | Tracking frame at which the event ends. |
| `frame_physical_start` | `int32` | On-ball engagements: frame from which the player keeps above 15 km/h up to frame_start, or frame_start if they do not reach it. |
| `time_start` | `duration[ms]` | Match clock when the event starts; the second period starts at 45:00. On on-ball engagements, the clock at frame_physical_start. |
| `time_end` | `duration[ms]` | Match clock when the event ends. |
| `minute_start` | `int32` | Minutes on the clock when the event starts; 45 at the start of the second period. |
| `second_start` | `int32` | Seconds part of the clock when the event starts. |
| `duration` | `float` | Length of the event, in seconds. |
| `period` | `int32` | Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout. |
| `attacking_side_id` | `int32` | ID of attacking_side: 1 left_to_right, 2 right_to_left. |
| `attacking_side` | `dictionary<values=string, indices=int32, ordered=0>` | Direction the event player's team attacks in this period, left_to_right or right_to_left. |
| `event_type_id` | `int32` | ID of event_type: 1 off_ball_run, 7 passing_option, 8 player_possession, 9 on_ball_engagement. |
| `event_type` | `dictionary<values=string, indices=int32, ordered=0>` | Type of the event: player_possession, passing_option, off_ball_run or on_ball_engagement. |
| `event_subtype_id` | `int32` | ID of event_subtype. |
| `event_subtype` | `dictionary<values=string, indices=int32, ordered=0>` | Subtype of an off-ball run or on-ball engagement; null for player possessions and passing options. |
| `player_id` | `int32` | ID of the player performing the event. |
| `player_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the player performing the event. |
| `player_position_id` | `int32` | ID of player_position, from 1 (GK) to 20 (RF). |
| `player_position` | `dictionary<values=string, indices=int32, ordered=0>` | Position of the player performing the event, such as GK, LB or CF. |
| `player_in_possession_id` | `int32` | ID of the player in possession. |
| `player_in_possession_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the player in possession. |
| `player_in_possession_position_id` | `int32` | ID of player_in_possession_position, from 1 (GK) to 20 (RF). |
| `player_in_possession_position` | `dictionary<values=string, indices=int32, ordered=0>` | Position of the player in possession. |
| `team_id` | `int32` | ID of the team of the player performing the event. |
| `team_shortname` | `dictionary<values=string, indices=int32, ordered=0>` | Short name of the team of the player performing the event. |
| `x_start` | `float` | x coordinate (m) of the event player at the start of the event. |
| `y_start` | `float` | y coordinate (m) of the event player at the start of the event. |
| `channel_id_start` | `int32` | ID of channel_start: 1 wide_left, 2 half_space_left, 3 center, 4 half_space_right, 5 wide_right. |
| `channel_start` | `dictionary<values=string, indices=int32, ordered=0>` | Channel where the event starts. |
| `third_id_start` | `int32` | ID of third_start: 1 defensive_third, 2 middle_third, 3 attacking_third. |
| `third_start` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pitch where the event starts. |
| `penalty_area_start` | `bool` | Whether the event starts in the penalty area. |
| `x_end` | `float` | x coordinate (m) of the event player at the end of the event. |
| `y_end` | `float` | y coordinate (m) of the event player at the end of the event. |
| `channel_id_end` | `int32` | ID of channel_end, numbered as channel_id_start. |
| `channel_end` | `dictionary<values=string, indices=int32, ordered=0>` | Channel where the event ends. |
| `third_id_end` | `int32` | ID of third_end, numbered as third_id_start. |
| `third_end` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pitch where the event ends. |
| `penalty_area_end` | `bool` | Whether the event ends in the penalty area. |
| `associated_player_possession_event_id` | `string` | event_id of the player possession the event is associated with. |
| `associated_player_possession_frame_start` | `int32` | Frame at which the associated player possession starts. |
| `associated_player_possession_frame_end` | `int32` | Frame at which the associated player possession ends. |
| `associated_player_possession_end_type_id` | `int32` | ID of associated_player_possession_end_type. |
| `associated_player_possession_end_type` | `dictionary<values=string, indices=int32, ordered=0>` | How the associated player possession ended: pass, shot, clearance, foul_suffered, possession_loss or unknown. |
| `associated_off_ball_run_event_id` | `string` | Passing options: event_id of the off-ball run the same player is making, or null. |
| `associated_off_ball_run_subtype_id` | `int32` | ID of associated_off_ball_run_subtype. |
| `associated_off_ball_run_subtype` | `dictionary<values=string, indices=int32, ordered=0>` | Passing options: subtype of the off-ball run the same player is making, or null. |
| `game_state_id` | `int32` | ID of game_state: 1 winning, 2 losing, 3 drawing. |
| `game_state` | `dictionary<values=string, indices=int32, ordered=0>` | Whether the event player's team is winning, losing or drawing when the event starts. |
| `team_score` | `int32` | Goals scored by the event player's team when the event starts. |
| `opponent_team_score` | `int32` | Goals scored by the opponents when the event starts. |
| `phase_index` | `int32` | index of the phase of play the event is in, matching phases_of_play.index. |
| `player_possession_phase_index` | `int32` | Player possessions: position of the possession within its phase, from 1 to n_player_possessions_in_phase. |
| `first_player_possession_in_team_possession` | `bool` | Player possessions: whether this is the first player possession of the team possession. |
| `last_player_possession_in_team_possession` | `bool` | Player possessions: whether this is the last player possession of the team possession. |
| `lead_to_different_phase` | `bool` | Player possessions: whether the possession ends the team possession or the next player possession is in a different phase. |
| `issued_from_different_phase` | `bool` | Player possessions: whether the possession starts the team possession or the previous player possession is in a different phase. |
| `n_player_possessions_in_phase` | `int32` | Number of player possessions in the same phase as this one. |
| `team_possession_loss_in_phase` | `bool` | Whether the team possession ends during the current phase; temporary disruptions do not end it. |
| `team_in_possession_phase_type_id` | `int32` | ID of team_in_possession_phase_type, in the PhaseType numbering. |
| `team_in_possession_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Phase of play of the team in possession, such as build_up, create or set_play. |
| `team_out_of_possession_phase_type_id` | `int32` | ID of team_out_of_possession_phase_type, in the PhaseType numbering. |
| `team_out_of_possession_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Phase of play of the team out of possession, such as low_block or high_block. |
| `current_team_in_possession_next_phase_type_id` | `int32` | ID of current_team_in_possession_next_phase_type. |
| `current_team_in_possession_next_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Next phase of the team now in possession, an out-of-possession phase if it loses the ball in the current one. |
| `current_team_out_of_possession_next_phase_type_id` | `int32` | ID of current_team_out_of_possession_next_phase_type. |
| `current_team_out_of_possession_next_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Next phase of the team now out of possession, an in-possession phase if it regains the ball in the current one. |
| `current_team_in_possession_previous_phase_type_id` | `int32` | ID of current_team_in_possession_previous_phase_type. |
| `current_team_in_possession_previous_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Previous phase of the team now in possession, in or out of possession depending on who had the ball. |
| `current_team_out_of_possession_previous_phase_type_id` | `int32` | ID of current_team_out_of_possession_previous_phase_type. |
| `current_team_out_of_possession_previous_phase_type` | `dictionary<values=string, indices=int32, ordered=0>` | Previous phase of the team now out of possession, in or out of possession depending on who had the ball. |
| `game_interruption_before_id` | `int32` | ID of game_interruption_before, in the GameInterruption numbering. |
| `game_interruption_before` | `dictionary<values=string, indices=int32, ordered=0>` | Stoppage before the player possession, such as throw_in_for; null if another player possession preceded it. |
| `game_interruption_after_id` | `int32` | ID of game_interruption_after, in the GameInterruption numbering. |
| `game_interruption_after` | `dictionary<values=string, indices=int32, ordered=0>` | Stoppage after the player possession; null if another player possession followed it. |
| `start_type_id` | `int32` | ID of start_type, in the StartType numbering. |
| `start_type` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: how the player got the ball, such as pass_reception, recovery or keep_possession. |
| `end_type_id` | `int32` | ID of end_type, in the EndType numbering. |
| `end_type` | `dictionary<values=string, indices=int32, ordered=0>` | How a player possession ended (such as pass or shot) or an on-ball engagement turned out (such as direct_regain). |
| `pass_angle_received` | `float` | Angle (degrees) of the received pass's trajectory before reception, relative to the direction of attack; null if not started by a pass reception. |
| `pass_direction_received_id` | `int32` | ID of pass_direction_received: 1 forward, 2 backward, 3 sideway left, 4 sideway right. |
| `pass_direction_received` | `dictionary<values=string, indices=int32, ordered=0>` | Direction of the received pass before the player's first touch. |
| `pass_distance_received` | `float` | Distance (m) from the pass location to where the player received it and started the possession. |
| `pass_range_received_id` | `int32` | ID of pass_range_received: 1 short, 2 medium, 3 long. |
| `pass_range_received` | `dictionary<values=string, indices=int32, ordered=0>` | Range of the received pass: short (under 15 m), medium (15 to 30 m) or long (over 30 m). |
| `pass_outcome_id` | `int32` | ID of pass_outcome: 1 successful, 2 unsuccessful, 3 offside. |
| `pass_outcome` | `dictionary<values=string, indices=int32, ordered=0>` | Outcome of the pass that ended the player possession; null if it did not end with a pass. |
| `targeted_passing_option_event_id` | `string` | Player possessions: event_id of the passing option the player passed to, or null if there was no pass attempt. |
| `high_pass` | `bool` | Whether the ball's maximum height during the pass was above 1.8 m; null where no pass or its trajectory cannot be assessed. |
| `lead_to_shot` | `bool` | Whether there is a shot within 10 seconds of the end of the event. |
| `lead_to_goal` | `bool` | Whether there is a goal within 10 seconds of the end of the event. |
| `targeted` | `bool` | Passing options and off-ball runs: whether the player is targeted by a pass. |
| `received` | `bool` | Passing options and off-ball runs: whether the player receives the ball. |
| `received_in_space` | `bool` | Whether the ball is received with the nearest opponent at least 3 m away; null if not received. |
| `possession_danger` | `bool` | On-ball engagements: whether the team in possession's expected possession value is above 3% for at least one frame between the engagement's start and the possession's end. |
| `beaten_by_possession` | `bool` | On-ball engagements: whether the defender, goal-side and close enough to intervene, failed to stop the possession significantly raising the chance of scoring. |
| `beaten_by_movement` | `bool` | On-ball engagements: whether the defender, positioned to control the receiver, failed to stop a significant rise in the chance of scoring between the pass and its reception. |
| `stop_possession_danger` | `bool` | On-ball engagements: whether a high-danger possession ended with the close defender intercepting or regaining the ball. |
| `reduce_possession_danger` | `bool` | On-ball engagements: whether the chance of scoring fell significantly from its peak while the defender was goal-side and within 5 m, the possession not ending in a shot. |
| `force_backward` | `bool` | On-ball engagements: whether the engagement forced the player in possession into a backward pass. |
| `distance_covered` | `float` | Distance (m) the player covers along their trajectory during the event; on-ball engagements from frame_physical_start. |
| `trajectory_angle` | `float` | Angle (degrees) of the player's movement from start to end location, relative to the direction of attack. |
| `trajectory_direction_id` | `int32` | ID of trajectory_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right. |
| `trajectory_direction` | `dictionary<values=string, indices=int32, ordered=0>` | Direction of the player's trajectory. |
| `in_to_out` | `bool` | Whether the player moved sideways from a central channel outward; null if they covered less than 2 m. |
| `out_to_in` | `bool` | Whether the player moved sideways from a wide channel inward; null if they covered less than 2 m. |
| `speed_avg` | `float` | Average speed (km/h) of the player while detected on screen; on-ball engagements from frame_physical_start; null if not reliable. |
| `speed_avg_band_id` | `int32` | ID of speed_avg_band: 1 jogging, 2 running, 3 hsr, 4 sprinting. |
| `speed_avg_band` | `dictionary<values=string, indices=int32, ordered=0>` | Band of speed_avg: jogging (under 15 km/h), running (15 to 20), hsr (20 to 25) or sprinting (over 25). |
| `location_to_player_in_possession_id_start` | `int32` | ID of location_to_player_in_possession_start: 1 behind, 2 same_line, 3 ahead. |
| `location_to_player_in_possession_start` | `dictionary<values=string, indices=int32, ordered=0>` | Position along x relative to the player in possession at the start of the event. |
| `location_to_player_in_possession_id_end` | `int32` | ID of location_to_player_in_possession_end, numbered as at the start. |
| `location_to_player_in_possession_end` | `dictionary<values=string, indices=int32, ordered=0>` | Position along x relative to the player in possession at the end of the event. |
| `distance_to_player_in_possession_start` | `float` | Distance (m) to the player in possession at the start of the event. |
| `distance_to_player_in_possession_end` | `float` | Distance (m) to the player in possession at the end of the event. |
| `player_in_possession_x_start` | `float` | x coordinate (m) of the player in possession at the start of the event. |
| `player_in_possession_y_start` | `float` | y coordinate (m) of the player in possession at the start of the event. |
| `player_in_possession_channel_id_start` | `int32` | ID of player_in_possession_channel_start, numbered as channel_id_start. |
| `player_in_possession_channel_start` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the player in possession at the start of the event, who may not have touched the ball yet. |
| `player_in_possession_third_id_start` | `int32` | ID of player_in_possession_third_start, numbered as third_id_start. |
| `player_in_possession_third_start` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the player in possession at the start of the event. |
| `player_in_possession_penalty_area_start` | `bool` | Whether the player in possession is in the penalty area at the start of the event. |
| `player_in_possession_x_end` | `float` | x coordinate (m) of the player in possession at the end of the event. |
| `player_in_possession_y_end` | `float` | y coordinate (m) of the player in possession at the end of the event. |
| `player_in_possession_channel_id_end` | `int32` | ID of player_in_possession_channel_end, numbered as channel_id_start. |
| `player_in_possession_channel_end` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the player in possession at the end of the event. |
| `player_in_possession_third_id_end` | `int32` | ID of player_in_possession_third_end, numbered as third_id_start. |
| `player_in_possession_third_end` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the player in possession at the end of the event. |
| `player_in_possession_penalty_area_end` | `bool` | Whether the player in possession is in the penalty area at the end of the event. |
| `passing_option_at_player_possession_start` | `bool` | Whether the player was a passing option during the first 0.5 s of the associated player possession. |
| `xloss_player_possession_start` | `float` | Probability that the player in possession loses the ball during the possession, shots excluded, at its start. |
| `xloss_player_possession_end` | `float` | Probability that the player in possession loses the ball, shots excluded, at the end of the possession. |
| `xloss_player_possession_max` | `float` | Highest probability of losing the ball, shots excluded, over the possession. |
| `xshot_player_possession_start` | `float` | Probability that the possession results in a shot, at its start. |
| `xshot_player_possession_end` | `float` | Probability that the possession results in a shot, at its end. |
| `xshot_player_possession_max` | `float` | Highest probability of the possession ending in a shot, over the possession. |
| `reception_difficulty_start` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: rating of the reception's difficulty, very_easy to very_hard. Not in the 2025-02-16 specification. |
| `reception_difficulty_start_id` | `int32` | ID of reception_difficulty_start, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `time_to_impact_start` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: rating, very_easy to very_hard, of the time before opponents can reach the player, at the start. Not in the 2025-02-16 specification. |
| `time_to_impact_start_id` | `int32` | ID of time_to_impact_start, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `space_constraint_start` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: rating, very_easy to very_hard, of the space around the player at the start. Not in the 2025-02-16 specification. |
| `space_constraint_start_id` | `int32` | ID of space_constraint_start, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `passing_option_ease_start` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: rating, very_easy to very_hard, of the passing options available at the start. Not in the 2025-02-16 specification. |
| `passing_option_ease_start_id` | `int32` | ID of passing_option_ease_start, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `overall_pressure_start` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: pressure on the player at the start, no_pressure to very_high_pressure. Not in the 2025-02-16 specification. |
| `overall_pressure_start_id` | `int32` | ID of overall_pressure_start, 1 (no_pressure) to 5 (very_high_pressure). Not in the 2025-02-16 specification. |
| `time_to_impact_end` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: time_to_impact rating at the end of the possession. Not in the 2025-02-16 specification. |
| `time_to_impact_end_id` | `int32` | ID of time_to_impact_end, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `passing_option_ease_end` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: passing_option_ease rating at the end of the possession. Not in the 2025-02-16 specification. |
| `passing_option_ease_end_id` | `int32` | ID of passing_option_ease_end, 1 (very_easy) to 5 (very_hard). Not in the 2025-02-16 specification. |
| `overall_pressure_end` | `dictionary<values=string, indices=int32, ordered=0>` | Player possessions: pressure on the player at the end, no_pressure to very_high_pressure. Not in the 2025-02-16 specification. |
| `overall_pressure_end_id` | `int32` | ID of overall_pressure_end, 1 (no_pressure) to 5 (very_high_pressure). Not in the 2025-02-16 specification. |
| `player_targeted_id` | `int32` | Player possessions: ID of the pass target; on-ball engagements: ID of the player engaged. Null if there is no pass or no identifiable target. |
| `player_targeted_name` | `dictionary<values=string, indices=int32, ordered=0>` | Name of the player in player_targeted_id. |
| `player_targeted_position_id` | `int32` | ID of player_targeted_position, from 1 (GK) to 20 (RF). |
| `player_targeted_position` | `dictionary<values=string, indices=int32, ordered=0>` | Position of the player in player_targeted_id. |
| `player_targeted_x_pass` | `float` | x coordinate (m) of the pass target at the moment of the final pass. |
| `player_targeted_y_pass` | `float` | y coordinate (m) of the pass target at the moment of the final pass. |
| `player_targeted_channel_pass_id` | `int32` | ID of player_targeted_channel_pass, numbered as channel_id_start. |
| `player_targeted_channel_pass` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the pass target at the moment of the final pass. |
| `player_targeted_third_pass_id` | `int32` | ID of player_targeted_third_pass, numbered as third_id_start. |
| `player_targeted_third_pass` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pass target at the moment of the final pass. |
| `player_targeted_penalty_area_pass` | `bool` | Whether the pass target is in the penalty area at the moment of the final pass. |
| `player_targeted_x_reception` | `float` | x coordinate (m) of the pass target at reception; null if no complete pass. |
| `player_targeted_y_reception` | `float` | y coordinate (m) of the pass target at reception; null if no complete pass. |
| `player_targeted_channel_reception_id` | `int32` | ID of player_targeted_channel_reception, numbered as channel_id_start. |
| `player_targeted_channel_reception` | `dictionary<values=string, indices=int32, ordered=0>` | Channel of the pass target at reception. |
| `player_targeted_third_reception_id` | `int32` | ID of player_targeted_third_reception, numbered as third_id_start. |
| `player_targeted_third_reception` | `dictionary<values=string, indices=int32, ordered=0>` | Third of the pass target at reception. |
| `player_targeted_penalty_area_reception` | `bool` | Whether the pass target is in the penalty area at reception. |
| `player_targeted_distance_to_goal_start` | `float` | On-ball engagements: distance (m) from the engaged player to the engaging player's goal at the start of the event. |
| `player_targeted_distance_to_goal_end` | `float` | On-ball engagements: distance (m) from the engaged player to the engaging player's goal at the end of the event. |
| `player_targeted_angle_to_goal_start` | `float` | On-ball engagements: angle (degrees) of the engaged player to the engaging player's goal at the start of the event. |
| `player_targeted_angle_to_goal_end` | `float` | On-ball engagements: angle (degrees) of the engaged player to the engaging player's goal at the end of the event. |
| `player_targeted_average_speed` | `float` | On-ball engagements: average speed (km/h) of the engaged player from frame_physical_start to frame_end. |
| `player_targeted_speed_avg_band_id` | `int32` | ID of player_targeted_speed_avg_band, numbered as speed_avg_band_id. |
| `player_targeted_speed_avg_band` | `dictionary<values=string, indices=int32, ordered=0>` | Band of player_targeted_average_speed, as speed_avg_band. |
| `speed_difference` | `float` | On-ball engagements: speed_avg minus player_targeted_average_speed; null if either is missing. |
| `player_targeted_xpass_completion` | `float` | Player possessions: probability of completing the final pass to its target. |
| `player_targeted_difficult_pass_target` | `bool` | Player possessions: whether player_targeted_xpass_completion is below 0.65. |
| `player_targeted_xthreat` | `float` | Player possessions: probability of a goal within 10 s of the final pass being completed, computed at the pass. |
| `player_targeted_dangerous` | `bool` | Player possessions: whether player_targeted_xthreat is above 2%. |
| `interplayer_distance` | `float` | Distance (m) from the pass location to the target (player possessions) or to the player (passing options) at the moment of the pass. |
| `interplayer_distance_range_id` | `int32` | ID of interplayer_distance_range: 1 short, 2 medium, 3 long. |
| `interplayer_distance_range` | `dictionary<values=string, indices=int32, ordered=0>` | Range of interplayer_distance: short (under 15 m), medium (15 to 30 m) or long (over 30 m). |
| `interplayer_distance_start` | `float` | On-ball engagements: distance (m) between the player and the engaged player at the start of the event. |
| `interplayer_distance_end` | `float` | On-ball engagements: distance (m) between the player and the engaged player at the end of the event. |
| `interplayer_distance_min` | `float` | On-ball engagements: smallest distance (m) to the engaged player while that player has the ball. |
| `interplayer_distance_start_physical` | `float` | On-ball engagements: distance (m) to the engaged player at frame_physical_start. |
| `close_at_player_possession_start` | `bool` | On-ball engagements: whether the defender is within 1.5 m and goal-side when the player possession starts; null if they do not overlap. |
| `interplayer_angle` | `float` | Angle (degrees) between the direction of attack and the vector from the pass location to the target (or the player, for passing options). |
| `interplayer_direction_id` | `int32` | ID of interplayer_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right. |
| `interplayer_direction` | `dictionary<values=string, indices=int32, ordered=0>` | Direction of interplayer_angle. |
| `angle_of_engagement` | `float` | On-ball engagements: angle (degrees) between the player's and the engaged player's velocities at the start of the event. |
| `goal_side_start` | `bool` | On-ball engagements: whether the player is closer to the centre of their own goal than the engaged player at the start. |
| `goal_side_end` | `bool` | On-ball engagements: whether the player is closer to the centre of their own goal than the engaged player at the end. |
| `last_defensive_line_x_start` | `float` | x coordinate (m) of the last defender at the start of the event. |
| `last_defensive_line_x_end` | `float` | x coordinate (m) of the last defender at the end of the event. |
| `delta_to_last_defensive_line_start` | `float` | Distance (m) along x from the last defender to the player at the start; negative once the player is past the line. |
| `delta_to_last_defensive_line_end` | `float` | Distance (m) along x from the last defender to the player at the end; negative once the player is past the line. |
| `delta_to_last_defensive_line_gain` | `float` | delta_to_last_defensive_line_end minus delta_to_last_defensive_line_start. |
| `last_defensive_line_height_start` | `float` | Distance (m) from the last defender to their own goal at the start of the event. |
| `last_defensive_line_height_end` | `float` | Distance (m) from the last defender to their own goal at the end of the event. |
| `last_defensive_line_height_gain` | `float` | last_defensive_line_height_end minus last_defensive_line_height_start. |
| `inside_defensive_shape_start` | `bool` | Whether the player starts the event inside the smallest convex polygon holding every opponent. |
| `inside_defensive_shape_end` | `bool` | Whether the player ends the event inside the smallest convex polygon holding every opponent. |
| `n_teammates_ahead_end` | `int32` | Number of teammates between the player and the opponents' goal at the end of the event. |
| `n_teammates_ahead_start` | `int32` | Number of teammates between the player and the opponents' goal at the start of the event. |
| `n_player_targeted_opponents_ahead_start` | `int32` | On-ball engagements: opponents between the engaged player and their opponents' goal at the start. |
| `n_player_targeted_opponents_ahead_end` | `int32` | On-ball engagements: opponents between the engaged player and their opponents' goal at the end. |
| `n_player_targeted_teammates_ahead_start` | `int32` | On-ball engagements: teammates between the engaged player and their opponents' goal at the start. |
| `n_player_targeted_teammates_ahead_end` | `int32` | On-ball engagements: teammates between the engaged player and their opponents' goal at the end. |
| `n_player_targeted_teammates_within_5m_start` | `int32` | On-ball engagements: teammates within 5 m of the engaged player at the start. |
| `n_player_targeted_teammates_within_5m_end` | `int32` | On-ball engagements: teammates within 5 m of the engaged player at the end. |
| `n_player_targeted_opponents_within_5m_start` | `int32` | On-ball engagements: opponents within 5 m of the engaged player at the start. |
| `n_player_targeted_opponents_within_5m_end` | `int32` | On-ball engagements: opponents within 5 m of the engaged player at the end. |
| `separation_start` | `float` | Distance (m) to the closest opponent at the start of the event. |
| `separation_end` | `float` | Distance (m) to the closest opponent at the end of the event. |
| `separation_gain` | `float` | separation_end minus separation_start; positive when the player gained separation. |
| `pass_distance` | `float` | Distance (m) from the pass location to the reception location of a completed pass; null otherwise. |
| `pass_range_id` | `int32` | ID of pass_range: 1 short, 2 medium, 3 long. |
| `pass_range` | `dictionary<values=string, indices=int32, ordered=0>` | Range of pass_distance: short (under 15 m), medium (15 to 30 m) or long (over 30 m). |
| `pass_angle` | `float` | Angle (degrees) between the direction of attack and the vector from pass to reception of a completed pass; null otherwise. |
| `pass_direction_id` | `int32` | ID of pass_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right. |
| `pass_direction` | `dictionary<values=string, indices=int32, ordered=0>` | Direction of pass_angle. |
| `pass_ahead` | `bool` | Whether the target (or, for passing options, the player) is at least 3 m ahead of the player in possession along x at the pass. |
| `passing_option_at_pass_moment` | `bool` | Passing options: whether the player is a passing option in the 0.5 s before the player in possession attempts a pass. |
| `dangerous` | `bool` | Passing options: whether xthreat is above 0.02, assuming the pass reaches the player. |
| `difficult_pass_target` | `bool` | Passing options: whether xpass_completion is below 0.65. |
| `xthreat` | `float` | Passing options: probability of a goal within 10 s of the player being successfully passed to, at the passing moment or the pass. |
| `xpass_completion` | `float` | Passing options: probability of completing a pass to the player, at the passing moment or the pass. |
| `passing_option_score` | `float` | Passing options: likelihood that the player will be passed to. |
| `predicted_passing_option` | `bool` | Passing options: whether the player is predicted to be a passing option, with passing_option_score at least 0.6. |
| `peak_passing_option_frame` | `int32` | Passing options: frame taken as the passing moment, the pass frame if targeted, otherwise estimated. |
| `n_simultaneous_passing_options` | `int32` | Passing options: number of passing options overlapping this one or within 5 frames of it. |
| `organised_defense` | `bool` | Whether the defence is organised at the passing moment; the line break and structure columns are filled only when it is. |
| `defensive_structure` | `int32` | Defensive structure used for line breaks at the pass, such as 442; null unless organised_defense. |
| `n_defensive_lines` | `int32` | Number of blocks of 2 or more players in defensive_structure; null unless organised_defense. |
| `first_line_break` | `bool` | Whether the pass breaks (or, if incomplete, would break) the first defensive line; null if it cannot be evaluated or there is no first line. |
| `first_line_break_type_id` | `int32` | ID of first_line_break_type: 1 through, 2 around. |
| `first_line_break_type` | `dictionary<values=string, indices=int32, ordered=0>` | How the first line was broken, through or around; null if it was not. |
| `second_last_line_break` | `bool` | Whether the pass breaks (or would break) the middle defensive line; null if it cannot be evaluated or there is no middle line. |
| `second_last_line_break_type_id` | `int32` | ID of second_last_line_break_type: 1 through, 2 around. |
| `second_last_line_break_type` | `dictionary<values=string, indices=int32, ordered=0>` | How the middle line was broken, through or around; null if it was not. |
| `last_line_break` | `bool` | Whether the pass breaks (or would break) the last defensive line; null if it cannot be evaluated or there is no last line. |
| `last_line_break_type_id` | `int32` | ID of last_line_break_type: 1 through, 2 around. |
| `last_line_break_type` | `dictionary<values=string, indices=int32, ordered=0>` | How the last line was broken, through or around; null if it was not. |
| `furthest_line_break_id` | `int32` | ID of furthest_line_break: 1 first_line, 2 second_last_line, 3 last_line. |
| `furthest_line_break` | `dictionary<values=string, indices=int32, ordered=0>` | The broken (or breakable) line closest to the opponents' goal; null if no line is broken. |
| `furthest_line_break_type_id` | `int32` | ID of furthest_line_break_type: 1 through, 2 around. |
| `furthest_line_break_type` | `dictionary<values=string, indices=int32, ordered=0>` | How furthest_line_break was broken, through or around. |
| `n_opponents_ahead_player_in_possession_pass_moment` | `int32` | Number of opponents ahead of the player in possession at the pass moment. Not in the 2025-02-16 specification. |
| `n_opponents_ahead_pass_reception` | `int32` | Number of opponents ahead of the receiver at the pass reception; null if the reception location cannot be determined. |
| `n_opponents_bypassed` | `int32` | Opponents ahead of the passer at release minus opponents ahead of the target at reception (or of the potential target, for incomplete passes); negative for backward passes. |
| `one_touch` | `bool` | Player possessions: whether the possession was a one-touch play. |
| `quick_pass` | `bool` | Player possessions: whether the possession lasts under 1 s and ends with a pass, without being one-touch. |
| `carry` | `bool` | Player possessions: whether the player covers at least 2 m during the possession. |
| `forward_momentum` | `bool` | Player possessions: whether the forward momentum conditions are met. |
| `is_header` | `bool` | Player possessions: whether the possession was a header. |
| `hand_pass` | `bool` | Goalkeeper possessions: whether the possession ends with a hand pass; null if the player is not the goalkeeper. |
| `initiate_give_and_go` | `bool` | Player possessions: whether the player makes a qualifying off-ball run within 2 s of passing. |
| `n_passing_options` | `int32` | Player possessions: number of passing options during the possession. |
| `n_off_ball_runs` | `int32` | Player possessions: number of off-ball runs during the possession. |
| `n_passing_options_line_break` | `int32` | Player possessions: passing options offering a line break. |
| `n_passing_options_first_line_break` | `int32` | Player possessions: passing options whose furthest breakable line is the first line. |
| `n_passing_options_second_last_line_break` | `int32` | Player possessions: passing options whose furthest breakable line is the middle line. |
| `n_passing_options_last_line_break` | `int32` | Player possessions: passing options whose furthest breakable line is the last line. |
| `n_passing_options_ahead` | `int32` | Player possessions: passing options at least 3 m ahead along x at some moment. |
| `n_passing_options_dangerous_difficult` | `int32` | Player possessions: passing options that are dangerous and difficult. |
| `n_passing_options_dangerous_not_difficult` | `int32` | Player possessions: passing options that are dangerous and not difficult. |
| `n_passing_options_not_dangerous_not_difficult` | `int32` | Player possessions: passing options that are neither dangerous nor difficult. |
| `n_passing_options_not_dangerous_difficult` | `int32` | Player possessions: passing options that are difficult and not dangerous. |
| `n_passing_options_at_start` | `int32` | Player possessions: passing options in the first 0.5 s; null if the possession lasts under 0.5 s. |
| `n_passing_options_at_end` | `int32` | Player possessions: passing options in the last 0.5 s; null if the possession lasts under 0.5 s. |
| `n_passing_options_ahead_at_start` | `int32` | Player possessions: passing options at least 3 m ahead along x in the first 0.5 s. |
| `n_passing_options_ahead_at_end` | `int32` | Player possessions: passing options at least 3 m ahead along x in the last 0.5 s. |
| `n_simultaneous_runs` | `int32` | Off-ball runs: number of off-ball runs overlapping this one or within 5 frames of it. |
| `give_and_go` | `bool` | Off-ball runs: whether the player starts the run less than 2 s after passing the ball. |
| `intended_run_behind` | `bool` | Runs in behind: whether the player shows intent to run behind the defensive line; null for other subtypes. |
| `push_defensive_line` | `bool` | Runs in behind: whether the last defender moves back at least 10 m during the run; null for other subtypes. |
| `break_defensive_line` | `bool` | Runs in behind: whether the player is 1 m behind the last defender in some frame within 1 s of the run's end; null for other subtypes. |
| `passing_option_at_start` | `bool` | Off-ball runs: whether the player was a passing option in the first 0.5 s of the run. |
| `n_opponents_ahead_end` | `int32` | Number of opponents, goalkeeper excluded, between the player and the opponents' goal at the end of the event. |
| `n_opponents_ahead_start` | `int32` | Number of opponents, goalkeeper excluded, between the player and the opponents' goal at the start of the event. |
| `n_opponents_overtaken` | `int32` | n_opponents_ahead_start minus n_opponents_ahead_end. |
| `affected_line_breaking_passing_option_id` | `string` | On-ball engagements: event_id of the possessor's most likely line-breaking, non-difficult passing option; null if none. |
| `affected_line_break_id` | `int32` | ID of affected_line_break: 1 first_line, 2 second_last_line, 3 last_line. |
| `affected_line_break` | `dictionary<values=string, indices=int32, ordered=0>` | On-ball engagements: the furthest line that option breaks or would break. |
| `affected_line_breaking_passing_option_attempted` | `bool` | On-ball engagements: whether the player in possession passed to that option. |
| `affected_line_breaking_passing_option_xthreat` | `float` | On-ball engagements: xthreat of that option. |
| `affected_line_breaking_passing_option_dangerous` | `bool` | On-ball engagements: whether that option was dangerous. |
| `affected_line_breaking_passing_option_run_subtype_id` | `int32` | ID of affected_line_breaking_passing_option_run_subtype. |
| `affected_line_breaking_passing_option_run_subtype` | `dictionary<values=string, indices=int32, ordered=0>` | On-ball engagements: subtype of the off-ball run that option is making, if any. |
| `pressing_chain` | `bool` | On-ball engagements: whether the event is part of a pressing chain. |
| `pressing_chain_length` | `int32` | On-ball engagements: number of pressing events in the chain; null outside a chain. |
| `pressing_chain_end_type_id` | `int32` | ID of pressing_chain_end_type: 1 regain, 2 disruption. |
| `pressing_chain_end_type` | `dictionary<values=string, indices=int32, ordered=0>` | On-ball engagements: outcome of the pressing chain, regain or disruption; null outside a chain or if possession was kept. |
| `pressing_chain_index` | `int32` | On-ball engagements: number of the pressing chain within the match. |
| `index_in_pressing_chain` | `int32` | On-ball engagements: position of the engagement within its pressing chain, by start frame. |
| `simultaneous_defensive_engagement_same_target` | `bool` | On-ball engagements: whether another engagement on the same target shares at least one frame with this one. |
| `simultaneous_defensive_engagement_same_target_rank` | `int32` | On-ball engagements: rank by start frame among simultaneous engagements on the same target; null if there are none. |
| `consecutive_on_ball_engagements` | `bool` | On-ball engagements: whether the player made another on-ball engagement in the preceding 4 s. |
| `is_player_possession_start_matched` | `bool` | Whether the start of the player possession is matched with the tracking data from player and ball positions. |
| `is_player_possession_end_matched` | `bool` | Whether the end of the player possession is matched with the tracking data from player and ball positions. |
| `is_previous_pass_matched` | `bool` | Whether the pass reception starting the possession is matched with the tracking; null if not started by a pass reception. |
| `is_pass_reception_matched` | `bool` | Whether the reception of the possession's final completed pass is matched with the tracking; null if none. |
| `fully_extrapolated` | `bool` | Whether the player is never detected in the video during the event, so their positions are all extrapolated. |
| `possession_epv_for_start` | `float` | Player possessions: expected possession value of the team in possession at the start. Not in the 2025-02-16 specification. |
| `possession_epv_for_end` | `float` | Player possessions: expected possession value of the team in possession at the end. Not in the 2025-02-16 specification. |
| `possession_epv_against_start` | `float` | Player possessions: expected possession value of the opponents at the start. Not in the 2025-02-16 specification. |
| `possession_epv_against_end` | `float` | Player possessions: expected possession value of the opponents at the end. Not in the 2025-02-16 specification. |
| `pass_reception_epv_for` | `float` | Player possessions: expected possession value of the team in possession at the reception of the final pass. Not in the 2025-02-16 specification. |
| `pass_reception_epv_against` | `float` | Player possessions: expected possession value of the opponents at the reception of the final pass. Not in the 2025-02-16 specification. |
| `possession_epv_total` | `float` | Player possessions: total change in expected possession value over the possession. Not in the 2025-02-16 specification. |
| `pass_epv_total` | `float` | Player possessions: total change in expected possession value from the final pass. Not in the 2025-02-16 specification. |
| `possession_epv_delta_for` | `float` | Player possessions: change in the team in possession's expected possession value over the possession. Not in the 2025-02-16 specification. |
| `possession_epv_delta_against` | `float` | Player possessions: change in the opponents' expected possession value over the possession. Not in the 2025-02-16 specification. |
| `pass_epv_delta_for` | `float` | Player possessions: change in the team in possession's expected possession value from the final pass. Not in the 2025-02-16 specification. |
| `pass_epv_delta_against` | `float` | Player possessions: change in the opponents' expected possession value from the final pass. Not in the 2025-02-16 specification. |
| `match_id` (partition) | `int32` | SkillCorner match ID, held in the partition directory name. |

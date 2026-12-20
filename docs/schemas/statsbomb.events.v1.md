## statsbomb.events v1

One row per event of a match, of every type, in published order. Column descriptions come from StatsBomb's Open Data Events specification (v4.0.0). Nested JSON keys are joined with _, so shot.outcome.name is shot_outcome_name, and the columns of one event type are null on the others. The line-ups of Starting XI and Tactical Shift events are left out. Locations are on a pitch 120 long and 80 wide, whatever the ground's size, with (0, 0) at the top left. Each event's locations are given as if its own team attacks towards x = 120, so the same spot in an opponent's event is at (120 - x, 80 - y).

| Column | Type | Description |
| --- | --- | --- |
| `id` | `string` | ID of the event, a UUID. |
| `index` | `int32` | Order of the event within the match, from 1. |
| `period` | `int32` | Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout. |
| `timestamp` | `duration[ms]` | Time since the start of the period, to the millisecond. |
| `minute` | `int32` | Minutes on the match clock, which restarts at 45 for the second half and 90 for extra time. |
| `second` | `int32` | Seconds part of the match clock. |
| `type_id` | `int32` | ID of type_name. |
| `type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Type of the event, in the EventType numbering. |
| `possession` | `int32` | Number of the possession within the match. |
| `possession_team_id` | `int32` | ID of possession_team_name. |
| `possession_team_name` | `dictionary<values=string, indices=int32, ordered=0>` | Team in possession, which can differ from the event's team. |
| `play_pattern_id` | `int32` | ID of play_pattern_name. |
| `play_pattern_name` | `dictionary<values=string, indices=int32, ordered=0>` | How the possession began, such as Regular Play or From Corner. |
| `team_id` | `int32` | ID of team_name. |
| `team_name` | `dictionary<values=string, indices=int32, ordered=0>` | Team of the event. |
| `player_id` | `int32` | ID of player_name. |
| `player_name` | `dictionary<values=string, indices=int32, ordered=0>` | Player of the event, or null for events of a whole team. |
| `position_id` | `int32` | ID of position_name. |
| `position_name` | `dictionary<values=string, indices=int32, ordered=0>` | Position of the player when the event took place. |
| `location_x` | `float` | x coordinate of the event, from 0 to 120. |
| `location_y` | `float` | y coordinate of the event, from 0 to 80. |
| `duration` | `float` | Length of the event, in seconds, or null. A deflected shot's usually runs to the block. |
| `under_pressure` | `bool` | Whether the action was made under pressure from an opponent. True or null, as published. |
| `off_camera` | `bool` | Whether the event took place while the camera was off. True or null, as published. |
| `out` | `bool` | Whether the event ended with the ball out of play. True or null, as published. |
| `counterpress` | `bool` | Whether a defensive event came within 5 seconds of an open-play turnover. True or null, as published. |
| `tactics_formation` | `int32` | Starting XI and Tactical Shift: the formation as digits, such as 442. |
| `50_50_outcome_id` | `int32` | ID of 50_50_outcome_name. |
| `50_50_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | 50/50: the outcome for the event's player. |
| `bad_behaviour_card_id` | `int32` | ID of bad_behaviour_card_name. |
| `bad_behaviour_card_name` | `dictionary<values=string, indices=int32, ordered=0>` | Bad Behaviour: the card shown. |
| `ball_receipt_outcome_id` | `int32` | ID of ball_receipt_outcome_name. |
| `ball_receipt_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Ball Receipt*: Incomplete, or null for a completed receipt. |
| `ball_recovery_offensive` | `bool` | Ball Recovery: whether the ball had been lost by a teammate. True or null, as published. |
| `ball_recovery_recovery_failure` | `bool` | Ball Recovery: whether the attempt failed. True or null, as published. |
| `block_deflection` | `bool` | Block: whether the block was a deflection. True or null, as published. |
| `block_offensive` | `bool` | Block: whether the block was offensive. True or null, as published. |
| `block_save_block` | `bool` | Block: whether an outfield player saved a shot. True or null, as published. |
| `carry_end_location_x` | `float` | x coordinate of the end of the carry, from 0 to 120. |
| `carry_end_location_y` | `float` | y coordinate of the end of the carry, from 0 to 80. |
| `clearance_body_part_id` | `int32` | ID of clearance_body_part_name. |
| `clearance_body_part_name` | `dictionary<values=string, indices=int32, ordered=0>` | Clearance: body part used. |
| `clearance_aerial_won` | `bool` | Clearance: whether it won an aerial duel. True or null, as published. |
| `clearance_head` | `bool` | Clearance: set with the body part Head. True or null, as published. Not in the specification. |
| `clearance_left_foot` | `bool` | Clearance: set with the body part Left Foot. True or null, as published. Not in the specification. |
| `clearance_right_foot` | `bool` | Clearance: set with the body part Right Foot. True or null, as published. Not in the specification. |
| `clearance_other` | `bool` | Clearance: set with the body part Other. True or null, as published. Not in the specification. |
| `dribble_outcome_id` | `int32` | ID of dribble_outcome_name. |
| `dribble_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Dribble: Complete or Incomplete. |
| `dribble_overrun` | `bool` | Dribble: whether the ball ran past the defender to another player. True or null, as published. |
| `dribble_nutmeg` | `bool` | Dribble: whether the ball went through the opponent's legs. True or null, as published. |
| `dribble_no_touch` | `bool` | Dribble: whether the player let the ball run past the opponent without touching it. True or null, as published. |
| `duel_type_id` | `int32` | ID of duel_type_name. |
| `duel_type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Duel: Aerial Lost or Tackle. |
| `duel_outcome_id` | `int32` | ID of duel_outcome_name. |
| `duel_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Duel: outcome of a tackle. |
| `foul_committed_type_id` | `int32` | ID of foul_committed_type_name. |
| `foul_committed_type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Foul Committed: type of offence, given for particular offences such as Handball. |
| `foul_committed_card_id` | `int32` | ID of foul_committed_card_name. |
| `foul_committed_card_name` | `dictionary<values=string, indices=int32, ordered=0>` | Foul Committed: the card shown, or null. |
| `foul_committed_offensive` | `bool` | Foul Committed: whether it was committed while in possession. True or null, as published. |
| `foul_committed_advantage` | `bool` | Foul Committed: whether the referee played advantage. True or null, as published. |
| `foul_committed_penalty` | `bool` | Foul Committed: whether a penalty was awarded. True or null, as published. |
| `foul_won_defensive` | `bool` | Foul Won: whether it was won while out of possession. True or null, as published. |
| `foul_won_advantage` | `bool` | Foul Won: whether the referee played advantage. True or null, as published. |
| `foul_won_penalty` | `bool` | Foul Won: whether a penalty was awarded. True or null, as published. |
| `goalkeeper_type_id` | `int32` | ID of goalkeeper_type_name. |
| `goalkeeper_type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Goal Keeper: type of the action, such as Shot Saved or Goal Conceded. |
| `goalkeeper_outcome_id` | `int32` | ID of goalkeeper_outcome_name. |
| `goalkeeper_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Goal Keeper: outcome of the action. |
| `goalkeeper_position_id` | `int32` | ID of goalkeeper_position_name. |
| `goalkeeper_position_name` | `dictionary<values=string, indices=int32, ordered=0>` | Goal Keeper: whether the keeper was Set, Moving or Prone before the shot. |
| `goalkeeper_technique_id` | `int32` | ID of goalkeeper_technique_name. |
| `goalkeeper_technique_name` | `dictionary<values=string, indices=int32, ordered=0>` | Goal Keeper: Diving or Standing. |
| `goalkeeper_body_part_id` | `int32` | ID of goalkeeper_body_part_name. |
| `goalkeeper_body_part_name` | `dictionary<values=string, indices=int32, ordered=0>` | Goal Keeper: body part used. |
| `goalkeeper_end_location_x` | `float` | x coordinate of the end of the action, from 0 to 120. Not in the specification. |
| `goalkeeper_end_location_y` | `float` | y coordinate of the end of the action, from 0 to 80. Not in the specification. |
| `goalkeeper_lost_in_play` | `bool` | Goal Keeper: set with the outcome Lost In Play. True or null, as published. Not in the specification. |
| `goalkeeper_lost_out` | `bool` | Goal Keeper: set with the outcome Lost Out. True or null, as published. Not in the specification. |
| `goalkeeper_success_in_play` | `bool` | Goal Keeper: set with the outcome Success In Play. True or null, as published. Not in the specification. |
| `goalkeeper_success_out` | `bool` | Goal Keeper: set with the outcome Success Out. True or null, as published. Not in the specification. |
| `goalkeeper_punched_out` | `bool` | Goal Keeper: set with the outcome Punched out. True or null, as published. Not in the specification. |
| `goalkeeper_saved_to_post` | `bool` | Goal Keeper: set with the type Saved to Post. True or null, as published. Not in the specification. |
| `goalkeeper_shot_saved_to_post` | `bool` | Goal Keeper: set with the type Shot Saved to Post. True or null, as published. Not in the specification. |
| `goalkeeper_shot_saved_off_target` | `bool` | Goal Keeper: set with the type Shot Saved Off Target. True or null, as published. Not in the specification. |
| `goalkeeper_penalty_saved_to_post` | `bool` | Goal Keeper: set with the type Penalty Saved to Post. True or null, as published. Not in the specification. |
| `half_end_early_video_end` | `bool` | Half End: whether the video ended before the final whistle. True or null, as published. |
| `half_end_match_suspended` | `bool` | Half End: whether the referee ended or postponed the match. True or null, as published. |
| `half_start_late_video_start` | `bool` | Half Start: whether the video started after kick-off. True or null, as published. |
| `injury_stoppage_in_chain` | `bool` | Injury Stoppage: whether the injured player's team had the ball before the stoppage. True or null, as published. |
| `interception_outcome_id` | `int32` | ID of interception_outcome_name. |
| `interception_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Interception: the outcome. |
| `miscontrol_aerial_won` | `bool` | Miscontrol: whether it won an aerial duel. True or null, as published. |
| `pass_recipient_id` | `int32` | ID of pass_recipient_name. |
| `pass_recipient_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: the intended recipient, or null. |
| `pass_length` | `float` | Pass: length, in yards. |
| `pass_angle` | `float` | Pass: angle, in radians: 0 is straight ahead, positive is clockwise. |
| `pass_height_id` | `int32` | ID of pass_height_name. |
| `pass_height_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: Ground Pass, Low Pass or High Pass. |
| `pass_end_location_x` | `float` | x coordinate of the end of the pass, from 0 to 120. |
| `pass_end_location_y` | `float` | y coordinate of the end of the pass, from 0 to 80. |
| `pass_body_part_id` | `int32` | ID of pass_body_part_name. |
| `pass_body_part_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: body part used, or null. |
| `pass_type_id` | `int32` | ID of pass_type_name. |
| `pass_type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: the situation, such as Corner or Throw-in, or null for an ordinary open-play pass. |
| `pass_outcome_id` | `int32` | ID of pass_outcome_name. |
| `pass_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: why it was not completed, or null for a completed pass. |
| `pass_technique_id` | `int32` | ID of pass_technique_name. |
| `pass_technique_name` | `dictionary<values=string, indices=int32, ordered=0>` | Pass: Inswinging, Outswinging, Straight or Through Ball, or null. |
| `pass_assisted_shot_id` | `string` | Pass: id of the shot it set up, or null. |
| `pass_shot_assist` | `bool` | Pass: whether it set up a shot that was not a goal. True or null, as published. |
| `pass_goal_assist` | `bool` | Pass: whether it set up a goal. True or null, as published. |
| `pass_aerial_won` | `bool` | Pass: whether it won an aerial duel. True or null, as published. Not in the specification. |
| `pass_backheel` | `bool` | Pass: whether it was a backheel. True or null, as published. |
| `pass_cross` | `bool` | Pass: whether it was a cross. True or null, as published. |
| `pass_cut_back` | `bool` | Pass: whether it was a low pass backwards inside the opponents' penalty area. True or null, as published. |
| `pass_deflected` | `bool` | Pass: whether it was deflected. True or null, as published. |
| `pass_inswinging` | `bool` | Pass: set with the technique Inswinging. True or null, as published. Not in the specification. |
| `pass_outswinging` | `bool` | Pass: set with the technique Outswinging. True or null, as published. Not in the specification. |
| `pass_straight` | `bool` | Pass: set with the technique Straight. True or null, as published. Not in the specification. |
| `pass_through_ball` | `bool` | Pass: set with the technique Through Ball. The specification lists it as deprecated. True or null, as published. |
| `pass_miscommunication` | `bool` | Pass: whether it was a miscommunication. True or null, as published. |
| `pass_no_touch` | `bool` | Pass: set with the body part No Touch. True or null, as published. Not in the specification. |
| `pass_switch` | `bool` | Pass: whether it crossed at least 40 yards of the pitch's width. True or null, as published. |
| `player_off_permanent` | `bool` | Player Off: whether the player left the match for good. True or null, as published. |
| `shot_statsbomb_xg` | `float` | Shot: StatsBomb's expected goals value, from 0 to 1. |
| `shot_end_location_x` | `float` | Shot: x coordinate of the shot's end, with the goal line at 120. |
| `shot_end_location_y` | `float` | Shot: y coordinate of the shot's end, with the posts at 36 and 44. |
| `shot_end_location_z` | `float` | Shot: height of the shot's end, with the crossbar at 2.67, or null where no height is published. |
| `shot_key_pass_id` | `string` | Shot: id of the pass that set it up, or null. |
| `shot_outcome_id` | `int32` | ID of shot_outcome_name. |
| `shot_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Shot: the outcome, such as Goal, Saved or Off T. |
| `shot_type_id` | `int32` | ID of shot_type_name. |
| `shot_type_name` | `dictionary<values=string, indices=int32, ordered=0>` | Shot: the situation, such as Open Play or Penalty. |
| `shot_technique_id` | `int32` | ID of shot_technique_name. |
| `shot_technique_name` | `dictionary<values=string, indices=int32, ordered=0>` | Shot: how it was struck, such as Normal or Volley. |
| `shot_body_part_id` | `int32` | ID of shot_body_part_name. |
| `shot_body_part_name` | `dictionary<values=string, indices=int32, ordered=0>` | Shot: body part used. |
| `shot_aerial_won` | `bool` | Shot: whether it won an aerial duel. True or null, as published. |
| `shot_deflected` | `bool` | Shot: whether it was deflected. True or null, as published. |
| `shot_first_time` | `bool` | Shot: whether it was the player's first touch. True or null, as published. |
| `shot_follows_dribble` | `bool` | Shot: whether it followed a successful dribble. True or null, as published. |
| `shot_kick_off` | `bool` | Shot: set with the type Kick Off. True or null, as published. Not in the specification. |
| `shot_one_on_one` | `bool` | Shot: whether the player was one on one with the goalkeeper. True or null, as published. Not in the specification. |
| `shot_open_goal` | `bool` | Shot: whether the goal was open. True or null, as published. |
| `shot_redirect` | `bool` | Shot: whether it was a redirected ball, judging by its name. True or null, as published. Not in the specification. |
| `shot_saved_off_target` | `bool` | Shot: set with the outcome Saved Off Target. True or null, as published. Not in the specification. |
| `shot_saved_to_post` | `bool` | Shot: set with the outcome Saved to Post. True or null, as published. Not in the specification. |
| `substitution_outcome_id` | `int32` | ID of substitution_outcome_name. |
| `substitution_outcome_name` | `dictionary<values=string, indices=int32, ordered=0>` | Substitution: Injury or Tactical. |
| `substitution_replacement_id` | `int32` | ID of substitution_replacement_name. |
| `substitution_replacement_name` | `dictionary<values=string, indices=int32, ordered=0>` | Substitution: the player coming on. The event's player goes off. |
| `match_id` (partition) | `int32` | StatsBomb match ID, held in the partition directory name. |

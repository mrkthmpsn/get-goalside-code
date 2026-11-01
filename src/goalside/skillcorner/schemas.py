"""SkillCorner's table schemas, every version, registered into ``goalside.schemas.REGISTRY``.

The column descriptions come from SkillCorner's CSV specifications, both dated
2025-02-16 and linked from the README of SkillCorner's ``opendata`` repository:

- ``skillcorner.dynamic_events``: *Dynamic Events CSV Specifications*,
  https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Dynamic%20Events/20250216%20-%20Dynamic%20Events%20CSV%20Specifications.pdf
- ``skillcorner.phases_of_play``: *Phases of Play CSV Specifications*,
  https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Phases%20of%20Play/20250216%20-%20Phases%20of%20Play%20CSV%20Specifications.pdf

Each table's description also names its specification. SkillCorner publishes
no specification for ``match.json``, so the descriptions of the four match
tables (``skillcorner.matches``, ``match_periods``, ``match_players`` and
``match_player_periods``) are written from its field names and the values in
the 20 matches of ``opendata/data/matches/``, and their table descriptions say
so. The descriptions of ``skillcorner.tracking`` and ``tracking_frames`` come
from the README's "Tracking Data Description" section and the tracking files'
values.

This module imports only ``pyarrow`` and ``goalside.schemas``, so a pipeline
can write a stated schema version without the converters.
"""

import pyarrow as pa

from goalside.schemas import TableSchema, register

INT = pa.int32()  # frames, IDs and counts all fit, and match the tracking and pose types
FLOAT = pa.float32()  # SkillCorner publishes these values to two decimals
BOOL = pa.bool_()
LABEL = pa.dictionary(pa.int32(), pa.string())  # categories with a handful of values
STRING = pa.string()  # free text such as names, and colours such as "#ff8000"
EVENT_REF = pa.string()  # event IDs such as "8_871", unique within a match
CLOCK = pa.duration("ms")  # match clock, published as "MM:SS.s" or "HH:MM:SS"
TIMESTAMP_UTC = pa.timestamp("ms", tz="UTC")  # match.json's date_time, to the second
TIMESTAMP_UTC_US = pa.timestamp("us", tz="UTC")  # match.json's last_modified, to the microsecond
DATE = pa.date32()

MATCH_ID = pa.field("match_id", INT)
MATCH_ID_DESCRIPTION = "SkillCorner match ID, held in the partition directory name."
PERIOD = pa.field("period", INT)
PERIOD_DESCRIPTION = "Period of the match, 1 or 2 in the published files, held in the partition directory name."

NOT_IN_SPECIFICATION = "Not in the 2025-02-16 specification."

DYNAMIC_EVENTS_COLUMNS = [
    ("event_id", EVENT_REF, "ID of the event, unique within the match."),
    ("index", INT, "Order of the event within the match; events at the same time are ordered by ID."),
    ("frame_start", INT, "Tracking frame at which the event starts."),
    ("frame_end", INT, "Tracking frame at which the event ends."),
    ("frame_physical_start", INT, "On-ball engagements: frame from which the player keeps above 15 km/h up to frame_start, or frame_start if they do not reach it."),
    ("time_start", CLOCK, "Match clock when the event starts; the second period starts at 45:00. On on-ball engagements, the clock at frame_physical_start."),
    ("time_end", CLOCK, "Match clock when the event ends."),
    ("minute_start", INT, "Minutes on the clock when the event starts; 45 at the start of the second period."),
    ("second_start", INT, "Seconds part of the clock when the event starts."),
    ("duration", FLOAT, "Length of the event, in seconds."),
    ("period", INT, "Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout."),
    ("attacking_side_id", INT, "ID of attacking_side: 1 left_to_right, 2 right_to_left."),
    ("attacking_side", LABEL, "Direction the event player's team attacks in this period, left_to_right or right_to_left."),
    ("event_type_id", INT, "ID of event_type: 1 off_ball_run, 7 passing_option, 8 player_possession, 9 on_ball_engagement."),
    ("event_type", LABEL, "Type of the event: player_possession, passing_option, off_ball_run or on_ball_engagement."),
    ("event_subtype_id", INT, "ID of event_subtype."),
    ("event_subtype", LABEL, "Subtype of an off-ball run or on-ball engagement; null for player possessions and passing options."),
    ("player_id", INT, "ID of the player performing the event."),
    ("player_name", LABEL, "Name of the player performing the event."),
    ("player_position_id", INT, "ID of player_position, from 1 (GK) to 20 (RF)."),
    ("player_position", LABEL, "Position of the player performing the event, such as GK, LB or CF."),
    ("player_in_possession_id", INT, "ID of the player in possession."),
    ("player_in_possession_name", LABEL, "Name of the player in possession."),
    ("player_in_possession_position_id", INT, "ID of player_in_possession_position, from 1 (GK) to 20 (RF)."),
    ("player_in_possession_position", LABEL, "Position of the player in possession."),
    ("team_id", INT, "ID of the team of the player performing the event."),
    ("team_shortname", LABEL, "Short name of the team of the player performing the event."),
    ("x_start", FLOAT, "x coordinate (m) of the event player at the start of the event."),
    ("y_start", FLOAT, "y coordinate (m) of the event player at the start of the event."),
    ("channel_id_start", INT, "ID of channel_start: 1 wide_left, 2 half_space_left, 3 center, 4 half_space_right, 5 wide_right."),
    ("channel_start", LABEL, "Channel where the event starts."),
    ("third_id_start", INT, "ID of third_start: 1 defensive_third, 2 middle_third, 3 attacking_third."),
    ("third_start", LABEL, "Third of the pitch where the event starts."),
    ("penalty_area_start", BOOL, "Whether the event starts in the penalty area."),
    ("x_end", FLOAT, "x coordinate (m) of the event player at the end of the event."),
    ("y_end", FLOAT, "y coordinate (m) of the event player at the end of the event."),
    ("channel_id_end", INT, "ID of channel_end, numbered as channel_id_start."),
    ("channel_end", LABEL, "Channel where the event ends."),
    ("third_id_end", INT, "ID of third_end, numbered as third_id_start."),
    ("third_end", LABEL, "Third of the pitch where the event ends."),
    ("penalty_area_end", BOOL, "Whether the event ends in the penalty area."),
    ("associated_player_possession_event_id", EVENT_REF, "event_id of the player possession the event is associated with."),
    ("associated_player_possession_frame_start", INT, "Frame at which the associated player possession starts."),
    ("associated_player_possession_frame_end", INT, "Frame at which the associated player possession ends."),
    ("associated_player_possession_end_type_id", INT, "ID of associated_player_possession_end_type."),
    ("associated_player_possession_end_type", LABEL, "How the associated player possession ended: pass, shot, clearance, foul_suffered, possession_loss or unknown."),
    ("associated_off_ball_run_event_id", EVENT_REF, "Passing options: event_id of the off-ball run the same player is making, or null."),
    ("associated_off_ball_run_subtype_id", INT, "ID of associated_off_ball_run_subtype."),
    ("associated_off_ball_run_subtype", LABEL, "Passing options: subtype of the off-ball run the same player is making, or null."),
    ("game_state_id", INT, "ID of game_state: 1 winning, 2 losing, 3 drawing."),
    ("game_state", LABEL, "Whether the event player's team is winning, losing or drawing when the event starts."),
    ("team_score", INT, "Goals scored by the event player's team when the event starts."),
    ("opponent_team_score", INT, "Goals scored by the opponents when the event starts."),
    ("phase_index", INT, "index of the phase of play the event is in, matching phases_of_play.index."),
    ("player_possession_phase_index", INT, "Player possessions: position of the possession within its phase, from 1 to n_player_possessions_in_phase."),
    ("first_player_possession_in_team_possession", BOOL, "Player possessions: whether this is the first player possession of the team possession."),
    ("last_player_possession_in_team_possession", BOOL, "Player possessions: whether this is the last player possession of the team possession."),
    ("lead_to_different_phase", BOOL, "Player possessions: whether the possession ends the team possession or the next player possession is in a different phase."),
    ("issued_from_different_phase", BOOL, "Player possessions: whether the possession starts the team possession or the previous player possession is in a different phase."),
    ("n_player_possessions_in_phase", INT, "Number of player possessions in the same phase as this one."),
    ("team_possession_loss_in_phase", BOOL, "Whether the team possession ends during the current phase; temporary disruptions do not end it."),
    ("team_in_possession_phase_type_id", INT, "ID of team_in_possession_phase_type, in the PhaseType numbering."),
    ("team_in_possession_phase_type", LABEL, "Phase of play of the team in possession, such as build_up, create or set_play."),
    ("team_out_of_possession_phase_type_id", INT, "ID of team_out_of_possession_phase_type, in the PhaseType numbering."),
    ("team_out_of_possession_phase_type", LABEL, "Phase of play of the team out of possession, such as low_block or high_block."),
    ("current_team_in_possession_next_phase_type_id", INT, "ID of current_team_in_possession_next_phase_type."),
    ("current_team_in_possession_next_phase_type", LABEL, "Next phase of the team now in possession, an out-of-possession phase if it loses the ball in the current one."),
    ("current_team_out_of_possession_next_phase_type_id", INT, "ID of current_team_out_of_possession_next_phase_type."),
    ("current_team_out_of_possession_next_phase_type", LABEL, "Next phase of the team now out of possession, an in-possession phase if it regains the ball in the current one."),
    ("current_team_in_possession_previous_phase_type_id", INT, "ID of current_team_in_possession_previous_phase_type."),
    ("current_team_in_possession_previous_phase_type", LABEL, "Previous phase of the team now in possession, in or out of possession depending on who had the ball."),
    ("current_team_out_of_possession_previous_phase_type_id", INT, "ID of current_team_out_of_possession_previous_phase_type."),
    ("current_team_out_of_possession_previous_phase_type", LABEL, "Previous phase of the team now out of possession, in or out of possession depending on who had the ball."),
    ("game_interruption_before_id", INT, "ID of game_interruption_before, in the GameInterruption numbering."),
    ("game_interruption_before", LABEL, "Stoppage before the player possession, such as throw_in_for; null if another player possession preceded it."),
    ("game_interruption_after_id", INT, "ID of game_interruption_after, in the GameInterruption numbering."),
    ("game_interruption_after", LABEL, "Stoppage after the player possession; null if another player possession followed it."),
    ("start_type_id", INT, "ID of start_type, in the StartType numbering."),
    ("start_type", LABEL, "Player possessions: how the player got the ball, such as pass_reception, recovery or keep_possession."),
    ("end_type_id", INT, "ID of end_type, in the EndType numbering."),
    ("end_type", LABEL, "How a player possession ended (such as pass or shot) or an on-ball engagement turned out (such as direct_regain)."),
    ("pass_angle_received", FLOAT, "Angle (degrees) of the received pass's trajectory before reception, relative to the direction of attack; null if not started by a pass reception."),
    ("pass_direction_received_id", INT, "ID of pass_direction_received: 1 forward, 2 backward, 3 sideway left, 4 sideway right."),
    ("pass_direction_received", LABEL, "Direction of the received pass before the player's first touch."),
    ("pass_distance_received", FLOAT, "Distance (m) from the pass location to where the player received it and started the possession."),
    ("pass_range_received_id", INT, "ID of pass_range_received: 1 short, 2 medium, 3 long."),
    ("pass_range_received", LABEL, "Range of the received pass: short (under 15 m), medium (15 to 30 m) or long (over 30 m)."),
    ("pass_outcome_id", INT, "ID of pass_outcome: 1 successful, 2 unsuccessful, 3 offside."),
    ("pass_outcome", LABEL, "Outcome of the pass that ended the player possession; null if it did not end with a pass."),
    ("targeted_passing_option_event_id", EVENT_REF, "Player possessions: event_id of the passing option the player passed to, or null if there was no pass attempt."),
    ("high_pass", BOOL, "Whether the ball's maximum height during the pass was above 1.8 m; null where no pass or its trajectory cannot be assessed."),
    ("lead_to_shot", BOOL, "Whether there is a shot within 10 seconds of the end of the event."),
    ("lead_to_goal", BOOL, "Whether there is a goal within 10 seconds of the end of the event."),
    ("targeted", BOOL, "Passing options and off-ball runs: whether the player is targeted by a pass."),
    ("received", BOOL, "Passing options and off-ball runs: whether the player receives the ball."),
    ("received_in_space", BOOL, "Whether the ball is received with the nearest opponent at least 3 m away; null if not received."),
    ("possession_danger", BOOL, "On-ball engagements: whether the team in possession's expected possession value is above 3% for at least one frame between the engagement's start and the possession's end."),
    ("beaten_by_possession", BOOL, "On-ball engagements: whether the defender, goal-side and close enough to intervene, failed to stop the possession significantly raising the chance of scoring."),
    ("beaten_by_movement", BOOL, "On-ball engagements: whether the defender, positioned to control the receiver, failed to stop a significant rise in the chance of scoring between the pass and its reception."),
    ("stop_possession_danger", BOOL, "On-ball engagements: whether a high-danger possession ended with the close defender intercepting or regaining the ball."),
    ("reduce_possession_danger", BOOL, "On-ball engagements: whether the chance of scoring fell significantly from its peak while the defender was goal-side and within 5 m, the possession not ending in a shot."),
    ("force_backward", BOOL, "On-ball engagements: whether the engagement forced the player in possession into a backward pass."),
    ("distance_covered", FLOAT, "Distance (m) the player covers along their trajectory during the event; on-ball engagements from frame_physical_start."),
    ("trajectory_angle", FLOAT, "Angle (degrees) of the player's movement from start to end location, relative to the direction of attack."),
    ("trajectory_direction_id", INT, "ID of trajectory_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right."),
    ("trajectory_direction", LABEL, "Direction of the player's trajectory."),
    ("in_to_out", BOOL, "Whether the player moved sideways from a central channel outward; null if they covered less than 2 m."),
    ("out_to_in", BOOL, "Whether the player moved sideways from a wide channel inward; null if they covered less than 2 m."),
    ("speed_avg", FLOAT, "Average speed (km/h) of the player while detected on screen; on-ball engagements from frame_physical_start; null if not reliable."),
    ("speed_avg_band_id", INT, "ID of speed_avg_band: 1 jogging, 2 running, 3 hsr, 4 sprinting."),
    ("speed_avg_band", LABEL, "Band of speed_avg: jogging (under 15 km/h), running (15 to 20), hsr (20 to 25) or sprinting (over 25)."),
    ("location_to_player_in_possession_id_start", INT, "ID of location_to_player_in_possession_start: 1 behind, 2 same_line, 3 ahead."),
    ("location_to_player_in_possession_start", LABEL, "Position along x relative to the player in possession at the start of the event."),
    ("location_to_player_in_possession_id_end", INT, "ID of location_to_player_in_possession_end, numbered as at the start."),
    ("location_to_player_in_possession_end", LABEL, "Position along x relative to the player in possession at the end of the event."),
    ("distance_to_player_in_possession_start", FLOAT, "Distance (m) to the player in possession at the start of the event."),
    ("distance_to_player_in_possession_end", FLOAT, "Distance (m) to the player in possession at the end of the event."),
    ("player_in_possession_x_start", FLOAT, "x coordinate (m) of the player in possession at the start of the event."),
    ("player_in_possession_y_start", FLOAT, "y coordinate (m) of the player in possession at the start of the event."),
    ("player_in_possession_channel_id_start", INT, "ID of player_in_possession_channel_start, numbered as channel_id_start."),
    ("player_in_possession_channel_start", LABEL, "Channel of the player in possession at the start of the event, who may not have touched the ball yet."),
    ("player_in_possession_third_id_start", INT, "ID of player_in_possession_third_start, numbered as third_id_start."),
    ("player_in_possession_third_start", LABEL, "Third of the player in possession at the start of the event."),
    ("player_in_possession_penalty_area_start", BOOL, "Whether the player in possession is in the penalty area at the start of the event."),
    ("player_in_possession_x_end", FLOAT, "x coordinate (m) of the player in possession at the end of the event."),
    ("player_in_possession_y_end", FLOAT, "y coordinate (m) of the player in possession at the end of the event."),
    ("player_in_possession_channel_id_end", INT, "ID of player_in_possession_channel_end, numbered as channel_id_start."),
    ("player_in_possession_channel_end", LABEL, "Channel of the player in possession at the end of the event."),
    ("player_in_possession_third_id_end", INT, "ID of player_in_possession_third_end, numbered as third_id_start."),
    ("player_in_possession_third_end", LABEL, "Third of the player in possession at the end of the event."),
    ("player_in_possession_penalty_area_end", BOOL, "Whether the player in possession is in the penalty area at the end of the event."),
    ("passing_option_at_player_possession_start", BOOL, "Whether the player was a passing option during the first 0.5 s of the associated player possession."),
    ("xloss_player_possession_start", FLOAT, "Probability that the player in possession loses the ball during the possession, shots excluded, at its start."),
    ("xloss_player_possession_end", FLOAT, "Probability that the player in possession loses the ball, shots excluded, at the end of the possession."),
    ("xloss_player_possession_max", FLOAT, "Highest probability of losing the ball, shots excluded, over the possession."),
    ("xshot_player_possession_start", FLOAT, "Probability that the possession results in a shot, at its start."),
    ("xshot_player_possession_end", FLOAT, "Probability that the possession results in a shot, at its end."),
    ("xshot_player_possession_max", FLOAT, "Highest probability of the possession ending in a shot, over the possession."),
    ("reception_difficulty_start", LABEL, "Player possessions: rating of the reception's difficulty, very_easy to very_hard. " + NOT_IN_SPECIFICATION),
    ("reception_difficulty_start_id", INT, "ID of reception_difficulty_start, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("time_to_impact_start", LABEL, "Player possessions: rating, very_easy to very_hard, of the time before opponents can reach the player, at the start. " + NOT_IN_SPECIFICATION),
    ("time_to_impact_start_id", INT, "ID of time_to_impact_start, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("space_constraint_start", LABEL, "Player possessions: rating, very_easy to very_hard, of the space around the player at the start. " + NOT_IN_SPECIFICATION),
    ("space_constraint_start_id", INT, "ID of space_constraint_start, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("passing_option_ease_start", LABEL, "Player possessions: rating, very_easy to very_hard, of the passing options available at the start. " + NOT_IN_SPECIFICATION),
    ("passing_option_ease_start_id", INT, "ID of passing_option_ease_start, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("overall_pressure_start", LABEL, "Player possessions: pressure on the player at the start, no_pressure to very_high_pressure. " + NOT_IN_SPECIFICATION),
    ("overall_pressure_start_id", INT, "ID of overall_pressure_start, 1 (no_pressure) to 5 (very_high_pressure). " + NOT_IN_SPECIFICATION),
    ("time_to_impact_end", LABEL, "Player possessions: time_to_impact rating at the end of the possession. " + NOT_IN_SPECIFICATION),
    ("time_to_impact_end_id", INT, "ID of time_to_impact_end, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("passing_option_ease_end", LABEL, "Player possessions: passing_option_ease rating at the end of the possession. " + NOT_IN_SPECIFICATION),
    ("passing_option_ease_end_id", INT, "ID of passing_option_ease_end, 1 (very_easy) to 5 (very_hard). " + NOT_IN_SPECIFICATION),
    ("overall_pressure_end", LABEL, "Player possessions: pressure on the player at the end, no_pressure to very_high_pressure. " + NOT_IN_SPECIFICATION),
    ("overall_pressure_end_id", INT, "ID of overall_pressure_end, 1 (no_pressure) to 5 (very_high_pressure). " + NOT_IN_SPECIFICATION),
    ("player_targeted_id", INT, "Player possessions: ID of the pass target; on-ball engagements: ID of the player engaged. Null if there is no pass or no identifiable target."),
    ("player_targeted_name", LABEL, "Name of the player in player_targeted_id."),
    ("player_targeted_position_id", INT, "ID of player_targeted_position, from 1 (GK) to 20 (RF)."),
    ("player_targeted_position", LABEL, "Position of the player in player_targeted_id."),
    ("player_targeted_x_pass", FLOAT, "x coordinate (m) of the pass target at the moment of the final pass."),
    ("player_targeted_y_pass", FLOAT, "y coordinate (m) of the pass target at the moment of the final pass."),
    ("player_targeted_channel_pass_id", INT, "ID of player_targeted_channel_pass, numbered as channel_id_start."),
    ("player_targeted_channel_pass", LABEL, "Channel of the pass target at the moment of the final pass."),
    ("player_targeted_third_pass_id", INT, "ID of player_targeted_third_pass, numbered as third_id_start."),
    ("player_targeted_third_pass", LABEL, "Third of the pass target at the moment of the final pass."),
    ("player_targeted_penalty_area_pass", BOOL, "Whether the pass target is in the penalty area at the moment of the final pass."),
    ("player_targeted_x_reception", FLOAT, "x coordinate (m) of the pass target at reception; null if no complete pass."),
    ("player_targeted_y_reception", FLOAT, "y coordinate (m) of the pass target at reception; null if no complete pass."),
    ("player_targeted_channel_reception_id", INT, "ID of player_targeted_channel_reception, numbered as channel_id_start."),
    ("player_targeted_channel_reception", LABEL, "Channel of the pass target at reception."),
    ("player_targeted_third_reception_id", INT, "ID of player_targeted_third_reception, numbered as third_id_start."),
    ("player_targeted_third_reception", LABEL, "Third of the pass target at reception."),
    ("player_targeted_penalty_area_reception", BOOL, "Whether the pass target is in the penalty area at reception."),
    ("player_targeted_distance_to_goal_start", FLOAT, "On-ball engagements: distance (m) from the engaged player to the engaging player's goal at the start of the event."),
    ("player_targeted_distance_to_goal_end", FLOAT, "On-ball engagements: distance (m) from the engaged player to the engaging player's goal at the end of the event."),
    ("player_targeted_angle_to_goal_start", FLOAT, "On-ball engagements: angle (degrees) of the engaged player to the engaging player's goal at the start of the event."),
    ("player_targeted_angle_to_goal_end", FLOAT, "On-ball engagements: angle (degrees) of the engaged player to the engaging player's goal at the end of the event."),
    ("player_targeted_average_speed", FLOAT, "On-ball engagements: average speed (km/h) of the engaged player from frame_physical_start to frame_end."),
    ("player_targeted_speed_avg_band_id", INT, "ID of player_targeted_speed_avg_band, numbered as speed_avg_band_id."),
    ("player_targeted_speed_avg_band", LABEL, "Band of player_targeted_average_speed, as speed_avg_band."),
    ("speed_difference", FLOAT, "On-ball engagements: speed_avg minus player_targeted_average_speed; null if either is missing."),
    ("player_targeted_xpass_completion", FLOAT, "Player possessions: probability of completing the final pass to its target."),
    ("player_targeted_difficult_pass_target", BOOL, "Player possessions: whether player_targeted_xpass_completion is below 0.65."),
    ("player_targeted_xthreat", FLOAT, "Player possessions: probability of a goal within 10 s of the final pass being completed, computed at the pass."),
    ("player_targeted_dangerous", BOOL, "Player possessions: whether player_targeted_xthreat is above 2%."),
    ("interplayer_distance", FLOAT, "Distance (m) from the pass location to the target (player possessions) or to the player (passing options) at the moment of the pass."),
    ("interplayer_distance_range_id", INT, "ID of interplayer_distance_range: 1 short, 2 medium, 3 long."),
    ("interplayer_distance_range", LABEL, "Range of interplayer_distance: short (under 15 m), medium (15 to 30 m) or long (over 30 m)."),
    ("interplayer_distance_start", FLOAT, "On-ball engagements: distance (m) between the player and the engaged player at the start of the event."),
    ("interplayer_distance_end", FLOAT, "On-ball engagements: distance (m) between the player and the engaged player at the end of the event."),
    ("interplayer_distance_min", FLOAT, "On-ball engagements: smallest distance (m) to the engaged player while that player has the ball."),
    ("interplayer_distance_start_physical", FLOAT, "On-ball engagements: distance (m) to the engaged player at frame_physical_start."),
    ("close_at_player_possession_start", BOOL, "On-ball engagements: whether the defender is within 1.5 m and goal-side when the player possession starts; null if they do not overlap."),
    ("interplayer_angle", FLOAT, "Angle (degrees) between the direction of attack and the vector from the pass location to the target (or the player, for passing options)."),
    ("interplayer_direction_id", INT, "ID of interplayer_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right."),
    ("interplayer_direction", LABEL, "Direction of interplayer_angle."),
    ("angle_of_engagement", FLOAT, "On-ball engagements: angle (degrees) between the player's and the engaged player's velocities at the start of the event."),
    ("goal_side_start", BOOL, "On-ball engagements: whether the player is closer to the centre of their own goal than the engaged player at the start."),
    ("goal_side_end", BOOL, "On-ball engagements: whether the player is closer to the centre of their own goal than the engaged player at the end."),
    ("last_defensive_line_x_start", FLOAT, "x coordinate (m) of the last defender at the start of the event."),
    ("last_defensive_line_x_end", FLOAT, "x coordinate (m) of the last defender at the end of the event."),
    ("delta_to_last_defensive_line_start", FLOAT, "Distance (m) along x from the last defender to the player at the start; negative once the player is past the line."),
    ("delta_to_last_defensive_line_end", FLOAT, "Distance (m) along x from the last defender to the player at the end; negative once the player is past the line."),
    ("delta_to_last_defensive_line_gain", FLOAT, "delta_to_last_defensive_line_end minus delta_to_last_defensive_line_start."),
    ("last_defensive_line_height_start", FLOAT, "Distance (m) from the last defender to their own goal at the start of the event."),
    ("last_defensive_line_height_end", FLOAT, "Distance (m) from the last defender to their own goal at the end of the event."),
    ("last_defensive_line_height_gain", FLOAT, "last_defensive_line_height_end minus last_defensive_line_height_start."),
    ("inside_defensive_shape_start", BOOL, "Whether the player starts the event inside the smallest convex polygon holding every opponent."),
    ("inside_defensive_shape_end", BOOL, "Whether the player ends the event inside the smallest convex polygon holding every opponent."),
    ("n_teammates_ahead_end", INT, "Number of teammates between the player and the opponents' goal at the end of the event."),
    ("n_teammates_ahead_start", INT, "Number of teammates between the player and the opponents' goal at the start of the event."),
    ("n_player_targeted_opponents_ahead_start", INT, "On-ball engagements: opponents between the engaged player and their opponents' goal at the start."),
    ("n_player_targeted_opponents_ahead_end", INT, "On-ball engagements: opponents between the engaged player and their opponents' goal at the end."),
    ("n_player_targeted_teammates_ahead_start", INT, "On-ball engagements: teammates between the engaged player and their opponents' goal at the start."),
    ("n_player_targeted_teammates_ahead_end", INT, "On-ball engagements: teammates between the engaged player and their opponents' goal at the end."),
    ("n_player_targeted_teammates_within_5m_start", INT, "On-ball engagements: teammates within 5 m of the engaged player at the start."),
    ("n_player_targeted_teammates_within_5m_end", INT, "On-ball engagements: teammates within 5 m of the engaged player at the end."),
    ("n_player_targeted_opponents_within_5m_start", INT, "On-ball engagements: opponents within 5 m of the engaged player at the start."),
    ("n_player_targeted_opponents_within_5m_end", INT, "On-ball engagements: opponents within 5 m of the engaged player at the end."),
    ("separation_start", FLOAT, "Distance (m) to the closest opponent at the start of the event."),
    ("separation_end", FLOAT, "Distance (m) to the closest opponent at the end of the event."),
    ("separation_gain", FLOAT, "separation_end minus separation_start; positive when the player gained separation."),
    ("pass_distance", FLOAT, "Distance (m) from the pass location to the reception location of a completed pass; null otherwise."),
    ("pass_range_id", INT, "ID of pass_range: 1 short, 2 medium, 3 long."),
    ("pass_range", LABEL, "Range of pass_distance: short (under 15 m), medium (15 to 30 m) or long (over 30 m)."),
    ("pass_angle", FLOAT, "Angle (degrees) between the direction of attack and the vector from pass to reception of a completed pass; null otherwise."),
    ("pass_direction_id", INT, "ID of pass_direction: 1 forward, 2 backward, 3 sideway left, 4 sideway right."),
    ("pass_direction", LABEL, "Direction of pass_angle."),
    ("pass_ahead", BOOL, "Whether the target (or, for passing options, the player) is at least 3 m ahead of the player in possession along x at the pass."),
    ("passing_option_at_pass_moment", BOOL, "Passing options: whether the player is a passing option in the 0.5 s before the player in possession attempts a pass."),
    ("dangerous", BOOL, "Passing options: whether xthreat is above 0.02, assuming the pass reaches the player."),
    ("difficult_pass_target", BOOL, "Passing options: whether xpass_completion is below 0.65."),
    ("xthreat", FLOAT, "Passing options: probability of a goal within 10 s of the player being successfully passed to, at the passing moment or the pass."),
    ("xpass_completion", FLOAT, "Passing options: probability of completing a pass to the player, at the passing moment or the pass."),
    ("passing_option_score", FLOAT, "Passing options: likelihood that the player will be passed to."),
    ("predicted_passing_option", BOOL, "Passing options: whether the player is predicted to be a passing option, with passing_option_score at least 0.6."),
    ("peak_passing_option_frame", INT, "Passing options: frame taken as the passing moment, the pass frame if targeted, otherwise estimated."),
    ("n_simultaneous_passing_options", INT, "Passing options: number of passing options overlapping this one or within 5 frames of it."),
    ("organised_defense", BOOL, "Whether the defence is organised at the passing moment; the line break and structure columns are filled only when it is."),
    ("defensive_structure", INT, "Defensive structure used for line breaks at the pass, such as 442; null unless organised_defense."),
    ("n_defensive_lines", INT, "Number of blocks of 2 or more players in defensive_structure; null unless organised_defense."),
    ("first_line_break", BOOL, "Whether the pass breaks (or, if incomplete, would break) the first defensive line; null if it cannot be evaluated or there is no first line."),
    ("first_line_break_type_id", INT, "ID of first_line_break_type: 1 through, 2 around."),
    ("first_line_break_type", LABEL, "How the first line was broken, through or around; null if it was not."),
    ("second_last_line_break", BOOL, "Whether the pass breaks (or would break) the middle defensive line; null if it cannot be evaluated or there is no middle line."),
    ("second_last_line_break_type_id", INT, "ID of second_last_line_break_type: 1 through, 2 around."),
    ("second_last_line_break_type", LABEL, "How the middle line was broken, through or around; null if it was not."),
    ("last_line_break", BOOL, "Whether the pass breaks (or would break) the last defensive line; null if it cannot be evaluated or there is no last line."),
    ("last_line_break_type_id", INT, "ID of last_line_break_type: 1 through, 2 around."),
    ("last_line_break_type", LABEL, "How the last line was broken, through or around; null if it was not."),
    ("furthest_line_break_id", INT, "ID of furthest_line_break: 1 first_line, 2 second_last_line, 3 last_line."),
    ("furthest_line_break", LABEL, "The broken (or breakable) line closest to the opponents' goal; null if no line is broken."),
    ("furthest_line_break_type_id", INT, "ID of furthest_line_break_type: 1 through, 2 around."),
    ("furthest_line_break_type", LABEL, "How furthest_line_break was broken, through or around."),
    ("n_opponents_ahead_player_in_possession_pass_moment", INT, "Number of opponents ahead of the player in possession at the pass moment. " + NOT_IN_SPECIFICATION),
    ("n_opponents_ahead_pass_reception", INT, "Number of opponents ahead of the receiver at the pass reception; null if the reception location cannot be determined."),
    ("n_opponents_bypassed", INT, "Opponents ahead of the passer at release minus opponents ahead of the target at reception (or of the potential target, for incomplete passes); negative for backward passes."),
    ("one_touch", BOOL, "Player possessions: whether the possession was a one-touch play."),
    ("quick_pass", BOOL, "Player possessions: whether the possession lasts under 1 s and ends with a pass, without being one-touch."),
    ("carry", BOOL, "Player possessions: whether the player covers at least 2 m during the possession."),
    ("forward_momentum", BOOL, "Player possessions: whether the forward momentum conditions are met."),
    ("is_header", BOOL, "Player possessions: whether the possession was a header."),
    ("hand_pass", BOOL, "Goalkeeper possessions: whether the possession ends with a hand pass; null if the player is not the goalkeeper."),
    ("initiate_give_and_go", BOOL, "Player possessions: whether the player makes a qualifying off-ball run within 2 s of passing."),
    ("n_passing_options", INT, "Player possessions: number of passing options during the possession."),
    ("n_off_ball_runs", INT, "Player possessions: number of off-ball runs during the possession."),
    ("n_passing_options_line_break", INT, "Player possessions: passing options offering a line break."),
    ("n_passing_options_first_line_break", INT, "Player possessions: passing options whose furthest breakable line is the first line."),
    ("n_passing_options_second_last_line_break", INT, "Player possessions: passing options whose furthest breakable line is the middle line."),
    ("n_passing_options_last_line_break", INT, "Player possessions: passing options whose furthest breakable line is the last line."),
    ("n_passing_options_ahead", INT, "Player possessions: passing options at least 3 m ahead along x at some moment."),
    ("n_passing_options_dangerous_difficult", INT, "Player possessions: passing options that are dangerous and difficult."),
    ("n_passing_options_dangerous_not_difficult", INT, "Player possessions: passing options that are dangerous and not difficult."),
    ("n_passing_options_not_dangerous_not_difficult", INT, "Player possessions: passing options that are neither dangerous nor difficult."),
    ("n_passing_options_not_dangerous_difficult", INT, "Player possessions: passing options that are difficult and not dangerous."),
    ("n_passing_options_at_start", INT, "Player possessions: passing options in the first 0.5 s; null if the possession lasts under 0.5 s."),
    ("n_passing_options_at_end", INT, "Player possessions: passing options in the last 0.5 s; null if the possession lasts under 0.5 s."),
    ("n_passing_options_ahead_at_start", INT, "Player possessions: passing options at least 3 m ahead along x in the first 0.5 s."),
    ("n_passing_options_ahead_at_end", INT, "Player possessions: passing options at least 3 m ahead along x in the last 0.5 s."),
    ("n_simultaneous_runs", INT, "Off-ball runs: number of off-ball runs overlapping this one or within 5 frames of it."),
    ("give_and_go", BOOL, "Off-ball runs: whether the player starts the run less than 2 s after passing the ball."),
    ("intended_run_behind", BOOL, "Runs in behind: whether the player shows intent to run behind the defensive line; null for other subtypes."),
    ("push_defensive_line", BOOL, "Runs in behind: whether the last defender moves back at least 10 m during the run; null for other subtypes."),
    ("break_defensive_line", BOOL, "Runs in behind: whether the player is 1 m behind the last defender in some frame within 1 s of the run's end; null for other subtypes."),
    ("passing_option_at_start", BOOL, "Off-ball runs: whether the player was a passing option in the first 0.5 s of the run."),
    ("n_opponents_ahead_end", INT, "Number of opponents, goalkeeper excluded, between the player and the opponents' goal at the end of the event."),
    ("n_opponents_ahead_start", INT, "Number of opponents, goalkeeper excluded, between the player and the opponents' goal at the start of the event."),
    ("n_opponents_overtaken", INT, "n_opponents_ahead_start minus n_opponents_ahead_end."),
    ("affected_line_breaking_passing_option_id", EVENT_REF, "On-ball engagements: event_id of the possessor's most likely line-breaking, non-difficult passing option; null if none."),
    ("affected_line_break_id", INT, "ID of affected_line_break: 1 first_line, 2 second_last_line, 3 last_line."),
    ("affected_line_break", LABEL, "On-ball engagements: the furthest line that option breaks or would break."),
    ("affected_line_breaking_passing_option_attempted", BOOL, "On-ball engagements: whether the player in possession passed to that option."),
    ("affected_line_breaking_passing_option_xthreat", FLOAT, "On-ball engagements: xthreat of that option."),
    ("affected_line_breaking_passing_option_dangerous", BOOL, "On-ball engagements: whether that option was dangerous."),
    ("affected_line_breaking_passing_option_run_subtype_id", INT, "ID of affected_line_breaking_passing_option_run_subtype."),
    ("affected_line_breaking_passing_option_run_subtype", LABEL, "On-ball engagements: subtype of the off-ball run that option is making, if any."),
    ("pressing_chain", BOOL, "On-ball engagements: whether the event is part of a pressing chain."),
    ("pressing_chain_length", INT, "On-ball engagements: number of pressing events in the chain; null outside a chain."),
    ("pressing_chain_end_type_id", INT, "ID of pressing_chain_end_type: 1 regain, 2 disruption."),
    ("pressing_chain_end_type", LABEL, "On-ball engagements: outcome of the pressing chain, regain or disruption; null outside a chain or if possession was kept."),
    ("pressing_chain_index", INT, "On-ball engagements: number of the pressing chain within the match."),
    ("index_in_pressing_chain", INT, "On-ball engagements: position of the engagement within its pressing chain, by start frame."),
    ("simultaneous_defensive_engagement_same_target", BOOL, "On-ball engagements: whether another engagement on the same target shares at least one frame with this one."),
    ("simultaneous_defensive_engagement_same_target_rank", INT, "On-ball engagements: rank by start frame among simultaneous engagements on the same target; null if there are none."),
    ("consecutive_on_ball_engagements", BOOL, "On-ball engagements: whether the player made another on-ball engagement in the preceding 4 s."),
    ("is_player_possession_start_matched", BOOL, "Whether the start of the player possession is matched with the tracking data from player and ball positions."),
    ("is_player_possession_end_matched", BOOL, "Whether the end of the player possession is matched with the tracking data from player and ball positions."),
    ("is_previous_pass_matched", BOOL, "Whether the pass reception starting the possession is matched with the tracking; null if not started by a pass reception."),
    ("is_pass_reception_matched", BOOL, "Whether the reception of the possession's final completed pass is matched with the tracking; null if none."),
    ("fully_extrapolated", BOOL, "Whether the player is never detected in the video during the event, so their positions are all extrapolated."),
    ("possession_epv_for_start", FLOAT, "Player possessions: expected possession value of the team in possession at the start. " + NOT_IN_SPECIFICATION),
    ("possession_epv_for_end", FLOAT, "Player possessions: expected possession value of the team in possession at the end. " + NOT_IN_SPECIFICATION),
    ("possession_epv_against_start", FLOAT, "Player possessions: expected possession value of the opponents at the start. " + NOT_IN_SPECIFICATION),
    ("possession_epv_against_end", FLOAT, "Player possessions: expected possession value of the opponents at the end. " + NOT_IN_SPECIFICATION),
    ("pass_reception_epv_for", FLOAT, "Player possessions: expected possession value of the team in possession at the reception of the final pass. " + NOT_IN_SPECIFICATION),
    ("pass_reception_epv_against", FLOAT, "Player possessions: expected possession value of the opponents at the reception of the final pass. " + NOT_IN_SPECIFICATION),
    ("possession_epv_total", FLOAT, "Player possessions: total change in expected possession value over the possession. " + NOT_IN_SPECIFICATION),
    ("pass_epv_total", FLOAT, "Player possessions: total change in expected possession value from the final pass. " + NOT_IN_SPECIFICATION),
    ("possession_epv_delta_for", FLOAT, "Player possessions: change in the team in possession's expected possession value over the possession. " + NOT_IN_SPECIFICATION),
    ("possession_epv_delta_against", FLOAT, "Player possessions: change in the opponents' expected possession value over the possession. " + NOT_IN_SPECIFICATION),
    ("pass_epv_delta_for", FLOAT, "Player possessions: change in the team in possession's expected possession value from the final pass. " + NOT_IN_SPECIFICATION),
    ("pass_epv_delta_against", FLOAT, "Player possessions: change in the opponents' expected possession value from the final pass. " + NOT_IN_SPECIFICATION),
]

PHASES_OF_PLAY_COLUMNS = [
    ("index", INT, "Order of the phase within the match; dynamic_events.phase_index refers to it."),
    ("frame_start", INT, "Tracking frame at which the phase starts, equal to the previous phase's frame_end where they are consecutive."),
    ("frame_end", INT, "Tracking frame at which the phase ends."),
    ("time_start", CLOCK, "Match clock when the phase starts; the second period starts at 45:00."),
    ("time_end", CLOCK, "Match clock when the phase ends."),
    ("minute_start", INT, "Minutes on the clock when the phase starts; 45 at the start of the second period."),
    ("second_start", INT, "Seconds part of the clock when the phase starts."),
    ("duration", FLOAT, "Length of the phase, in seconds."),
    ("period", INT, "Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout."),
    ("attacking_side_id", INT, "ID of attacking_side: 1 left_to_right, 2 right_to_left."),
    ("team_in_possession_id", INT, "ID of the team in possession."),
    ("attacking_side", LABEL, "Direction the team in possession attacks in this period, left_to_right or right_to_left."),
    ("team_in_possession_shortname", LABEL, "Short name of the team in possession."),
    ("n_player_possessions_in_phase", INT, "Number of distinct player possessions in the phase."),
    ("team_possession_loss_in_phase", BOOL, "Whether the team in possession loses the ball at the end of the phase."),
    ("team_possession_lead_to_goal", BOOL, "Whether the team possession ends with a goal."),
    ("team_possession_lead_to_shot", BOOL, "Whether at least one shot occurs during or at the end of the team possession."),
    ("team_in_possession_phase_type", LABEL, "Phase of the team in possession: build_up, create, finish, quick_break, transition, chaotic, direct or set_play."),
    ("team_in_possession_phase_type_id", INT, "ID of team_in_possession_phase_type, in the PhaseType numbering."),
    ("team_out_of_possession_phase_type", LABEL, "Phase of the team out of possession, such as low_block, high_block or defending_set_play."),
    ("team_out_of_possession_phase_type_id", INT, "ID of team_out_of_possession_phase_type, in the PhaseType numbering."),
    ("x_start", FLOAT, "x coordinate (m) of the ball at the start of the phase."),
    ("y_start", FLOAT, "y coordinate (m) of the ball at the start of the phase."),
    ("channel_id_start", INT, "ID of channel_start: 1 wide_left, 2 half_space_left, 3 center, 4 half_space_right, 5 wide_right."),
    ("channel_start", LABEL, "Channel of the ball at the start of the phase."),
    ("third_id_start", INT, "ID of third_start: 1 defensive_third, 2 middle_third, 3 attacking_third."),
    ("third_start", LABEL, "Third of the pitch where the ball is at the start of the phase."),
    ("penalty_area_start", BOOL, "Whether the phase starts in the out-of-possession team's penalty area."),
    ("x_end", FLOAT, "x coordinate (m) of the ball at the end of the phase."),
    ("y_end", FLOAT, "y coordinate (m) of the ball at the end of the phase."),
    ("channel_id_end", INT, "ID of channel_end, numbered as channel_id_start."),
    ("channel_end", LABEL, "Channel of the ball at the end of the phase."),
    ("third_id_end", INT, "ID of third_end, numbered as third_id_start."),
    ("third_end", LABEL, "Third of the pitch where the ball is at the end of the phase."),
    ("penalty_area_end", BOOL, "Whether the phase ends in the out-of-possession team's penalty area."),
    ("team_in_possession_width_start", FLOAT, "Width (m) of the team in possession at the start of the phase."),
    ("team_in_possession_width_end", FLOAT, "Width (m) of the team in possession at the end of the phase."),
    ("team_in_possession_length_start", FLOAT, "Length (m) of the team in possession at the start of the phase."),
    ("team_in_possession_length_end", FLOAT, "Length (m) of the team in possession at the end of the phase."),
    ("team_out_of_possession_width_start", FLOAT, "Width (m) of the team out of possession at the start of the phase."),
    ("team_out_of_possession_width_end", FLOAT, "Width (m) of the team out of possession at the end of the phase."),
    ("team_out_of_possession_length_start", FLOAT, "Length (m) of the team out of possession at the start of the phase."),
    ("team_out_of_possession_length_end", FLOAT, "Length (m) of the team out of possession at the end of the phase."),
]


def _match_partitioned_schema(
    name: str,
    description: str,
    columns: list[tuple[str, pa.DataType, str]],
    by_period: bool = False,
) -> TableSchema:
    """Build version 1 of a table partitioned by ``match_id`` from (name, type, description) rows.

    Args:
        name: The schema name.
        description: What one row of the table is.
        columns: One (name, Arrow type, description) row per file column.
        by_period: Partition by ``period`` as well, inside each match.

    Returns:
        The ``TableSchema``, unregistered.
    """
    arrow_columns = pa.schema([(column, type_) for column, type_, _ in columns])
    descriptions = {column: text for column, _, text in columns}
    descriptions[MATCH_ID.name] = MATCH_ID_DESCRIPTION
    partitions = (MATCH_ID,)
    if by_period:
        partitions = (MATCH_ID, PERIOD)
        descriptions[PERIOD.name] = PERIOD_DESCRIPTION
    return TableSchema(
        name=name,
        version=1,
        columns=arrow_columns,
        partitions=partitions,
        description=description,
        column_descriptions=descriptions,
    )


DYNAMIC_EVENTS = _match_partitioned_schema(
    "skillcorner.dynamic_events",
    "One row per Dynamic Events record: player possessions, passing options, off-ball runs "
    "and on-ball engagements. Column descriptions come from SkillCorner's Dynamic "
    "Events CSV Specifications (2025-02-16), except for the 29 columns marked as "
    "absent from it, which are described from their names and published values. "
    "Frames are tracking frames at 10 fps. x and y are in metres from the centre of "
    "the pitch, x along its length, given as if the event's team attacks towards "
    "positive x, so on rows whose attacking_side is right_to_left both are negated "
    "relative to tracking.",
    DYNAMIC_EVENTS_COLUMNS,
)
register(DYNAMIC_EVENTS)

PHASES_OF_PLAY = _match_partitioned_schema(
    "skillcorner.phases_of_play",
    "One row per phase of play, giving the phase types of the team in possession "
    "and of the team out of possession. Column descriptions come from SkillCorner's "
    "Phases of Play CSV Specifications (2025-02-16). Frames are tracking frames at "
    "10 fps; some frames of a period fall between phases. x and y are in metres "
    "from the centre of the pitch, x along its length, given as if the team in "
    "possession attacks towards positive x.",
    PHASES_OF_PLAY_COLUMNS,
)
register(PHASES_OF_PLAY)

MATCH_JSON_SOURCE = (
    "SkillCorner publishes no specification for match.json, so the column descriptions are "
    "written from its field names and the values in the 20 matches of opendata/data/matches/. "
    "Nested JSON keys are joined with _, so home_team.short_name is home_team_short_name."
)


def _team_columns(side: str) -> list[tuple[str, pa.DataType, str]]:
    """Build the columns of one team and its kit, for ``side`` ``"home"`` or ``"away"``."""
    return [
        (f"{side}_team_id", INT, f"ID of the {side} team, as team_id in the dynamic_events and match_players tables."),
        (f"{side}_team_name", STRING, f"Full name of the {side} team."),
        (f"{side}_team_short_name", STRING, f"Short name of the {side} team, as team_shortname in the dynamic_events table."),
        (f"{side}_team_acronym", STRING, f"Three-letter acronym of the {side} team."),
        (f"{side}_team_kit_id", INT, f"ID of the kit the {side} team wore."),
        (f"{side}_team_kit_team_id", INT, f"Team the {side} team's kit belongs to."),
        (f"{side}_team_kit_season_id", INT, f"ID of the season the {side} team's kit is registered to, which can differ from the match's season."),
        (f"{side}_team_kit_season_start_year", INT, "First year of that kit season."),
        (f"{side}_team_kit_season_end_year", INT, "Last year of that kit season."),
        (f"{side}_team_kit_season_name", STRING, "Name of that kit season, such as 2020/2021."),
        (f"{side}_team_kit_name", LABEL, f"Name of the {side} team's kit, such as Home or Away, as published (case varies)."),
        (f"{side}_team_kit_jersey_color", STRING, f"Shirt colour of the {side} team's kit, as a hex code."),
        (f"{side}_team_kit_number_color", STRING, f"Shirt number colour of the {side} team's kit, as a hex code."),
    ]


MATCHES_COLUMNS = [
    ("home_team_score", INT, "Goals scored by the home team."),
    ("away_team_score", INT, "Goals scored by the away team."),
    ("date_time", TIMESTAMP_UTC, "Kick-off date and time, in UTC."),
    ("stadium_id", INT, "ID of the stadium."),
    ("stadium_name", STRING, "Name of the stadium."),
    ("stadium_city", STRING, "City of the stadium."),
    ("stadium_capacity", INT, "Capacity of the stadium; null where not published."),
    *_team_columns("home"),
    *_team_columns("away"),
    ("home_team_playing_time_minutes_tip", FLOAT, "Minutes of play with the home team in possession."),
    ("home_team_playing_time_minutes_otip", FLOAT, "Minutes of play with the home team out of possession."),
    ("away_team_playing_time_minutes_tip", FLOAT, "Minutes of play with the away team in possession."),
    ("away_team_playing_time_minutes_otip", FLOAT, "Minutes of play with the away team out of possession."),
    ("competition_edition_id", INT, "ID of the competition edition, a competition in one season."),
    ("competition_edition_competition_id", INT, "ID of the competition."),
    ("competition_edition_competition_area", STRING, "Country or area code of the competition, such as AUS."),
    ("competition_edition_competition_name", STRING, "Name of the competition, such as A-League."),
    ("competition_edition_competition_gender", LABEL, "Gender of the competition, such as male."),
    ("competition_edition_competition_age_group", LABEL, "Age group of the competition, such as adult."),
    ("competition_edition_season_id", INT, "ID of the season."),
    ("competition_edition_season_start_year", INT, "First year of the season."),
    ("competition_edition_season_end_year", INT, "Last year of the season."),
    ("competition_edition_season_name", STRING, "Name of the season, such as 2024/2025."),
    ("competition_edition_name", STRING, "Name of the competition edition, such as AUS - A-League - 2024/2025."),
    ("competition_round_id", INT, "ID of the competition round."),
    ("competition_round_name", STRING, "Name of the round, such as Round 9."),
    ("competition_round_round_number", INT, "Number of the round."),
    ("competition_round_potential_overtime", BOOL, "Whether the round's matches can go to extra time."),
    ("status", LABEL, "Status of the match record, such as closed; 1953632 is published as not_started although it was played."),
    ("ball_trackable_object", INT, "ID of the ball in the tracking data."),
    ("pitch_length", INT, "Length of the pitch, in metres."),
    ("pitch_width", INT, "Width of the pitch, in metres."),
]

MATCH_PERIODS_COLUMNS = [
    ("period", INT, "Period of the match: 1 and 2 for the halves, 3 and 4 for extra time."),
    ("name", LABEL, "Name of the period, such as period_1."),
    ("start_frame", INT, "Tracking frame at which the period starts."),
    ("end_frame", INT, "Tracking frame at which the period ends."),
    ("duration_frames", INT, "end_frame minus start_frame."),
    ("duration_minutes", FLOAT, "Length of the period, in minutes."),
    ("home_team_side", LABEL, "Direction the home team attacks in the period, left_to_right or right_to_left, from match.json's home_team_side list."),
]

MATCH_PLAYERS_COLUMNS = [
    ("player_role_id", INT, "ID of the player's role in match.json's numbering (0 GK, 17 SUB), which differs from player_position_id in the dynamic_events table."),
    ("player_role_position_group", LABEL, "Group of the player's role, such as Central Defender or Midfield."),
    ("player_role_name", LABEL, "Name of the player's role, such as Left Center Back."),
    ("player_role_acronym", LABEL, "Acronym of the player's role, such as LCB or SUB."),
    ("start_time", CLOCK, "Match clock when the player came on, 0 for a starter; null for an unused substitute."),
    ("end_time", CLOCK, "Match clock when the player went off; null for a player on the pitch at the end of the match and for an unused substitute."),
    ("number", INT, "Shirt number."),
    ("yellow_card", INT, "Yellow cards received."),
    ("red_card", INT, "Red cards received."),
    ("injured", BOOL, "Whether the player is marked as injured."),
    ("goal", INT, "Goals scored."),
    ("own_goal", INT, "Own goals scored."),
    ("playing_time_total_minutes_tip", FLOAT, "Minutes on the pitch with their team in possession; null for an unused substitute."),
    ("playing_time_total_minutes_otip", FLOAT, "Minutes on the pitch with their team out of possession; null for an unused substitute."),
    ("playing_time_total_start_frame", INT, "Tracking frame at which the player came on; null for an unused substitute."),
    ("playing_time_total_end_frame", INT, "Tracking frame at which the player went off; null for an unused substitute."),
    ("playing_time_total_minutes_played", FLOAT, "Minutes played; null for an unused substitute."),
    ("playing_time_total_minutes_played_regular_time", FLOAT, "Minutes played in regular time; null for an unused substitute."),
    ("team_player_id", INT, "ID of the player's membership of the team."),
    ("team_id", INT, "ID of the player's team."),
    ("id", INT, "ID of the player, as player_id in the tracking, dynamic_events and match_player_periods tables."),
    ("first_name", STRING, "First name as published, which can end with a space."),
    ("last_name", STRING, "Last name."),
    ("short_name", STRING, "Short name, such as B. Warland, as player_name in the dynamic_events table."),
    ("birthday", DATE, "Date of birth; null where not published."),
    ("trackable_object", INT, "ID of the player as a tracked object."),
    ("gender", LABEL, "Gender of the player, such as male."),
    ("last_modified", TIMESTAMP_UTC_US, "When SkillCorner last modified the player's record, in UTC; null in the 10 files that do not publish it."),
]

MATCH_PLAYER_PERIODS_COLUMNS = [
    ("player_id", INT, "ID of the player, as match_players.id."),
    ("period", INT, "Period of the match, parsed from name (period_2 is 2)."),
    ("name", LABEL, "Name of the period, such as period_1, as published."),
    ("minutes_tip", FLOAT, "Minutes on the pitch in the period with their team in possession."),
    ("minutes_otip", FLOAT, "Minutes on the pitch in the period with their team out of possession."),
    ("start_frame", INT, "Tracking frame at which the player's time in the period starts."),
    ("end_frame", INT, "Tracking frame at which the player's time in the period ends."),
    ("minutes_played", FLOAT, "Minutes played in the period."),
]

MATCHES = _match_partitioned_schema(
    "skillcorner.matches",
    "One row per match: score, kick-off, stadium, teams and kits, competition, round "
    "and pitch size, from match.json. " + MATCH_JSON_SOURCE,
    MATCHES_COLUMNS,
)
register(MATCHES)

MATCH_PERIODS = _match_partitioned_schema(
    "skillcorner.match_periods",
    "One row per period of a match, with its frames and the home team's direction of "
    "attack, from match.json's match_periods and home_team_side. " + MATCH_JSON_SOURCE,
    MATCH_PERIODS_COLUMNS,
)
register(MATCH_PERIODS)

MATCH_PLAYERS = _match_partitioned_schema(
    "skillcorner.match_players",
    "One row per player in a match's squad, unused substitutes included, from "
    "match.json's players. " + MATCH_JSON_SOURCE,
    MATCH_PLAYERS_COLUMNS,
)
register(MATCH_PLAYERS)

MATCH_PLAYER_PERIODS = _match_partitioned_schema(
    "skillcorner.match_player_periods",
    "One row per player per period they played, from match.json's "
    "players[].playing_time.by_period. " + MATCH_JSON_SOURCE,
    MATCH_PLAYER_PERIODS_COLUMNS,
)
register(MATCH_PLAYER_PERIODS)

TRACKING_SOURCE = (
    "The column descriptions come from the Tracking Data Description section of the "
    "opendata README, the published description of the tracking JSONL, and from its values. "
    "Nested JSON keys are joined with _. Coordinates are metres from the centre of the "
    "pitch, x along the long side and y along the short side; which end each team attacks "
    "is in match_periods.home_team_side."
)

IMAGE_CORNERS = (
    ("x_top_left", "x coordinate (m) of the top-left corner"),
    ("y_top_left", "y coordinate (m) of the top-left corner"),
    ("x_bottom_left", "x coordinate (m) of the bottom-left corner"),
    ("y_bottom_left", "y coordinate (m) of the bottom-left corner"),
    ("x_bottom_right", "x coordinate (m) of the bottom-right corner"),
    ("y_bottom_right", "y coordinate (m) of the bottom-right corner"),
    ("x_top_right", "x coordinate (m) of the top-right corner"),
    ("y_top_right", "y coordinate (m) of the top-right corner"),
)

TRACKING_COLUMNS = [
    ("frame", INT, "Tracking frame, at 10 fps."),
    ("player_id", INT, "ID of the player, as match_players.id."),
    ("x", FLOAT, "x coordinate (m) of the player."),
    ("y", FLOAT, "y coordinate (m) of the player."),
    ("is_detected", BOOL, "Whether the player is detected in the video; false where SkillCorner's model extrapolated the position of a player outside the camera's view."),
]

TRACKING_FRAMES_COLUMNS = [
    ("frame", INT, "Tracking frame, at 10 fps."),
    ("timestamp", CLOCK, "Match clock of the frame, to a tenth of a second; the second period starts at 45:00."),
    ("ball_data_x", FLOAT, "x coordinate (m) of the ball; null on frames where the broadcast shows no play."),
    ("ball_data_y", FLOAT, "y coordinate (m) of the ball."),
    ("ball_data_z", FLOAT, "Height (m) of the ball."),
    ("ball_data_is_detected", BOOL, "Whether the ball is detected in the video."),
    ("possession_player_id", INT, "ID of the player in possession; null when no player has the ball."),
    ("possession_group", LABEL, "Team in possession, home team or away team; null when neither has the ball."),
    *[
        (f"image_corners_projection_{corner}", FLOAT, f"{text} of the camera's view projected onto the pitch.")
        for corner, text in IMAGE_CORNERS
    ],
]

TRACKING = _match_partitioned_schema(
    "skillcorner.tracking",
    "One row per player per tracking frame, from the extrapolated tracking JSONL, which "
    "lists all 22 players in every frame where the broadcast shows play; frames without "
    "play have no rows. " + TRACKING_SOURCE,
    TRACKING_COLUMNS,
    by_period=True,
)
register(TRACKING)

TRACKING_FRAMES = _match_partitioned_schema(
    "skillcorner.tracking_frames",
    "One row per tracking frame within a period, with the match clock, the ball, "
    "possession and the camera's view projected onto the pitch, including frames "
    "without play. " + TRACKING_SOURCE,
    TRACKING_FRAMES_COLUMNS,
    by_period=True,
)
register(TRACKING_FRAMES)

POSE_SOURCE = (
    "The column descriptions come from data/bodypose/README.md in the opendata repository "
    "and from the values of the sample and the two full matches. Nested JSON keys are joined "
    "with _. Pose frames are numbered at 25 fps, so pose frame = 2.5 × tracking frame."
)

POSE_COLUMNS = [
    ("frame", INT, "Pose frame, at 25 fps."),
    ("player_id", INT, "ID of the player, as match_players.id."),
    ("joint", LABEL, "Name of the joint, one of the 29 the README lists, such as lShoulder; l and r are the player's own left and right."),
    ("x", FLOAT, "x coordinate (m) of the joint, on the pitch."),
    ("y", FLOAT, "y coordinate (m) of the joint, on the pitch."),
    ("z", FLOAT, "Height (m) of the joint relative to the player's centroid, which is accurate for the player's pose and may not share a ground level with the pitch."),
    ("p90_mae_cm", FLOAT, "Predicted error (cm): 90% of joint estimates lie within this radius of the true position, relative to the player's pose."),
]

POSE_FRAME_COLUMN_DESCRIPTIONS = {
    "frame": "Pose frame, at 25 fps.",
    "timestamp": "Match clock of the frame, to a hundredth of a second; the second period starts at 45:00.",
}

POSE_FRAMES_COLUMNS = [
    (name, type_, POSE_FRAME_COLUMN_DESCRIPTIONS.get(name, description))
    for name, type_, description in TRACKING_FRAMES_COLUMNS
]

POSE_PLAYERS_COLUMNS = [
    ("frame", INT, "Pose frame, at 25 fps."),
    ("player_id", INT, "ID of the player, as match_players.id."),
    ("x", FLOAT, "x coordinate (m) of the player, interpolated to 25 fps; generated separately from tracking's x."),
    ("y", FLOAT, "y coordinate (m) of the player, interpolated to 25 fps; generated separately from tracking's y."),
    ("is_detected", BOOL, "Whether the player is detected in the video at the frame."),
]

POSE = _match_partitioned_schema(
    "skillcorner.pose",
    "One row per joint per player on the pitch per pose frame, for the players whose pose "
    "SkillCorner resolved; a player whose joints are null at a frame has no rows. Joints the "
    "file gives for squad players off the pitch, such as a substitute at the touchline before "
    "coming on, are left out, using the same match_player_periods spans as pose_players. Pose "
    "is given only for detected players, and pose and XY tracking are generated separately, so "
    "the two can be slightly misaligned. " + POSE_SOURCE,
    POSE_COLUMNS,
    by_period=True,
)
register(POSE)

POSE_FRAMES = _match_partitioned_schema(
    "skillcorner.pose_frames",
    "One row per pose frame within a period, with the match clock, the ball at 25 fps, "
    "possession and the camera's view projected onto the pitch, in the same columns as "
    "skillcorner.tracking_frames. " + POSE_SOURCE,
    POSE_FRAMES_COLUMNS,
    by_period=True,
)
register(POSE_FRAMES)

POSE_PLAYERS = _match_partitioned_schema(
    "skillcorner.pose_players",
    "One row per player on the pitch per pose frame, with the position and detection the pose "
    "file gives. The pose file also lists squad players while they are off the pitch; the "
    "converter keeps a player at pose frames 2.5 × start_frame up to 2.5 × (end_frame + 1) of "
    "their match_player_periods rows. " + POSE_SOURCE,
    POSE_PLAYERS_COLUMNS,
    by_period=True,
)
register(POSE_PLAYERS)

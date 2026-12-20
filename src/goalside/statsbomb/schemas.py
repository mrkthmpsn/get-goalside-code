"""StatsBomb's table schemas, every version, registered into ``goalside.schemas.REGISTRY``.

The column descriptions come from the specifications in the ``doc/`` folder of
StatsBomb's ``open-data`` repository: *Open Data Competitions v2.0.0*, *Open
Data Matches v3.0.0* and *Open Data Events v4.0.0*. Columns marked as absent
from the specification are described from their names and published values.

This module imports only ``pyarrow`` and ``goalside.schemas``, so a pipeline
can write a stated schema version without the converters.
"""

import pyarrow as pa

from goalside.schemas import TableSchema, register

INT = pa.int32()
FLOAT = pa.float32()  # holds every digit StatsBomb publishes, up to eight significant figures
BOOL = pa.bool_()
LABEL = pa.dictionary(pa.int32(), pa.string())  # names that repeat within a file
STRING = pa.string()
EVENT_ID = pa.string()  # UUIDs such as "62f4c16f-a4d0-42a5-bdd1-81cf2e70a694"
CLOCK = pa.duration("ms")  # published as "HH:MM:SS.mmm"
DATE = pa.date32()
TIME_OF_DAY = pa.time32("ms")
TIMESTAMP = pa.timestamp("us")  # published without a time zone

NOT_IN_SPECIFICATION = "Not in the specification."
FLAG = "True or null, as published."

Column = tuple[str, pa.DataType, str]


def _pair(name: str, description: str) -> list[Column]:
    """Build the ``_id`` and ``_name`` columns of an object published as an ID and a name."""
    return [
        (f"{name}_id", INT, f"ID of {name}_name."),
        (f"{name}_name", LABEL, description),
    ]


def _flag(name: str, description: str, *, in_specification: bool = True) -> Column:
    """Build a column StatsBomb publishes only when it is true."""
    note = "" if in_specification else f" {NOT_IN_SPECIFICATION}"
    return (name, BOOL, f"{description} {FLAG}{note}")


def _location(name: str, subject: str, *, in_specification: bool = True) -> list[Column]:
    """Build the ``_x`` and ``_y`` columns of a pitch location."""
    note = "" if in_specification else f" {NOT_IN_SPECIFICATION}"
    return [
        (f"{name}_x", FLOAT, f"x coordinate of {subject}, from 0 to 120.{note}"),
        (f"{name}_y", FLOAT, f"y coordinate of {subject}, from 0 to 80.{note}"),
    ]


COMPETITIONS_COLUMNS: list[Column] = [
    ("competition_id", INT, "ID of the competition."),
    ("season_id", INT, "ID of the season, shared by competitions with the same season name."),
    ("country_name", STRING, "Country the competition belongs to, or the region for an international one."),
    ("competition_name", STRING, "Name of the competition."),
    ("competition_gender", LABEL, "Gender of the players competing: male or female."),
    ("competition_youth", BOOL, f"Whether it is a youth competition. {NOT_IN_SPECIFICATION}"),
    ("competition_international", BOOL, f"Whether it is an international competition. {NOT_IN_SPECIFICATION}"),
    ("season_name", STRING, "Name of the season, such as 2023/2024 or 2022."),
    ("match_updated", TIMESTAMP, "When a match in the competition-season was last updated."),
    ("match_updated_360", TIMESTAMP, f"When StatsBomb 360 data for a match was last updated, or null. {NOT_IN_SPECIFICATION}"),
    ("match_available_360", TIMESTAMP, f"When StatsBomb 360 data was made available, or null for a competition-season without any. {NOT_IN_SPECIFICATION}"),
    ("match_available", TIMESTAMP, "When an available match was last updated or made available, whichever is later."),
]


def _team_columns(side: str) -> list[Column]:
    """Build the columns of one team, for ``side`` ``"home"`` or ``"away"``."""
    return [
        (f"{side}_team_id", INT, f"ID of the {side} team."),
        (f"{side}_team_name", STRING, f"Name of the {side} team."),
        (f"{side}_team_gender", LABEL, f"Gender of the {side} team: male or female."),
        (f"{side}_team_group", STRING, f"Group or conference of the {side} team, or null."),
        (f"{side}_team_country_id", INT, f"ID of {side}_team_country_name."),
        (f"{side}_team_country_name", STRING, f"Country of the {side} team."),
    ]


MATCHES_COLUMNS: list[Column] = [
    ("match_id", INT, "ID of the match, which names its events file."),
    ("match_date", DATE, "Date of the match."),
    ("kick_off", TIME_OF_DAY, "Kick-off time. StatsBomb's specification gives no time zone."),
    ("competition_country_name", STRING, "Country the competition belongs to, or the region for an international one."),
    ("competition_name", STRING, "Name of the competition."),
    ("season_name", STRING, "Name of the season."),
    *_team_columns("home"),
    *_team_columns("away"),
    ("home_score", INT, "Final score of the home team."),
    ("away_score", INT, "Final score of the away team."),
    ("match_status", LABEL, "Collection status of the events, such as available."),
    ("match_status_360", LABEL, f"Collection status of the StatsBomb 360 data: available, processing, scheduled or unscheduled. {NOT_IN_SPECIFICATION}"),
    ("last_updated", TIMESTAMP, "When the match was last updated."),
    ("last_updated_360", TIMESTAMP, f"When the match's StatsBomb 360 data was last updated, or null. {NOT_IN_SPECIFICATION}"),
    ("metadata_data_version", LABEL, "Version of StatsBomb's collection the events follow, such as 1.1.0, or null."),
    ("metadata_shot_fidelity_version", LABEL, "Precision of shot, freeze frame and paired event locations: 2 is high, 1 is standard, or null."),
    ("metadata_xy_fidelity_version", LABEL, f"Precision of the other locations, such as 2, or null. {NOT_IN_SPECIFICATION}"),
    ("match_week", INT, "Week of the competition the match belongs to."),
    ("competition_stage_id", INT, "ID of competition_stage_name."),
    ("competition_stage_name", LABEL, "Stage of the competition, such as Regular Season or Final."),
    ("stadium_id", INT, "ID of the stadium, or null."),
    ("stadium_name", STRING, "Name of the stadium, or null."),
    ("stadium_country_id", INT, "ID of stadium_country_name."),
    ("stadium_country_name", STRING, "Country of the stadium."),
    ("referee_id", INT, "ID of the referee, or null."),
    ("referee_name", STRING, "Name of the referee, or null."),
    ("referee_country_id", INT, "ID of referee_country_name."),
    ("referee_country_name", STRING, "Country of the referee."),
]

EVENTS_COLUMNS: list[Column] = [
    ("id", EVENT_ID, "ID of the event, a UUID."),
    ("index", INT, "Order of the event within the match, from 1."),
    ("period", INT, "Period of the match: 1 and 2 for the halves, 3 and 4 for extra time, 5 for a penalty shootout."),
    ("timestamp", CLOCK, "Time since the start of the period, to the millisecond."),
    ("minute", INT, "Minutes on the match clock, which restarts at 45 for the second half and 90 for extra time."),
    ("second", INT, "Seconds part of the match clock."),
    *_pair("type", "Type of the event, in the EventType numbering."),
    ("possession", INT, "Number of the possession within the match."),
    *_pair("possession_team", "Team in possession, which can differ from the event's team."),
    *_pair("play_pattern", "How the possession began, such as Regular Play or From Corner."),
    *_pair("team", "Team of the event."),
    *_pair("player", "Player of the event, or null for events of a whole team."),
    *_pair("position", "Position of the player when the event took place."),
    *_location("location", "the event"),
    ("duration", FLOAT, "Length of the event, in seconds, or null. A deflected shot's usually runs to the block."),
    _flag("under_pressure", "Whether the action was made under pressure from an opponent."),
    _flag("off_camera", "Whether the event took place while the camera was off."),
    _flag("out", "Whether the event ended with the ball out of play."),
    _flag("counterpress", "Whether a defensive event came within 5 seconds of an open-play turnover."),
    ("tactics_formation", INT, "Starting XI and Tactical Shift: the formation as digits, such as 442."),
    *_pair("50_50_outcome", "50/50: the outcome for the event's player."),
    *_pair("bad_behaviour_card", "Bad Behaviour: the card shown."),
    *_pair("ball_receipt_outcome", "Ball Receipt*: Incomplete, or null for a completed receipt."),
    _flag("ball_recovery_offensive", "Ball Recovery: whether the ball had been lost by a teammate."),
    _flag("ball_recovery_recovery_failure", "Ball Recovery: whether the attempt failed."),
    _flag("block_deflection", "Block: whether the block was a deflection."),
    _flag("block_offensive", "Block: whether the block was offensive."),
    _flag("block_save_block", "Block: whether an outfield player saved a shot."),
    *_location("carry_end_location", "the end of the carry"),
    *_pair("clearance_body_part", "Clearance: body part used."),
    _flag("clearance_aerial_won", "Clearance: whether it won an aerial duel."),
    _flag("clearance_head", "Clearance: set with the body part Head.", in_specification=False),
    _flag("clearance_left_foot", "Clearance: set with the body part Left Foot.", in_specification=False),
    _flag("clearance_right_foot", "Clearance: set with the body part Right Foot.", in_specification=False),
    _flag("clearance_other", "Clearance: set with the body part Other.", in_specification=False),
    *_pair("dribble_outcome", "Dribble: Complete or Incomplete."),
    _flag("dribble_overrun", "Dribble: whether the ball ran past the defender to another player."),
    _flag("dribble_nutmeg", "Dribble: whether the ball went through the opponent's legs."),
    _flag("dribble_no_touch", "Dribble: whether the player let the ball run past the opponent without touching it."),
    *_pair("duel_type", "Duel: Aerial Lost or Tackle."),
    *_pair("duel_outcome", "Duel: outcome of a tackle."),
    *_pair("foul_committed_type", "Foul Committed: type of offence, given for particular offences such as Handball."),
    *_pair("foul_committed_card", "Foul Committed: the card shown, or null."),
    _flag("foul_committed_offensive", "Foul Committed: whether it was committed while in possession."),
    _flag("foul_committed_advantage", "Foul Committed: whether the referee played advantage."),
    _flag("foul_committed_penalty", "Foul Committed: whether a penalty was awarded."),
    _flag("foul_won_defensive", "Foul Won: whether it was won while out of possession."),
    _flag("foul_won_advantage", "Foul Won: whether the referee played advantage."),
    _flag("foul_won_penalty", "Foul Won: whether a penalty was awarded."),
    *_pair("goalkeeper_type", "Goal Keeper: type of the action, such as Shot Saved or Goal Conceded."),
    *_pair("goalkeeper_outcome", "Goal Keeper: outcome of the action."),
    *_pair("goalkeeper_position", "Goal Keeper: whether the keeper was Set, Moving or Prone before the shot."),
    *_pair("goalkeeper_technique", "Goal Keeper: Diving or Standing."),
    *_pair("goalkeeper_body_part", "Goal Keeper: body part used."),
    *_location("goalkeeper_end_location", "the end of the action", in_specification=False),
    _flag("goalkeeper_lost_in_play", "Goal Keeper: set with the outcome Lost In Play.", in_specification=False),
    _flag("goalkeeper_lost_out", "Goal Keeper: set with the outcome Lost Out.", in_specification=False),
    _flag("goalkeeper_success_in_play", "Goal Keeper: set with the outcome Success In Play.", in_specification=False),
    _flag("goalkeeper_success_out", "Goal Keeper: set with the outcome Success Out.", in_specification=False),
    _flag("goalkeeper_punched_out", "Goal Keeper: set with the outcome Punched out.", in_specification=False),
    _flag("goalkeeper_saved_to_post", "Goal Keeper: set with the type Saved to Post.", in_specification=False),
    _flag("goalkeeper_shot_saved_to_post", "Goal Keeper: set with the type Shot Saved to Post.", in_specification=False),
    _flag("goalkeeper_shot_saved_off_target", "Goal Keeper: set with the type Shot Saved Off Target.", in_specification=False),
    _flag("goalkeeper_penalty_saved_to_post", "Goal Keeper: set with the type Penalty Saved to Post.", in_specification=False),
    _flag("half_end_early_video_end", "Half End: whether the video ended before the final whistle."),
    _flag("half_end_match_suspended", "Half End: whether the referee ended or postponed the match."),
    _flag("half_start_late_video_start", "Half Start: whether the video started after kick-off."),
    _flag("injury_stoppage_in_chain", "Injury Stoppage: whether the injured player's team had the ball before the stoppage."),
    *_pair("interception_outcome", "Interception: the outcome."),
    _flag("miscontrol_aerial_won", "Miscontrol: whether it won an aerial duel."),
    *_pair("pass_recipient", "Pass: the intended recipient, or null."),
    ("pass_length", FLOAT, "Pass: length, in yards."),
    ("pass_angle", FLOAT, "Pass: angle, in radians: 0 is straight ahead, positive is clockwise."),
    *_pair("pass_height", "Pass: Ground Pass, Low Pass or High Pass."),
    *_location("pass_end_location", "the end of the pass"),
    *_pair("pass_body_part", "Pass: body part used, or null."),
    *_pair("pass_type", "Pass: the situation, such as Corner or Throw-in, or null for an ordinary open-play pass."),
    *_pair("pass_outcome", "Pass: why it was not completed, or null for a completed pass."),
    *_pair("pass_technique", "Pass: Inswinging, Outswinging, Straight or Through Ball, or null."),
    ("pass_assisted_shot_id", EVENT_ID, "Pass: id of the shot it set up, or null."),
    _flag("pass_shot_assist", "Pass: whether it set up a shot that was not a goal."),
    _flag("pass_goal_assist", "Pass: whether it set up a goal."),
    _flag("pass_aerial_won", "Pass: whether it won an aerial duel.", in_specification=False),
    _flag("pass_backheel", "Pass: whether it was a backheel."),
    _flag("pass_cross", "Pass: whether it was a cross."),
    _flag("pass_cut_back", "Pass: whether it was a low pass backwards inside the opponents' penalty area."),
    _flag("pass_deflected", "Pass: whether it was deflected."),
    _flag("pass_inswinging", "Pass: set with the technique Inswinging.", in_specification=False),
    _flag("pass_outswinging", "Pass: set with the technique Outswinging.", in_specification=False),
    _flag("pass_straight", "Pass: set with the technique Straight.", in_specification=False),
    _flag("pass_through_ball", "Pass: set with the technique Through Ball. The specification lists it as deprecated."),
    _flag("pass_miscommunication", "Pass: whether it was a miscommunication."),
    _flag("pass_no_touch", "Pass: set with the body part No Touch.", in_specification=False),
    _flag("pass_switch", "Pass: whether it crossed at least 40 yards of the pitch's width."),
    _flag("player_off_permanent", "Player Off: whether the player left the match for good."),
    ("shot_statsbomb_xg", FLOAT, "Shot: StatsBomb's expected goals value, from 0 to 1."),
    ("shot_end_location_x", FLOAT, "Shot: x coordinate of the shot's end, with the goal line at 120."),
    ("shot_end_location_y", FLOAT, "Shot: y coordinate of the shot's end, with the posts at 36 and 44."),
    ("shot_end_location_z", FLOAT, "Shot: height of the shot's end, with the crossbar at 2.67, or null where no height is published."),
    ("shot_key_pass_id", EVENT_ID, "Shot: id of the pass that set it up, or null."),
    *_pair("shot_outcome", "Shot: the outcome, such as Goal, Saved or Off T."),
    *_pair("shot_type", "Shot: the situation, such as Open Play or Penalty."),
    *_pair("shot_technique", "Shot: how it was struck, such as Normal or Volley."),
    *_pair("shot_body_part", "Shot: body part used."),
    _flag("shot_aerial_won", "Shot: whether it won an aerial duel."),
    _flag("shot_deflected", "Shot: whether it was deflected."),
    _flag("shot_first_time", "Shot: whether it was the player's first touch."),
    _flag("shot_follows_dribble", "Shot: whether it followed a successful dribble."),
    _flag("shot_kick_off", "Shot: set with the type Kick Off.", in_specification=False),
    _flag("shot_one_on_one", "Shot: whether the player was one on one with the goalkeeper.", in_specification=False),
    _flag("shot_open_goal", "Shot: whether the goal was open."),
    _flag("shot_redirect", "Shot: whether it was a redirected ball, judging by its name.", in_specification=False),
    _flag("shot_saved_off_target", "Shot: set with the outcome Saved Off Target.", in_specification=False),
    _flag("shot_saved_to_post", "Shot: set with the outcome Saved to Post.", in_specification=False),
    *_pair("substitution_outcome", "Substitution: Injury or Tactical."),
    *_pair("substitution_replacement", "Substitution: the player coming on. The event's player goes off."),
]

RELATED_EVENTS_COLUMNS: list[Column] = [
    ("event_id", EVENT_ID, "id of the event that lists the other, as in the events table."),
    ("related_event_id", EVENT_ID, "id of the event it lists, in the same match."),
]

SHOT_FREEZE_FRAMES_COLUMNS: list[Column] = [
    ("event_id", EVENT_ID, "id of the shot, as in the events table."),
    ("freeze_frame_index", INT, "Place of the player in the shot's published list, from 0."),
    *_pair("player", "The player."),
    *_pair("position", "Position of the player when the shot was taken."),
    ("teammate", BOOL, "Whether the player is on the shooter's team."),
    *_location("location", "the player, in the shooting team's direction"),
]

MATCH_PARTITION = {"match_id": "StatsBomb match ID, held in the partition directory name."}
SEASON_PARTITIONS = {
    "competition_id": "ID of the competition, held in the partition directory name.",
    "season_id": "ID of the season, held in the partition directory name.",
}

PITCH = (
    "Locations are on a pitch 120 long and 80 wide, whatever the ground's size, with (0, 0) at "
    "the top left."
)


def _schema(
    name: str, description: str, columns: list[Column], partitions: dict[str, str]
) -> TableSchema:
    """Build version 1 of a table schema.

    Args:
        name: The schema name.
        description: What one row of the table is.
        columns: One (name, Arrow type, description) row per file column.
        partitions: Each partition's description, keyed by name. Partitions are integers.

    Returns:
        The ``TableSchema``, unregistered.
    """
    arrow_columns = pa.schema([(column, type_) for column, type_, _ in columns])
    descriptions = {column: text for column, _, text in columns} | partitions
    partition_fields = tuple(pa.field(partition, INT) for partition in partitions)
    return TableSchema(
        name=name,
        version=1,
        columns=arrow_columns,
        partitions=partition_fields,
        description=description,
        column_descriptions=descriptions,
    )


COMPETITIONS = _schema(
    "statsbomb.competitions",
    "One row per competition-season in StatsBomb's open data, from competitions.json. Column "
    "descriptions come from StatsBomb's Open Data Competitions specification (v2.0.0).",
    COMPETITIONS_COLUMNS,
    {},
)
register(COMPETITIONS)

MATCHES = _schema(
    "statsbomb.matches",
    "One row per match of a competition-season, from its file in matches/. Column descriptions "
    "come from StatsBomb's Open Data Matches specification (v3.0.0). Nested JSON keys are joined "
    "with _, and a key that already starts with its parent's name is kept, so "
    "home_team.home_team_id is home_team_id. Managers are left out.",
    MATCHES_COLUMNS,
    SEASON_PARTITIONS,
)
register(MATCHES)

EVENTS = _schema(
    "statsbomb.events",
    "One row per event of a match, of every type, in published order. Column descriptions come "
    "from StatsBomb's Open Data Events specification (v4.0.0). Nested JSON keys are joined with "
    "_, so shot.outcome.name is shot_outcome_name, and the columns of one event type are null on "
    f"the others. The line-ups of Starting XI and Tactical Shift events are left out. {PITCH} "
    "Each event's locations are given as if its own team attacks towards x = 120, so the same "
    "spot in an opponent's event is at (120 - x, 80 - y).",
    EVENTS_COLUMNS,
    MATCH_PARTITION,
)
register(EVENTS)

RELATED_EVENTS = _schema(
    "statsbomb.related_events",
    "One row per entry of an event's related_events list. Some links are listed by only one of "
    "the two events.",
    RELATED_EVENTS_COLUMNS,
    MATCH_PARTITION,
)
register(RELATED_EVENTS)

SHOT_FREEZE_FRAMES = _schema(
    "statsbomb.shot_freeze_frames",
    "One row per player in a shot's freeze frame, which gives players' positions when the shot "
    f"was taken. The shooter's is the shot's own location in the events table. {PITCH} Every "
    "player's location is given as if the shooter's team attacks towards x = 120.",
    SHOT_FREEZE_FRAMES_COLUMNS,
    MATCH_PARTITION,
)
register(SHOT_FREEZE_FRAMES)

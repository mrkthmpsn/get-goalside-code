"""The fixed categories of StatsBomb's events, as ``CodedEnum`` enums.

StatsBomb publishes each category as an ID and a name, held in a pair of
columns such as ``shot_outcome_id`` and ``shot_outcome_name``. IDs and labels
are as published in the events of 2,844 matches from 17 men's and women's
competition-seasons. Three members are in StatsBomb's *Open Data Events v4.0.0*
specification and absent from those matches: ``DuelOutcome.LOST``,
``DuelOutcome.SUCCESS`` and ``GoalkeeperOutcome.IN_PLAY``. ``Position.SUBSTITUTE``
is in the matches and absent from the specification.

``EVENTS_CODED_COLUMNS`` and ``SHOT_FREEZE_FRAMES_CODED_COLUMNS`` give the enum
of each column pair, and the converter checks every value against it.
"""

from enum import unique

from goalside.coded_enum import CodedEnum


@unique
class EventType(CodedEnum):
    """The type of an event."""

    BALL_RECOVERY = 2, "Ball Recovery"
    DISPOSSESSED = 3, "Dispossessed"
    DUEL = 4, "Duel"
    BLOCK = 6, "Block"
    OFFSIDE = 8, "Offside"
    CLEARANCE = 9, "Clearance"
    INTERCEPTION = 10, "Interception"
    DRIBBLE = 14, "Dribble"
    SHOT = 16, "Shot"
    PRESSURE = 17, "Pressure"
    HALF_START = 18, "Half Start"
    SUBSTITUTION = 19, "Substitution"
    OWN_GOAL_AGAINST = 20, "Own Goal Against"
    FOUL_WON = 21, "Foul Won"
    FOUL_COMMITTED = 22, "Foul Committed"
    GOALKEEPER = 23, "Goal Keeper"
    BAD_BEHAVIOUR = 24, "Bad Behaviour"
    OWN_GOAL_FOR = 25, "Own Goal For"
    PLAYER_ON = 26, "Player On"
    PLAYER_OFF = 27, "Player Off"
    SHIELD = 28, "Shield"
    PASS = 30, "Pass"
    FIFTY_FIFTY = 33, "50/50"
    HALF_END = 34, "Half End"
    STARTING_XI = 35, "Starting XI"
    TACTICAL_SHIFT = 36, "Tactical Shift"
    ERROR = 37, "Error"
    MISCONTROL = 38, "Miscontrol"
    DRIBBLED_PAST = 39, "Dribbled Past"
    INJURY_STOPPAGE = 40, "Injury Stoppage"
    REFEREE_BALL_DROP = 41, "Referee Ball-Drop"
    BALL_RECEIPT = 42, "Ball Receipt*"
    CARRY = 43, "Carry"


@unique
class PlayPattern(CodedEnum):
    """How the possession an event belongs to began."""

    REGULAR_PLAY = 1, "Regular Play"
    FROM_CORNER = 2, "From Corner"
    FROM_FREE_KICK = 3, "From Free Kick"
    FROM_THROW_IN = 4, "From Throw In"
    OTHER = 5, "Other"
    FROM_COUNTER = 6, "From Counter"
    FROM_GOAL_KICK = 7, "From Goal Kick"
    FROM_KEEPER = 8, "From Keeper"
    FROM_KICK_OFF = 9, "From Kick Off"


@unique
class Position(CodedEnum):
    """A player's tactical position.

    ``SUBSTITUTE`` is on events of a player on the bench, such as a card shown to them.
    """

    SUBSTITUTE = 0, "Substitute"
    GOALKEEPER = 1, "Goalkeeper"
    RIGHT_BACK = 2, "Right Back"
    RIGHT_CENTER_BACK = 3, "Right Center Back"
    CENTER_BACK = 4, "Center Back"
    LEFT_CENTER_BACK = 5, "Left Center Back"
    LEFT_BACK = 6, "Left Back"
    RIGHT_WING_BACK = 7, "Right Wing Back"
    LEFT_WING_BACK = 8, "Left Wing Back"
    RIGHT_DEFENSIVE_MIDFIELD = 9, "Right Defensive Midfield"
    CENTER_DEFENSIVE_MIDFIELD = 10, "Center Defensive Midfield"
    LEFT_DEFENSIVE_MIDFIELD = 11, "Left Defensive Midfield"
    RIGHT_MIDFIELD = 12, "Right Midfield"
    RIGHT_CENTER_MIDFIELD = 13, "Right Center Midfield"
    CENTER_MIDFIELD = 14, "Center Midfield"
    LEFT_CENTER_MIDFIELD = 15, "Left Center Midfield"
    LEFT_MIDFIELD = 16, "Left Midfield"
    RIGHT_WING = 17, "Right Wing"
    RIGHT_ATTACKING_MIDFIELD = 18, "Right Attacking Midfield"
    CENTER_ATTACKING_MIDFIELD = 19, "Center Attacking Midfield"
    LEFT_ATTACKING_MIDFIELD = 20, "Left Attacking Midfield"
    LEFT_WING = 21, "Left Wing"
    RIGHT_CENTER_FORWARD = 22, "Right Center Forward"
    CENTER_FORWARD = 23, "Center Forward"
    LEFT_CENTER_FORWARD = 24, "Left Center Forward"
    SECONDARY_STRIKER = 25, "Secondary Striker"


@unique
class BodyPart(CodedEnum):
    """The body part used for a shot, pass, clearance or goalkeeper action.

    Both hands, chest and single hands belong to goalkeeper actions; drop kick,
    keeper arm and no touch belong to passes.
    """

    BOTH_HANDS = 35, "Both Hands"
    CHEST = 36, "Chest"
    HEAD = 37, "Head"
    LEFT_FOOT = 38, "Left Foot"
    LEFT_HAND = 39, "Left Hand"
    RIGHT_FOOT = 40, "Right Foot"
    RIGHT_HAND = 41, "Right Hand"
    DROP_KICK = 68, "Drop Kick"
    KEEPER_ARM = 69, "Keeper Arm"
    OTHER = 70, "Other"
    NO_TOUCH = 106, "No Touch"


@unique
class ShotOutcome(CodedEnum):
    """The outcome of a shot."""

    BLOCKED = 96, "Blocked"
    GOAL = 97, "Goal"
    OFF_TARGET = 98, "Off T"
    POST = 99, "Post"
    SAVED = 100, "Saved"
    WAYWARD = 101, "Wayward"
    SAVED_OFF_TARGET = 115, "Saved Off Target"
    SAVED_TO_POST = 116, "Saved to Post"


@unique
class ShotTechnique(CodedEnum):
    """How a shot was struck."""

    BACKHEEL = 89, "Backheel"
    DIVING_HEADER = 90, "Diving Header"
    HALF_VOLLEY = 91, "Half Volley"
    LOB = 92, "Lob"
    NORMAL = 93, "Normal"
    OVERHEAD_KICK = 94, "Overhead Kick"
    VOLLEY = 95, "Volley"


@unique
class ShotType(CodedEnum):
    """The situation a shot was taken from."""

    CORNER = 61, "Corner"
    FREE_KICK = 62, "Free Kick"
    KICK_OFF = 65, "Kick Off"
    OPEN_PLAY = 87, "Open Play"
    PENALTY = 88, "Penalty"


@unique
class GoalkeeperType(CodedEnum):
    """The type of a goalkeeper event."""

    COLLECTED = 25, "Collected"
    GOAL_CONCEDED = 26, "Goal Conceded"
    KEEPER_SWEEPER = 27, "Keeper Sweeper"
    PENALTY_CONCEDED = 28, "Penalty Conceded"
    PENALTY_SAVED = 29, "Penalty Saved"
    PUNCH = 30, "Punch"
    SAVE = 31, "Save"
    SHOT_FACED = 32, "Shot Faced"
    SHOT_SAVED = 33, "Shot Saved"
    SMOTHER = 34, "Smother"
    PENALTY_SAVED_TO_POST = 109, "Penalty Saved to Post"
    SAVED_TO_POST = 110, "Saved to Post"
    SHOT_SAVED_OFF_TARGET = 113, "Shot Saved Off Target"
    SHOT_SAVED_TO_POST = 114, "Shot Saved to Post"


@unique
class GoalkeeperOutcome(CodedEnum):
    """The outcome of a goalkeeper event."""

    LOST = 1, "Lost"
    WON = 4, "Won"
    LOST_IN_PLAY = 13, "Lost In Play"
    LOST_OUT = 14, "Lost Out"
    SUCCESS = 15, "Success"
    SUCCESS_IN_PLAY = 16, "Success In Play"
    SUCCESS_OUT = 17, "Success Out"
    CLAIM = 47, "Claim"
    CLEAR = 48, "Clear"
    COLLECTED_TWICE = 49, "Collected Twice"
    FAIL = 50, "Fail"
    IN_PLAY = 51, "In Play"
    IN_PLAY_DANGER = 52, "In Play Danger"
    IN_PLAY_SAFE = 53, "In Play Safe"
    NO_TOUCH = 55, "No Touch"
    SAVED_TWICE = 56, "Saved Twice"
    TOUCHED_IN = 58, "Touched In"
    TOUCHED_OUT = 59, "Touched Out"
    PUNCHED_OUT = 117, "Punched out"


@unique
class GoalkeeperPosition(CodedEnum):
    """How the goalkeeper was positioned before a shot."""

    MOVING = 42, "Moving"
    PRONE = 43, "Prone"
    SET = 44, "Set"


@unique
class GoalkeeperTechnique(CodedEnum):
    """The technique of a goalkeeper action."""

    DIVING = 45, "Diving"
    STANDING = 46, "Standing"


@unique
class PassHeight(CodedEnum):
    """The height of a pass."""

    GROUND = 1, "Ground Pass"
    LOW = 2, "Low Pass"
    HIGH = 3, "High Pass"


@unique
class PassOutcome(CodedEnum):
    """Why a pass was not completed; a completed pass has no outcome."""

    INCOMPLETE = 9, "Incomplete"
    INJURY_CLEARANCE = 74, "Injury Clearance"
    OUT = 75, "Out"
    OFFSIDE = 76, "Pass Offside"
    UNKNOWN = 77, "Unknown"


@unique
class PassTechnique(CodedEnum):
    """The technique of a corner, or a through ball."""

    INSWINGING = 104, "Inswinging"
    OUTSWINGING = 105, "Outswinging"
    STRAIGHT = 107, "Straight"
    THROUGH_BALL = 108, "Through Ball"


@unique
class PassType(CodedEnum):
    """The situation a pass was made from; an ordinary open-play pass has no type."""

    CORNER = 61, "Corner"
    FREE_KICK = 62, "Free Kick"
    GOAL_KICK = 63, "Goal Kick"
    INTERCEPTION = 64, "Interception"
    KICK_OFF = 65, "Kick Off"
    RECOVERY = 66, "Recovery"
    THROW_IN = 67, "Throw-in"


@unique
class BallReceiptOutcome(CodedEnum):
    """The outcome of a ball receipt; a completed receipt has no outcome."""

    INCOMPLETE = 9, "Incomplete"


@unique
class DribbleOutcome(CodedEnum):
    """The outcome of a dribble."""

    COMPLETE = 8, "Complete"
    INCOMPLETE = 9, "Incomplete"


@unique
class DuelType(CodedEnum):
    """The type of a duel."""

    AERIAL_LOST = 10, "Aerial Lost"
    TACKLE = 11, "Tackle"


@unique
class DuelOutcome(CodedEnum):
    """The outcome of a tackle or an interception."""

    LOST = 1, "Lost"
    WON = 4, "Won"
    LOST_IN_PLAY = 13, "Lost In Play"
    LOST_OUT = 14, "Lost Out"
    SUCCESS = 15, "Success"
    SUCCESS_IN_PLAY = 16, "Success In Play"
    SUCCESS_OUT = 17, "Success Out"


@unique
class FiftyFiftyOutcome(CodedEnum):
    """The outcome of a 50/50 for the event's player."""

    LOST = 1, "Lost"
    SUCCESS_TO_OPPOSITION = 2, "Success To Opposition"
    SUCCESS_TO_TEAM = 3, "Success To Team"
    WON = 4, "Won"


@unique
class FoulType(CodedEnum):
    """The type of a foul, given for particular offences only."""

    SIX_SECONDS = 19, "6 Seconds"
    BACKPASS_PICK = 20, "Backpass Pick"
    DANGEROUS_PLAY = 21, "Dangerous Play"
    DIVE = 22, "Dive"
    FOUL_OUT = 23, "Foul Out"
    HANDBALL = 24, "Handball"


@unique
class Card(CodedEnum):
    """The card shown for a foul or for bad behaviour."""

    RED = 5, "Red Card"
    SECOND_YELLOW = 6, "Second Yellow"
    YELLOW = 7, "Yellow Card"


@unique
class SubstitutionOutcome(CodedEnum):
    """Why a substitution was made."""

    INJURY = 102, "Injury"
    TACTICAL = 103, "Tactical"


EVENTS_CODED_COLUMNS: dict[str, type[CodedEnum]] = {
    "type": EventType,
    "play_pattern": PlayPattern,
    "position": Position,
    "50_50_outcome": FiftyFiftyOutcome,
    "bad_behaviour_card": Card,
    "ball_receipt_outcome": BallReceiptOutcome,
    "clearance_body_part": BodyPart,
    "dribble_outcome": DribbleOutcome,
    "duel_type": DuelType,
    "duel_outcome": DuelOutcome,
    "foul_committed_type": FoulType,
    "foul_committed_card": Card,
    "goalkeeper_type": GoalkeeperType,
    "goalkeeper_outcome": GoalkeeperOutcome,
    "goalkeeper_position": GoalkeeperPosition,
    "goalkeeper_technique": GoalkeeperTechnique,
    "goalkeeper_body_part": BodyPart,
    "interception_outcome": DuelOutcome,
    "pass_height": PassHeight,
    "pass_body_part": BodyPart,
    "pass_type": PassType,
    "pass_outcome": PassOutcome,
    "pass_technique": PassTechnique,
    "shot_outcome": ShotOutcome,
    "shot_type": ShotType,
    "shot_technique": ShotTechnique,
    "shot_body_part": BodyPart,
    "substitution_outcome": SubstitutionOutcome,
}

SHOT_FREEZE_FRAMES_CODED_COLUMNS: dict[str, type[CodedEnum]] = {"position": Position}

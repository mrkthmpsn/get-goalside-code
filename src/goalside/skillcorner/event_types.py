"""The event types of SkillCorner's categorical columns, as ``CodedEnum`` enums.

Each categorical column of the Dynamic Events and phases of play data holds a
label, paired with an ``_id`` column holding SkillCorner's numeric ID for it. IDs and
labels are as SkillCorner publishes them in the CSVs and in its Dynamic Events
CSV Specifications (2025-02-16), including members that none of the 20
open-data matches use, such as the penalty interruptions.
``DYNAMIC_EVENTS_TYPE_COLUMNS`` and ``PHASES_OF_PLAY_TYPE_COLUMNS`` give the enum
of each label column, and the converters check every value against it.
"""

from enum import Enum, unique
from typing import Self


class CodedEnum(Enum):
    """An enum whose members are declared as ``NAME = id, "label"``.

    The value is the ID, so ``EndType(2)`` looks a member up by ID, and each
    member also has ``.id`` and ``.label``. The value is set in ``__new__``,
    because a value set in ``__init__`` is left out of the lookup by value.
    Subclasses are decorated with ``enum.unique``, which raises when two
    members share an ID.
    """

    id: int
    label: str

    def __new__(cls, id_: int, label: str) -> Self:
        member = object.__new__(cls)
        member._value_ = id_
        member.id = id_
        member.label = label
        return member

    @classmethod
    def from_label(cls, label: str) -> Self:
        """Get the member with a given label.

        Args:
            label: The label, as SkillCorner publishes it.

        Returns:
            The member whose ``label`` equals ``label``.

        Raises:
            ValueError: If no member has the label.
        """
        for member in cls:
            if member.label == label:
                return member
        raise ValueError(f"{label!r} is not a valid {cls.__name__} label")

    @classmethod
    def labels(cls) -> list[str]:
        """Get the members' labels.

        Returns:
            List of labels in ID order.
        """
        members_by_id = sorted(cls, key=lambda member: member.id)
        return [member.label for member in members_by_id]


@unique
class EventType(CodedEnum):
    """The four types of Dynamic Events record."""

    OFF_BALL_RUN = 1, "off_ball_run"
    PASSING_OPTION = 7, "passing_option"
    PLAYER_POSSESSION = 8, "player_possession"
    ON_BALL_ENGAGEMENT = 9, "on_ball_engagement"


@unique
class EventSubtype(CodedEnum):
    """Subtypes of off-ball runs (1–10) and on-ball engagements (11–15)."""

    BEHIND = 1, "behind"
    COMING_SHORT = 2, "coming_short"
    CROSS_RECEIVER = 3, "cross_receiver"
    DROPPING_OFF = 4, "dropping_off"
    OVERLAP = 5, "overlap"
    PULLING_HALF_SPACE = 6, "pulling_half_space"
    PULLING_WIDE = 7, "pulling_wide"
    RUN_AHEAD_OF_THE_BALL = 8, "run_ahead_of_the_ball"
    SUPPORT = 9, "support"
    UNDERLAP = 10, "underlap"
    PRESSING = 11, "pressing"
    PRESSURE = 12, "pressure"
    COUNTER_PRESS = 13, "counter_press"
    RECOVERY_PRESS = 14, "recovery_press"
    OTHER = 15, "other"


@unique
class StartType(CodedEnum):
    """How a player possession started; set only on ``player_possession`` rows."""

    PASS_RECEPTION = 1, "pass_reception"
    PASS_INTERCEPTION = 2, "pass_interception"
    KEEP_POSSESSION = 3, "keep_possession"
    RECOVERY = 4, "recovery"
    FREE_KICK_RECEPTION = 5, "free_kick_reception"
    FREE_KICK_INTERCEPTION = 6, "free_kick_interception"
    THROW_IN_RECEPTION = 7, "throw_in_reception"
    THROW_IN_INTERCEPTION = 8, "throw_in_interception"
    GOAL_KICK_RECEPTION = 9, "goal_kick_reception"
    GOAL_KICK_INTERCEPTION = 10, "goal_kick_interception"
    CORNER_RECEPTION = 11, "corner_reception"
    CORNER_INTERCEPTION = 12, "corner_interception"
    UNKNOWN = 13, "unknown"


@unique
class EndType(CodedEnum):
    """How a player possession ended (1–6) or an on-ball engagement turned out (7–11)."""

    PASS = 1, "pass"
    SHOT = 2, "shot"
    CLEARANCE = 3, "clearance"
    FOUL_SUFFERED = 4, "foul_suffered"
    POSSESSION_LOSS = 5, "possession_loss"
    UNKNOWN = 6, "unknown"
    DIRECT_REGAIN = 7, "direct_regain"
    INDIRECT_REGAIN = 8, "indirect_regain"
    DIRECT_DISRUPTION = 9, "direct_disruption"
    INDIRECT_DISRUPTION = 10, "indirect_disruption"
    FOUL_COMMITTED = 11, "foul_committed"


@unique
class PhaseType(CodedEnum):
    """Phases of play, in one ID space for both sides of the ball.

    In-possession phases are 0–7, out-of-possession phases 8–13 and 15, and
    ``chaotic`` and ``disruption`` occur on both sides.
    """

    BUILD_UP = 0, "build_up"
    CREATE = 1, "create"
    FINISH = 2, "finish"
    QUICK_BREAK = 3, "quick_break"
    TRANSITION = 4, "transition"
    CHAOTIC = 5, "chaotic"
    DIRECT = 6, "direct"
    SET_PLAY = 7, "set_play"
    LOW_BLOCK = 8, "low_block"
    MEDIUM_BLOCK = 9, "medium_block"
    HIGH_BLOCK = 10, "high_block"
    DEFENDING_TRANSITION = 11, "defending_transition"
    DEFENDING_QUICK_BREAK = 12, "defending_quick_break"
    DEFENDING_SET_PLAY = 13, "defending_set_play"
    DISRUPTION = 14, "disruption"
    DEFENDING_DIRECT = 15, "defending_direct"


@unique
class GameInterruption(CodedEnum):
    """The stoppage just before or after an event, from the event team's side."""

    CORNER_FOR = 1, "corner_for"
    CORNER_AGAINST = 2, "corner_against"
    FREE_KICK_FOR = 3, "free_kick_for"
    FREE_KICK_AGAINST = 4, "free_kick_against"
    GOAL_FOR = 5, "goal_for"
    GOAL_AGAINST = 6, "goal_against"
    GOAL_KICK_FOR = 7, "goal_kick_for"
    GOAL_KICK_AGAINST = 8, "goal_kick_against"
    PENALTY_FOR = 9, "penalty_for"
    PENALTY_AGAINST = 10, "penalty_against"
    THROW_IN_FOR = 11, "throw_in_for"
    THROW_IN_AGAINST = 12, "throw_in_against"


@unique
class PassOutcome(CodedEnum):
    """Outcome of the pass that ended a player possession."""

    SUCCESSFUL = 1, "successful"
    UNSUCCESSFUL = 2, "unsuccessful"
    OFFSIDE = 3, "offside"


# Dynamic Events label column -> its enum. Each column's IDs are in ``<column>_id``.
DYNAMIC_EVENTS_TYPE_COLUMNS: dict[str, type[CodedEnum]] = {
    "event_type": EventType,
    "event_subtype": EventSubtype,
    "associated_off_ball_run_subtype": EventSubtype,
    "affected_line_breaking_passing_option_run_subtype": EventSubtype,
    "start_type": StartType,
    "end_type": EndType,
    "associated_player_possession_end_type": EndType,
    "team_in_possession_phase_type": PhaseType,
    "team_out_of_possession_phase_type": PhaseType,
    "current_team_in_possession_next_phase_type": PhaseType,
    "current_team_out_of_possession_next_phase_type": PhaseType,
    "current_team_in_possession_previous_phase_type": PhaseType,
    "current_team_out_of_possession_previous_phase_type": PhaseType,
    "game_interruption_before": GameInterruption,
    "game_interruption_after": GameInterruption,
    "pass_outcome": PassOutcome,
}

# Phases of play label column -> its enum, with IDs in ``<column>_id``.
PHASES_OF_PLAY_TYPE_COLUMNS: dict[str, type[CodedEnum]] = {
    "team_in_possession_phase_type": PhaseType,
    "team_out_of_possession_phase_type": PhaseType,
}

"""The DFL's table schemas, every version, registered into ``goalside.schemas.REGISTRY``.

The tables hold the IDSSE open dataset: position data and match information
from seven matches of the 2022/23 Bundesliga and 2. Bundesliga, published on
figshare (doi:10.6084/m9.figshare.28196177) with the data descriptor Bassek et
al., "An integrated dataset of spatiotemporal and event data in elite soccer",
*Scientific Data* 12, 195 (2025), doi:10.1038/s41597-025-04505-y. Column names
are the XML attribute names as published. The descriptions of
``dfl.positions`` come from the descriptor's "Data Records" section, which
defines each frame attribute and its unit, checked against the values of all
seven files; the descriptor describes match information only in outline, so the
match tables' descriptions are written from their attribute names and values.
Each table's description says which.

This module imports only ``pyarrow`` and ``goalside.schemas``, so a pipeline
can write a stated schema version without the converters.
"""

import pyarrow as pa

from goalside.schemas import TableSchema, register

INT = pa.int32()  # frame numbers, minutes, counts and codes all fit
FLOAT = pa.float32()  # the DFL publishes these values to two decimals
BOOL = pa.bool_()  # published as true and false
LABEL = pa.dictionary(pa.int32(), pa.string())  # attributes with a handful of values
STRING = pa.string()  # IDs such as DFL-OBJ-0000XT, names and colours
TIMESTAMP_UTC = pa.timestamp("ms", tz="UTC")  # published in ISO 8601 with milliseconds
DURATION = pa.duration("ms")  # match information's gross and net times, published in ms

MATCH_ID = pa.field("match_id", STRING)
MATCH_ID_DESCRIPTION = (
    "DFL match ID, such as DFL-MAT-J03WOH, held in the partition directory name in place of "
    "the XML's MatchId attributes."
)

DESCRIPTOR = (
    "Bassek et al., An integrated dataset of spatiotemporal and event data in elite soccer, "
    "Scientific Data 12, 195 (2025)"
)

POSITIONS_COLUMNS = [
    ("GameSection", LABEL, "Half the frame set belongs to: firstHalf or secondHalf."),
    ("TeamId", STRING, "ID of the object's team, as dfl.match_teams.TeamId; BALL for the ball and referee for the referee and assistants."),
    ("PersonId", STRING, "ID of the player or referee, as dfl.match_players.PersonId or dfl.match_referees.PersonId; the ball has an ID of its own."),
    ("N", INT, "Frame number, at 25 fps: from 10000 in the first half and from 100000 in the second."),
    ("T", TIMESTAMP_UTC, "Time of the frame, in UTC; each frame is 40 ms after the one before, and every object has the same T at the same N."),
    ("X", FLOAT, "x coordinate (m) from the centre spot, along the pitch's length."),
    ("Y", FLOAT, "y coordinate (m) from the centre spot, along the pitch's width."),
    ("Z", FLOAT, "Height (m) of the ball; null on rows of other objects."),
    ("D", FLOAT, "Distance (cm) covered since the preceding frame; 0 on the first frame of a frame set."),
    ("S", FLOAT, "Speed (km/h)."),
    ("A", FLOAT, "Acceleration (m/s²), from −7.99 to 7.99 in the published files; 0 on every ball frame."),
    ("M", INT, "Minute of play: 1 plus the whole minutes since the half's first frame, counting from 46 in the second half."),
    ("BallPossession", INT, "Team in possession: 1 home, 2 away, set on every ball frame, including when the ball is dead; null on rows of other objects."),
    ("BallStatus", INT, "Whether the ball is in play: 0 dead, as when the referee has stopped play, 1 live; null on rows of other objects."),
]

POSITIONS = TableSchema(
    name="dfl.positions",
    version=1,
    columns=pa.schema([(name, type_) for name, type_, _ in POSITIONS_COLUMNS]),
    partitions=(MATCH_ID,),
    description=(
        "One row per object per frame, from the positions XML (DFL_04_03_positions_raw_"
        "observed), which holds one frame set per object per half: every player while on the "
        "pitch, the ball, and in the two Bundesliga matches the referee and both assistants. "
        "A player's frame set starts when they come on and ends when they go off or are sent "
        "off. Rows are ordered by N, then TeamId and PersonId. Coordinates are metres from the "
        "centre spot, fixed to the pitch, so teams switch ends at half-time. Column "
        f"descriptions come from the data descriptor ({DESCRIPTOR}) and the values of the "
        "seven published files."
    ),
    column_descriptions={
        **{name: text for name, _, text in POSITIONS_COLUMNS},
        MATCH_ID.name: MATCH_ID_DESCRIPTION,
    },
)
register(POSITIONS)

MATCH_INFORMATION_SOURCE = (
    "Column descriptions are written from the attribute names and the values in the seven "
    f"published match information files (DFL_02_01_matchinformation), which the data "
    f"descriptor ({DESCRIPTOR}) describes in outline only."
)

MATCHES_COLUMNS = [
    # General
    ("TypeOfSport", LABEL, "Sport, in German: Fußball."),
    ("CompetitionName", STRING, "Name of the competition: Bundesliga or 2. Bundesliga."),
    ("CompetitionId", STRING, "ID of the competition, such as DFL-COM-000001."),
    ("Host", STRING, "Body hosting the competition, in German."),
    ("Type", LABEL, "Kind of competition, in German, such as Ligabetrieb (league play)."),
    ("MatchDay", INT, "Matchday of the season."),
    ("Season", STRING, "Season, such as 2022/2023."),
    ("SeasonId", STRING, "ID of the season."),
    ("PlannedKickoffTime", TIMESTAMP_UTC, "Scheduled kick-off, in UTC."),
    ("KickoffTime", TIMESTAMP_UTC, "Kick-off, in UTC; from 2.24 s after to 1.62 s before the first position frame's T in the published files."),
    ("DlProviderId", STRING, "Another ID of the match, published as digits."),
    ("MatchTitle", STRING, "Home and guest team names joined by a colon."),
    ("HomeTeamName", STRING, "Name of the home team."),
    ("HomeTeamId", STRING, "ID of the home team, as dfl.match_teams.TeamId."),
    ("GuestTeamName", STRING, "Name of the guest (away) team."),
    ("GuestTeamId", STRING, "ID of the guest team, as dfl.match_teams.TeamId."),
    ("Result", STRING, "Final score, home goals first, such as 1:2."),
    # Environment
    ("Country", STRING, "Country of the stadium, in German."),
    ("StadiumId", STRING, "ID of the stadium."),
    ("StadiumName", STRING, "Name of the stadium."),
    ("StadiumAddress", STRING, "Address of the stadium."),
    ("NeutralVenue", BOOL, "Whether the match is played at a neutral venue."),
    ("Roof", LABEL, "State of the stadium roof, such as open."),
    ("Floodlight", LABEL, "Floodlight use: on, off or required."),
    ("Temperature", INT, "Temperature (°C)."),
    ("AirHumidity", INT, "Air humidity (%)."),
    ("AirPressure", INT, "Air pressure (hPa)."),
    ("PitchErosion", LABEL, "Wear of the pitch: none, low or medium in the published files."),
    ("NumberOfSpectators", INT, "Number of spectators."),
    ("StadiumCapacity", INT, "Capacity of the stadium."),
    ("Precipitation", LABEL, "Precipitation, such as none or lightRain."),
    ("SoldOut", BOOL, "Whether the match is sold out."),
    ("PitchX", FLOAT, "Length of the pitch (m)."),
    ("PitchY", FLOAT, "Width of the pitch (m)."),
    # OtherGameInformation
    ("TotalTimeFirstHalf", DURATION, "Gross length of the first half, published in milliseconds: its last position frame's T minus its first."),
    ("TotalTimeSecondHalf", DURATION, "Gross length of the second half, published in milliseconds."),
    ("PlayingTimeFirstHalf", DURATION, "Net playing time of the first half, published in milliseconds: 40 ms per position frame with BallStatus 1, to within 40 ms."),
    ("PlayingTimeSecondHalf", DURATION, "Net playing time of the second half, published in milliseconds."),
]

MATCH_TEAMS_COLUMNS = [
    ("TeamId", STRING, "ID of the team, such as DFL-CLU-00000P."),
    ("TeamName", STRING, "Name of the team."),
    ("Role", LABEL, "home or guest."),
    ("PlayerShirtType", LABEL, "Kit the team wore, in German: Heimtrikot (home), Auswärtstrikot (away) or Ausweichtrikot (alternative)."),
    ("PlayerShirtMainColor", STRING, "Main colour of the shirt, as a hex code."),
    ("PlayerShirtSecondaryColor", STRING, "Secondary colour of the shirt, as a hex code."),
    ("PlayerShirtNumberColor", STRING, "Colour of the shirt number, as a hex code."),
    ("LineUp", LABEL, "Formation, chosen by an operator from the DFL's templates, such as 4-2-3-1."),
]

MATCH_PLAYERS_COLUMNS = [
    ("TeamId", STRING, "ID of the player's team, from the Team element the player is listed in."),
    ("PersonId", STRING, "ID of the player, as dfl.positions.PersonId."),
    ("ShirtNumber", INT, "Shirt number."),
    ("FirstName", STRING, "First name."),
    ("LastName", STRING, "Last name."),
    ("Shortname", STRING, "Name as usually shown, such as F. Klaus."),
    ("Starting", BOOL, "Whether the player started the match."),
    ("PlayingPosition", LABEL, "Position as a German abbreviation, such as TW (Torwart, goalkeeper), LV (Linksverteidiger, left back) or IVL (left centre back); published exactly for the players who played, so null for an unused substitute."),
    ("TeamLeader", BOOL, "Whether the player is the team's captain."),
]

MATCH_REFEREES_COLUMNS = [
    ("PersonId", STRING, "ID of the referee, as dfl.positions.PersonId where they are tracked."),
    ("Role", LABEL, "Role: referee, firstAssistant, secondAssistant, fourthOfficial or videoReferee."),
    ("FirstName", STRING, "First name."),
    ("LastName", STRING, "Last name."),
    ("Shortname", STRING, "Name as usually shown."),
]


def _match_information_schema(
    name: str, description: str, columns: list[tuple[str, pa.DataType, str]]
) -> TableSchema:
    """Build version 1 of a match information table, partitioned by ``match_id``.

    Args:
        name: The schema name.
        description: What one row of the table is and where it comes from.
        columns: One (name, Arrow type, description) row per file column.

    Returns:
        The ``TableSchema``, unregistered.
    """
    descriptions = {column: text for column, _, text in columns}
    descriptions[MATCH_ID.name] = MATCH_ID_DESCRIPTION
    return TableSchema(
        name=name,
        version=1,
        columns=pa.schema([(column, type_) for column, type_, _ in columns]),
        partitions=(MATCH_ID,),
        description=f"{description} {MATCH_INFORMATION_SOURCE}",
        column_descriptions=descriptions,
    )


MATCHES = _match_information_schema(
    "dfl.matches",
    "One row per match: competition, kick-off, teams, result, stadium, weather, pitch size and "
    "each half's gross and net time, from the General, Environment and OtherGameInformation "
    "elements' attributes.",
    MATCHES_COLUMNS,
)
register(MATCHES)

MATCH_TEAMS = _match_information_schema(
    "dfl.match_teams",
    "One row per team in a match, with its kit and formation, from the Team elements.",
    MATCH_TEAMS_COLUMNS,
)
register(MATCH_TEAMS)

MATCH_PLAYERS = _match_information_schema(
    "dfl.match_players",
    "One row per player in a match's squad, unused substitutes included, from the Player "
    "elements. The file publishes no birth dates.",
    MATCH_PLAYERS_COLUMNS,
)
register(MATCH_PLAYERS)

MATCH_REFEREES = _match_information_schema(
    "dfl.match_referees",
    "One row per match official, from the Referee elements.",
    MATCH_REFEREES_COLUMNS,
)
register(MATCH_REFEREES)

"""Converting synthetic DFL position and match information files, and finding source files."""

import datetime

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from goalside.dfl import _source
from goalside.dfl.constants import CREDIT
from goalside.dfl.match_information import (
    convert_match_information,
    scan_match_players,
    scan_match_referees,
    scan_match_teams,
    scan_matches,
)
from goalside.dfl.positions import convert_positions, scan_positions
from goalside.dfl.schemas import MATCH_PLAYERS, MATCHES, POSITIONS
from goalside.io.parquet import row_groups

MATCH_ID = "DFL-MAT-TEST01"
HOME, GUEST = "DFL-CLU-00000H", "DFL-CLU-00000G"
BALL_ID = "DFL-OBJ-0000XT"
KICK_OFF = datetime.datetime(2022, 8, 26, 16, 32, 9, 720000, tzinfo=datetime.UTC)
HALF_START = {"firstHalf": 10000, "secondHalf": 100000}


def frame_attributes(section, frame, ball=False):
    """The attributes of one frame, with the ball's three extra ones when ``ball`` is true."""
    time = KICK_OFF + datetime.timedelta(milliseconds=40 * (frame - HALF_START[section]))
    if section == "secondHalf":
        time += datetime.timedelta(minutes=60)
    attributes = {
        "N": str(frame),
        "T": time.isoformat(timespec="milliseconds"),
        "X": f"{frame % 50 - 25:.2f}",
        "Y": "1.50",
        "D": "12.34",
        "S": "4.50",
        "A": "-0.25",
        "M": "1" if section == "firstHalf" else "46",
    }
    if ball:
        attributes = {**attributes, "Z": "0.11", "BallPossession": "2", "BallStatus": "1"}
    return attributes


def frame_set(section, team, person, frames, match_id=MATCH_ID, frame_extra=None, **extra):
    """A FrameSet element's XML, one Frame per number in ``frames``."""
    ball = team == "BALL"
    lines = []
    for frame in frames:
        attributes = {**frame_attributes(section, frame, ball), **(frame_extra or {})}
        lines.append("<Frame " + " ".join(f'{name}="{value}"' for name, value in attributes.items()) + "/>")
    set_attributes = {
        "GameSection": section, "MatchId": match_id, "TeamId": team, "PersonId": person, **extra
    }
    opening = " ".join(f'{name}="{value}"' for name, value in set_attributes.items())
    return f"<FrameSet {opening}>" + "".join(lines) + "</FrameSet>"


def positions_xml(frame_sets, match_id=MATCH_ID):
    """A whole positions document holding ``frame_sets``."""
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>'
        '<PutDataRequest RequestId="r" MessageTime="2022-08-27T09:25:43.443+00:00" '
        'TransmissionComplete="true" TransmissionSuspended="false">'
        f'<Positions EventTime="2022-08-26T16:32:09.720+00:00">'
        f'<MetaData MatchId="{match_id}" Type="pitch-size"><PitchSize X="105.00" Y="68.00"/></MetaData>'
        + "".join(frame_sets)
        + "</Positions></PutDataRequest>"
    )


def standard_frame_sets():
    """Frame sets of two halves: a substitution, a player all match, a guest, a referee, the ball."""
    first, second = range(10000, 10004), range(100000, 100003)
    return [
        frame_set("firstHalf", HOME, "DFL-OBJ-00000B", range(10000, 10002)),
        frame_set("firstHalf", HOME, "DFL-OBJ-00000C", range(10002, 10004)),
        frame_set("firstHalf", HOME, "DFL-OBJ-00000A", first),
        frame_set("firstHalf", GUEST, "DFL-OBJ-00000D", first),
        frame_set("firstHalf", "referee", "DFL-OBJ-00000R", first),
        frame_set("firstHalf", "BALL", BALL_ID, first),
        frame_set("secondHalf", HOME, "DFL-OBJ-00000A", second),
        frame_set("secondHalf", HOME, "DFL-OBJ-00000C", second),
        frame_set("secondHalf", GUEST, "DFL-OBJ-00000D", second),
        frame_set("secondHalf", "BALL", BALL_ID, second),
    ]


def write_positions(tmp_path, frame_sets, match_id=MATCH_ID):
    """Write a positions document under its figshare name and return its folder."""
    folder = tmp_path / "source"
    folder.mkdir(exist_ok=True)
    name = f"DFL_04_03_positions_raw_observed_DFL-COM-000002_{match_id}.xml"
    (folder / name).write_text(positions_xml(frame_sets, match_id), encoding="utf-8")
    return folder


def test_positions_rows_are_typed_sorted_and_null_off_the_ball(tmp_path):
    folder = write_positions(tmp_path, standard_frame_sets())
    summary = convert_positions(MATCH_ID, tmp_path / "data", source=folder)

    table = pq.read_table(summary.files[0])
    assert table.schema.remove_metadata() == POSITIONS.columns
    rows = scan_positions(tmp_path / "data").collect()
    first_frame = rows.filter(pl.col("N") == 10000)
    assert first_frame["PersonId"].to_list() == [
        BALL_ID, "DFL-OBJ-00000D", "DFL-OBJ-00000A", "DFL-OBJ-00000B", "DFL-OBJ-00000R"
    ]
    assert rows["N"].is_sorted()
    assert rows["match_id"].unique().to_list() == [MATCH_ID]
    ball = rows.filter(pl.col("TeamId") == "BALL")
    others = rows.filter(pl.col("TeamId") != "BALL")
    assert ball["Z"].null_count() == 0 and ball["BallPossession"].to_list()[0] == 2
    assert others["Z"].null_count() == others.height
    assert others["BallStatus"].null_count() == others.height
    assert first_frame["T"][0] == KICK_OFF
    assert rows.filter(pl.col("GameSection") == "secondHalf")["M"].unique().to_list() == [46]
    assert rows["D"][0] == pytest.approx(12.34)


def test_positions_summary_counts_rows_teams_and_ball_frames(tmp_path):
    folder = write_positions(tmp_path, standard_frame_sets())
    summary = convert_positions(MATCH_ID, tmp_path / "data", source=folder)
    assert summary.frame_sets == 10
    assert summary.rows == 2 + 2 + 4 + 4 + 4 + 4 + 3 + 3 + 3 + 3
    assert summary.ball_frames == {"firstHalf": 4, "secondHalf": 3}
    assert summary.rows_by_team == {HOME: 14, GUEST: 7, "referee": 4, "BALL": 7}
    assert summary.frame_sets_with_gaps == 0


def test_positions_footer_names_the_schema_match_and_credit(tmp_path):
    folder = write_positions(tmp_path, standard_frame_sets())
    summary = convert_positions(MATCH_ID, tmp_path / "data", source=folder)
    metadata = pq.read_metadata(summary.files[0]).metadata
    assert metadata[b"goalside.schema"] == b"dfl.positions"
    assert metadata[b"goalside.schema_version"] == b"1"
    assert metadata[b"match_id"] == MATCH_ID.encode()
    assert metadata[b"credit"].decode() == CREDIT
    assert metadata[b"source"].decode().startswith("DFL_04_03_positions_raw_observed_")


def test_positions_row_groups_hold_a_fixed_number_of_frames_per_half(tmp_path):
    folder = write_positions(tmp_path, standard_frame_sets())
    summary = convert_positions(MATCH_ID, tmp_path / "data", source=folder, frames_per_row_group=2)
    ranges = [(group["min"], group["max"]) for group in row_groups(summary.files[0], "N")]
    assert ranges == [(10000, 10001), (10002, 10003), (100000, 100001), (100002, 100002)]


def test_positions_counts_frame_sets_with_gaps(tmp_path):
    frame_sets = [frame_set("firstHalf", HOME, "DFL-OBJ-00000A", [10000, 10001, 10005])]
    folder = write_positions(tmp_path, frame_sets)
    assert convert_positions(MATCH_ID, tmp_path / "data", source=folder).frame_sets_with_gaps == 1


def test_positions_replace_the_match_partition(tmp_path):
    folder = write_positions(tmp_path, standard_frame_sets())
    convert_positions(MATCH_ID, tmp_path / "data", source=folder)
    write_positions(tmp_path, [frame_set("firstHalf", HOME, "DFL-OBJ-00000A", [10000])])
    convert_positions(MATCH_ID, tmp_path / "data", source=folder)
    assert scan_positions(tmp_path / "data").collect().height == 1


@pytest.mark.parametrize(
    ("frame_sets", "message"),
    [
        ([frame_set("firstHalf", HOME, "P", [10000], frame_extra={"Q": "1"})], r"\['Q'\] are not in the schema"),
        ([frame_set("firstHalf", HOME, "P", [10000], Colour="red")], r"\['Colour'\] are not in the schema"),
        ([frame_set("firstHalf", HOME, "P", [10000], match_id="DFL-MAT-OTHER")], "holds match DFL-MAT-OTHER"),
        ([frame_set("firstHalf", HOME, "P", [10000]).replace('"firstHalf"', '"extraTime"')], "is not one of"),
        (["<Substitution/>"], "element Substitution in Positions is not in the schema"),
    ],
    ids=["frame attribute", "frame set attribute", "match", "game section", "element"],
)
def test_positions_raise_outside_the_schema(tmp_path, frame_sets, message):
    folder = write_positions(tmp_path, frame_sets)
    with pytest.raises(ValueError, match=message):
        convert_positions(MATCH_ID, tmp_path / "data", source=folder)


def test_positions_raise_on_a_frame_missing_an_attribute(tmp_path):
    complete = frame_set("firstHalf", HOME, "P", [10000, 10001])
    missing_speed = complete.replace(' S="4.50"', "", 1)
    folder = write_positions(tmp_path, [missing_speed])
    with pytest.raises(ValueError, match="S is on 1 of its 2 frames"):
        convert_positions(MATCH_ID, tmp_path / "data", source=folder)


def test_positions_raise_on_a_value_that_does_not_parse(tmp_path):
    folder = write_positions(tmp_path, [frame_set("firstHalf", HOME, "P", [10000], frame_extra={"X": "left"})])
    with pytest.raises(pa.ArrowInvalid):
        convert_positions(MATCH_ID, tmp_path / "data", source=folder)


MATCH_INFORMATION = """<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>
<PutDataRequest RequestId="r" MessageTime="2024-02-28T08:15:28.955+00:00" TransmissionComplete="true" TransmissionSuspended="false">
<MatchInformation>
<General TypeOfSport="Fußball" CompetitionName="2. Bundesliga" CompetitionId="DFL-COM-000002" Host="Host" Type="Ligabetrieb" MatchDay="6" Season="2022/2023" SeasonId="DFL-SEA-0001K6" PlannedKickoffTime="2022-08-26T16:30:00.000+00:00" KickoffTime="2022-08-26T16:32:08.100+00:00" MatchId="{match_id}" DlProviderId="182321" MatchTitle="Home:Guest" HomeTeamName="Home" HomeTeamId="{home}" GuestTeamName="Guest" GuestTeamId="{guest}" Result="4:0"/>
<Environment Country="Deutschland" StadiumId="DFL-STA-00000P" StadiumName="Arena" StadiumAddress="Street 1" NeutralVenue="false" Roof="open" Floodlight="on" Temperature="23" AirHumidity="56" AirPressure="1015" PitchErosion="low" NumberOfSpectators="20745" StadiumCapacity="54600" Precipitation="none" SoldOut="false" PitchX="105.00" PitchY="68.00"/>
<Teams>
<Team TeamId="{home}" TeamName="Home" Role="home" PlayerShirtType="Heimtrikot" PlayerShirtMainColor="#9F1922" PlayerShirtSecondaryColor="#FFFFFF" PlayerShirtNumberColor="#FFFFFF" LineUp="4-2-3-1">
<Players>
<Player PersonId="DFL-OBJ-00000A" ShirtNumber="1" FirstName="Anna" LastName="Alpha" Shortname="A. Alpha" Starting="true" PlayingPosition="TW" TeamLeader="true"{player_extra}/>
<Player PersonId="DFL-OBJ-00000B" ShirtNumber="22" FirstName="Ben" LastName="Beta" Shortname="B. Beta" Starting="false" TeamLeader="false"/>
</Players>
<TrainerStaff><Trainer PersonId="DFL-OBJ-00000T" Role="headcoach" FirstName="T" LastName="Trainer" Shortname="T. Trainer"/></TrainerStaff>
<OfficialStaff/>{team_extra}
</Team>
<Team TeamId="{guest}" TeamName="Guest" Role="guest" PlayerShirtType="Auswärtstrikot" PlayerShirtMainColor="#000000" PlayerShirtSecondaryColor="#FFFFFF" PlayerShirtNumberColor="#FFFFFF" LineUp="3-3-2-2">
<Players>
<Player PersonId="DFL-OBJ-00000D" ShirtNumber="9" FirstName="Dora" LastName="Delta" Shortname="D. Delta" Starting="true" PlayingPosition="STZ" TeamLeader="false"/>
</Players>
</Team>
</Teams>
<Referees>
<Referee PersonId="DFL-OBJ-00000R" Role="referee" FirstName="Rita" LastName="Ref" Shortname="R. Ref"/>
<Referee PersonId="DFL-OBJ-00000V" Role="videoReferee" FirstName="Vic" LastName="Var" Shortname="V. Var"/>
</Referees>
<OtherGameInformation TotalTimeFirstHalf="2776920" TotalTimeSecondHalf="2711560" PlayingTimeFirstHalf="1513720" PlayingTimeSecondHalf="1364040"/>
</MatchInformation>
</PutDataRequest>
"""


def write_match_information(tmp_path, match_id=MATCH_ID, player_extra="", team_extra=""):
    """Write a match information document under its figshare name and return its path."""
    folder = tmp_path / "source"
    folder.mkdir(exist_ok=True)
    text = MATCH_INFORMATION.format(
        match_id=match_id, home=HOME, guest=GUEST, player_extra=player_extra, team_extra=team_extra
    )
    path = folder / f"DFL_02_01_matchinformation_DFL-COM-000002_{MATCH_ID}.xml"
    path.write_text(text, encoding="utf-8")
    return path


def test_match_information_tables_are_typed(tmp_path):
    path = write_match_information(tmp_path)
    written = convert_match_information(MATCH_ID, tmp_path / "data", source=path)
    assert sorted(written) == ["dfl.match_players", "dfl.match_referees", "dfl.match_teams", "dfl.matches"]

    match = scan_matches(tmp_path / "data").collect()
    assert match.columns == [*MATCHES.columns.names, "match_id"]
    row = match.row(0, named=True)
    assert row["match_id"] == MATCH_ID
    assert row["TypeOfSport"] == "Fußball"
    assert row["MatchDay"] == 6
    assert row["KickoffTime"] == datetime.datetime(2022, 8, 26, 16, 32, 8, 100000, tzinfo=datetime.UTC)
    assert row["SoldOut"] is False
    assert row["PitchX"] == 105.0
    assert row["TotalTimeFirstHalf"] == datetime.timedelta(milliseconds=2776920)


def test_match_players_take_their_team_and_have_no_position_when_unused(tmp_path):
    convert_match_information(MATCH_ID, tmp_path / "data", source=write_match_information(tmp_path))
    players = scan_match_players(tmp_path / "data").collect()
    assert players.columns == [*MATCH_PLAYERS.columns.names, "match_id"]
    assert players["TeamId"].to_list() == [HOME, HOME, GUEST]
    assert players["PlayingPosition"].to_list() == ["TW", None, "STZ"]
    assert players["Starting"].to_list() == [True, False, True]
    assert players["ShirtNumber"].to_list() == [1, 22, 9]
    assert scan_match_teams(tmp_path / "data").collect()["Role"].to_list() == ["home", "guest"]
    assert scan_match_referees(tmp_path / "data").collect()["Role"].to_list() == ["referee", "videoReferee"]


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"match_id": "DFL-MAT-OTHER"}, "holds match DFL-MAT-OTHER"),
        ({"player_extra": ' Birthday="2000-01-01"'}, r"\['Birthday'\] are not in the schema"),
        ({"team_extra": "<Mascot/>"}, "element Mascot is not in the schema"),
    ],
    ids=["match", "attribute", "element"],
)
def test_match_information_raises_outside_the_schema(tmp_path, arguments, message):
    path = write_match_information(tmp_path, **arguments)
    with pytest.raises(ValueError, match=message):
        convert_match_information(MATCH_ID, tmp_path / "data", source=path)


def test_locate_source_finds_the_one_file_of_a_kind(tmp_path):
    path = write_match_information(tmp_path)
    assert _source.locate_source(_source.MATCH_INFORMATION, MATCH_ID, source=path.parent) == path
    assert _source.locate_source(_source.MATCH_INFORMATION, MATCH_ID, source=path) == path
    with pytest.raises(FileNotFoundError, match="downloaded by hand"):
        _source.locate_source(_source.POSITIONS, MATCH_ID, source=path.parent)
    (path.parent / f"DFL_02_01_matchinformation_DFL-COM-000009_{MATCH_ID}.xml").write_text("")
    with pytest.raises(ValueError, match="more than one file"):
        _source.locate_source(_source.MATCH_INFORMATION, MATCH_ID, source=path.parent)


def test_locate_source_defaults_to_the_data_directory(tmp_path):
    data = tmp_path / "data"
    folder = _source.source_dir(data)
    folder.mkdir(parents=True)
    path = folder / f"DFL_02_01_matchinformation_DFL-COM-000002_{MATCH_ID}.xml"
    path.write_text("")
    assert folder == data.resolve() / "dfl" / "source"
    assert _source.locate_source(_source.MATCH_INFORMATION, MATCH_ID, data) == path.resolve()

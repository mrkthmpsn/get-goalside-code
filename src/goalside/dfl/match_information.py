"""Converting and scanning the DFL's match information.

A match's ``DFL_02_01_matchinformation_…`` XML (about 12 KB) is converted into
four tables, each at
``<data_dir>/dfl/tables/<table>/match_id=<id>/part-0.parquet``: ``dfl.matches``
(one row), ``dfl.match_teams`` (one row per team), ``dfl.match_players`` (one
row per squad player) and ``dfl.match_referees`` (one row per official). Each
element's attributes become columns under their published names.

The teams' ``TrainerStaff`` and ``OfficialStaff`` are left out. The converter
raises on any other element or attribute outside the four schemas.
"""

import shutil
import xml.etree.ElementTree as ET
from os import PathLike
from pathlib import Path
from xml.etree.ElementTree import Element

import polars as pl

from goalside.dfl._source import MATCH_INFORMATION, locate_source, tables_dir
from goalside.dfl._xml import check_attributes, typed_table
from goalside.dfl.constants import CREDIT
from goalside.dfl.schemas import MATCH_PLAYERS, MATCH_REFEREES, MATCH_TEAMS, MATCHES
from goalside.io.parquet import partition_path, write_parquet
from goalside.io.scan import scan_table

MATCH_ELEMENTS = ("General", "Environment", "OtherGameInformation")
TEAM_ELEMENTS_LEFT_OUT = {"TrainerStaff", "OfficialStaff"}


def convert_match_information(
    match_id: str,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    compression: str = "zstd",
) -> dict[str, Path]:
    """Convert a match's match information XML into the four match tables.

    Each table's existing partition for the match is replaced.

    Args:
        match_id: The DFL match ID, such as ``"DFL-MAT-J03WOH"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The XML file, or a folder holding it under its figshare
            name; ``None`` searches ``<data_dir>/dfl/source/``.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        Dict of each table's schema name and its written Parquet file.

    Raises:
        ValueError: If ``General/@MatchId`` is another match, or an element or
            attribute outside the schemas appears.
    """
    path = locate_source(MATCH_INFORMATION, match_id, data_dir, source)
    root = ET.parse(path).getroot()
    information = root.find("MatchInformation")
    if information is None:
        raise ValueError(f"{path.name} has no MatchInformation element")
    general = information.find("General")
    published_id = general.get("MatchId") if general is not None else None
    if published_id != match_id:
        raise ValueError(f"{path.name} holds match {published_id}, expected {match_id}")

    match_rows = [_match_row(information, path.name)]
    team_rows = _team_rows(information, path.name)
    player_rows = _player_rows(information, path.name)
    referee_rows = _referee_rows(information, path.name)
    tables = [
        (MATCHES, typed_table(match_rows, MATCHES.columns)),
        (MATCH_TEAMS, typed_table(team_rows, MATCH_TEAMS.columns)),
        (MATCH_PLAYERS, typed_table(player_rows, MATCH_PLAYERS.columns)),
        (MATCH_REFEREES, typed_table(referee_rows, MATCH_REFEREES.columns)),
    ]
    tables_root = tables_dir(data_dir)
    written = {}
    for schema, table in tables:
        file_path = partition_path(tables_root, schema, match_id=match_id)
        shutil.rmtree(file_path.parent, ignore_errors=True)
        written[schema.name] = write_parquet(
            table,
            file_path,
            schema,
            source=path.name,
            match_id=match_id,
            credit=CREDIT,
            compression=compression,
        )
    return written


def scan_matches(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``dfl.matches`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` as ``String``.
    """
    return scan_table(tables_dir(data_dir), MATCHES)


def scan_match_teams(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``dfl.match_teams`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` as ``String``.
    """
    return scan_table(tables_dir(data_dir), MATCH_TEAMS)


def scan_match_players(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``dfl.match_players`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` as ``String``.
    """
    return scan_table(tables_dir(data_dir), MATCH_PLAYERS)


def scan_match_referees(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``dfl.match_referees`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` as ``String``.
    """
    return scan_table(tables_dir(data_dir), MATCH_REFEREES)


def _children(element: Element, allowed: set[str], where: str) -> dict[str, list[Element]]:
    """Group an element's children by tag, raising on a tag outside ``allowed``."""
    grouped: dict[str, list[Element]] = {}
    for child in element:
        if child.tag not in allowed:
            raise ValueError(f"{where}: element {child.tag} is not in the schema")
        grouped.setdefault(child.tag, []).append(child)
    return grouped


def _match_row(information: Element, file_name: str) -> dict[str, str]:
    """The attributes of ``General``, ``Environment`` and ``OtherGameInformation``, as one row."""
    allowed = {*MATCH_ELEMENTS, "Teams", "Referees"}
    children = _children(information, allowed, f"{file_name} MatchInformation")
    columns = set(MATCHES.columns.names)
    row: dict[str, str] = {}
    for tag in MATCH_ELEMENTS:
        for element in children.get(tag, []):
            where = f"{file_name} {tag}"
            check_attributes(element.attrib, columns | {"MatchId"}, where)
            _children(element, set(), where)
            row.update({name: value for name, value in element.attrib.items() if name != "MatchId"})
    return row


def _teams(information: Element, file_name: str) -> list[Element]:
    """The ``Team`` elements, raising on any other element under ``Teams``."""
    teams = []
    for teams_element in information.findall("Teams"):
        teams += _children(teams_element, {"Team"}, f"{file_name} Teams").get("Team", [])
    return teams


def _team_rows(information: Element, file_name: str) -> list[dict[str, str]]:
    """One row of attributes per ``Team``."""
    rows = []
    for team in _teams(information, file_name):
        where = f"{file_name} Team"
        check_attributes(team.attrib, MATCH_TEAMS.columns.names, where)
        _children(team, {"Players", *TEAM_ELEMENTS_LEFT_OUT}, where)
        rows.append(dict(team.attrib))
    return rows


def _player_rows(information: Element, file_name: str) -> list[dict[str, str]]:
    """One row of attributes per ``Player``, with the ``TeamId`` of the team listing them."""
    rows = []
    for team in _teams(information, file_name):
        for players in team.findall("Players"):
            for player in _children(players, {"Player"}, f"{file_name} Players").get("Player", []):
                where = f"{file_name} Player"
                check_attributes(player.attrib, set(MATCH_PLAYERS.columns.names) - {"TeamId"}, where)
                _children(player, set(), where)
                rows.append({"TeamId": team.get("TeamId"), **player.attrib})
    return rows


def _referee_rows(information: Element, file_name: str) -> list[dict[str, str]]:
    """One row of attributes per ``Referee``."""
    rows = []
    for referees in information.findall("Referees"):
        for referee in _children(referees, {"Referee"}, f"{file_name} Referees").get("Referee", []):
            where = f"{file_name} Referee"
            check_attributes(referee.attrib, MATCH_REFEREES.columns.names, where)
            _children(referee, set(), where)
            rows.append(dict(referee.attrib))
    return rows

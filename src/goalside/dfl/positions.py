"""Converting and scanning the DFL's position data.

A match's ``DFL_04_03_positions_raw_observed_…`` XML (349–419 MB) holds one
``FrameSet`` per object per half, each a list of ``Frame`` elements at 25 fps:
every player while on the pitch, the ball, and in some matches the referee and
both assistants. It is converted into ``dfl.positions``, one row per object per
frame, at ``<data_dir>/dfl/tables/positions/match_id=<id>/part-0.parquet``.

The file is read with ``iterparse``, one ``Frame`` at a time, and each frame
set's attribute strings become typed arrays when the frame set ends, so memory
holds the strings of one frame set and the typed arrays of the match. The rows
are then sorted by ``N``, ``TeamId`` and ``PersonId`` and written in row groups
of ``frames_per_row_group`` frames, so that a filter on ``N`` reads only the
row groups it needs.
"""

import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from os import PathLike
from pathlib import Path

import numpy as np
import polars as pl
import pyarrow as pa

from goalside.dfl._source import POSITIONS as POSITIONS_KIND
from goalside.dfl._source import locate_source, tables_dir
from goalside.dfl._xml import check_attributes, typed_array
from goalside.dfl.constants import BALL_TEAM_ID, CREDIT, POSITIONS_FPS
from goalside.dfl.schemas import POSITIONS
from goalside.io.parquet import ParquetTableWriter, partition_path
from goalside.io.scan import scan_table

GAME_SECTIONS = ("firstHalf", "secondHalf")
FRAME_SET_ATTRIBUTES = ("GameSection", "MatchId", "TeamId", "PersonId")
FRAME_ATTRIBUTES = tuple(
    name for name in POSITIONS.columns.names if name not in FRAME_SET_ATTRIBUTES
)
FRAMES_PER_MINUTE = 60 * POSITIONS_FPS

# The elements each element may contain, with None for the document root.
CHILD_ELEMENTS = {
    None: {"PutDataRequest"},
    "PutDataRequest": {"Positions"},
    "Positions": {"MetaData", "FrameSet"},
    "MetaData": {"PitchSize"},
    "PitchSize": set(),
    "FrameSet": {"Frame"},
    "Frame": set(),
}


@dataclass
class PositionsSummary:
    """Counts from converting one match's positions, for checking against an independent count.

    Attributes:
        frame_sets: ``FrameSet`` elements read.
        rows: Rows written, one per ``Frame`` element.
        ball_frames: Frames of the ball's frame set in each ``GameSection``.
        rows_by_team: Rows per ``TeamId``, with ``BALL`` and ``referee`` among them.
        frame_sets_with_gaps: Frame sets whose ``N`` does not rise by one from
            each frame to the next.
        files: Every Parquet file written.
    """

    frame_sets: int = 0
    rows: int = 0
    ball_frames: dict[str, int] = field(default_factory=dict)
    rows_by_team: dict[str, int] = field(default_factory=dict)
    frame_sets_with_gaps: int = 0
    files: list[Path] = field(default_factory=list)


@dataclass
class _FrameSet:
    """One frame set's attributes and typed columns, ``None`` for an attribute its frames lack."""

    game_section: str
    team_id: str
    person_id: str
    length: int
    columns: dict[str, np.ndarray | None]


def convert_positions(
    match_id: str,
    data_dir: str | PathLike[str] | None = None,
    *,
    source: str | PathLike[str] | None = None,
    frames_per_row_group: int = FRAMES_PER_MINUTE,
    compression: str = "zstd",
) -> PositionsSummary:
    """Convert a match's positions XML into ``dfl.positions``.

    The match's existing partition is replaced.

    Args:
        match_id: The DFL match ID, such as ``"DFL-MAT-J03WOH"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        source: The XML file, or a folder holding it under its figshare
            name; ``None`` searches ``<data_dir>/dfl/source/``.
        frames_per_row_group: Frames of a half per row group, counted from the
            half's first frame; 1,500 is one minute.
        compression: Parquet compression codec, such as ``"zstd"``.

    Returns:
        The ``PositionsSummary`` of what was read and written.

    Raises:
        ValueError: If an element or attribute outside the schema appears, a
            ``MatchId`` is another match, a ``GameSection`` is neither
            ``firstHalf`` nor ``secondHalf``, or a frame lacks an attribute
            the other frames of its frame set carry.
        pyarrow.ArrowInvalid: If a value does not parse as its column's type.
    """
    path = locate_source(POSITIONS_KIND, match_id, data_dir, source)
    frame_sets = _read_frame_sets(path, match_id)

    summary = PositionsSummary(frame_sets=len(frame_sets))
    ball_frames: Counter[str] = Counter()
    rows_by_team: Counter[str] = Counter()
    for frame_set in frame_sets:
        summary.rows += frame_set.length
        rows_by_team[frame_set.team_id] += frame_set.length
        if frame_set.team_id == BALL_TEAM_ID:
            ball_frames[frame_set.game_section] += frame_set.length
        if np.any(np.diff(frame_set.columns["N"]) != 1):
            summary.frame_sets_with_gaps += 1
    summary.ball_frames = dict(ball_frames)
    summary.rows_by_team = dict(rows_by_team)

    tables_root = tables_dir(data_dir)
    file_path = partition_path(tables_root, POSITIONS, match_id=match_id)
    shutil.rmtree(file_path.parent, ignore_errors=True)
    if not frame_sets:
        return summary
    with ParquetTableWriter(
        file_path,
        POSITIONS,
        source=path.name,
        match_id=match_id,
        credit=CREDIT,
        compression=compression,
    ) as writer:
        for table in _row_groups(frame_sets, frames_per_row_group):
            writer.write(table)
    summary.files.append(file_path)
    return summary


def scan_positions(data_dir: str | PathLike[str] | None = None) -> pl.LazyFrame:
    """Lazily scan the ``dfl.positions`` table, every match converted.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        A ``LazyFrame`` with the table's columns, and ``match_id`` as ``String``.
    """
    return scan_table(tables_dir(data_dir), POSITIONS)


def _read_frame_sets(path: Path, match_id: str) -> list[_FrameSet]:
    """Stream the XML and return its frame sets with typed columns, in file order."""
    frame_sets: list[_FrameSet] = []
    stack: list = []
    attributes: dict[str, str] = {}
    strings: dict[str, list[str]] = {}
    for event, element in ET.iterparse(path, events=("start", "end")):
        if event == "start":
            parent = stack[-1].tag if stack else None
            if element.tag not in CHILD_ELEMENTS.get(parent, set()):
                message = f"element {element.tag} in {parent} is not in the schema"
                raise ValueError(f"{path.name}: {message}")
            stack.append(element)
            if element.tag == "FrameSet":
                attributes = _frame_set_attributes(element.attrib, path.name, match_id)
                strings = {name: [] for name in FRAME_ATTRIBUTES}
            elif element.tag == "MetaData":
                _check_match_id(element.get("MatchId"), path.name, match_id)
            continue

        stack.pop()
        if element.tag == "Frame":
            try:
                for name, value in element.attrib.items():
                    strings[name].append(value)
            except KeyError:
                where = f"{path.name} Frame N={element.get('N')}"
                check_attributes(element.attrib, FRAME_ATTRIBUTES, where)
                raise
            element.clear()
        elif element.tag == "FrameSet":
            frame_sets.append(_typed_frame_set(attributes, strings, path.name))
            strings = {}
            element.clear()
            stack[-1].remove(element)
    return frame_sets


def _frame_set_attributes(attrib: dict[str, str], file_name: str, match_id: str) -> dict[str, str]:
    """Check a ``FrameSet``'s attributes and return them."""
    where = f"{file_name} FrameSet"
    check_attributes(attrib, FRAME_SET_ATTRIBUTES, where)
    missing = [name for name in FRAME_SET_ATTRIBUTES if name not in attrib]
    if missing:
        raise ValueError(f"{where} {dict(attrib)}: attributes {missing} are missing")
    _check_match_id(attrib["MatchId"], file_name, match_id)
    if attrib["GameSection"] not in GAME_SECTIONS:
        section = attrib["GameSection"]
        raise ValueError(f"{where}: GameSection {section!r} is not one of {GAME_SECTIONS}")
    return dict(attrib)


def _check_match_id(published: str | None, file_name: str, match_id: str) -> None:
    """Raise if a ``MatchId`` attribute names another match."""
    if published != match_id:
        raise ValueError(f"{file_name} holds match {published}, expected {match_id}")


def _typed_frame_set(
    attributes: dict[str, str], strings: dict[str, list[str]], file_name: str
) -> _FrameSet:
    """Parse one frame set's attribute strings into numpy arrays of the columns' types."""
    length = len(strings["N"])
    columns: dict[str, np.ndarray | None] = {}
    for name in FRAME_ATTRIBUTES:
        values = strings[name]
        if not values:
            columns[name] = None
            continue
        if len(values) != length:
            person, section = attributes["PersonId"], attributes["GameSection"]
            where = f"{file_name} FrameSet of {person} in {section}"
            raise ValueError(f"{where}: {name} is on {len(values)} of its {length} frames")
        array = typed_array(values, POSITIONS.columns.field(name).type)
        if pa.types.is_timestamp(array.type):
            array = array.cast(pa.int64())
        columns[name] = array.to_numpy()
    return _FrameSet(
        game_section=attributes["GameSection"],
        team_id=attributes["TeamId"],
        person_id=attributes["PersonId"],
        length=length,
        columns=columns,
    )


def _row_groups(frame_sets: list[_FrameSet], frames_per_row_group: int):
    """Yield the match's rows as tables, sorted by ``N``, ``TeamId`` and ``PersonId``.

    Each table holds the rows of ``frames_per_row_group`` frames of one half,
    counted from the half's first frame. The frame sets' columns are emptied as
    they are gathered.
    """
    keys = [(frame_set.team_id, frame_set.person_id) for frame_set in frame_sets]
    object_rank = {key: rank for rank, key in enumerate(sorted(set(keys)))}
    lengths = np.array([frame_set.length for frame_set in frame_sets])
    set_index = np.repeat(np.arange(len(frame_sets)), lengths)
    set_rank = np.array([object_rank[key] for key in keys])
    sections = [GAME_SECTIONS.index(frame_set.game_section) for frame_set in frame_sets]
    set_section = np.array(sections, np.int32)
    set_team = np.array([team_id for team_id, _ in keys], dtype=object)
    set_person = np.array([person_id for _, person_id in keys], dtype=object)

    frames = np.concatenate([frame_set.columns["N"] for frame_set in frame_sets])
    sort_key = frames.astype(np.int64) * len(object_rank) + set_rank[set_index]
    order = np.argsort(sort_key, kind="stable")
    sorted_sets = set_index[order]
    sorted_frames = frames[order]

    sorted_sections = set_section[sorted_sets]
    half_start = np.zeros(len(GAME_SECTIONS), np.int64)
    for section in np.unique(sorted_sections):
        half_start[section] = sorted_frames[sorted_sections == section].min()
    offsets = sorted_frames - half_start[sorted_sections]
    group = sorted_sections.astype(np.int64) * (1 << 40) + offsets // frames_per_row_group
    bounds = [0, *(np.flatnonzero(np.diff(group)) + 1), len(order)]

    # Each column is gathered into sorted order and its frame sets' arrays released, so
    # memory holds about one copy of the match's values at a time.
    del frames, sort_key, sorted_frames, offsets
    values, missing = {}, {}
    for name in FRAME_ATTRIBUTES:
        type_ = POSITIONS.columns.field(name).type
        dtype = np.int64 if pa.types.is_timestamp(type_) else type_.to_pandas_dtype()
        present = np.array([frame_set.columns[name] is not None for frame_set in frame_sets])
        missing[name] = None if present.all() else ~present[sorted_sets]
        parts = []
        for frame_set in frame_sets:
            column = frame_set.columns[name]
            parts.append(column if column is not None else np.zeros(frame_set.length, dtype))
            frame_set.columns[name] = None
        values[name] = np.concatenate(parts)[order]
        del parts

    section_values = pa.array(GAME_SECTIONS, pa.string())
    for start, end in zip(bounds[:-1], bounds[1:]):
        rows = slice(start, end)
        sets = sorted_sets[rows]
        arrays = {
            "GameSection": pa.DictionaryArray.from_arrays(
                pa.array(set_section[sets], pa.int32()), section_values
            ),
            "TeamId": pa.array(set_team[sets], pa.string()),
            "PersonId": pa.array(set_person[sets], pa.string()),
        }
        for name in FRAME_ATTRIBUTES:
            type_ = POSITIONS.columns.field(name).type
            mask = missing[name][rows] if missing[name] is not None else None
            if pa.types.is_timestamp(type_):
                arrays[name] = pa.array(values[name][rows], pa.int64(), mask=mask).cast(type_)
            else:
                arrays[name] = pa.array(values[name][rows], type_, mask=mask)
        columns = [arrays[name] for name in POSITIONS.columns.names]
        yield pa.Table.from_arrays(columns, schema=POSITIONS.columns)

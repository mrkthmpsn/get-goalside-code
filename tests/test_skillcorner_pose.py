"""Converting synthetic body pose files, and downloading the pose archives."""

import gzip
import hashlib
import json

import polars as pl
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from goalside.io.parquet import partition_path, row_groups, write_parquet
from goalside.skillcorner import pose as pose_module
from goalside.skillcorner._opendata import tables_dir
from goalside.skillcorner.constants import POSE_JOINTS
from goalside.skillcorner.pose import (
    convert_pose,
    download_pose_match,
    pose_source_dir,
    pose_window,
    scan_pose,
    scan_pose_frames,
    scan_pose_players,
)
from goalside.skillcorner.schemas import MATCH_PLAYER_PERIODS, POSE, POSE_FRAMES, POSE_PLAYERS

TAIL_JOINT = {"xyz": [0, 0, 0], "p90_mae_cm": 1}
FLAT_JOINT = {"xyz": [0, 0], "p90_mae_cm": 1}

ON_PLAYER = 7
SUBSTITUTE = 3
BENCHED = 9


def joints(count=len(POSE_JOINTS)):
    """A ``joints`` object with the first ``count`` joints at made-up positions."""
    return {
        name: {"xyz": [float(i), -float(i), 0.1 * i], "p90_mae_cm": 12.0}
        for i, name in enumerate(POSE_JOINTS[:count])
    }


def pose_record(frame, period=1, players=None):
    """A pose record with ``players`` given as (player_id, is_detected, joints) triples."""
    if players is None:
        players = ((ON_PLAYER, True, joints()), (SUBSTITUTE, True, None), (BENCHED, False, None))
    return {
        "frame": frame,
        "timestamp": None if period is None else f"00:00:{frame / 25:05.2f}",
        "period": period,
        "ball_data": {"x": 1.0, "y": 2.0, "z": 0.2, "is_detected": True},
        "possession": {"player_id": None, "group": "home team"},
        "image_corners_projection": {"x_top_left": -5.0},
        "player_data": [
            {
                "player_id": player_id,
                "x": 1.5,
                "y": -1.5,
                "is_detected": detected,
                "joints": player_joints,
            }
            for player_id, detected, player_joints in players
        ],
    }


def write_pose(path, records):
    with gzip.open(path, "wt", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record) + "\n")
    return path


@pytest.fixture
def data_dir(tmp_path):
    """A data directory with match 1's ``match_player_periods``.

    ``ON_PLAYER`` plays tracking frames 0–999 of both periods, ``SUBSTITUTE``
    tracking frames 2–999 of period 1 (pose frames 5 onwards), and ``BENCHED``
    has no rows.
    """
    periods = pa.table(
        {
            "player_id": pa.array([ON_PLAYER, ON_PLAYER, SUBSTITUTE], pa.int32()),
            "period": pa.array([1, 2, 1], pa.int32()),
            "name": pa.array(["period_1", "period_2", "period_1"]).dictionary_encode().cast(
                MATCH_PLAYER_PERIODS.columns.field("name").type
            ),
            "minutes_tip": pa.array([1.0, 1.0, 1.0], pa.float32()),
            "minutes_otip": pa.array([1.0, 1.0, 1.0], pa.float32()),
            "start_frame": pa.array([0, 0, 2], pa.int32()),
            "end_frame": pa.array([999, 999, 999], pa.int32()),
            "minutes_played": pa.array([2.0, 2.0, 2.0], pa.float32()),
        },
        schema=MATCH_PLAYER_PERIODS.columns,
    )
    path = partition_path(tables_dir(tmp_path), MATCH_PLAYER_PERIODS, match_id=1)
    footer = {"source": "1_match.json", "match_id": 1, "credit": "test"}
    write_parquet(periods, path, MATCH_PLAYER_PERIODS, **footer)
    return tmp_path


def convert(data_dir, records, **options):
    source = write_pose(data_dir / "1.jsonl.gz", records)
    return convert_pose(1, data_dir, source=source, **options)


def test_tables_read_back_as_declared(data_dir):
    summary = convert(data_dir, [pose_record(frame) for frame in range(5, 8)])
    for schema in (POSE, POSE_FRAMES, POSE_PLAYERS):
        path = partition_path(tables_dir(data_dir), schema, match_id=1, period=1)
        assert pq.read_schema(path).remove_metadata().equals(schema.columns)
    assert len(summary.files) == 3


def test_off_pitch_players_are_left_out_and_counted(data_dir):
    records = [pose_record(frame) for frame in (3, 4, 5, 6)]
    summary = convert(data_dir, records)
    players = scan_pose_players(data_dir).collect().sort("frame", "player_id")
    assert players.select("frame", "player_id").rows() == [
        (3, ON_PLAYER),
        (4, ON_PLAYER),
        (5, SUBSTITUTE),
        (5, ON_PLAYER),
        (6, SUBSTITUTE),
        (6, ON_PLAYER),
    ]
    assert summary.player_frames == 12
    assert summary.off_pitch_player_frames == 6
    assert summary.player_frames_without_joints == 2


def test_off_pitch_joints_are_left_out_and_counted(data_dir):
    """A benched player with joints, such as a substitute at the touchline, adds no pose rows."""
    players = ((ON_PLAYER, True, joints()), (BENCHED, True, joints()))
    summary = convert(data_dir, [pose_record(5, players=players)])
    pose = scan_pose(data_dir).collect()
    assert set(pose["player_id"].to_list()) == {ON_PLAYER}
    assert summary.pose_rows == len(POSE_JOINTS)
    assert summary.off_pitch_pose_rows == len(POSE_JOINTS)


def test_on_pitch_span_runs_to_the_frame_before_the_next_tracking_frame(data_dir):
    """Tracking frame 999 covers pose frames 2,497.5 up to 2,500, so pose frame 2,499 is in it."""
    without_joints = ((ON_PLAYER, False, None), (SUBSTITUTE, False, None))
    records = [pose_record(2499), pose_record(2500, players=without_joints)]
    convert(data_dir, records)
    players = scan_pose_players(data_dir).collect()
    on_pitch = players.group_by("frame").len().sort("frame").rows()
    assert on_pitch == [(2499, 2)]


def test_joints_become_one_row_each(data_dir):
    summary = convert(data_dir, [pose_record(5)])
    pose = scan_pose(data_dir).collect()
    assert summary.pose_rows == pose.height == len(POSE_JOINTS)
    assert pose["joint"].cast(pl.String).to_list() == list(POSE_JOINTS)
    assert set(pose["player_id"].to_list()) == {ON_PLAYER}
    assert pose.schema["period"] == pl.Int32


def test_frames_table_and_periods(data_dir):
    records = [pose_record(5), pose_record(6), pose_record(7, period=2)]
    convert(data_dir, records)
    frames = scan_pose_frames(data_dir).collect().sort("frame")
    assert frames.select("period", "frame").rows() == [(1, 5), (1, 6), (2, 7)]
    assert frames["ball_data_x"].to_list() == [1.0, 1.0, 1.0]


def test_one_row_group_per_batch_of_frames(data_dir):
    convert(data_dir, [pose_record(frame) for frame in range(5, 12)], frames_per_batch=3)
    path = partition_path(tables_dir(data_dir), POSE, match_id=1, period=1)
    ranges = [(group["min"], group["max"]) for group in row_groups(path)]
    assert ranges == [(5, 7), (8, 10), (11, 11)]


def test_pose_window_reads_one_players_frames(data_dir):
    convert(data_dir, [pose_record(frame) for frame in range(5, 10)])
    window = pose_window(1, ON_PLAYER, 6, 7, data_dir)
    assert sorted(set(window["frame"].to_list())) == [6, 7]
    assert window.height == 2 * len(POSE_JOINTS)


@pytest.mark.parametrize(
    "records, message",
    [
        ([pose_record(0, period=None)], "has players but no period"),
        ([pose_record(6), pose_record(5)], "must increase"),
        (
            [pose_record(5, players=((ON_PLAYER, True, {"tail": TAIL_JOINT}),))],
            "joint 'tail'",
        ),
        (
            [pose_record(5, players=((ON_PLAYER, True, {"nose": FLAT_JOINT}),))],
            "joint 'nose'",
        ),
    ],
)
def test_conversion_errors(data_dir, records, message):
    with pytest.raises(ValueError, match=message):
        convert(data_dir, records)


def test_missing_match_player_periods_raises(tmp_path):
    source = write_pose(tmp_path / "1.jsonl.gz", [pose_record(5)])
    with pytest.raises(FileNotFoundError, match="convert_match"):
        convert_pose(1, tmp_path, source=source)


def write_manifest(data_dir, content):
    folder = pose_source_dir(data_dir)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {
        "base_url": "https://example.test/resolve/main",
        "matches": {"1": {"file": "raw/1.jsonl.zip"}},
        "files": {
            "raw/1.jsonl.zip": {
                "size_bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        },
    }
    (folder / "MANIFEST.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_archive_of_the_manifest_size_is_not_fetched(tmp_path, monkeypatch):
    write_manifest(tmp_path, b"archive")
    existing = pose_source_dir(tmp_path) / "1.jsonl.zip"
    existing.write_bytes(b"archive")
    monkeypatch.setattr(pose_module, "fetch", lambda url, dest: pytest.fail("fetched"))
    assert download_pose_match(1, tmp_path) == existing


def test_archive_is_fetched_and_verified(tmp_path, monkeypatch):
    write_manifest(tmp_path, b"archive")
    fetched = []

    def fake_fetch(url, dest):
        fetched.append(url)
        dest.write_bytes(b"archive")
        return dest

    monkeypatch.setattr(pose_module, "fetch", fake_fetch)
    path = download_pose_match(1, tmp_path)
    assert fetched == ["https://example.test/resolve/main/raw/1.jsonl.zip"]
    assert path.read_bytes() == b"archive"


def test_archive_with_the_wrong_hash_is_removed(tmp_path, monkeypatch):
    write_manifest(tmp_path, b"archive")

    def fake_fetch(url, dest):
        dest.write_bytes(b"corrupt")
        return dest

    monkeypatch.setattr(pose_module, "fetch", fake_fetch)
    with pytest.raises(ValueError, match="SHA256"):
        download_pose_match(1, tmp_path)
    assert not (pose_source_dir(tmp_path) / "1.jsonl.zip").exists()


def test_match_without_pose_raises(tmp_path):
    write_manifest(tmp_path, b"archive")
    with pytest.raises(KeyError, match="no body pose"):
        download_pose_match(2, tmp_path)

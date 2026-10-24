"""Converting synthetic tracking JSONL files into the tracking tables."""

import json

import polars as pl
import pyarrow.parquet as pq
import pytest

from goalside.io.parquet import row_groups
from goalside.skillcorner import _opendata
from goalside.skillcorner.constants import CREDIT, OPENDATA_MEDIA_URL
from goalside.skillcorner.schemas import TRACKING, TRACKING_FRAMES
from goalside.skillcorner.tracking import (
    convert_tracking,
    download_tracking,
    scan_tracking,
    scan_tracking_frames,
)

LFS_POINTER = b"version https://git-lfs.github.com/spec/v1\noid sha256:00\nsize 1\n"


def tracking_record(frame, period=1, players=((7, True), (3, False)), possession=None):
    """A tracking record with players given as (player_id, is_detected) pairs."""
    if players:
        ball = {"x": 1.0, "y": 2.0, "z": 0.2, "is_detected": True}
    else:
        ball = {"x": None, "y": None, "z": None, "is_detected": None}
    return {
        "frame": frame,
        "timestamp": None if period is None else f"00:00:{frame / 10:05.2f}",
        "period": period,
        "ball_data": ball,
        "possession": possession or {"player_id": None, "group": "home team"},
        "image_corners_projection": {"x_top_left": -5.0},
        "player_data": [
            {
                "x": float(player_id),
                "y": -float(player_id),
                "player_id": player_id,
                "is_detected": detected,
            }
            for player_id, detected in players
        ],
    }


def write_jsonl(path, records):
    path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")
    return path


@pytest.fixture
def five_frames(tmp_path):
    """A null-period record, three frames of play, a frame without play, and a period 2 frame."""
    records = [tracking_record(0, period=None, players=())]
    records += [tracking_record(frame) for frame in range(1, 4)]
    records.append(tracking_record(4, players=()))
    possession = {"player_id": 7, "group": "home team"}
    records.append(tracking_record(5, period=2, possession=possession))
    return write_jsonl(tmp_path / "1_tracking_extrapolated.jsonl", records)


def convert(tmp_path, source, **options):
    return convert_tracking(1, tmp_path, source=source, **options)


def test_tables_read_back_as_declared(five_frames, tmp_path):
    summary = convert(tmp_path, five_frames)
    tables_root = tmp_path / "skillcorner" / "tables"
    tracking = pq.read_schema(tables_root / "tracking/match_id=1/period=1/part-0.parquet")
    frames = pq.read_schema(tables_root / "tracking_frames/match_id=1/period=1/part-0.parquet")
    assert tracking.remove_metadata().equals(TRACKING.columns)
    assert frames.remove_metadata().equals(TRACKING_FRAMES.columns)
    assert tracking.metadata[b"credit"] == CREDIT.encode()
    assert tracking.metadata[b"goalside.schema"] == b"skillcorner.tracking"
    assert len(summary.files) == 4


def test_counts_and_sort_order(five_frames, tmp_path):
    summary = convert(tmp_path, five_frames)
    assert summary.frames == 5
    assert summary.frames_without_period == 1
    assert summary.frames_without_players == 1
    assert summary.player_frames == 8
    assert summary.detected_player_frames == 4
    rows = scan_tracking(tmp_path).collect()
    assert rows.height == 8
    keys = list(zip(rows["period"], rows["frame"], rows["player_id"]))
    assert keys == sorted(keys)
    assert rows.filter(pl.col("player_id") == 3)["is_detected"].to_list() == [False] * 4
    assert rows.schema["period"] == pl.Int32


def test_frames_table_keeps_frames_without_players_and_possession(five_frames, tmp_path):
    convert(tmp_path, five_frames)
    frames = scan_tracking_frames(tmp_path).collect().sort("frame")
    assert frames["frame"].to_list() == [1, 2, 3, 4, 5]
    assert frames["ball_data_x"].to_list() == [1.0, 1.0, 1.0, None, 1.0]
    assert frames["possession_player_id"].to_list() == [None, None, None, None, 7]
    assert frames["image_corners_projection_x_top_left"][0] == -5.0
    assert frames["image_corners_projection_y_top_right"][0] is None
    assert frames["timestamp"][0].total_seconds() == pytest.approx(0.1)


def test_one_row_group_per_batch_of_frames(tmp_path):
    records = [tracking_record(frame) for frame in range(1, 8)]
    source = write_jsonl(tmp_path / "1.jsonl", records)
    convert(tmp_path, source, frames_per_batch=3)
    path = tmp_path / "skillcorner/tables/tracking/match_id=1/period=1/part-0.parquet"
    ranges = [(group["min"], group["max"]) for group in row_groups(path)]
    assert ranges == [(1, 3), (4, 6), (7, 7)]


def test_rerun_replaces_the_match_partitions(five_frames, tmp_path):
    convert(tmp_path, five_frames)
    one_frame = write_jsonl(tmp_path / "again.jsonl", [tracking_record(1)])
    convert(tmp_path, one_frame)
    assert scan_tracking_frames(tmp_path).collect()["frame"].to_list() == [1]


def test_null_period_record_with_players_raises(tmp_path):
    source = write_jsonl(tmp_path / "1.jsonl", [tracking_record(0, period=None)])
    with pytest.raises(ValueError, match="no period"):
        convert(tmp_path, source)


def test_frame_going_backwards_raises(tmp_path):
    source = write_jsonl(tmp_path / "1.jsonl", [tracking_record(2), tracking_record(1)])
    with pytest.raises(ValueError, match="must increase"):
        convert(tmp_path, source)


def test_download_uses_the_media_host(tmp_path, monkeypatch):
    fetched = []

    def fake_fetch(url, dest):
        fetched.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b'{"frame": 0}\n')
        return dest

    monkeypatch.setattr(_opendata, "fetch", fake_fetch)
    path = download_tracking(1, tmp_path)
    expected = f"{OPENDATA_MEDIA_URL}/data/matches/1/1_tracking_extrapolated.jsonl"
    assert fetched == [expected]
    assert path.name == "1_tracking_extrapolated.jsonl"


def test_download_of_a_pointer_raises_and_is_removed(tmp_path, monkeypatch):
    def fake_fetch(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(LFS_POINTER)
        return dest

    monkeypatch.setattr(_opendata, "fetch", fake_fetch)
    with pytest.raises(ValueError, match="LFS pointer"):
        download_tracking(1, tmp_path)
    assert not list(tmp_path.rglob("*.jsonl"))

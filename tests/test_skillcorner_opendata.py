"""SkillCorner's folders under the data directory, and match file downloads."""

import pytest

from goalside.skillcorner import _opendata
from goalside.skillcorner._opendata import download_match_file, source_dir, tables_dir
from goalside.skillcorner.constants import OPENDATA_MEDIA_URL, OPENDATA_RAW_URL

LFS_POINTER = (
    b"version https://git-lfs.github.com/spec/v1\n"
    b"oid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393\n"
    b"size 12345\n"
)


def test_folders_under_the_data_directory(tmp_path):
    assert source_dir(tmp_path) == tmp_path.resolve() / "skillcorner" / "source"
    assert tables_dir(tmp_path) == tmp_path.resolve() / "skillcorner" / "tables"


def test_match_file_already_present_is_not_fetched(tmp_path, monkeypatch):
    existing = source_dir(tmp_path) / "matches" / "1" / "1_match.json"
    existing.parent.mkdir(parents=True)
    existing.write_bytes(b"{}")
    monkeypatch.setattr(_opendata, "fetch", lambda url, dest: pytest.fail("fetched"))
    assert download_match_file(1, "match.json", tmp_path) == existing


def test_match_file_is_fetched_from_the_opendata_path(tmp_path, monkeypatch):
    requested = []

    def fake_fetch(url, dest):
        requested.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"event_id\n")
        return dest

    monkeypatch.setattr(_opendata, "fetch", fake_fetch)
    path = download_match_file(1925299, "dynamic_events.csv", tmp_path)
    assert path.read_bytes() == b"event_id\n"
    expected_url = f"{OPENDATA_RAW_URL}/data/matches/1925299/1925299_dynamic_events.csv"
    assert requested == [expected_url]

    download_match_file(
        1925299, "tracking_extrapolated.jsonl", tmp_path, base_url=OPENDATA_MEDIA_URL
    )
    assert requested[1].startswith(OPENDATA_MEDIA_URL)


def test_lfs_pointer_download_raises_and_is_removed(tmp_path, monkeypatch):
    def fake_fetch(url, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(LFS_POINTER)
        return dest

    monkeypatch.setattr(_opendata, "fetch", fake_fetch)
    with pytest.raises(ValueError, match="LFS pointer"):
        download_match_file(1, "tracking_extrapolated.jsonl", tmp_path)
    pointer = source_dir(tmp_path) / "matches" / "1" / "1_tracking_extrapolated.jsonl"
    assert not pointer.exists()

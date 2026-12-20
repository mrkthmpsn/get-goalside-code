"""StatsBomb's folders under the data directory, downloads at a commit, and reading JSON files."""

import gzip

import pytest

from goalside.statsbomb import _open_data
from goalside.statsbomb._open_data import (
    download_source_file,
    locate_source,
    read_records,
    source_dir,
    source_path,
    tables_dir,
)
from goalside.statsbomb.competitions import download_competitions
from goalside.statsbomb.constants import OPEN_DATA_COMMIT
from goalside.statsbomb.events import download_events
from goalside.statsbomb.matches import download_matches

OTHER_COMMIT = "3bfbffe1de5750ebd47d770be0bb924a10cde54f"


@pytest.fixture
def requested(monkeypatch):
    """The URLs requested, with each download replaced by writing an empty gzipped list."""
    urls = []

    def fake_fetch(url, dest, *, compressed):
        assert compressed
        urls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(gzip.compress(b"[]"))
        return dest

    monkeypatch.setattr(_open_data, "fetch", fake_fetch)
    return urls


def test_folders_under_the_data_directory(tmp_path):
    provider = tmp_path.resolve() / "statsbomb"
    assert source_dir(tmp_path) == provider / "source" / OPEN_DATA_COMMIT
    assert source_dir(tmp_path, OTHER_COMMIT) == provider / "source" / OTHER_COMMIT
    assert tables_dir(tmp_path) == provider / "tables"


@pytest.mark.parametrize("commit", ["master", "b0bc9f2", OPEN_DATA_COMMIT.upper(), ""])
def test_a_commit_that_is_not_a_full_sha_raises(tmp_path, requested, commit):
    with pytest.raises(ValueError, match="40-character SHA"):
        download_source_file("competitions.json", tmp_path, commit)
    assert requested == []


def test_each_data_type_downloads_from_the_pinned_commit(tmp_path, requested):
    base = f"https://raw.githubusercontent.com/hudl/open-data/{OPEN_DATA_COMMIT}/data"
    competitions = download_competitions(tmp_path)
    matches = download_matches(43, 106, tmp_path)
    events = download_events(3869685, tmp_path)
    assert requested == [
        f"{base}/competitions.json",
        f"{base}/matches/43/106.json",
        f"{base}/events/3869685.json",
    ]
    root = source_dir(tmp_path)
    assert competitions == root / "competitions.json.gz"
    assert matches == root / "matches" / "43" / "106.json.gz"
    assert events == root / "events" / "3869685.json.gz"


def test_a_present_file_is_kept_and_another_commit_is_downloaded(tmp_path, requested):
    first = download_events(1, tmp_path)
    assert download_events(1, tmp_path) == first
    assert len(requested) == 1
    second = download_events(1, tmp_path, commit=OTHER_COMMIT)
    assert second != first
    assert f"/{OTHER_COMMIT}/" in requested[1]


def test_locate_source_names_the_commit_or_the_file_given(tmp_path):
    path, footer_name = locate_source("events/1.json", tmp_path, OTHER_COMMIT, None)
    assert path == source_path("events/1.json", tmp_path, OTHER_COMMIT)
    assert footer_name == f"hudl/open-data@{OTHER_COMMIT}/data/events/1.json"

    local = tmp_path / "clone" / "1.json"
    assert locate_source("events/1.json", tmp_path, OTHER_COMMIT, local) == (local, "1.json")


def test_read_records_reads_plain_and_gzipped_json(tmp_path):
    plain = tmp_path / "plain.json"
    plain.write_bytes(b'[{"id": 1}]')
    compressed = tmp_path / "compressed.json.gz"
    compressed.write_bytes(gzip.compress(b'[{"id": 1}]'))
    assert read_records(plain) == read_records(compressed) == [{"id": 1}]


def test_read_records_raises_on_an_object(tmp_path):
    path = tmp_path / "object.json"
    path.write_bytes(b'{"id": 1}')
    with pytest.raises(ValueError, match="holds a dict, expected a list"):
        read_records(path)

"""Reading plain, gzipped and zipped JSONL files one record at a time."""

import gzip
import zipfile

from goalside.skillcorner.jsonl import iter_records

RECORDS_TEXT = b'{"frame": 1, "period": 1}\n\n{"frame": 2, "period": null}\n'
EXPECTED = [{"frame": 1, "period": 1}, {"frame": 2, "period": None}]


def test_plain_file_skips_blank_lines(tmp_path):
    path = tmp_path / "1_tracking_extrapolated.jsonl"
    path.write_bytes(RECORDS_TEXT)
    assert list(iter_records(path)) == EXPECTED


def test_gzipped_file(tmp_path):
    path = tmp_path / "sample.jsonl.gz"
    with gzip.open(path, "wb") as file:
        file.write(RECORDS_TEXT)
    assert list(iter_records(path)) == EXPECTED


def test_zipped_file_reads_the_member_named_after_the_archive(tmp_path):
    path = tmp_path / "1925299.jsonl.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("1925299.jsonl", RECORDS_TEXT)
    assert list(iter_records(path)) == EXPECTED

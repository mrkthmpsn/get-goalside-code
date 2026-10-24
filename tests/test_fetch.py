"""Downloads through a .part file, and Git LFS pointer detection."""

from goalside.io.fetch import fetch, is_lfs_pointer

LFS_POINTER = (
    b"version https://git-lfs.github.com/spec/v1\n"
    b"oid sha256:4d7a214614ab2935c943f9e0ff69d22eadbb8f32b1258daaa5e2ca24d17e2393\n"
    b"size 12345\n"
)


def test_lfs_pointer_is_detected(tmp_path):
    pointer = tmp_path / "pointer.jsonl"
    pointer.write_bytes(LFS_POINTER)
    events = tmp_path / "events.csv"
    events.write_bytes(b"event_id,index\n8_0,0\n")
    assert is_lfs_pointer(pointer)
    assert not is_lfs_pointer(events)


def test_fetch_writes_the_file_and_removes_the_part_file(tmp_path):
    source = tmp_path / "source.csv"
    source.write_bytes(b"a,b\n1,2\n")
    dest = tmp_path / "out" / "copy.csv"
    assert fetch(source.as_uri(), dest) == dest
    assert dest.read_bytes() == b"a,b\n1,2\n"
    assert not (tmp_path / "out" / "copy.csv.part").exists()

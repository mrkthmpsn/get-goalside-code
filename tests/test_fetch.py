"""Downloads through a resumable .part file, hashing, and Git LFS pointer detection."""

import gzip
import hashlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from goalside.io.fetch import fetch, is_lfs_pointer, sha256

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


BODY = bytes(range(256)) * 40


class RangeHandler(BaseHTTPRequestHandler):
    """Serves ``BODY`` at any path, honouring ``Range`` when the server allows it."""

    def do_GET(self):
        range_header = self.headers.get("Range")
        self.server.requests.append(range_header)
        if range_header and self.server.honour_range:
            start = int(range_header.removeprefix("bytes=").rstrip("-"))
            body = BODY[start:]
            self.send_response(206)
        else:
            body = BODY
            self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        """Keep the server's request log out of the test output."""


@pytest.fixture(params=[True, False], ids=["range", "no-range"])
def server(request):
    """A local HTTP server serving ``BODY``, with and without ``Range`` support."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), RangeHandler)
    httpd.honour_range = request.param
    httpd.requests = []
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def test_fetch_resumes_a_part_file(tmp_path, server):
    dest = tmp_path / "archive.zip"
    partial = tmp_path / "archive.zip.part"
    partial.write_bytes(BODY[:1000])
    url = f"http://127.0.0.1:{server.server_port}/archive.zip"
    fetch(url, dest)
    assert dest.read_bytes() == BODY
    assert server.requests == ["bytes=1000-"]
    assert not partial.exists()


def test_fetch_without_a_part_file_sends_no_range(tmp_path, server):
    url = f"http://127.0.0.1:{server.server_port}/archive.zip"
    fetch(url, tmp_path / "archive.zip")
    assert server.requests == [None]


class FixedHandler(BaseHTTPRequestHandler):
    """Serves the server's ``body`` with its ``response_headers``, at any path."""

    def do_GET(self):
        encoding, byte_range = self.headers.get("Accept-Encoding"), self.headers.get("Range")
        self.server.requests.append((encoding, byte_range))
        self.send_response(200)
        for name, value in self.server.response_headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(self.server.body)

    def log_message(self, *args):
        """Keep the server's request log out of the test output."""


@pytest.fixture
def fixed_server():
    """A local HTTP server whose ``body`` and ``response_headers`` the test sets."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), FixedHandler)
    httpd.requests = []
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("server_compresses", [True, False])
def test_compressed_fetch_writes_a_gzip_file(tmp_path, fixed_server, server_compresses):
    if server_compresses:
        fixed_server.body = gzip.compress(BODY)
        fixed_server.response_headers = {"Content-Encoding": "gzip"}
    else:
        fixed_server.body = BODY
        fixed_server.response_headers = {}
    fixed_server.response_headers["Content-Length"] = str(len(fixed_server.body))
    dest = tmp_path / "events.json.gz"
    (tmp_path / "events.json.gz.part").write_bytes(b"left from a failed download")
    fetch(f"http://127.0.0.1:{fixed_server.server_port}/events.json", dest, compressed=True)
    assert gzip.decompress(dest.read_bytes()) == BODY
    assert fixed_server.requests == [("gzip", None)]


@pytest.mark.parametrize("compressed", [True, False])
def test_a_download_cut_short_raises_and_leaves_only_the_part_file(
    tmp_path, fixed_server, compressed
):
    fixed_server.body = BODY[:1000]
    fixed_server.response_headers = {"Content-Length": str(len(BODY))}
    dest = tmp_path / "events.json"
    url = f"http://127.0.0.1:{fixed_server.server_port}/events.json"
    with pytest.raises(ConnectionError, match=f"1000 of {len(BODY)} bytes"):
        fetch(url, dest, compressed=compressed)
    assert not dest.exists()
    assert (tmp_path / "events.json.part").exists()


def test_sha256_of_a_file(tmp_path):
    path = tmp_path / "body.bin"
    path.write_bytes(BODY)
    assert sha256(path) == hashlib.sha256(BODY).hexdigest()

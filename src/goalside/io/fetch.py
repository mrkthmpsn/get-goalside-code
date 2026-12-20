"""Downloading files over HTTP, hashing them, and recognising Git LFS pointer files."""

import gzip
import hashlib
import urllib.request
from os import PathLike
from pathlib import Path

LFS_POINTER_PREFIX = b"version https://git-lfs.github.com/spec/v1"

CHUNK_BYTES = 1 << 20
PARTIAL_CONTENT = 206


def fetch(url: str, dest: str | PathLike[str], *, compressed: bool = False) -> Path:
    """Download a URL to a file, through a ``.part`` file renamed once complete.

    A download that fails part-way leaves only the ``.part`` file, so a file at
    ``dest`` is always complete. When a ``.part`` file is already there, the
    rest of the file is requested with an HTTP ``Range`` header and appended;
    a server that answers with the whole file has it written from the start.
    Parent directories are created, and an existing file at ``dest`` is
    replaced.

    Args:
        url: The URL to download.
        dest: The file to write.
        compressed: Ask the server for a gzip-compressed response and write
            ``dest`` as a gzip file. A response that arrives uncompressed is
            compressed as it is written. The download starts from the
            beginning each time.

    Returns:
        ``dest`` as a ``Path``.

    Raises:
        ConnectionError: If the connection closes before the number of bytes
            the server stated has arrived. The ``.part`` file is kept.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".part")
    resume_from = partial.stat().st_size if partial.exists() and not compressed else 0
    request = urllib.request.Request(url)
    if compressed:
        request.add_header("Accept-Encoding", "gzip")
    if resume_from:
        request.add_header("Range", f"bytes={resume_from}-")
    with urllib.request.urlopen(request) as response:
        resumed = resume_from > 0 and response.getcode() == PARTIAL_CONTENT
        arrives_compressed = response.headers.get("Content-Encoding") == "gzip"
        opener = gzip.open if compressed and not arrives_compressed else open
        received = 0
        with opener(partial, "ab" if resumed else "wb") as out:
            while chunk := response.read(CHUNK_BYTES):
                out.write(chunk)
                received += len(chunk)
        stated = response.headers.get("Content-Length")
    if stated is not None and received != int(stated):
        raise ConnectionError(f"{url}: {received} of {stated} bytes arrived")
    partial.replace(dest)
    return dest


def sha256(path: str | PathLike[str]) -> str:
    """Get the SHA256 digest of a file, read a megabyte at a time.

    Args:
        path: The file to hash.

    Returns:
        The digest as 64 lower-case hex characters.
    """
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        while chunk := file.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def is_lfs_pointer(path: str | PathLike[str]) -> bool:
    """Check whether a file is a Git LFS pointer file.

    GitHub's raw URLs serve a pointer for files stored in Git LFS: a few lines
    of text naming the real file's hash and size.

    Args:
        path: The file to check.

    Returns:
        True when the file starts with the Git LFS pointer header.
    """
    with Path(path).open("rb") as file:
        start = file.read(len(LFS_POINTER_PREFIX))
    return start == LFS_POINTER_PREFIX

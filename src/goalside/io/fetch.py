"""Downloading files over HTTP, and recognising Git LFS pointer files."""

import urllib.request
from os import PathLike
from pathlib import Path

LFS_POINTER_PREFIX = b"version https://git-lfs.github.com/spec/v1"

CHUNK_BYTES = 1 << 20


def fetch(url: str, dest: str | PathLike[str]) -> Path:
    """Download a URL to a file, through a ``.part`` file renamed once complete.

    A download that fails part-way leaves only the ``.part`` file, so a file at
    ``dest`` is always complete. Parent directories are created, and an
    existing file at ``dest`` is replaced.

    Args:
        url: The URL to download.
        dest: The file to write.

    Returns:
        ``dest`` as a ``Path``.
    """
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(url) as response, partial.open("wb") as out:
        while chunk := response.read(CHUNK_BYTES):
            out.write(chunk)
    partial.replace(dest)
    return dest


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

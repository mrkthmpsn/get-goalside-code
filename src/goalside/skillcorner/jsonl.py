"""Streaming records out of SkillCorner's JSONL files, one line at a time.

Adapted from ``iter_sample`` and ``iter_match`` in SkillCorner's
``src/data/pose_loading.py`` (https://github.com/SkillCorner/opendata), MIT
licence, Copyright (c) 2020 SkillCorner, and extended to read gzipped, zipped
and plain files through one function, parsing each line with ``orjson``.
``NOTICE`` carries SkillCorner's licence notice.
"""

import gzip
import zipfile
from collections.abc import Iterator
from os import PathLike
from pathlib import Path
from typing import IO, Any

import orjson


def iter_records(path: str | PathLike[str]) -> Iterator[dict[str, Any]]:
    """Read a JSONL file one record at a time.

    The file may be gzipped (``.jsonl.gz``), inside a zip (``.jsonl.zip``,
    holding a member named after the archive without ``.zip``, as SkillCorner's
    body pose archives do), or plain. Memory use stays at one line whatever the
    file's size. Blank lines are skipped.

    Args:
        path: The JSONL file.

    Yields:
        One parsed record per non-blank line.
    """
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as file:
            yield from _parse_lines(file)
    elif path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive, archive.open(path.stem) as file:
            yield from _parse_lines(file)
    else:
        with path.open("rb") as file:
            yield from _parse_lines(file)


def _parse_lines(file: IO[bytes]) -> Iterator[dict[str, Any]]:
    """Parse each non-blank line of an open binary file as one JSON record."""
    for line in file:
        if line.strip():
            yield orjson.loads(line)

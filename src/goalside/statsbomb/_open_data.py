"""StatsBomb's folders under the data directory, and downloads from its ``open-data`` repository.

Source files are kept in one folder per commit of the repository, so files from
two commits sit side by side, and are stored gzip-compressed. An events file of
3 MB takes about 0.3 MB.
"""

import gzip
import re
from os import PathLike
from pathlib import Path
from typing import Any

import orjson

from goalside.io.fetch import fetch
from goalside.paths import data_dir as resolve_data_dir
from goalside.statsbomb.constants import OPEN_DATA_COMMIT, OPEN_DATA_REPOSITORY

PROVIDER_DIR = "statsbomb"
COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
GZIP_MAGIC = b"\x1f\x8b"


def source_dir(
    data_dir: str | PathLike[str] | None = None, commit: str = OPEN_DATA_COMMIT
) -> Path:
    """Get the folder one commit's files download into.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full 40-character SHA of a commit of ``open-data``.

    Returns:
        ``<data_dir>/statsbomb/source/<commit>``, which mirrors the ``data/``
        folder of the repository.

    Raises:
        ValueError: If ``commit`` is a branch, a tag or a shortened SHA.
    """
    if not COMMIT_PATTERN.fullmatch(commit):
        raise ValueError(f"commit must be a full 40-character SHA, got {commit!r}")
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "source" / commit


def tables_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder StatsBomb's converted tables are written to.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/statsbomb/tables``, holding one folder per table.
    """
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "tables"


def source_path(
    name: str, data_dir: str | PathLike[str] | None = None, commit: str = OPEN_DATA_COMMIT
) -> Path:
    """Get where a file of the repository's ``data/`` folder is stored.

    Args:
        name: The file's path in ``data/``, such as ``"events/3749079.json"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full 40-character SHA of a commit of ``open-data``.

    Returns:
        ``<data_dir>/statsbomb/source/<commit>/<name>.gz``.
    """
    folder = source_dir(data_dir, commit)
    return folder / f"{name}.gz"


def download_source_file(
    name: str, data_dir: str | PathLike[str] | None = None, commit: str = OPEN_DATA_COMMIT
) -> Path:
    """Download a file of the repository's ``data/`` folder, unless it is already there.

    Args:
        name: The file's path in ``data/``, such as ``"events/3749079.json"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The full 40-character SHA of a commit of ``open-data``.

    Returns:
        The path from ``source_path``.
    """
    path = source_path(name, data_dir, commit)
    if not path.exists():
        url = f"https://raw.githubusercontent.com/{OPEN_DATA_REPOSITORY}/{commit}/data/{name}"
        fetch(url, path, compressed=True)
    return path


def locate_source(
    name: str,
    data_dir: str | PathLike[str] | None,
    commit: str,
    source: str | PathLike[str] | None,
) -> tuple[Path, str]:
    """Get the file a converter reads, and how the Parquet footer names it.

    Args:
        name: The file's path in ``data/``, such as ``"events/3749079.json"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        commit: The commit whose downloaded file is read when ``source`` is ``None``.
        source: A file to read in its place, or ``None``.

    Returns:
        The file, and its footer name: ``hudl/open-data@<commit>/data/<name>``
        for a downloaded file, or the file name of ``source``.
    """
    if source is not None:
        return Path(source), Path(source).name
    path = source_path(name, data_dir, commit)
    footer_name = f"{OPEN_DATA_REPOSITORY}@{commit}/data/{name}"
    return path, footer_name


def read_records(path: Path) -> list[dict[str, Any]]:
    """Read a JSON file holding a list of objects, gzip-compressed or plain.

    Args:
        path: The file to read.

    Returns:
        List of the objects, in file order.

    Raises:
        ValueError: If the file holds something other than a list.
    """
    content = path.read_bytes()
    if content.startswith(GZIP_MAGIC):
        content = gzip.decompress(content)
    records = orjson.loads(content)
    if not isinstance(records, list):
        raise ValueError(f"{path.name} holds a {type(records).__name__}, expected a list")
    return records

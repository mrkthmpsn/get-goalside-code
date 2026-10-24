"""SkillCorner's folders under the data directory, and downloads of match files
from the ``opendata`` repository."""

from os import PathLike
from pathlib import Path

from goalside.io.fetch import fetch, is_lfs_pointer
from goalside.paths import data_dir as resolve_data_dir
from goalside.skillcorner.constants import OPENDATA_RAW_URL

PROVIDER_DIR = "skillcorner"


def source_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder SkillCorner's files download into.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source``, which mirrors the ``data/`` folder of
        SkillCorner's ``opendata`` repository.
    """
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "source"


def tables_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder SkillCorner's converted tables are written to.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/tables``, holding one folder per table.
    """
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "tables"


def match_file_path(
    match_id: int, name: str, data_dir: str | PathLike[str] | None = None
) -> Path:
    """Get where a match file from ``data/matches/`` is stored under the data directory.

    Args:
        match_id: SkillCorner match ID.
        name: The file name after the match ID, such as ``"dynamic_events.csv"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/skillcorner/source/matches/<match_id>/<match_id>_<name>``.
    """
    match_folder = source_dir(data_dir) / "matches" / str(match_id)
    return match_folder / f"{match_id}_{name}"


def download_match_file(
    match_id: int,
    name: str,
    data_dir: str | PathLike[str] | None = None,
    *,
    base_url: str = OPENDATA_RAW_URL,
) -> Path:
    """Download a match file from ``data/matches/`` of SkillCorner's ``opendata`` repository.

    The download is skipped when the file is already there. GitHub publishes no
    size or hash for these files, so presence is the only check, and ``fetch``
    writes through a ``.part`` file so that a present file is complete.

    Args:
        match_id: SkillCorner match ID.
        name: The file name after the match ID, such as ``"dynamic_events.csv"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``.
        base_url: The host and repository path to download from:
            ``OPENDATA_RAW_URL`` for files in the repository, and
            ``OPENDATA_MEDIA_URL`` for files stored in Git LFS, such as tracking.

    Returns:
        The path from ``match_file_path``.

    Raises:
        ValueError: If a Git LFS pointer arrives, which happens when a file
            stored in Git LFS is requested from ``OPENDATA_RAW_URL``. The
            pointer file is removed.
    """
    path = match_file_path(match_id, name, data_dir)
    if not path.exists():
        url = f"{base_url}/data/matches/{match_id}/{path.name}"
        fetch(url, path)
    if is_lfs_pointer(path):
        path.unlink()
        raise ValueError(f"{path.name} is a Git LFS pointer, not the data")
    return path

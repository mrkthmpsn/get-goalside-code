"""The DFL's folders under the data directory, and finding a match's XML file among them.

The figshare dataset is a flat list of 21 files, three per match, named
``DFL_<kind>_<competition ID>_<match ID>.xml``, such as
``DFL_04_03_positions_raw_observed_DFL-COM-000002_DFL-MAT-J03WOH.xml``. They
are downloaded by hand into ``<data_dir>/dfl/source/``, or left where they are
and passed to a converter as ``source``.
"""

from os import PathLike
from pathlib import Path

from goalside.paths import data_dir as resolve_data_dir

PROVIDER_DIR = "dfl"

MATCH_INFORMATION = "02_01_matchinformation"
POSITIONS = "04_03_positions_raw_observed"


def source_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder the DFL's files are expected in.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/dfl/source``, holding the figshare files as they are named there.
    """
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "source"


def tables_dir(data_dir: str | PathLike[str] | None = None) -> Path:
    """Get the folder the DFL's converted tables are written to.

    Args:
        data_dir: The data directory, resolved by ``goalside.data_dir``.

    Returns:
        ``<data_dir>/dfl/tables``, holding one folder per table.
    """
    return resolve_data_dir(data_dir) / PROVIDER_DIR / "tables"


def locate_source(
    kind: str,
    match_id: str,
    data_dir: str | PathLike[str] | None = None,
    source: str | PathLike[str] | None = None,
) -> Path:
    """Find the file of one kind for one match.

    Args:
        kind: The part of the file name after ``DFL_``: ``MATCH_INFORMATION``
            or ``POSITIONS``.
        match_id: The DFL match ID, such as ``"DFL-MAT-J03WOH"``.
        data_dir: The data directory, resolved by ``goalside.data_dir``, whose
            ``source_dir`` is searched when ``source`` is ``None``.
        source: A file, returned as it is, or a folder to search.

    Returns:
        The file's path.

    Raises:
        FileNotFoundError: If ``source`` does not exist, or the folder holds no
            file named ``DFL_<kind>_*_<match_id>.xml``.
        ValueError: If the folder holds more than one.
    """
    folder = Path(source) if source is not None else source_dir(data_dir)
    if folder.is_file():
        return folder
    if not folder.is_dir():
        raise FileNotFoundError(f"{folder} does not exist")
    matches = sorted(folder.glob(f"DFL_{kind}_*_{match_id}.xml"))
    if not matches:
        raise FileNotFoundError(
            f"{folder} holds no DFL_{kind}_*_{match_id}.xml; the files are downloaded by "
            "hand from the dataset's figshare page"
        )
    if len(matches) > 1:
        names = [path.name for path in matches]
        raise ValueError(f"{folder} holds more than one file for {match_id}: {names}")
    return matches[0]

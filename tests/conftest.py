"""The ``--run-large`` option, the directory test downloads are cached in, the
folder of the DFL's files, and a synthetic table schema with a table in its
columns.

Tests marked ``large`` need a large download, such as a match's tracking
(about 100 MB) or a full body pose archive (about 600 MB), and are skipped
unless pytest runs with ``--run-large``. Tests of the DFL's published files
need them downloaded by hand, since figshare's download host refuses scripts,
and are skipped unless ``GOALSIDE_DFL_SOURCE_DIR`` names their folder.
"""

import os
from pathlib import Path

import pyarrow as pa
import pytest

from goalside.schemas import TableSchema

pytest_plugins = ["pytester"]

TEST_DATA_DIR_ENV = "GOALSIDE_TEST_DATA_DIR"
DFL_SOURCE_DIR_ENV = "GOALSIDE_DFL_SOURCE_DIR"

# Plots are drawn without a display, so a test never opens a window.
os.environ.setdefault("MPLBACKEND", "Agg")

JOINT_TYPE = pa.dictionary(pa.int32(), pa.string())


def pytest_addoption(parser):
    parser.addoption(
        "--run-large",
        action="store_true",
        default=False,
        help="run tests marked large, which download large files",
    )


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-large"):
        return
    skip_large = pytest.mark.skip(reason="needs --run-large")
    for item in items:
        if "large" in item.keywords:
            item.add_marker(skip_large)


@pytest.fixture(scope="session")
def test_data_dir(pytestconfig) -> Path:
    """The data directory for tests' downloads, kept between runs.

    ``GOALSIDE_TEST_DATA_DIR`` if set and not empty, otherwise
    ``goalside-data`` in pytest's cache directory
    (``.pytest_cache/d/goalside-data/``), which ``pytest --cache-clear``
    empties.
    """
    override = os.environ.get(TEST_DATA_DIR_ENV)
    if override:
        path = Path(override).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path
    return pytestconfig.cache.mkdir("goalside-data")


@pytest.fixture(scope="session")
def dfl_source_dir() -> Path:
    """The folder holding the DFL's 21 figshare files, from ``GOALSIDE_DFL_SOURCE_DIR``.

    The test is skipped when the variable is unset or empty, or names a folder
    holding no DFL match information file.
    """
    folder = os.environ.get(DFL_SOURCE_DIR_ENV)
    if not folder:
        pytest.skip(f"needs {DFL_SOURCE_DIR_ENV}, a folder of the DFL's figshare files")
    path = Path(folder).resolve()
    if not any(path.glob("DFL_02_01_matchinformation_*.xml")):
        pytest.skip(f"{DFL_SOURCE_DIR_ENV} names {path}, which holds no DFL files")
    return path


@pytest.fixture
def make_schema():
    """A factory for ``test.joints`` v1, partitioned by ``match_id`` and ``period``.

    Keyword arguments replace the ``TableSchema`` fields.
    """

    def make(**overrides) -> TableSchema:
        fields = {
            "name": "test.joints",
            "version": 1,
            "columns": pa.schema(
                [("frame", pa.int32()), ("joint", JOINT_TYPE), ("x", pa.float32())]
            ),
            "partitions": (pa.field("match_id", pa.int32()), pa.field("period", pa.int32())),
            "description": "One row per joint per frame.",
            "column_descriptions": {
                "frame": "Frame number.",
                "joint": "Joint name.",
                "x": "Position along the long side of the pitch, in metres.",
                "match_id": "Match ID.",
                "period": "Period of play.",
            },
        }
        fields.update(overrides)
        return TableSchema(**fields)

    return make


@pytest.fixture
def joints_table() -> pa.Table:
    """Three rows in ``test.joints`` v1's columns, over frames 1 to 3."""
    frames = pa.array([1, 2, 3], pa.int32())
    joint_names = pa.array(["neck", "neck", "nose"])
    joints = joint_names.dictionary_encode().cast(JOINT_TYPE)
    x = pa.array([0.5, 1.0, 1.5], pa.float32())
    return pa.table({"frame": frames, "joint": joints, "x": x})

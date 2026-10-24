"""The ``--run-large`` option and the directory test downloads are cached in.

Tests marked ``large`` need a large download, such as a match's tracking
(about 100 MB) or a full body pose archive (about 600 MB), and are skipped
unless pytest runs with ``--run-large``.
"""

import os
from pathlib import Path

import pytest

pytest_plugins = ["pytester"]

TEST_DATA_DIR_ENV = "GOALSIDE_TEST_DATA_DIR"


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

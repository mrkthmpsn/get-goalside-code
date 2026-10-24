"""The package's version and licence metadata."""

import importlib.metadata
import tomllib
from pathlib import Path

import goalside

PYPROJECT = Path(__file__).parents[1] / "pyproject.toml"


def test_version_matches_pyproject():
    with PYPROJECT.open("rb") as f:
        version = tomllib.load(f)["project"]["version"]
    assert goalside.__version__ == version


def test_metadata_reports_mit_licence():
    metadata = importlib.metadata.metadata("goalside")
    assert metadata["License-Expression"] == "MIT"

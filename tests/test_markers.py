"""The large marker, run in a separate pytest session through pytester."""

from pathlib import Path

import pytest

CONFTEST = Path(__file__).with_name("conftest.py")

TESTS = """
import pytest

@pytest.mark.large
def test_large():
    pass

def test_plain():
    pass
"""


@pytest.fixture
def marker_session(pytester):
    pytester.makeconftest(CONFTEST.read_text())
    pytester.makeini(
        """
        [pytest]
        addopts = --strict-markers
        markers = large: needs a large download; runs with --run-large
        """
    )
    pytester.makepyfile(TESTS)
    return pytester


def test_large_skipped_without_flag(marker_session):
    result = marker_session.runpytest("-rs")
    result.assert_outcomes(passed=1, skipped=1)
    result.stdout.fnmatch_lines(["*needs --run-large*"])


def test_large_runs_with_flag(marker_session):
    result = marker_session.runpytest("--run-large")
    result.assert_outcomes(passed=2)

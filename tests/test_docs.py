"""The code in the README and in every recipe, run as a reader would run it.

Each Markdown file's ``python`` blocks run in order as one script, in a
temporary working directory, with ``GOALSIDE_DATA_DIR`` pointing at the test
data cache. A file's first line says which data it needs:

- ``<!-- needs: small -->``: the small files, every run;
- ``<!-- needs: pose-sample -->``: the small files and the 309-frame pose
  sample, which the document's code downloads and converts in a data directory
  of its own, every run;
- ``<!-- needs: tracking -->``: match 1925299's tracking, with ``--run-large``;
- ``<!-- needs: pose -->``: match 1925299's full body pose, with ``--run-large``.

Blocks fenced as ``py`` rather than ``python`` are shown but not run, for code
whose data the tests cannot fetch: the DFL's files are downloaded by hand.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from goalside.skillcorner._opendata import tables_dir
from goalside.skillcorner.dynamic_events import convert_dynamic_events, download_dynamic_events
from goalside.skillcorner.match import convert_match, download_match
from goalside.skillcorner.phases_of_play import convert_phases_of_play, download_phases_of_play
from goalside.skillcorner.pose import convert_pose, download_pose_match
from goalside.skillcorner.tracking import convert_tracking, download_tracking

ROOT = Path(__file__).parents[1]
DOCUMENTS = [ROOT / "README.md", *sorted((ROOT / "docs" / "recipes").glob("*.md"))]
NEEDS = re.compile(r"<!-- needs: ([a-z-]+) -->")
PYTHON_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)
LARGE_NEEDS = {"tracking", "pose"}
MATCH_ID = 1925299


def needs(document):
    """The data a document's code needs, from its first line; the default is the small files."""
    first_line = document.read_text(encoding="utf-8").splitlines()[0]
    found = NEEDS.search(first_line)
    return found.group(1) if found else "small"


def code_of(document):
    """The document's python blocks, joined in order."""
    blocks = PYTHON_BLOCK.findall(document.read_text(encoding="utf-8"))
    return "\n\n".join(blocks)


def document_params():
    """One test parameter per document with code, marked large when it needs a large download."""
    params = []
    for document in DOCUMENTS:
        if not code_of(document):
            continue
        marks = (pytest.mark.large,) if needs(document) in LARGE_NEEDS else ()
        name = document.relative_to(ROOT).as_posix()
        params.append(pytest.param(document, id=name, marks=marks))
    return params


def ensure_converted(data_dir, need):
    """Convert match 1925299's tables a document needs, downloading only what isn't cached."""
    download_match(MATCH_ID, data_dir)
    convert_match(MATCH_ID, data_dir)
    download_dynamic_events(MATCH_ID, data_dir)
    convert_dynamic_events(MATCH_ID, data_dir)
    download_phases_of_play(MATCH_ID, data_dir)
    convert_phases_of_play(MATCH_ID, data_dir)
    tables = tables_dir(data_dir)
    if need in LARGE_NEEDS and not (tables / "tracking" / f"match_id={MATCH_ID}").exists():
        download_tracking(MATCH_ID, data_dir)
        convert_tracking(MATCH_ID, data_dir)
    if need == "pose" and not (tables / "pose" / f"match_id={MATCH_ID}").exists():
        archive = download_pose_match(MATCH_ID, data_dir)
        convert_pose(MATCH_ID, data_dir, source=archive)


@pytest.mark.parametrize("document", document_params())
def test_document_code_runs(document, test_data_dir, tmp_path):
    need = needs(document)
    data_dir = test_data_dir / "pose-sample" if need == "pose-sample" else test_data_dir
    if need != "pose-sample":
        ensure_converted(data_dir, need)
    script = tmp_path / "document.py"
    code = code_of(document)
    script.write_text(code, encoding="utf-8")
    # UTF-8 output, because Polars draws its printed tables with box-drawing characters.
    environment = {
        **os.environ, "GOALSIDE_DATA_DIR": str(data_dir), "MPLBACKEND": "Agg", "PYTHONIOENCODING": "utf-8",
    }
    result = subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, env=environment,
        capture_output=True, encoding="utf-8", errors="replace", timeout=1800,
    )
    assert result.returncode == 0, f"{document.name} failed:\n{result.stderr[-3000:]}"

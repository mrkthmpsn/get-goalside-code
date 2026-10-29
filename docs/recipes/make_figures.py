"""Redraw the figures shown in the recipes, by running the recipes' own code.

Run from the repository's root once the recipes' data is converted:

    uv run python docs/recipes/make_figures.py <data_dir> <pose_sample_data_dir>

``<data_dir>`` holds match 1925299's converted tables, tracking included, and
``<pose_sample_data_dir>`` the same match's tables with the 309-frame pose
sample converted, as the body pose recipes set up. Each recipe file's code runs
in ``docs/recipes/images/``, and only the figures named in ``FIGURES`` are kept.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

RECIPES = Path(__file__).parent
IMAGES = RECIPES / "images"
PYTHON_BLOCK = re.compile(r"```python\n(.*?)```", re.DOTALL)
FIGURES = {
    "5-body-pose.md": ["shot-snapshot.png", "shot-sequence.png"],
    "2-on-the-pitch.md": ["positions-at-a-pass.png", "shot.gif"],
}


def run_recipe(recipe: str, data_dir: Path) -> None:
    """Run one recipe file's code in the images folder, keeping only its listed figures."""
    text = (RECIPES / recipe).read_text(encoding="utf-8")
    blocks = PYTHON_BLOCK.findall(text)
    code = "\n\n".join(blocks)
    # UTF-8 output, so the tables the recipes print can be redirected to a file on Windows.
    environment = {
        **os.environ,
        "GOALSIDE_DATA_DIR": str(data_dir),
        "MPLBACKEND": "Agg",
        "PYTHONIOENCODING": "utf-8",
    }
    before = set(IMAGES.iterdir())
    subprocess.run([sys.executable, "-c", code], cwd=IMAGES, env=environment, check=True)
    for path in set(IMAGES.iterdir()) - before:
        if path.name not in FIGURES[recipe]:
            path.unlink()


def main(data_dir: Path, pose_sample_dir: Path) -> None:
    """Redraw every listed figure."""
    IMAGES.mkdir(exist_ok=True)
    for figure in [name for names in FIGURES.values() for name in names]:
        (IMAGES / figure).unlink(missing_ok=True)
    run_recipe("5-body-pose.md", pose_sample_dir)
    run_recipe("2-on-the-pitch.md", data_dir)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

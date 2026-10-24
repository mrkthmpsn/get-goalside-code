"""The data directory that loaders read from and write to."""

import os
from pathlib import Path

DATA_DIR_ENV = "GOALSIDE_DATA_DIR"


def data_dir(path: str | os.PathLike[str] | None = None) -> Path:
    """Get the data directory as an absolute path.

    The directory is, in order of precedence:

    1. ``path``, if given;
    2. the ``GOALSIDE_DATA_DIR`` environment variable, if set and not empty;
    3. ``data/`` under the current working directory.

    The environment variable and the working directory are read on each call,
    and a relative path resolves against the working directory at that time.
    The path is returned whether or not the directory exists.

    Each provider has its own folder under the data directory, holding
    ``source/`` for files as downloaded and ``tables/`` for the converted
    Parquet. For SkillCorner:

    - ``skillcorner/source/`` mirrors the ``data/`` folder of SkillCorner's
      ``opendata`` repository, such as
      ``matches/<id>/<id>_dynamic_events.csv`` and
      ``bodypose/MANIFEST.json``, with each full body pose archive from
      Hugging Face at ``bodypose/<id>.jsonl.zip``;
    - ``skillcorner/tables/<table>/match_id=<id>/part-0.parquet`` holds each
      table, with a further ``period=<n>/`` level for tables partitioned by
      period.

    Args:
        path: The data directory. ``None`` falls back to the environment
            variable, then to ``data/``.

    Returns:
        The resolved, absolute data directory.
    """
    if path is None:
        path = os.environ.get(DATA_DIR_ENV) or "data"
    return Path(path).resolve()

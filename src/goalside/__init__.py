"""Load and analyse football providers' open data.

``__version__`` is the installed distribution's version, read from its
metadata, whose single source is the ``version`` field in ``pyproject.toml``.
"""

import importlib.metadata

from goalside.paths import data_dir

__all__ = ["data_dir"]

__version__ = importlib.metadata.version("goalside")

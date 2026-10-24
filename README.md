# get-goalside-code

`goalside` is a Python toolkit for loading and analysing football providers' open data. Loaded data is stored as Parquet tables with named, versioned schemas, so an analysis can state the `goalside` version and schemas it used and be reproduced from the same open data. SkillCorner's open data is the first provider covered.

## Status

The package is pre-release (`0.1.0.dev0`) and is not on PyPI yet. The first release, 0.1.0, will include the SkillCorner loaders, table schemas and frame functions; until then, the package has its data-directory function, the table schema registry with `goalside.schemas.validate()`, and the Parquet writer the loaders will use, and the API may change.

## Installing

Until it is on PyPI, install from a clone of this repository with [uv](https://docs.astral.sh/uv/), a Python package and project manager, using Python 3.12 or later. From the clone's root folder:

```bash
uv sync
```

`uv sync` creates a virtual environment in `.venv/` with `goalside` and its development dependencies installed, and `uv run python` runs Python inside it.

## The data directory

No data is stored in this repository; the loaders download each provider's files into a data directory and write the converted tables beside them. `goalside.data_dir()` returns that directory, which is, in order of precedence:

1. a path passed to it, as `goalside.data_dir("path/to/data")`;
2. the `GOALSIDE_DATA_DIR` environment variable, if set and not empty;
3. `data/` under the current working directory.

Because of the last step, running from two different working directories downloads everything twice, which setting `GOALSIDE_DATA_DIR` to one fixed path avoids.

## Crediting the data

SkillCorner's open data belongs to SkillCorner, and SkillCorner must be credited in anything published from it, such as a chart, a paper or a post. The data is not covered by this repository's licence.

## Licence

The code is released under the MIT licence; see [LICENSE](LICENSE). [NOTICE](NOTICE) says what the licence covers and what it does not.

## Contributing

Contributions are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers setting up, running the tests, what counts as a breaking change to a table, and the code conventions.

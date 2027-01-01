# Contributing

Contributions to the code are welcome: loaders, schemas and functions on the tables. The [README](README.md) covers what the toolkit is for.

## Getting set up

The project requires Python 3.12 or later and uses [uv](https://docs.astral.sh/uv/) for dependencies and builds.

```
uv sync
uv run pytest
uv build
```

`uv sync` installs the package and the development dependencies into `.venv/`, and `uv build` writes a wheel and a source distribution to `dist/`. The development dependencies include matplotlib, which the `plot` extra installs for users, and mplsoccer, whose pitches the plotting tests draw on.

Tests that need open data download it into `goalside-data` in pytest's cache directory (`.pytest_cache/d/goalside-data/`), or into the folder named by `GOALSIDE_TEST_DATA_DIR` if that is set, and reuse it on later runs; `uv run pytest --cache-clear` empties the cache. Every run fetches the small files: about 5 MB for a SkillCorner match, and under 1 MB for StatsBomb's competitions, one competition-season's matches and one match's events. `uv run pytest --run-large` also runs the tests marked `large`, which need a SkillCorner match's tracking (about 100 MB) or a full body pose archive (about 600 MB), and four more StatsBomb matches (about 1 MB). figshare's download host refuses scripts, so the DFL's tests read its files from the folder named by `GOALSIDE_DFL_SOURCE_DIR`, where they are downloaded by hand, and are skipped when it is unset. The DFL's position tests convert a 349–419 MB file per match and are also marked `large`.

The repository holds code and tests only, and the tests read the providers' files as published, because the table schemas are derived from those files and a test on the real files fails when a provider changes them. Synthetic records cover the cases the real files never show.

## What counts as a breaking change

The tables are the public contract: an analysis built on the toolkit names the `goalside` version and the table schemas it needs, so that anyone loading the same open data can reproduce it, and other pipelines may write Parquet in those schemas without using this package's converters. So:

- **New schema versions are registered when a change to a table's columns, types or meanings is made.** Add the new version to the provider's `schemas.py` as a `TableSchema` with the next version number, beside the existing versions, point the converter at it, and list the change in `CHANGELOG.md`. Released versions stay as they are, so that data written to them still validates against the version it states.
- **Every column and partition of a `TableSchema` has a description**, which is where its meaning is recorded, so a change of meaning shows up as a changed description in a new version. `TableSchema` raises if one is missing.
- **Column names and meanings follow the provider.** A provider-native table keeps the provider's names, even where they are awkward; renaming or reinterpreting belongs in a later cross-provider layer.
- **Every Parquet file carries the provider's credit** in its footer, alongside the schema name and version, because converters write through the `goalside.io.parquet` module (its `write_parquet` function for a whole table, its `ParquetTableWriter` class for one row group at a time), which adds those keys and checks the table against its schema first. SkillCorner, StatsBomb and the DFL all require credit in anything published from their data.
- **Removing or renaming a public function** is a breaking change before 1.0 as well as after; record it in the changelog.

## Conventions

- **One module per data type per provider** (`goalside/skillcorner/tracking.py`), holding its download, conversion and queries. Code shared across a provider's data types sits beside them in a `_`-prefixed module.
- **Converters write explicit schemas**, so every match's partition has the same types whatever values a given file holds.
- **Categorical values go through `CodedEnum` event types** (`EndType.SHOT.label`), so a misspelt value raises an error when the code runs.
- **Frame conversions and coordinate transforms have unit tests**, because an off-by-one frame or a wrong sign is silent and affects every result built on it.
- **Adapted third-party code** names its source, licence and copyright holder in the module docstring and in `NOTICE`.

### Docstrings and comments

A function's docstring opens with what the function does, adds only what a caller needs to use it correctly, and then describes each argument under `Args:`, what comes back under `Returns:`, and each exception a caller can act on under `Raises:`:

```python
def scrabble_scores(text: str) -> dict[str, int]:
    """Function to get the Scrabble score of each word in a string.

    A string of several words is split on whitespace. Uses UK Scrabble letter
    values.

    Args:
        text: One word, or several words separated by whitespace.

    Returns:
        Dict of each word and its Scrabble score.
    """
```

- State what the code does, positively, with the code as the subject, and leave out what it does not do unless a reader would otherwise assume it.
- Describe the thing itself: its structure, its arguments and return, and the rules governing its own fields. A claim about what happens elsewhere in the system goes stale when that part changes; naming a collaborator that appears in the signature or the return type is fine.
- Leave out asides that characterise rather than inform ("Pure wiring —").
- Use the code's own terms (table and column names, types in the signature).
- State data properties with their size where it is known, such as "13,340 frames within the periods of match 1925299".
- Name variables in readable words (`partition`, `column_name`), even when that makes them longer; `i` and `j` for indexes, `x`, `y` and `z` for coordinates, and the `pa`, `pq` and `pl` import aliases are the exceptions.
- Build a returned object from named values: assign each helper call's result to a variable before the `return` line.

## Submitting a change

1. Work on a branch and open a pull request against `main`.
2. Add tests beside the ones for the module you changed. A loader or schema change needs a test on the provider's real file.
3. If you changed dependencies, run `uv lock` and commit the lock file.
4. If you changed a table, add a schema version as described above and a `CHANGELOG.md` entry.

GitHub Actions (`.github/workflows/ci.yml`) runs `uv run pytest` on Ubuntu and Windows for every pull request and every push to `main`, and checks that the built wheel installs and runs the README's quick start. The tests marked `large` run locally only, so a change to a loader also needs `uv run pytest --run-large`.

Bug reports are welcome as issues. Include the `goalside` version (`goalside.__version__`), the provider and match ID, and the table and schema version involved. Each problem found in a released version is recorded in [PROBLEMS.md](PROBLEMS.md), with the versions it affects, its effect on tables and results, and the release that fixed it.

# Contributing

Contributions to the code are welcome: loaders, schemas and functions on the tables. The [README](README.md) covers what the toolkit is for.

## Getting set up

The project requires Python 3.12 or later and uses [uv](https://docs.astral.sh/uv/) for dependencies and builds.

```
uv sync
uv run pytest
uv build
```

`uv sync` installs the package and the development dependencies into `.venv/`, and `uv build` writes a wheel and a source distribution to `dist/`.

Tests that need open data download it into `goalside-data` in pytest's cache directory (`.pytest_cache/d/goalside-data/`), or into the folder named by `GOALSIDE_TEST_DATA_DIR` if that is set, and reuse it on later runs; `uv run pytest --cache-clear` empties the cache. Every run fetches the small files, about 5 MB per match. `uv run pytest --run-large` also runs the tests marked `large`, which need a match's tracking (about 100 MB) or a full body pose archive (about 600 MB).

No data is committed to this repository. The tests read the providers' files as published, because the table schemas are derived from those files and a test on a synthetic copy would not catch the provider changing them. Synthetic records are used only for cases the real files never show.

## What counts as a breaking change

The tables are the public contract: an analysis built on the toolkit names the `goalside` version and the table schemas it needs, so that anyone loading the same open data can reproduce it, and other pipelines may write Parquet in those schemas without using this package's converters. So:

- **A change to a table's columns, types or meanings is a new schema version.** Add it to the provider's `schemas.py` as a `TableSchema` with the next version, beside the old one, which stays, point the converter at the new one, and list the change in `CHANGELOG.md`. Never edit a released schema version in place, because data written to it would then fail validation against its own stated version.
- **Every column and partition of a `TableSchema` has a description**, which is where its meaning is recorded, so a change of meaning shows up as a changed description in a new version. `TableSchema` raises if one is missing.
- **Column names and meanings follow the provider.** A provider-native table keeps the provider's names, even where they are awkward; renaming or reinterpreting belongs in a later cross-provider layer, not in the provider's tables.
- **Every Parquet file carries the provider's credit** in its footer, alongside the schema name and version, because converters write through `goalside.io.parquet` (`write_parquet` for a whole table, `ParquetTableWriter` for one row group at a time), which adds those keys and checks the table against its schema first. SkillCorner requires credit in anything published from its data.
- **Removing or renaming a public function** is a breaking change before 1.0 as well as after; record it in the changelog.

## Conventions

- **One module per data type per provider** (`goalside/skillcorner/tracking.py`), holding its download, conversion and queries. Code shared across a provider's data types sits beside them in a `_`-prefixed module.
- **Converters write explicit schemas** rather than inferring types, so every match's partition has the same types whatever a given file happens to hold.
- **Categorical values go through `CodedEnum` event types** (`EndType.SHOT.label`), never string literals, so a misspelt value raises instead of matching no rows.
- **Frame conversions and coordinate transforms have unit tests**, because an off-by-one frame or a wrong sign is silent and affects every result built on it.
- **Adapted third-party code** names its source, licence and copyright holder in the module docstring and in `NOTICE`.

### Docstrings and comments

Describe the thing itself — its structure, its arguments and return, the rules governing its own fields — not its role in a story about the system.

- No asides that characterise rather than inform ("Pure wiring —").
- No definition by negation: say what the function does, not what it isn't or doesn't need.
- No claims about other parts of the system. Naming a collaborator that appears in the signature or the return type is fine; asserting what happens downstream is not, because the claim goes stale when the other part changes.
- Use the code's own terms (table and column names, types in the signature) rather than invented metaphor.
- State data properties with their size where it is known: "13,340 frames within the periods of match 1925299", not "many frames".

## Submitting a change

1. Work on a branch and open a pull request against `main`.
2. Add tests beside the ones for the module you changed. A loader or schema change needs a test on the provider's real file.
3. If you changed dependencies, run `uv lock` and commit the lock file.
4. If you changed a table, add a schema version as described above and a `CHANGELOG.md` entry.

Bug reports are welcome as issues. Include the `goalside` version (`goalside.__version__`), the provider and match ID, and the table and schema version involved.

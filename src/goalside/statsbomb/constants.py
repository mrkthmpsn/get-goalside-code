"""StatsBomb's data credit, and the repository and commit its open data is read from."""

CREDIT = "Data: StatsBomb open data (https://github.com/hudl/open-data)"

OPEN_DATA_REPOSITORY = "hudl/open-data"

# The commit of 2026-05-26, "Added 1647 new games, updated 1213 games". Fixing it here
# means one version of goalside loads the same data each time.
OPEN_DATA_COMMIT = "b0bc9f22dd77c206ddedc1d742893b3bbe64baec"

# Problem log

Problems found in released versions of `goalside`, in its code or its documentation. Each entry says which versions contain the problem, what it did to the tables and results produced with them, and which release fixed it, so that anyone holding data or results from an affected version can tell whether to produce them again. `CHANGELOG.md` records every change in a release, and each fix recorded here also appears under that release's **Fixed** heading there. A problem found and fixed before any release carried it is recorded in the commit that fixed it. Properties of a provider's published data, such as a match whose lineup and events give one player different IDs, are in `docs/`, such as [docs/skillcorner-data.md](docs/skillcorner-data.md).

Entries are grouped under the earliest release that contains the problem, with the same version headings as `CHANGELOG.md` (`## [0.1.0] - YYYY-MM-DD`). Each has a short title, then:

- **Affected:** the released versions that contain the problem, such as "0.1.0 to 0.1.2", or "0.1.0 and later" while it is open.
- **Found:** the date, and how the problem came to light: a test, a review, an issue.
- **Problem:** what was wrong, and in which function, table or document.
- **Effect:** what it changed for users: which tables and schema versions hold wrong values, which functions raise or return wrong results, what a document misstated, and whether tables converted with an affected version need converting again.
- **Cause:** why it happened, where that is known.
- **Fix:** the release and commit that fixed it, with the schema version it added if it changed a table's columns, types or meanings, or "Open".

## [0.2.0] - 2026-11-19

### The README's pose clean-up example read a table it had not made

- **Affected:** 0.2.0 and later.
- **Found:** 2026-12-20, by the test that runs the README's code, on GitHub Actions.
- **Problem:** the example under "Cleaning body pose" scanned the `skillcorner.pose` table, and nothing earlier in the README downloads or converts a match's pose.
- **Effect:** the example raised a Polars `ComputeError` saying that no files were found, unless the reader had already converted the pose of match 1925299. No table or function is affected.
- **Cause:** the example was tested on a data directory that already held the converted pose.
- **Fix:** Open until the next release. On `main`, the example downloads and converts the 309-frame pose sample first.

## [0.1.0] - 2026-11-03

### A download cut short was saved as complete

- **Affected:** 0.1.0 and later.
- **Found:** 2026-12-19, by a test against a local server that closed the connection after 400 of 1,000 bytes.
- **Problem:** the `fetch` function in `goalside.io.fetch` did not compare the bytes received with the size the server stated. When a connection closed part-way, it renamed the `.part` file to its final name, and later downloads were skipped because the file was there.
- **Effect:** the Dynamic Events, phases of play, `match.json`, tracking and 309-frame pose sample downloads could leave a shortened file. Full pose archives are checked against SkillCorner's SHA256, so they raised instead. Converting a shortened file raises an error in most cases, because the cut falls inside a line or a JSON value. A CSV cut exactly at the end of a line converts without an error, and its tables lack the rest of the match. No such file has been seen in SkillCorner's downloads. To check a table, compare its row count or its last period with the published file; if they differ, delete the file under `skillcorner/source/`, then download and convert it again.
- **Cause:** Python's `http.client` raises for a short response when it is read in one call, and returns what arrived when it is read in chunks, as `fetch` does.
- **Fix:** Open until the next release. Commit `2e22b03` fixes it on `main`, where `fetch` raises a `ConnectionError` and keeps the `.part` file, so the next call resumes it.

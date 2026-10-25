# Problem log

Problems found in released versions of `goalside`, in its code or its documentation. Each entry says which versions contain the problem, what it did to the tables and results produced with them, and which release fixed it, so that anyone holding data or results from an affected version can tell whether to produce them again. `CHANGELOG.md` records every change in a release, and each fix recorded here also appears under that release's **Fixed** heading there. A problem found and fixed before any release carried it is recorded in the commit that fixed it. Properties of a provider's published data, such as a match whose lineup and events give one player different IDs, are in `docs/`, such as [docs/skillcorner-data.md](docs/skillcorner-data.md).

Entries are grouped under the earliest release that contains the problem, with the same version headings as `CHANGELOG.md` (`## [0.1.0] - YYYY-MM-DD`). Each has a short title, then:

- **Affected:** the released versions that contain the problem, such as "0.1.0 to 0.1.2", or "0.1.0 and later" while it is open.
- **Found:** the date, and how the problem came to light: a test, a review, an issue.
- **Problem:** what was wrong, and in which function, table or document.
- **Effect:** what it changed for users: which tables and schema versions hold wrong values, which functions raise or return wrong results, what a document misstated, and whether tables converted with an affected version need converting again.
- **Cause:** why it happened, where that is known.
- **Fix:** the release and commit that fixed it, with the schema version it added if it changed a table's columns, types or meanings, or "Open".

No released version has a recorded problem yet.

# Project workflow preferences

## Release shorthand

When the user says **"do a release"**, they mean:

1. Update `CHANGELOG.md` for the release using Keep a Changelog conventions and Semantic Versioning.
2. Review and commit the release changes with a descriptive Conventional Commit message.
3. Push the commit to the configured GitHub remote.

That request explicitly authorizes the commit and GitHub push; no additional push confirmation is required. A Git tag or GitHub Releases entry is outside this shorthand unless separately requested.

Preserve authored project data. Exclude secrets, credentials and generated caches from commits. Run relevant checks and report any outstanding failures with the release result.

## Local EFTA source archive

The user has a mostly complete (completeness unverified) EFTA 1 PDF collection at
`L:\EFTA-1-RELEASE`. Consider this local source when locating EFTA PDFs for future
research. See [the archive note and supplied inventory](docs/NOTES.md#local-efta-1-pdf-archive)
before assuming a source needs downloading. Inventory recorded on 2026-12-16.

# Project workflow preferences

## Release shorthand

When the user says **"do a release"**, they mean:

1. Update `CHANGELOG.md` for the release using Keep a Changelog conventions and Semantic Versioning.
2. Review and commit the release changes with a descriptive Conventional Commit message.
3. Push the commit to the configured GitHub remote.

That request explicitly authorizes the commit and GitHub push; no additional push confirmation is required. A Git tag or GitHub Releases entry is outside this shorthand unless separately requested.

Preserve authored project data. Exclude secrets, credentials and generated caches from commits. Run relevant checks and report any outstanding failures with the release result.

# Working plan sources

Release 2.18.0 preserved the supplied `working.zip`, its six loose PNGs under
`working/`, and the staircase PSDs. The loose PNGs and the PSDs use Git LFS; run
`git lfs pull` after cloning to retrieve the originals. Their original bytes and
filenames are retained.

`working.zip` passed ZIP CRC validation on 2026-12-12. It contained `1.png`
through `6.png`. These are large source scans, including images above
100 megapixels, rather than editor-sized previews.

## Removed archives

`working.zip` and the owner's `house.zip` were removed from the repository root
on 2026-12-18. Before removal, every file in both archives was matched by size
and CRC-32 to an identical loose file in the project: 6 of 6 in `working.zip`
and 64 of 64 in `house.zip`. Both archives remain in Git history and Git LFS;
commit `e13376f` is the last one that contains them.

## Incomplete cellar copy

The supplied `house-plan/Cellar/epstein.zip` is an incomplete 3,932,160-byte copy:
its bytes exactly match the beginning of `working.zip`, but it has no ZIP central
directory and cannot be opened as a complete archive. It is preserved unchanged
as supplied evidence. Use the loose PNGs under `working/` instead.

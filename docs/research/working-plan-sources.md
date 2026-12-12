# Working plan sources

Release 2.18.0 preserves the supplied `working.zip`, its six loose PNGs under
`working/`, and staircase PSDs under `docs/_other-floorplans/spiral-staircase/`.
These files use Git LFS; run `git lfs pull` after cloning to retrieve the originals.
Their original bytes and filenames are retained.

The complete `working.zip` passed ZIP CRC validation on 2026-12-12. It contains
`1.png` through `6.png`. These are large source scans, including images above
100 megapixels, rather than editor-sized previews.

The supplied `house-plan/Cellar/epstein.zip` is an incomplete 3,932,160-byte copy:
its bytes exactly match the beginning of `working.zip`, but it has no ZIP central
directory and cannot be opened as a complete archive. It is preserved unchanged
as supplied evidence. Use the complete `working.zip` or the loose PNGs instead.

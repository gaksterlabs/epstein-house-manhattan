# Proposed GitHub publication checklist

This is a review checklist, not permission to publish. No repository was initialized, no files were removed, and nothing was committed, pushed or published.

- [ ] Choose a licence for original code and original modelling work; confirm ownership. No licence is inferred or added by the pipeline.
- [ ] Review retained Visio/DOCX/stencils/SVG/trace artefacts for embedded third-party photographs, personal information, proprietary stencil content and redistribution rights. Retaining them locally is not publication clearance.
- [ ] Review seven selected architectural documents and current official availability. Confirm content/redactions and any required restrictions. Resolve the live DOJ test in the verification report.
- [ ] Keep unreviewed EFTA photographs and the three out-of-range PDFs out of the publication. Public DOJ hosting does not establish photographic copyright permission.
- [ ] Read the manifest's unresolved list; do not claim that the original photo reference corpus or a photograph-textured model can currently be rebuilt.
- [ ] Run `python tools\stage_checkout.py` and inspect every allowlisted path. It includes only original/unreproven work plus named source/tools/docs/tests; rights review is still required.
- [ ] Create a candidate with `--stage` into a new/empty directory. Reconstruct from an archive/cache there, verify checksums, run Python/Node tests and the real browser smoke test.
- [ ] Independently try one reviewed official download in a fresh destination, manually completing age verification. Verify its pin and inspect access/range behaviour. Never substitute a withdrawn/modified document.
- [ ] Confirm no PDFs, EFTA reference PNGs, cache files, temporary profiles, marker files, secrets or machine-specific archive inventories are staged. `.gitignore` alone is not a publication audit.
- [ ] If Git is initialized later, inspect `git status`, `git ls-files` and `git diff --cached`. `.gitignore` never removes previously tracked files. Any tracked redundant assets must be reported for a separately approved removal; no history rewrite is authorized.
- [ ] Check hosting limits for individual original authoring files (current largest is about 45.96 MB), total repository size, README instructions and third-party attributions, including the embedded Three.js distribution.
- [ ] Obtain explicit approval before pushing or publishing. Separately approve any file deletion, tracked-file removal or Git history modification.

The local audit found no `.git` directory in this project or its parents, so there are no tracked redundant assets or Git history to report in the inspected scope. Other copies/remotes were not assumed or searched as substitute repositories.

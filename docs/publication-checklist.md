# Proposed GitHub publication checklist

This checklist applies to source changes in the existing public repository. It does not authorize a push or publication. Installation-generated assets remain local and ignored.

- [ ] Choose a licence for original code and original modelling work; confirm ownership. No licence is inferred or added by the pipeline.
- [ ] Review retained Visio/DOCX/stencils/SVG/trace artefacts for embedded third-party photographs, personal information, proprietary stencil content and redistribution rights. Retaining them locally is not publication clearance.
- [ ] Check the current installation report for measured live-source availability and offline reconstruction results.
- [ ] Keep unreviewed EFTA photographs and the three out-of-range PDFs out of the publication. Public DOJ hosting does not establish photographic copyright permission.
- [ ] Distinguish reconstructing the full reference collection from authoring a photograph-textured model. The acquisition specification now covers all 1,501 source PDFs and 1,505 PNGs; no photograph-textured mesh generator is supplied.
- [ ] Run `python tools\stage_checkout.py` and inspect every allowlisted path. It includes only original/unreproven work plus named source/tools/docs/tests; rights review is still required.
- [ ] Create a candidate with `--stage` into a new/empty directory. Reconstruct from an archive/cache there, verify checksums, run Python/Node tests and the real browser smoke test.
- [ ] Independently try one reviewed official download in a fresh destination, manually completing age verification. Verify its pin and inspect access/range behaviour. Never substitute a withdrawn/modified document.
- [ ] Confirm no acquired EFTA PDFs, reference PNGs, cache files, temporary profiles, marker files, secrets or machine-specific archive inventories are staged. The already published `docs/efta-contact-sheet.pdf` is an explicit source allowlist entry. `.gitignore` alone is not a publication audit.
- [ ] Inspect `git status`, `git ls-files` and `git diff --cached`. `.gitignore` never removes previously tracked files. Review the documented 2.0.0 path migration and preserve original authoring bytes; no history rewrite is authorized.
- [ ] Check hosting limits for individual original authoring files (current largest is about 45.96 MB), total repository size, README instructions and third-party attributions, including the embedded Three.js distribution.
- [ ] Obtain explicit approval before pushing or publishing. Separately approve any file deletion, tracked-file removal or Git history modification.

The 2026-11-29 storage audit predates this checkout. Current changes are in an existing clone; historical findings about the absence of Git do not apply here.

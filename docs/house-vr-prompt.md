# Codex implementation prompt

Implement the first House VR milestone in the prepared epstein-house-manhattan working directory. Read AGENTS.md and docs/house-vr-plan.md first. Inspect the current branch, diff, build pipeline and bundled Three.js version. Preserve existing work and authored reconstruction data. Work on the prepared branch. Do not reset, commit, push or release.

Proceed through implementation and verification in this task. Start with a reproducible route test against the freshly generated model. The acceptance route is East 71st Street footpath facing the open main doors, lower landing, eight steps, ground-floor hall, at least one adjoining room, then back down and out to the footpath. It must work at 1:1 scale using only a Quest 3 headset and Touch Plus controllers, seated or standing, without teleporting or physically walking.

Extend the existing Three.js viewer with WebXR. Reuse the building generator, scene, walking collisions, ground support and stair logic. Separate tracked head pose from virtual movement. Implement left-stick analogue travel, right-stick snap turns, recovery to the street, and reliable session exit and re-entry. Preserve desktop and offline workflows. Keep the entrance open for this milestone. Defer later phases in the plan.

Add a Windows launch command for local Quest Browser testing, concise setup instructions and automated regression checks. Run relevant existing and new tests. If no headset is connected, complete all code and desktop-verifiable work, then provide a short on-device checklist. Clearly separate verified results from pending Quest tests. Report changed files, the exact command to launch, known limitations and any geometry assumptions. Do not claim headset performance without measuring it.

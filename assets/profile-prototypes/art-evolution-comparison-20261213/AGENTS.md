# Art Evolution Lab — agent entry point

Scope: this subtree is a **review-only static comparison tool**. Its authoritative source owner is this profile repository, not MoonWake or a vendor-specific AI harness.

1. Read the repository root `AGENTS.md` and preserve its public-release and private-artwork gates.
2. Read `assets/profile-artifact-sources.v1.json`, `docs/profile-artifact-consumption.md`, and the current state of [PR #50](https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/50). The private V14 artwork is not in public Git.
3. Use `python scripts/profile_artifacts.py status --json` to discover private cached artifacts. With a verified authorized Drive source, use `python scripts/profile_artifacts.py fetch`, then revalidate the exact bytes.
4. Read this directory's `README.md`, `art-evolution.v1.json`, `compare.html`, and `build_compare.py`. Run `python -m unittest discover -s assets/profile-prototypes/art-evolution-comparison-20261213 -p 'test_public.py' -v`.
5. Build any personalized standalone **outside the public checkout** using `python assets/profile-prototypes/art-evolution-comparison-20261213/build_compare.py --baseline /private/V14.zip --output /private/compare.html --version V14`. Import the next ZIP in the browser. Save privacy-safe comparison receipts alongside private artifacts, not in public Git.
6. The operator **confirmed the V14 self-contained preview works and prefers 15 FPS over 25 FPS** for visual review. This is an accepted comparison preference, **not** authorization to publish V14, waive 250 kB limits, replace V13, or change GitHub settings.
7. Verify both image decoding (naturalWidth/naturalHeight), actual frame-rate asset switching (src differences), GIF/WebP frame count and durations, theme, reduced motion, mobile width, camera stability, seams, and size budget. A button label change is not certification.
8. Use the actual owner repository for code, evaluation and release. MoonWake may orchestrate and hand off but is never the artwork master. Other harnesses (AGY, Cursor, Claude, Codex, OpenCode, ChatGPT) must not use a different authority or request already retrievable private assets from the user.

**Receipt:** CHANGED | PROVED | NEXT; distinguish built, browser tested, user visually preferred, fully aesthetically accepted, merged, published and live observed. Do not claim account activation or harness hook installation from this file. File-based instructions require the receiving harness to load this path.

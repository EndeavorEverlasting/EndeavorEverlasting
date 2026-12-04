# EndeavorEverlasting — source-preserving GIF orchestration handoff

## 2026-12-04 integration checkpoint — complement the hero, never echo it

The approved V12 image contains the promise **“Turning everyday friction into robust systems.”** once, as embedded banner text. After #44 (copy contract), #46 (visual checks), and #47 (README editorial), `main` now uses the complementary H1 **“Making the handoff count.”** and has no repeat of that embedded banner slogan. A subsequent guard PR #48 was opened to make this invariant durable; inspect its current merge status rather than assuming it landed.

**The draft artwork branch predates those editorial changes.** Before making a production release PR or merging #42, integrate the current `origin/main` safely in an isolated worktree, preserve the accepted copy and release history, and rerun the current exact-head verifiers. Do not promote the old README heading from this branch back onto `main`. Separate the gallery/prototype-only changes from production promotion; retain source hash evidence.

Local agent continuation commands (run from an already authenticated local checkout, without discarding other work):

```sh
git fetch origin
git worktree add --detach ../profile-gif-review origin/design/cosmic-gif-prototypes-20261203
cd ../profile-gif-review
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/verify_package.py
# Open assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/gallery.html
# Compare both mappings with actual README text; note that the PR branch needs latest main integration before promotion.
```

Acceptance: each scene contributes new visual information, the banner is the single headline image, prose never echoes its full slogan, motion joins across independently timed GIFs, 900px and 255px layouts remain legible in light and dark modes, and approved source scene centers do not change. Record which arrangement was selected by the operator; no mapping has yet been approved. Finish quality, static fallbacks, production cadence, accessible CTA, immutable next-release capture, exact-head checks, main integration and actual public-page observation before claiming live.


**Operator correction 2026-12-03:** Convergence Spine, Nebula Relay and Orbit Nexus are **APPROVED VISUAL ARTWORK**. We are to orchestrate these existing images into one page-wide aesthetic journey. Do not replace them with the later AI-generated continuous panorama; that artwork is an optional, separately reviewed exploration only.

**Target repository:** `EndeavorEverlasting/EndeavorEverlasting` · **Draft PR:** https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/42 · **Candidate status:** original approved GIF/PNG sources and both 6×220ms orchestrated review arrangements are now committed to the review branch; production export and live release remain incomplete.

## Recover & verify

1. Recover `design/cosmic-gif-prototypes-20261203` in a clean isolated worktree (do not reset or overwrite a local agent's existing edits). Exact approved originals and both arrangements are now tracked in `assets/profile-prototypes/approved-gif-orchestration-20261203/`; the historical ZIP remains optional provenance, not a missing prerequisite.
2. Run `python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/verify_package.py` with Pillow and NumPy. Independently compare the checked-out `approved_source` SHA-256 values against `orchestrated/manifest.json` and source-lock invariants. A committed verifier is not evidence it ran on this host.
3. Open `assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/gallery.html` locally and review both GIF orders with dark/light and 255px toggles. The gallery now loads the exact committed V12 UNIVERSAL banner from `assets/profile-releases/v12/assets/hero.png`, and the prose matches the merged main-branch nonredundant heading. Review its physical seams and text scale; the closing CTA is still a preview overlay, not finished GIF text.
4. Check both candidate mappings. **Original-role order** keeps Convergence Spine → Nebula Relay → Orbit Nexus but the second source art handoff has a 262px anchor jump. **Geometry-aligned order** is Convergence Spine → Orbit Nexus → Nebula Relay, with smaller 54/110px anchor separations. These are alternatives of the **same approved visual assets**, not new designs. The operator still chooses the mapping.

## Admit review assets to GitHub, then select

- The narrow prototype-path scope rule has already landed on `main` via #43. Preserve it; do not rewrite scope guards, relax immutable archive protection or edit release quality-floor code in an artwork PR.
- The **original approved binary sources** and both orchestrated review GIF/PNG sets are now committed on PR #42's branch; fetch the current branch and verify exact remote hashes against `manifest.json` before continuing. Do not overwrite `assets/profile-releases/v12/` or change already published banner bytes.
- An exact source-based re-render is possible with `python approved_source/orchestrate_approved.py --output orchestrated` (Pillow, NumPy, SciPy). Renderer enforces source hashes. The original source GIFs must remain available; an internally invented substitute does not qualify.
- Report separately the states SOURCE_VERIFIED, REVIEW_GIFS_GENERATED, BINARY_GITHUB_COMMITTED, FULL_PAGE_REVIEWED, SLOT_MAPPING_SELECTED, PRODUCTION_ASSETS_VERIFIED, PR_MERGED and LIVE_OBSERVED. None can stand in for another.

## After operator selects mapping

- Generate production **21×130ms GIFs**, max 250,000 bytes per GIF, proper dimensions/quality-floor metrics, and static PNG fallbacks. Existing review candidates are only **6×220ms** and must not be directly promoted. Optimize encoder without replacing approved artwork; preserve existing approved scene centers and record differences.
- Align with exact V12 hero, preserve readable closing text `Explore the projects. Build with me.` and repository invitation link. The gallery uses a CSS overlay to demonstrate positioning; production must fulfill the repository's actual accessible and visual CTA contract.
- Capture an immutable **new version** using the existing `profile_release.py` workflow; verify via native suite and exact-head scope/quality checks, then merge once authorized and independently inspect GitHub public profile including dark/light, desktop/mobile and reduced motion. No direct live publication or original overwrite is authorized by this handoff.

# EndeavorEverlasting — source-preserving GIF orchestration handoff

**Operator correction 2026-12-03:** Convergence Spine, Nebula Relay and Orbit Nexus are **APPROVED VISUAL ARTWORK**. We are to orchestrate these existing images into one page-wide aesthetic journey. Do not replace them with the later AI-generated continuous panorama; that artwork is an optional, separately reviewed exploration only.

**Target repository:** `EndeavorEverlasting/EndeavorEverlasting` · **Draft PR:** https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/42 · **Candidate status:** rendered and seam-tested, not committed as binaries and not live.

## Recover & verify

1. Unpack the accompanying `EndeavorEverlasting_Approved_GIF_Orchestration.zip`, retaining `approved_source/` and `orchestrated/` sibling folders.
2. Run `python orchestrated/verify_package.py` with Pillow and NumPy available; independently compare `approved_source` SHA-256 against `orchestrated/manifest.json`.
3. Open `orchestrated/gallery.html` locally and review all three GIFs as a coherent sequence against the V12 banner and the actual README text. Use theme and 255px toggles. Screenshot-derived hero crop is illustrative only. Retrieve exact current `assets/profile-releases/v12/assets/hero.png` separately for final visual qualification.
4. Check both candidate mappings. **Original-role order** keeps Convergence Spine → Nebula Relay → Orbit Nexus but the second source art handoff has a 262px anchor jump. **Geometry-aligned order** is Convergence Spine → Orbit Nexus → Nebula Relay, with smaller 54/110px anchor separations. These are alternatives of the **same approved visual assets**, not new designs. The operator still chooses the mapping.

## Admit review assets to GitHub, then select

- Scope validator `scripts/verify_profile_scope.py` currently restricts accepted paths; add a narrowly scoped prototype-only path in a **separate validator/governance change with tests**, never disable archive protection or widen production editing permissions. Review/gate on exact-head proof.
- Add the **original approved binary sources** and the orchestrated review GIF/PNG pairs under the admitted prototype directory. Verify GitHub file hashes on readback. Do not overwrite `assets/profile-releases/v12/` or alter the live README.
- An exact source-based re-render is possible with `python approved_source/orchestrate_approved.py --output orchestrated` (Pillow, NumPy, SciPy). Renderer enforces source hashes. The original source GIFs must remain available; an internally invented substitute does not qualify.
- Report separately the states SOURCE_VERIFIED, REVIEW_GIFS_GENERATED, BINARY_GITHUB_COMMITTED, FULL_PAGE_REVIEWED, SLOT_MAPPING_SELECTED, PRODUCTION_ASSETS_VERIFIED, PR_MERGED and LIVE_OBSERVED. None can stand in for another.

## After operator selects mapping

- Generate production **21×130ms GIFs**, max 250,000 bytes per GIF, proper dimensions/quality-floor metrics, and static PNG fallbacks. Existing review candidates are only **6×220ms** and must not be directly promoted. Optimize encoder without replacing approved artwork; preserve existing approved scene centers and record differences.
- Align with exact V12 hero, preserve readable closing text `Explore the projects. Build with me.` and repository invitation link. The gallery uses a CSS overlay to demonstrate positioning; production must fulfill the repository's actual accessible and visual CTA contract.
- Capture an immutable **new version** using the existing `profile_release.py` workflow; verify via native suite and exact-head scope/quality checks, then merge once authorized and independently inspect GitHub public profile including dark/light, desktop/mobile and reduced motion. No direct live publication or original overwrite is authorized by this handoff.

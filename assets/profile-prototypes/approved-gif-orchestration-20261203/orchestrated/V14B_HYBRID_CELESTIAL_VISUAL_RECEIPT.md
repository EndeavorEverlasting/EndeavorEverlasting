# V14B celestial hybridization — rendered prototype / review-only

**Release decision:** HOLD pending operator aesthetic approval, GIF budget decision, and real GitHub light/dark browser certification. **Do not replace the active README or publish assets from this record alone.** This design is a continuation of PR #50, not a competing project.

## Operator design authority

On 2026-12-04, the operator endorsed the new dual-theme portrait-free celestial banner concept inspired by GitHub's adaptive light/dark profile layouts, and explicitly rejected showing the portrait twice. The actual portrait belongs only in GitHub's built-in left sidebar. The right banner and every animated panel must be **nonfigurative cosmic artwork**.

Preserve:
- Strong typography and the exact brand line, **“Turning everyday friction into robust systems.”**
- One coherent galaxy + cyan/amber filament + dendritic nexus world, viewed as the observer facing toward/above the cosmos, without a second profile face.
- Light exposure: ice-white skies, pearl clouds, turquoise/cyan currents, warm amber/gold highlights.
- Dark exposure: genuinely deep navy/black backdrop, bright cyan/amber stars and filaments—not a washed-inverted image and not a solid blue slab.
- Exact relative scene geometry, pulse trajectory, and section flow across both themes. Do **not** paint a dark rectangle into light mode or insert unrelated stock/GIF scenes.
- The actual approved left-side avatar unchanged. Treat rendered GitHub screenshots as concept references, not license to alter live account settings or avatar pixels.
- Existing README prose, GitHub links, reduced-motion semantics, V11 floor and immutable previous releases until certified.

## New local prototype artifacts (created and inspected, **not in this Git branch**)

Original conversation-delivered package, now discoverable from the repository-owned private Drive manifest as `EndeavorEverlasting-V14B-REVIEW-ONLY-celestial-gifs.zip`, SHA-256 `75c807713e5442a72cab0c77978de6309452605ec6e36d64524a77e74d025ce7`. It includes the real nine-frame image-generated celestial source `celestial-source.gif` (SHA-256 `9c3c28ccd3931a2802e378033060b46bb1eb2b6b139f3f3d9b16e121f32cb38e`), `render.py`, six real GIFs, six animated WebPs, six PNG reduced-motion posters, `preview.html` and `visual-certification.json`.

These binary files are deliberately **not in public GitHub**, but are now durably persisted in private Google Drive and indexed by `assets/profile-artifact-sources.v1.json`. The exact ZIP is retrievable by any authorized consumer using `python scripts/profile_artifacts.py fetch`; **do not request a human to forward this conversation or copy the ZIP**. Source bytes must still be SHA-256-verified in the consuming runtime. If provider access is unavailable, report `BLOCKED_AUTH` for retrieval, not `TESTED`, and continue safe source-level validation.

### Deterministic first prototype

All six outputs derive from one 403×425 image-generated nine-frame animated vertical field. Bidirectional Farnebäck optical flow fills the nine phase transitions into 45 independently rendered frames (40 ms each, 1.8-second seamless loop). Moving glints travel the same continuous spline across all three crops. Dark and light share exact geometric source coordinates. This specifically replaces V13's duplicated frames/marker-pixel trick.

| Panel | Light GIF | Dark GIF | Light animated WebP | Dark animated WebP |
|---|---:|---:|---:|---:|
| stitch-descent | 1,201,527 B | 902,352 B | 335,222 B | 564,408 B |
| stitch-resume | 948,787 B | 771,527 B | 262,696 B | 447,862 B |
| stitch-pulse | 1,241,805 B | 948,764 B | 378,790 B | 635,632 B |

All six were decoded after GIF encoding: 45/45 distinct frames, uniform 40-ms durations, adjacent mean absolute pixel differences strictly >0, and **exact decoded RGB equality at both inter-panel seams across all 45 phases**. Those facts establish **technical motion**, not artistic smoothness on the user's actual display. Manual playback and source-to-banner comparison remain required.

**Budget HOLD:** All six GIFs exceed the prior V13 250,000-byte-per-GIF cap. The lower-bitrate animated WebP candidates are smaller but still require explicit GitHub support verification, fallback selection, and an authorized budget/format policy decision. Do not silently change performance thresholds, reduce to a repeated-frame slideshow, or merge a budget failure.

## Local agent certification / next largest coherent sprint

1. Run `python scripts/profile_artifacts.py fetch` and `python scripts/profile_artifacts.py resume` from the current V14 branch to retrieve and verify the **exact** private Drive-owned ZIP without a human courier. Use the verified private cache, inspect `preview.html` in both themes, and run enclosed `render.py` to reproduce/compare outputs with source and manifest. Confirm GIF decodability, actual 45-frame timing and repeatability; repair differences.
2. Compare the banner, GIFs, and handoffs **as one page** in light and dark GitHub chrome, including at 255px mobile width, not as isolated poster thumbnails. Inspect frame-by-frame and in actual playback for visible seam breaks, photometric mismatch, optical-flow ghosting/wobbling, palette shimmer, abrupt loop closure and missing/incorrect CTA. Upgrade motion where necessary; retain user's nonfigurative celestial theme.
3. Evaluate native animated WebP, GIF, PNG fallbacks, and `<picture>` media queries for real GitHub README compatibility and actual GitHub/theme switching. Verify in a browser—not merely in a local HTML mock. Keep scripts and semantic tests deterministic.
4. Keep `assets/profile-releases/v01..v13`, published `README.md`, avatar, copy and all unrelated files untouched until the operator accepts the final art and an immutable V14 package passes quality, scope, performance and browser checks. Capture screenshot pairs, hashes, command outputs, passing/failing checks, per-file bytes and exact branch/commit state.
5. Commit only in-scope proven improvements to PR #50, keeping it draft until real visual approval. Report `CHANGED | PROVED | NEXT` separately for render, checked GIF, browser, operator approval, release and live observation. No claim of GitHub publication based on a local preview.

**Minimum design acceptance:** The GIFs feel visually cut from the same universe as the portrait-free light and dark heroes, rather than three independently art-directed inserts. Only the avatar at left represents the person. The galaxy spirals through the opening, the cyan/amber signal passes through the middle, and the branching stellar network converges at the close.

## December 4 review refinement — geometrically exact inter-panel joins

After the initial scene prototype, the exporter was updated to resample the **whole celestial field** before dividing it into three panels, assign a common seam row at each cut, and quantize all three pieces through one per-theme shared palette. A separate decoder script `verify.py` re-reads every rendered GIF, checks all actual 45-frame durations and SHA-256 values, finds no held/duplicate frames, measures seamless loop closure, confirms light/dark luminance difference (123.7 mean RGB points in the first scene), and compares the complete RGB seam rows for both joins on every frame. **Result: 0 decoded RGB difference** in both themes, both joins, all 45 phases. The 250k size gate still explicitly **HOLD**; none of this supersedes subjective played-motion review, budget resolution, or real GitHub publication.

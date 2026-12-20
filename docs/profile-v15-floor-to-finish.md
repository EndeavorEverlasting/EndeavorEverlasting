# Profile v15 floor-to-finish contract

**Release:** catalog `v15` -- artwork title "V16 Convergence seam — 2048 px strips"
**Catalog:** `assets/profile-releases.json` (active `v15`, archive URLs)
**Renderer:** `scripts/render_profile_motion.py --v16`
**Verifier:** `scripts/verify_profile_visuals.py`
**Artwork floor commit:** `aa41cf0f71815c480da024be188e7ada7229bfd3`
**Profile copy floor commit:** `13b7832053fe91f3c2e1f593f7434fe2e9aa3458`
**Live profile:** <https://github.com/EndeavorEverlasting>
**Contract state:** Floor accepted and live-observed on 20 Dec 2026. The operator approved the sign-off copy below on 20 Dec 2026, and it is published in `README.md`.

## Purpose

This contract states the floor that v15 must keep and the finish line that a change must reach before it counts as live. It records the accepted v15 technical floor, the cloud and orb baseline, the GitHub style match profile with confidence intervals, and the approved sign-off paragraph. The next visual release uses catalog id `v16`, not this release.

The contract does not authorize a README, artwork, or account change by itself. Artwork releases, editorial copy, and governance changes keep their separate review and approval gates.

## Floor: accepted v15 facts

These facts must stay true until a later approved release replaces them:

- v15 is the active archived release. Releases v01 through v15 stay immutable.
- The README media blocks use the v15 archive URLs. The top hero, opening strip, continuation strip, and linked closing invitation keep their order.
- Each animated strip is 2048 px wide with these exact dimensions: `stitch-descent.gif`/`.png` 2048 x 674, `stitch-resume.gif`/`.png` 2048 x 905, and `stitch-pulse.gif`/`.png` 2048 x 674.
- Each animated strip keeps 55 frames at 50 ms (20 fps), an infinite loop, and a 64-color shared palette. Each picture keeps its reduced-motion PNG fallback. The PNG poster equals frame 1 of its GIF.
- Each GIF is at most 2,000,000 bytes. The three GIFs together are at most 6,000,000 bytes.
- The hero, three GIFs, and three PNG stills in `assets/profile-releases/v15/assets/` match these exact SHA-256 digests. The working copies under `assets/` match the same bytes:

| Asset | SHA-256 |
| --- | --- |
| `assets/profile-releases/v15/assets/hero.png` | `76fcce6469819a2d6f428743269aa27c077a48b616fcb9771a4f45b23273c987` |
| `assets/profile-releases/v15/assets/stitch-descent.gif` | `b8ac3cde7628737bc7b92d81f23479b5ebe85e6d6bdd020ab49b3194b92a07ad` |
| `assets/profile-releases/v15/assets/stitch-descent.png` | `6b6c352a4cc549a5f51addb2543303d8b2d1b2c4a433e50437d56b51916c0109` |
| `assets/profile-releases/v15/assets/stitch-resume.gif` | `4ec06c2ff8955d79ec1a77a6cf7168eba339be68f22c8a12f9cb365a11f7b70f` |
| `assets/profile-releases/v15/assets/stitch-resume.png` | `234b4e54e06bc98407700da4ee3414f7943df27573ea866f4519674f9e3df2c1` |
| `assets/profile-releases/v15/assets/stitch-pulse.gif` | `10ee0adf06cdb7515f7d7149154a581bf3f350c037f5c83c01cb9ed80a260c91` |
| `assets/profile-releases/v15/assets/stitch-pulse.png` | `5034be1233c810201120cfe40f75b224d0d57a578b6c75c5f3ea7717e04d7ed7` |

- Every orb keeps its full halo (1.25 x `ORB_HALO_BASE`) inside its paired cloud core on every frame. The cloud-field margin is at least 0.20 and the maximum excursion is 0. `check_v16_containment()` enforces this for all three strips. On `pulse`, no orb halo enters `V16_TEXT_CLEAR`, the clear box around the invitation text.
- `scripts/verify_profile_visuals.py` enforces these technical facts. `assets/profile-artwork-review.json` records them in `quality_floor_v16`.
- The approved closing sentence stays the same: "When I collaborate with someone, I leave an indelible mark: a conversation alone lays the foundation. My deliverables leave teams with self-sustaining, holistic systems that support the organization long after I do."
- No private data, credentials, browser sessions, or private source images enter public Git.

### Cloud and orb baseline in v15

The v15 strips have one cloud system. It is the baseline for the next release, not a new free choice.

- The strip renderer builds one fractal noise cloud texture (`cloud_noise`) and one fixed dome field for the cloud banks. The texture and the dome field do not move between frames.
- Each orb center follows a periodic path around a moving cloud blob. `orb_state()` adds the orb's own offset path to `blob_state(blob, phase)`. The containment check keeps the orb halo inside the blob core and outside the pulse text box for every frame.
- The cloud light around each blob uses `blob_state(blob, 0.0)`. The lit cloud core stays at the frame-0 blob position while the orb and its blob move. The clouds therefore do not track the full orb traversal, and v15 has one cloud depth field, not several moving layers.
- v15 fixes its accepted bytes and gates. The enhanced cloud traversal and the added moving cloud layers belong to the next release, catalog id `v16`. That release needs its own accepted specification before any new artwork is rendered.

## Aesthetic profile: v15 against the GitHub styles

**Match means visual fit:** how well the art sits in the page, keeps its hierarchy, and stays readable in a given GitHub style. It is not a WCAG score or a measured contrast ratio.

**Method:** an independent operator review on 20 Dec 2026 gave one match estimate for each GitHub style. The 90% interval is a provisional judgment band of plus or minus 7 percentage points around that estimate. It records uncertainty in that review, not sampling error. Replace it with a measured or multi-reviewer interval when that evidence exists. Style names come from the dated 2026-12-06 baseline; a fresh Appearance-page readback remains a separate host check.

| GitHub style | Match | 90% interval | What fits | What falls short |
| --- | --- | --- | --- | --- |
| Soft dark | 90% | 83-97% | Dark navy and slate fields blend into the softer dark canvas. Cyan and orange filaments and the hero's slate-blue type field sit naturally. White invitation text stays clear. | The 2048 px strips still end in hard rectangles, and the strips run darker and more saturated than the surrounding page. |
| Dark default | 85% | 78-92% | The near-black page suits the dark void and star field. Bright cyan and orange filaments and white type carry strong contrast. | The hero is lighter and bluer than the near-black page. Rectangular art edges show at the seams. |
| Dark tritanopia | 80% | 73-87% | The dark field and bright luminance structure still carry the composition. White text and glows remain visible. | Cyan and orange hue paths lose separation, so some filaments and handoff cues read as the same tone. |
| Dark protanopia and deuteranopia | 80% | 73-87% | Broad cyan and orange contrast and bright glows keep the main routes readable. White text stays clear. | Subtle orange ember highlights and warm gradients lose intensity, and some junctions are harder to separate. |
| Light default | 40% | 33-47% | The hero is self-contained and keeps its own light type. The closing invitation text stays readable inside the final GIF. | Large dark rectangles break the white page. Hard edges, dark navy fields, and bright stars do not blend with the light surface. |
| Light protanopia and deuteranopia | 50% | 43-57% | The self-contained hero and closing invitation still work. Stronger surface contrast helps separate the art blocks from the page. | The art remains a dark insert on a bright page. Orange and cyan routes lose some separation under this palette. |
| Light tritanopia | 55% | 48-62% | The cooler, higher-contrast light surface sits closest to the art's cyan and slate range. White invitation text stays legible. | Dark blocks still interrupt the bright page. Cyan and orange routes lose depth, and the seams stay visible. |

### Reading the profile

- The accepted art is built for dark surfaces. Its four strongest styles are the dark family (80-90% match).
- Light styles are the known gap (40-55% match). v15 is not a light-theme deliverable; a light-theme revision would be a new visual change, not a copy fix.
- The largest visual causes of the light gap are the dark rectangular fields and hard seams. The confidence bands overlap inside each family, so do not rank two styles in the same family as clearly better without a fresh browser review.
- A fresh GitHub Appearance reading, contrast variants, reduced-motion behavior, and a second independent reviewer remain open finish checks for any future claim beyond this review.

## Sign-off paragraph prototype

### Current published text

> ### How I approach problems
>
> **Understand the real workflow.** Start with the person, the constraint, and the failure mode.
>
> **Make the next run easier.** Replace fragile one-off instructions with reusable scripts, contracts, and sensible interfaces.
>
> **Treat evidence as part of the product.** Tests, logs, review gates, and honest status reporting belong in the workflow, not in an afterthought.

### Operator work in progress

> Future life cycles become sustainable money-makers. Fragile one-off instructions are replaced with reusable scripts, reliable contracts, and sensible interfaces.
>
> Evidence innately constitutes the product. Tests, logs, review gates, and honest benchmarks and evaluations are born into organizational workflows. Deliverables are never afterthoughts.

### Proposed replacement

> ### How I approach problems
>
> **Understand the real workflow.** Start with the person, the constraint, and the failure mode.
>
> **Make the next run easier.** Replace fragile one-off instructions with reusable scripts, reliable contracts, and sensible interfaces. Each cycle should cost less and return more than the one before it.
>
> **Treat evidence as part of the product.** Tests, logs, review gates, and honest benchmarks belong in the workflow from the start. Deliverables are never an afterthought.
>
> The result is work that keeps paying off. Teams get systems they can run without me, and improvements that keep returning value after the handoff. If a process still depends on one person or one fragile step, let's build the system that replaces it.

### Why this version

- It keeps the accurate first sentence about starting with the person, the constraint, and the failure mode.
- It turns "sustainable money-makers" into a concrete outcome: each cycle costs less and returns more.
- It says what changes without exposing the method: reusable scripts, reliable contracts, sensible interfaces, and evidence built into the workflow.
- It adds a clear reason to collaborate: a process that still depends on one person or one fragile step.
- It keeps the operator's plain, direct voice and avoids repeating the approved closing sentence.

**Approval state:** APPROVED by the operator on 20 Dec 2026. Published in `README.md` through README-only PR #73 (merge `13b7832053fe91f3c2e1f593f7434fe2e9aa3458`) and live-observed.

## Finish line

A change reaches the finish line only when all of these are true:

1. A clean checkout passes `python scripts/profile_release.py verify --base <full default-branch SHA>`.
2. The PR scope check passes, and artwork, copy, and evaluator changes stay in separate changes.
3. The change lands on the default branch through the normal verified flow: a direct mainline commit or, when a review need calls for it, a merged PR.
4. `python scripts/verify_profile_visuals.py --live` passes from the landed commit.
5. The public profile page is opened and the media blocks, links, and copy are observed at the landed commit.
6. A merged commit, a green PR, or a local preview is not reported as live proof.
7. A mainline provenance claim is backed by `python scripts/provider_grounded_mainline.py` reading the exact default-branch head and file blob through the authenticated `gh` CLI. The gate proves file provenance only; tests, review, and host effects stay separate.

## Change control

- Keep v01 through v15 immutable. The next visual release uses catalog id `v16` and its own `assets/profile-releases/v16/` archive. Catalog id and artwork title are separate: catalog `v15` carries the title "V16 Convergence seam — 2048 px strips". Do not change v15 or reuse its id.
- Keep the v15 floor hashes, technical floor facts, and approved closing sentence unchanged unless a new approved release says otherwise.
- Treat the style scores and intervals as dated operator evidence. Update them with a new review or measured browser evidence; do not silently tighten them to make a claim pass.
- The approved sign-off text is pinned in `README.md` and in this contract. Change it only through a new approved copy change. Do not let a contract-only update change the live README.

# Profile v16 floor-to-finish contract

**Release:** catalog `v16` -- artwork title "V16 orbiting cloud drift and light knots — 2048 px strips"
**Catalog:** `assets/profile-releases.json` (active `v16`, archive URLs)
**Renderer:** `scripts/render_v16_strips.py` (reuses helpers from `scripts/render_profile_motion.py`)
**Cloud and orb owner:** `scripts/profile_cloud_motion.py`
**Reusable generator:** `scripts/profile_art_generator.py`
**Verifier:** `scripts/verify_profile_visuals.py`
**Accepted floor commit:** `f4a1b9bfabcc4d74d7b9f87fbbad2caaba3fb132` (release landed on `main`; design spec landed at `4beb243`)
**Live profile:** <https://github.com/EndeavorEverlasting>
**Contract state:** Floor accepted and live-observed on 2026-12-22. The operator approved the V16 artwork on 2026-12-22 and asked to keep this floor as the minimum for every later release.

## Purpose

This contract pins the accepted v16 floor and the finish line that a later change must reach before it counts as live. It is the non-regression floor: releases after v16 must keep every fact and gate below as a minimum.

The contract does not authorize a README, artwork, catalog, or account change by itself. Artwork releases, editorial copy, evaluator changes, and governance changes keep their separate review and approval gates. The repeatable process from a floor to live proof is in [the v16 floor-to-finish specification](profile-v16-floor-to-finish-spec.md).

## Floor: accepted v16 facts

These facts must stay true until a later approved release replaces them. A later release may raise a gate; it may not lower or remove one.

- v16 is the active archived release. Releases v01 through v16 stay immutable, including their bytes, archive README, and catalog entries.
- The README media blocks use the v16 archive URLs (`assets/profile-releases/v16/assets/...`). The top hero, opening strip, continuation strip, and linked closing invitation keep their order and copy.
- Each animated strip is 2048 px wide with these exact dimensions: `stitch-descent.gif`/`.png` 2048 x 674, `stitch-resume.gif`/`.png` 2048 x 905, and `stitch-pulse.gif`/`.png` 2048 x 674.
- Each animated strip keeps 55 frames at 50 ms (20 fps), an infinite loop, and 64 colors from the shared palette. Each picture keeps its reduced-motion PNG fallback. The PNG poster equals frame 1 of its GIF.
- Each GIF is at most 3,000,000 bytes. The three GIFs together are at most 9,000,000 bytes. Operator approval 2026-12-22 raised this from the v15 2 MB / 6 MB gate so multi-layer diffusion clouds could keep depth; the accepted v15 floor and archive stay unchanged.
- Delivered GIF sizes: descent 2,611,458 bytes, resume 2,882,702 bytes, pulse 2,672,744 bytes, total 8,166,904 bytes.
- The hero, three GIFs, and three PNG stills in `assets/profile-releases/v16/assets/` match these exact SHA-256 digests. The working copies under `assets/` match the same bytes:

| Asset | SHA-256 |
| --- | --- |
| `assets/profile-releases/v16/assets/hero.png` | `76fcce6469819a2d6f428743269aa27c077a48b616fcb9771a4f45b23273c987` |
| `assets/profile-releases/v16/assets/stitch-descent.gif` | `64940aba1d504b7f751df07cda87efaaf185029f3c5712d68dabaf6422307b53` |
| `assets/profile-releases/v16/assets/stitch-descent.png` | `8e4b8497cc721a5508e5597fe93c996ee9f041a4c40fc687a484deddd50f4c9c` |
| `assets/profile-releases/v16/assets/stitch-resume.gif` | `23aaae32c8510dbc83cbb82ae2218e7ba3361e35a6241aa463a2a0cc4f32750a` |
| `assets/profile-releases/v16/assets/stitch-resume.png` | `ef139d89daddc796419ac73b18b754564cba91b4e073d53e4d16ae9eba6ebeef` |
| `assets/profile-releases/v16/assets/stitch-pulse.gif` | `c911849cd3ac8d74f0633bded14051d759600b4d0bc9278af566f76d7c4c1c62` |
| `assets/profile-releases/v16/assets/stitch-pulse.png` | `cb13795dabf0030b1caaa22eb097ec7b4543f6e9b6be745665794617c59e0c97` |

- The archived `assets/profile-releases/v16/README.md` matches its catalog digest `cafd64ceb20be18aa27c77e11e518af687ceff6afbbdb729e8db17b54c5a9111`.
- Every orb keeps its full halo (1.25 x `ORB_HALO_BASE`, where `ORB_HALO_BASE` is 4.6 base px) inside its paired cloud core on every frame. The cloud-field margin is at least 0.20 and the maximum excursion is 0. `check_v16_containment()` enforces this for all three strips; measured margins are descent 0.8614, resume 0.9083, and pulse 0.8994. On `pulse`, no orb halo enters `V16_TEXT_CLEAR`, the clear box around the invitation text.
- The V16 cloud gates hold on every strip and all 55 frames:
  - The cloud stack has three required layers in draw order: `far`, `mid`, and `near`. Each has its own seed, scale, opacity, color mix, drift, radii, and draw order.
  - Each layer has nonzero drift that closes at frame 55. Drift speed increases with depth: far 5.67, mid 14.17, near 22.09 base px per loop (far < mid < near).
  - Every required layer binds a cloud lobe to each orb. The lobe tracks the full owner path `orb center + offset + layer drift` with a maximum lag of 2 base px or less. Measured maximum lobe lag is 0.0000 base px over 3 strips x 55 frames.
  - Cloud containment uses the union of the bound lobes. Measured minimum cloud margin is 0.5773 on descent, resume, and pulse.
  - The cloud light for each orb uses the current frame phase, not phase 0.
  - Frame 55 equals frame 0 for cloud fields, light, halo, and drift. The loop seam stays below the measured seam gate values below.
- `scripts/verify_profile_visuals.py` enforces these technical facts. `assets/profile-artwork-review.json` records them in `quality_floor_v16`; the floor record must stay byte-identical unless a new approved floor supersedes it.

### Measured quality floor values in v16

The `quality_floor_v16` record keeps the V11 baseline (`v11`) with its directions and tolerances. The delivered v16 artwork measures:

| Metric | v16 measured | Floor rule |
| --- | --- | --- |
| `opening.frame_delta_median` | 6858 | minimum 6621 (V11 6623 - 2) |
| `continuation.frame_delta_median` | 9315 | minimum 8784 (V11 8786 - 2) |
| `nexus.frame_delta_median` | 8069 | minimum 7905.5 (V11 7907.5 - 2) |
| `opening.loop_seam_ratio` | 0.7348 | maximum 1.1718 (V11 1.1218 + 0.05) |
| `continuation.loop_seam_ratio` | 0.5433 | maximum 0.5556 (V11 0.5056 + 0.05) |
| `nexus.loop_seam_ratio` | 0.4682 | maximum 0.9100 (V11 0.91 + 0.05) |
| `opening.first_frame.dark_void_fraction` | 0.0881 | within 0.06 of V11 0.1183 |
| `continuation.first_frame.dark_void_fraction` | 0.1209 | within 0.06 of V11 0.1236 |
| `opening.first_frame.filament_fraction` | 0.8838 | within 0.03 of V11 0.8426 |
| `continuation.first_frame.filament_fraction` | 0.8677 | within 0.03 of V11 0.8555 |
| `handoff.edge_light_profile_distance` | 0.5212 | within 0.10 of V11 0.7592 |
| `opening.height_at_phone_px` / `continuation.height_at_phone_px` / `nexus.height_at_phone_px` | 84 / 113 / 84 | minimum 0 at 255 px phone width |
| `nexus.text_bright_fraction_min` | 2.0522 | minimum 0.02 |
| `opening.first_frame.blue_fraction` / `continuation.first_frame.blue_fraction` | 0.7719 / 0.7553 | minimum V11 - 0.02 |
| `opening.first_frame.ember_fraction` / `continuation.first_frame.ember_fraction` | 0.0273 / 0.0224 | minimum V11 - 0.02 |
| strip cadence | 55 frames, 50 ms on all strips | exact (within 0) |

- The approved closing sentence stays the same: "When I collaborate with someone, I leave an indelible mark: a conversation alone lays the foundation. My deliverables leave teams with self-sustaining, holistic systems that support the organization long after I do."
- No private data, credentials, browser sessions, or private source images enter public Git.

### Cloud, orb, and light baseline in v16

The v16 strips are the accepted baseline for the next release, not a new free choice. V16 replaces the v15 single fixed cloud field with layered clouds that track the orbs:

- Three soft diffusion layers: wide slate haze (`far`), feathered cloud body (`mid`), and dense core (`near`). Fractal dome banks build each mass; bridge domes join banks only in the haze and body layers. The far bank chain drifts on the owner lobe paths; mid and near puffs sit at fixed centres by design, while the lit cloud body follows the orb phase.
- Orbs are irregular bright light knots: a wobbled core with an eccentric white-hot spark and a soft plume, not a hard disc. Glints are tapered comet lenses that fade at the curve ends. Junction flares are wobbled blooms that peak mid-loop.
- Orb and glint light dips about 62% at phase 0 with an ease-off shape motion to keep the loop seam quiet. The 64-color palette sampling stays unchanged from the approved hero palette.
- The V16 renderer and helpers are pinned for reproducible rebuilds. Use `python scripts/profile_art_generator.py verify --release v16 --input <private-dir>` to check rebuilt bytes against the catalog digests, or `render` to build them into a private directory outside the checkout. Do not edit `scripts/render_v16_strips.py`, `scripts/render_profile_motion.py`, `scripts/profile_cloud_motion.py`, or the accepted bytes to build a later release; add a separate renderer for the later release.
- **Known gap accepted with v16 (operator review, 2026-12-22):** the third strip (`pulse`) orbs still read like discs. Fixing that is a v17 visual tweak, not a change to v16. It must be specified and accepted as a new release while keeping this floor.

## Aesthetic profile: v15 operator evidence carried forward

No new numeric GitHub style match table was collected for v16. The dated 20 Dec 2026 operator review for v15 remains the latest style evidence and carries forward unchanged; v16 keeps the same dark-surface build and palette roles. The operator accepted the v16 visuals on 22 Dec 2026 ("I love the latest version"), which is visual acceptance of the delivered artwork, not a new per-style percentage review.

| GitHub style | Match (20 Dec 2026) | 90% interval | Main fit | Main gap |
| --- | --- | --- | --- | --- |
| Soft dark | 90% | 83-97% | Dark navy and slate blend with the softer canvas; cyan and ember filaments hold. | Hard strip edges; strips run darker than the page. |
| Dark default | 85% | 78-92% | Near-black page suits the void and star field; bright filaments and white type read well. | Hero is lighter and bluer than the page; rectangular seams show. |
| Dark tritanopia | 80% | 73-87% | Luminance structure and white text stay visible. | Cyan and ember paths lose hue separation. |
| Dark protanopia and deuteranopia | 80% | 73-87% | Broad cyan/ember contrast and glows keep routes readable. | Warm ember highlights lose intensity; some junctions are harder to separate. |
| Light default | 40% | 33-47% | Hero and closing invitation stay self-contained and readable. | Dark rectangles and hard edges break the white page. |
| Light protanopia and deuteranopia | 50% | 43-57% | Self-contained hero and invitation still work; surface contrast helps. | Art stays a dark insert on a bright page; some route separation is lost. |
| Light tritanopia | 55% | 48-62% | Cooler, higher-contrast light surface sits closest to the art range. | Dark blocks interrupt the page; seams stay visible. |

- The accepted art is built for dark surfaces. Light styles remain the known gap and a future visual change, not a copy fix.
- A fresh GitHub Appearance reading, contrast variants, reduced-motion behavior, and an independent second reviewer remain open finish checks in issues #53 and #37 for any claim beyond this review.

## Finish line

A change reaches the finish line only when all of these are true:

1. A clean checkout passes `python scripts/profile_release.py verify --base <full default-branch SHA>`.
2. The scope check passes for every landing range, and artwork, copy, evaluator, and governance changes stay in separate changes as the scope guard requires.
3. The change lands on the default branch through the normal verified flow: a direct mainline fast-forward or compare-and-swap push once checks pass. Do not open or create pull requests; use issues for tracking and reviews.
4. `python scripts/verify_profile_visuals.py --live` passes from the landed commit.
5. The public profile page is opened and the media blocks, links, and copy are observed at the landed commit, including light theme, dark theme, reduced motion, and mobile width when the change is visual.
6. A merged commit, a green check, or a local preview is not reported as live proof.
7. A mainline provenance claim is backed by `python scripts/provider_grounded_mainline.py` reading the exact default-branch head and file blob through the authenticated `gh` CLI. The gate proves file provenance only; tests, review, and host effects stay separate.
8. For artwork rebuilds, `python scripts/profile_art_generator.py verify --release v16 --input <private-dir>` reproduces the pinned digests, or the verifier reports the exact mismatch.

## Change control and the non-regression rule

- Keep v01 through v16 immutable. The next visual release uses a new catalog id (`v17`) and its own archive. Do not change v16 or reuse its id.
- **Never regress:** the v16 floor is the minimum for every later release. A later release must keep every pinned fact above: dimensions, cadence, 64-color shared palette, poster equality, byte gate (at most 3,000,000 bytes per GIF and 9,000,000 total), orb containment, cloud layer count and drift order, orb-tracking lag, loop seam, quality floor measurements, and unchanged floor records.
- `scripts/verify_profile_visuals.py::quality_floor_for()` keeps the v16 floor (`quality_floor_v16`) for catalog v15 and every later release until a newer floor is deliberately registered with its own contract and tests. `scripts/test_profile_v16_floor.py` pins the floor record digest, the delivered hashes, and the gate values so an accidental weakening fails a test.
- Change a gate or the floor only by a reviewed update to this contract plus the release that approves it. A later release may tighten a gate with operator approval recorded in its own specification; it may not lower or remove a v16 gate, tolerance, or measurement.
- Add new floors under new keys (for example `quality_floor_v17`); never edit `quality_floor`, `quality_floor_v13`, `quality_floor_v15`, or `quality_floor_v16` to make a candidate pass.
- Treat the style scores and intervals as dated operator evidence. Update them with a new review or measured browser evidence; do not silently tighten them to make a claim pass.
- Record a known gap, such as the third-strip orb shape, in the next release specification instead of changing accepted bytes. V16 is a live floor, not a draft.

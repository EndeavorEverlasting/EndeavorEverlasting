# Profile v17 natural-geometry specification

**Status:** PROPOSED on 2026-12-23. No artwork is rendered, accepted, or published under this specification. It grants no rendering, catalog, or release authority until it lands on `main` and the operator accepts the resulting specification.
**Owner:** EndeavorEverlasting/EndeavorEverlasting.
**Work issue:** [#37](https://github.com/EndeavorEverlasting/EndeavorEverlasting/issues/37).
**Target catalog id:** `v17` (new archive and new floor contract; never reuse `v16`).
**Starting floor:** accepted catalog `v16`, "V16 orbiting cloud drift and light knots — 2048 px strips", pinned in [the v16 floor-to-finish contract](profile-v16-floor-to-finish.md) and [the v16 floor-to-finish specification](profile-v16-floor-to-finish-spec.md). Accepted floor commit `f4a1b9bfabcc4d74d7b9f87fbbad2caaba3fb132`; current main baseline at decision time `004029d8f23f12431cae23e655eb2a8d959466d4`.
**Date:** 2026-12-23 (proposed).

## 1. Operator direction and goal

The V16 strips still reveal perfect geometric shapes inside the organic scene. The operator reported:

- perfect circles in the background mist;
- disc-like reveals through the diffusion layers around the orb-bound cloud masses;
- four disc-like orbs in the `resume` strip, visible because their slow motion exposes the underlying composition;
- the same four-disc reveal in `pulse`, where the known V16 gap is that the orbs still read like discs;
- a request for mathematical transforms on these shapes so no perfect circles or clean discs shine through a natural, irregular aesthetic;
- a request for more cloud diffusion layers where they help hide the disc-like nature.

V17 must remove these geometric reveals while preserving the accepted V16 identity: navy field, cyan and ember palette roles, filament braid, junction flares, descending signal, layered luminous cloud depth, Fibonacci cadence, copy, and README layout. The edits are localized shape and diffusion refinements, not a redesign.

This specification includes the pulse orb disc fix as a required V17 change. It never changes V16 bytes, V16 floor records, or any V16 gate.

## 2. Starting floor: accepted V16 facts that must not regress

The V16 floor is the minimum for V17. The following facts stay true and unchanged:

- Releases `v01` through `v16` are immutable, including archive bytes, archive README files, and `assets/profile-releases.json` entries for those releases.
- `quality_floor`, `quality_floor_v13`, `quality_floor_v15`, and `quality_floor_v16` in `assets/profile-artwork-review.json` stay byte-identical. `scripts/test_profile_v16_floor.py` pins the `quality_floor_v16` digest and the accepted V16 file digests.
- Every V16 SHA-256 in `docs/profile-v16-floor-to-finish.md` stays exact, and the working copies under `assets/` equal the archive copies.
- The V16 technical floor stays exact: 2048 px width; `descent` 2048 x 674, `resume` 2048 x 905, `pulse` 2048 x 674; 55 frames at 50 ms; infinite loop; 64 shared colors; each reduced-motion PNG equals frame 1 of its GIF; at most 3,000,000 bytes per GIF and 9,000,000 bytes total.
- The V16 cloud and orb gates stay in force: three required layers (`far`, `mid`, `near`) in draw order; drift speed strictly increases with depth (`far < mid < near`); every required layer binds one lobe to each orb and tracks the owner path with lag at most 2 base px; cloud containment margin at least 0.20 with excursion 0; every orb and its full halo (1.25 x `ORB_HALO_BASE`) stays inside its paired cloud core; on `pulse`, no orb halo enters `V16_TEXT_CLEAR`.
- V16 delivered GIF sizes are descent 2,611,458 bytes, resume 2,882,702 bytes, and pulse 2,672,744 bytes, total 8,166,904 bytes. The remaining headroom below the 3 MB / 9 MB gate is descent 388,542 bytes, resume 117,298 bytes, pulse 327,256 bytes, total 833,096 bytes. V17 must fit inside this budget unless the operator approves a gate raise in this specification.

The V16 renderer, owner, verifier behavior, and archived bytes are the baseline. V17 must not edit `scripts/render_v16_strips.py`, `scripts/render_v15_convergence.py`, `scripts/render_profile_motion.py`, `scripts/profile_cloud_motion.py`, or any accepted release bytes to build V17.

## 3. Observed V16 shape defects

These are the specific causes to fix. Line references are to the accepted V16 source at `004029d8f23f12431cae23e655eb2a8d959466d4`.

### 3.1 Perfect circles in the background mist

`scripts/render_v16_strips.py:132-133` defines `FAR_MIST` counts and radii. Each ambient mist patch is stamped with `_stamp_dome` (`lines 158-175`) and composited with a constant-width radial alpha band and a lit top rim (`lines 596-613`). The result is a set of clean translucent circles and circular rim arcs in the background of all three strips.

### 3.2 Round cloud banks around the four orbs

`BANK_HARMONIC` (`line 104`) is low for `mid` (0.095) and `near` (0.075). `_stamp_blob` (`lines 178-200`) uses only third- and fifth-order angular harmonics, and satellite domes use 0.6 times the layer harmonic. The Gaussian blurs in `_composite_cloud_stack` then smooth the silhouette toward a circle. The four orb-bound cloud masses read as round dark discs, most clearly in `resume` and `pulse`.

### 3.3 Rotating disc orbs

`_composite_orbs` (`scripts/render_v16_strips.py:881-950`) has these defects:

- `rot = tw - 0.6 * sin(tw)` (`line 920`) turns the whole knot almost one full turn per loop. A near-rigid single-turn rotation exposes the disc composition, especially when the orb moves slowly.
- `wob` (`lines 921-922`) uses only 2θ and 3θ terms tied to that one rotation angle.
- `core` (`line 924`) and `halo` (`line 940`) are radial Gaussian profiles over the same `rc` field, so the halo follows the same regular contour.
- `spark` (`line 928`) is a round Gaussian dot orbiting a perfect circle.
- `breath` is a uniform scale pulse, which preserves the regular outline.
- `pulse` orbs move least (`ax`, `ay` 1.2 to 1.4 base px in `profile_cloud_motion.py`, compared with 1.5 to 2.0 in `descent`), so the rotation is easiest to see there. This is the known V16 gap for V17.

### 3.4 Exact ellipses and circular masks

- The mid-layer cloud light (`render_v16_strips.py:672-686`) is an exact elliptical Gaussian `g_light`. The `pulse_boost` factor 0.80 makes a larger glowing ellipse around each pulse orb.
- The near-layer orb protection mask (`lines 553-554`) subtracts a perfect circular Gaussian around each orb from the near cloud field, which can leave a round hole through the diffusion layer.
- The orb containment mask `cmask` in `_composite_orbs` is the union of exact ellipses for the three V16 layers.

## 4. Terms

- **Natural-geometry transform:** a deterministic, periodic deformation that changes the outline of a shape across space and time without turning it into another clean geometric figure. Examples: angular noise warping the radius, multi-frequency unequal lobes, asymmetric overlapping sub-lobes, and non-rigid harmonic phase drift.
- **Disc-like reveal:** a visually readable circular or elliptical boundary, disc, ring, or rigidly rotating round light that shows through a more organic layer.
- **Diffusion veil:** an extra soft cloud layer whose opacity and irregular outline sit over another layer's edge to soften or hide a geometric contour. A veil may cover an outer orb halo but never the bright orb core or the `pulse` text clear box.
- **Rigid rotation:** one angular angle advances the whole shape together, so the shape repeats like a spinning template. V17 forbids rigid single-turn orb rotation.
- **Shape irregularity metric:** a measured value from decoded frames or the deterministic owner field, such as best-fit circle residual, angular harmonic energy above order 3, or de-rotated contour residual.
- **Bound lobe and layer drift:** same meaning as V16. Each required layer binds one cloud lobe to each orb, and layer drift is periodic over the 55-frame loop.

## 5. Required V17 changes

Each change is required. The implementation may tune constants inside the new V17 owner, but it must satisfy the behavioral requirements and the automated gates in section 10.

### 5.1 Replace ambient mist circles with irregular wisps

- Every ambient mist patch in `FAR_MIST` must be built from a small cluster of overlapping irregular sub-lobes or a noise-warped radius field. A single circle or a constant-width radial alpha band must not produce the patch.
- The patch boundary must use at least three unequal angular lobes plus a static fractal erosion or domain warp. Break the lit rim into partial arcs instead of one continuous circular rim.
- Keep each strip's mist count, rough placement, size range, and opacity close to V16 so the depth and palette stay stable.
- The resulting patches must still loop exactly at frame 55 and must not enter the `pulse` text clear box.

### 5.2 Break cloud-bank roundness and add diffusion veils

- Raise the shape irregularity of the `mid` and `near` cloud banks. The bank outline must include higher-order terms (7th and 11th order or equivalent noise warp), asymmetric satellite placement, and less Gaussian smoothing of the silhouette than V16. The dark cloud around each orb must not read as a round disc.
- Add at least one extra diffusion veil layer, for example `veil`, with its own seed, scale, opacity, color mix, field, and drift. The layer must be a separate field; it may not be a copy, scaled copy, or static slice of another layer.
- Put the veil over the outer orb halo edges while keeping the bright orb core and the `pulse` text clear box untouched. The explicit draw order must be recorded in the V17 owner.
- All cloud layers, including the veil, must have nonzero periodic drift that closes at frame 55. Drift speed must strictly increase with depth in the declared draw order. The three V16 layer names and depth order stay present; V17 must not remove or hide a required V16 layer.
- Every required layer must bind one lobe to each orb and keep the V16 lobe-tracking rule (lag at most 2 base px). V16's measured lag was 0.0000 base px; V17 must not exceed the V16 limit.
- The extra layer must add a visible contribution in every strip. An invisible or zero-opacity layer does not count.

### 5.3 Rework orbs as non-rigid light knots

For every orb in every strip (`descent`, `resume`, `pulse`):

- Remove the near-rigid single-turn rotation. Replace `rot = tw - 0.6 * sin(tw)` with non-rigid shape evolution where at least two angular harmonics advance at different phase rates, including at least one harmonic that does not share the main rotation direction. The orb must not read as one rotating template.
- Use at least four unequal angular harmonics (including orders above 3) plus a static or slowly evolving noise warp. The bright core must be an elongated, asymmetric light pocket, not a radial Gaussian disc.
- Warp the halo radius with the same irregular field. Break the outer halo into a soft plume or lobe instead of a clean radial falloff. Clip the halo with an irregular, cloud-aligned mask, never a clean ellipse.
- Replace the round orbiting spark with an elongated streak or irregular hot kernel that moves on a slow precessing ellipse or wandering path. Keep the white-hot highlight.
- Remove the uniform scale breathing or make the breathing shape-dependent so it cannot preserve a regular outline.
- Keep the V16 phase-0 quiet dip (about 62% light dip with eased shape motion) so the loop seam stays quiet. Keep the full orb halo (1.25 x `ORB_HALO_BASE`) inside the paired cloud core with margin at least 0.20 and excursion 0 on every frame.
- Keep the existing orb centers, tones, and bound cloud lobes unless a measured containment fix is required. Do not move orbs into the `pulse` text clear box.

### 5.4 Remove exact ellipses and circular masks

- Replace the mid-layer elliptical cloud light with an irregular cloud-aligned glow that uses the current frame phase. Reduce or remove the clean elliptical `pulse_boost`; if pulse needs a stronger glow to stay legible, shape it with the same irregular field and keep it outside the text clear box.
- Replace the circular near-layer orb protection mask with an irregular mask that follows the cloud erosion field and the orb's outer shape. It must not carve a clean circular hole.
- Replace the orb containment mask union of exact ellipses with a union of irregular bound-lobe contours. The containment rule stays the same: the union of the bound cloud lobes is the mask, and no layer may be subtracted from it to make a check pass.
- All masks must stay periodic over 55 frames and must not flash or chatter between frames.

### 5.5 Pulse orb fix

The `pulse` strip is the primary operator-visible failure. In addition to section 5.3:

- Give the four pulse orbs the weakest rigid motion: no full-turn spin, and no single shared angular phase. Their shape must change through unequal harmonic drift and diffusion veils rather than through rotation.
- Let the extra diffusion veil cross the outer halo edge of each pulse orb and move independently enough to hide the circular edge, without covering the bright core.
- Keep the invitation text stationary and crisp: "Explore the projects." and "Build with me." stay in place. No orb halo, veil, or mist patch enters `V16_TEXT_CLEAR`.
- Optional refinement: feather the text-clear cutoff with the cloud erosion field instead of the current rectangular distance mask, so no rectangular dark edge appears. If used, the clear box still protects the full text area and the halo rule still holds.

### 5.6 Preserve V16 identity

Do not change the following without separate operator approval recorded in this specification:

- navy background field, cyan and ember palette roles, hero blend, filament braid, junction flare placement, star field, and comet glint treatment;
- Fibonacci composition, 55-frame 50 ms cadence, 2048 px widths, strip heights, loop behavior, 64 shared colors, GIF delivery, and frame-1 PNG poster rule;
- README layout, copy, links, archive URLs, and media block order;
- any V16 byte, archive README, V16 catalog entry, or V16 floor record.

## 6. Cloud layers and compositing order

V17 keeps the V16 layer model and adds at least one diffusion veil. The required V16 layers stay:

1. `far`: broad, soft banks behind the filaments; smallest drift and lowest contrast.
2. `mid`: main cloud body around the filaments and orbs; carries paired cloud light and follows the orb traversal.
3. `near`: narrower wisps in front of filaments and outer halos; largest drift among the V16 layers.

The V17 owner must declare the full ordered layer list, for example:

```
far -> mid -> near -> veil
```

or place the veil between two existing layers. In every case:

- each layer has a separate field, seed, scale, opacity, color mix, drift, and draw order;
- every layer has nonzero drift that returns to frame 0 at frame 55;
- drift strictly increases with draw order (the V16 `far < mid < near` order remains true, and the veil follows the declared order);
- every layer adds visible contribution in every strip;
- every required layer binds a lobe to each orb and meets the 2 base px lag limit against the full owner path `orb center + offset + layer drift`;
- compositing order is background field, far clouds, filaments and junction pulses, mid clouds and cloud light, orb cores and halos, V17 diffusion veil(s), near wisps, text clear layer, and text. If the V17 owner places a veil after `near`, it must still leave the text and bright orb cores clear.

## 7. Containment, occlusion, and text

The V16 containment rules stay in force for every layer, including new veils:

- On every frame, every orb center and its full halo (1.25 x `ORB_HALO_BASE`) stays inside the paired cloud core. Cloud-field margin is at least 0.20 and maximum excursion is 0.
- The union of the bound cloud lobes for an orb is the containment mask. No layer is subtracted from that mask to make a check pass.
- On `pulse`, no orb halo, mist patch, or veil enters `V16_TEXT_CLEAR`.
- A near wisp or veil may pass over a filament and the outer edge of an orb halo. It must not cover the bright orb core or enter the clear text box.
- No layer may jump, flicker, flash, or change density from frame to frame faster than a cloud reads at 20 fps.

## 8. Seamless loop and strip handoffs

- Every layer field, orb shape, halo, mask, and drift repeats exactly after 55 frames. Frame 55 equals frame 0.
- Frame 54 to frame 0 must not show a shape jump, spike, or halo pop. The phase-0 quiet dip stays.
- The exit cloud and filament state of `descent` must lead into the entry state of `resume`. The exit state of `resume` must lead into the entry state of `pulse`. Keep the same cadence and palette roles at both handoffs.
- Do not freeze clouds, orbs, or veils at a strip boundary to hide a seam.

## 9. Technical floor and implementation boundaries

The V16 technical gate stays the minimum for V17 unless the operator approves a raised value in this document:

- Width 2048 px; `descent` 2048 x 674, `resume` 2048 x 905, `pulse` 2048 x 674.
- 55 frames at 50 ms, infinite loop, 64 shared colors.
- At most 3,000,000 bytes per GIF and 9,000,000 bytes for the three GIFs. V16 already uses 8,166,904 bytes total, so the V17 candidate has 833,096 bytes of total headroom. Extra layers and transforms must stay inside this budget, or the operator must approve a higher gate in a reviewed update to this specification.
- Each reduced-motion PNG equals frame 1 of its GIF.
- GIF remains the delivery format.

Implementation boundaries:

- Create a separate V17 renderer module (for example `scripts/render_v17_strips.py`) and a separate deterministic V17 cloud/orb owner module (for example `scripts/profile_cloud_motion_v17.py`). Do not edit accepted V16 renderer, V16 owner, or V16 bytes.
- When the V17 release is prepared, register the V17 renderer in `RENDERERS` in `scripts/profile_art_generator.py` and verify the rendered bytes against the pinned `v17` catalog digests. Do not change the `v16` renderer registration or expected digests.
- Put V17 layer constants, orb geometry, transforms, irregular mask helpers, and drift helpers in the V17 owner so the renderer and verifier use one source.
- Add V17 verifier checks and unit tests before committing any candidate art. Do not weaken any V15 or V16 check. Existing V16 tests must keep passing on V16 bytes.
- Candidate GIF and PNG bytes stay in a private workspace outside the public checkout until operator visual acceptance. Use the private Art Evolution Lab packet for review.
- Do not add a catalog entry, archive path, `quality_floor_v17` record, or README media path for `v17` before operator visual acceptance and the release sequence in section 11.

## 10. Automated checks before release

Run all existing V16 floor, scope, visual, generator, and provider tests first. Then run the new V17 checks on every strip and all 55 frames. The verifier must report the strip, frame, layer, orb, and measured value on failure. A check that looks at only one strip fails the specification.

1. **V16 regression:** `python -m unittest discover -s scripts -p "test_profile_v16_floor.py" -v` passes; V16 archive and working SHA-256 values match the V16 contract; `quality_floor_v16` and all earlier floor records are byte-identical; V16 bytes stay unchanged.
2. **Layer count and order:** the V17 owner declares at least the V16 `far`, `mid`, and `near` layers plus at least one extra diffusion veil layer, with separate seeds, scales, opacities, color mixes, and draw orders. Draw order is explicit and stable.
3. **Layer motion and visibility:** each layer has nonzero periodic drift, closes at frame 55, satisfies strict drift increase in draw order, and adds visible contribution in every strip.
4. **Orb tracking and phase lock:** every required layer binds a lobe to each orb; measured lobe lag against the full expected path is at most 2 base px on every frame; cloud light uses the current frame phase.
5. **Containment and text:** cloud containment minimum margin at least 0.20 with excursion 0; every orb halo stays inside its cloud core; no halo, mist patch, or veil enters `V16_TEXT_CLEAR` on `pulse`.
6. **No perfect circles or clean ellipses:** measure the actual decoded frame contours or deterministic mask fields for ambient mist patches, cloud bank silhouettes, each orb halo/core, the near orb-protection mask, and the mid cloud light. Each must fail a best-fit circle/ellipse residual gate and show at least three unequal angular lobes with meaningful higher-order harmonic content. The exact numeric thresholds are measured against V16 and frozen in `quality_floor_v17` at release acceptance; they must be stricter than the V16 measured baseline and may not be lowered later to make a candidate pass.
7. **No rigid orb rotation:** measure orb shape between frames after centroid and scale alignment. The best-fit rigid rotation over the 55-frame loop must be less than a half turn total (V16 performs about one full turn), and the de-rotated shape residual must show non-rigid shape change rather than a rotating template. Each orb must use at least two independent harmonic phase rates. Freeze the exact thresholds in `quality_floor_v17` at acceptance.
8. **Loop and handoff:** frame 55 equals frame 0; frame 54 to frame 0 shows no jump; the V16 handoff checks still pass.
9. **Technical floor:** dimensions, frame count, delay, palette, loop flag, poster equality, per-file byte cap, and total byte cap match section 9.
10. **Identity:** palette roles, copy, README media order, and `pulse` text stay unchanged. No V16 artifact changed.

Unit tests for the V17 owner and verifier must cover at least these cases:

- A pure circle or a clean ellipse mask fails the shape-irregularity check.
- A low-order two- or three-lobe shape with no noise warp fails the higher-order content check.
- A single rigid full-turn orb rotation fails the non-rigid rotation check.
- A static or zero-opacity veil layer fails.
- A wrong drift order (including a veil with drift not greater than the layer before it) fails.
- A lobe that stays at frame 0 fails when its orb moves more than 2 base px.
- An orb halo that leaves its cloud core or enters the `pulse` text clear box fails with the frame index.
- A frame-55 seam that does not equal frame 0 fails.
- A byte-budget overrun or wrong width fails.
- The V16 floor test suite still passes unchanged.

## 11. Review and release sequence

1. Land this specification on `main` under the work issue as a governance-only change. Do not render art before this step.
2. Add the V17 cloud/orb owner, renderer, verifier checks, and unit tests as separate source work. Show local tests pass. Do not change the catalog, archive, README, V16 bytes, or V16 floor records.
3. Render candidate strips in a private review workspace outside the public checkout. Do not publish candidate bytes.
4. Review in the private Art Evolution Lab at 15 FPS and at native 2048 px. Check display width at 1080p (1x) and 4K-equivalent (2x OS scaling), in light and dark GitHub themes, with reduced motion and mobile width. Record accepted attributes and rejected variants. Confirm that no perfect circles, clean ellipses, or rigid spinning orbs remain.
5. Obtain operator visual acceptance for the exact candidate bytes, identified by SHA-256 digests. Record the approval date and wording in the release record or issue. An agent, test, or green check cannot supply operator visual acceptance.
6. Release transaction: add and commit the approved working bytes under `assets/`, update `assets/profile-artwork-review.json` with the review record and a new `quality_floor_v17` key, and capture the immutable `v17` release with `python scripts/profile_release.py capture v17 --title "<title>"`. Keep the V16 archive, catalog entry, and floor records unchanged.
7. Run `python scripts/profile_release.py restore v17 --apply` and commit the README archive URLs and catalog selection. Keep scoped commits separate as required by `scripts/verify_profile_scope.py`: governance/specification, tooling/evaluator, and artwork/catalog/README changes stay in separate landing ranges.
8. Run `python scripts/profile_release.py verify --base <full default-branch SHA>`, land on `main` once checks pass, run `python scripts/verify_profile_visuals.py --live` from the landed commit, open the public profile to observe the result, and record the landed commit and observed result.
9. Back the mainline claim with `python scripts/provider_grounded_mainline.py --repository EndeavorEverlasting/EndeavorEverlasting --path <repo-path> --blob-sha <git blob sha> --head-sha <main commit sha>`.
10. Write the V17 floor-to-finish contract and add V17 floor tests. Those remain a separate governance/tooling change after acceptance.

Host checks that remain open in issue #53 and #58 stay separate from this source work. A green local check or a merged commit is not live proof.

## 12. Rejection criteria

Reject a V17 candidate when any of these is true:

- Any perfect background circle or clean elliptical glow remains visible in any strip.
- Any orb still reads as a spinning disc, especially a `pulse` orb.
- The orb-bound cloud masses still read as round discs or clean ellipses.
- A cloud layer, veil, or orb is static, invisible, or shares a field with another layer.
- Layer drift does not strictly increase with draw order, or a layer does not close at frame 55.
- Orb lobe tracking exceeds 2 base px, cloud containment margin falls below 0.20, or orbit excursion is not 0.
- Any orb halo, mist patch, or veil enters the `pulse` text clear box or covers the bright orb core.
- The loop jumps at frame 55 to frame 0 or at a strip boundary.
- The candidate looks softer, more banded, noisier, or less clear than V16, or loses the accepted navy/cyan/ember identity.
- Any V16 byte, archive README, catalog entry, README media path, floor record, or V16 gate changes.
- The palette, copy, layout, or identity changes without recorded operator approval.
- The byte gate is exceeded without a reviewed, operator-approved gate raise in this specification.
- The candidate bytes differ from the exact bytes the operator accepted.

## 13. Change control

- This specification is proposed until it lands on `main` and the operator accepts it. Record acceptance in this document or a later issue comment.
- Change these gates only by a reviewed update to this document. Do not weaken a gate to make a candidate pass.
- The `v01` through `v16` releases stay immutable. The next archive is `v17`, with its own floor contract and its own `quality_floor_v17` record added alongside (never replacing) the existing floor records.
- V16 remains the non-regression floor for V17. The V16 floor-to-finish contract and specification stay unchanged by this document.

## 14. Acceptance and realization record

- **Operator acceptance:** PENDING. No V17 candidate bytes exist yet.
- **Realized artifacts:** PENDING. No V17 renderer, owner, verifier, archive, or README change exists yet.
- **Known gaps carried from V16:** the `pulse` orbs still read like discs; perfect background mist circles and disc-like reveals around orb-bound cloud masses are visible; V17 must fix them under this specification.

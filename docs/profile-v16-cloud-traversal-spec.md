# Profile v16 cloud-traversal specification

**Status:** ACCEPTED AND REALIZED on 2026-12-22. The operator approved the
rendered V16 artwork on 2026-12-22, and it is live as catalog release `v16`
at main commit `f4a1b9bfabcc4d74d7b9f87fbbad2caaba3fb132`. The accepted floor
is pinned in [the v16 floor-to-finish contract](profile-v16-floor-to-finish.md);
the reusable process is in [the v16 floor-to-finish specification](profile-v16-floor-to-finish-spec.md).
This document keeps its original design requirements and adds the realization
record in section 13.
**Owner:** EndeavorEverlasting/EndeavorEverlasting.
**Target catalog id:** `v16` (immutable archive under
`assets/profile-releases/v16/`).
**Baseline:** accepted catalog `v15`, artwork title "V16 Convergence seam —
2048 px strips", pinned in
[the v15 floor-to-finish contract](profile-v15-floor-to-finish.md).
**Date:** 2026-12-20 (proposed); 2026-12-22 (accepted and realized).

## 1. Operator direction and goal

The V16 strips must make the background clouds track the orbs. The clouds
must move with the orb traversal in every animated strip. The clouds must use
more than one moving layer, so the scenery has more depth.

The accepted V15 identity stays. Do not change the navy field, cyan and ember
palette roles, filament braid, junction pulses, descending signal, Fibonacci
cadence, copy, or README layout.

## 2. Observed V15 baseline

- `scripts/render_profile_motion.py --v16` builds one cloud texture
  (`cloud_noise`) and one fixed dome field for the cloud banks. Neither field
  moves between frames.
- Each orb center uses `orb_state(name, index, phase)`. The function adds the
  orb's own offset path to `blob_state(blob, phase)`.
- The cloud light uses `blob_state(blob, 0.0)`. The lit cloud core stays at
  the frame-0 position while the orb and its blob move.
- `scripts/verify_profile_visuals.py::check_v16_containment()` checks every
  frame of all three strips. Every orb halo stays inside its cloud core. No
  orb halo enters the `pulse` text clear box.
- The V15 technical floor is 2048 px wide, 55 frames at 50 ms, 64 shared
  colors, at most 2,000,000 bytes per GIF and 6,000,000 bytes total, and a
  PNG poster equal to frame 1.

## 3. Terms

- **Orb traversal:** the full periodic path of one orb over the 55-frame loop.
  The phase is `frame / 55`. Frame 55 equals frame 0.
- **Cloud layer:** one separate cloud field with its own seed, scale,
  opacity, color mix, motion path, and draw order.
- **Orb-bound cloud lobe:** a cloud mass in a layer that moves with one orb's
  traversal on every frame. A lobe fixed at its frame-0 center is not bound.
- **Layer drift:** the extra periodic motion of one layer around its bound
  orb path. Drift must complete a whole number of cycles over the 55 frames.
- **Depth order:** far clouds sit behind the filaments. Mid clouds sit around
  the filaments and behind the orb cores. Near wisps sit in front of the
  filaments and the outer orb halos.

## 4. Required cloud layers

Each strip (`descent`, `resume`, `pulse`) must have at least three required
cloud layers:

1. `far`: broad, soft banks behind the filaments. It has the smallest drift
   and the lowest contrast.
2. `mid`: the main cloud body around the filaments and orbs. It carries the
   paired cloud light for each orb and uses the same orb traversal.
3. `near`: narrower wisps in front of the filaments and outer halos. It has
   the largest drift and adds foreground depth.

Rules for the layers:

- Each layer is a separate field. No layer is a copy, scaled copy, or static
  slice of another layer.
- Each layer has a nonzero periodic drift over the 55 frames and returns to
  its frame-0 state at frame 55.
- The drift speed increases with depth: `far < mid < near`. The measured
  mean drift in base pixels per loop must satisfy this order.
- Each layer has its own opacity and color mix. Every layer must add a visible
  contribution in every strip. An invisible layer does not count toward the
  three-layer minimum.
- More layers may be added if they keep the same order, loop, and gate rules.

## 5. Orb-following cloud motion

For each strip `s` and orb `i`, let `o(s, i, phase)` be the existing periodic
orb center from `orb_state()`.

- Every required layer must contain at least one cloud lobe bound to each orb.
- A bound lobe has a center path:

  ```
  lobe_center(layer, orb, phase) = o(s, i, phase) + offset(layer, orb)
                                   + drift(layer, phase) - drift(layer, 0)
  ```

  `offset` is a constant in base pixels. `drift` is periodic over the loop.
- The lobe center must track the orb path on every frame. The maximum lag
  between the measured lobe center and the full expected path
  `lobe_center(layer, orb, phase)` is 2 base pixels (8.5 px at 2048 px wide).
  The full expected path includes the orb center, the constant offset, and
  the layer drift term. Comparing only to `o(s, i, phase) + offset` without
  layer drift fails the check. A lobe that stays at frame-0 while the orb
  moves past 2 base pixels fails.
- The mid layer must carry the cloud light for the paired orb. The cloud light
  uses the same phase as the orb. Evaluating the cloud light at phase 0 for
  all frames is a defect.
- Far and near layers must follow the same orb paths with their own offsets
  and drift. They must not move in the opposite direction of their paired orb
  across most of the loop.
- Clouds must move smoothly. No layer may jump, flicker, flash, or change
  density from frame to frame faster than a cloud reads at 20 fps.

## 6. Containment, occlusion, and text

The V15 containment rules stay in force for the new layers:

- On every frame, every orb center and its full halo (1.25 x `ORB_HALO_BASE`)
  stays inside the paired cloud core. The cloud-field margin is at least 0.20.
  The maximum excursion is 0.
- The union of the cloud lobes for an orb is the containment mask. Do not
  subtract another layer from that mask to make a check pass.
- On `pulse`, no orb halo enters `V16_TEXT_CLEAR`, the clear box around the
  invitation text. The text stays stationary and readable.
- A near wisp may pass over a filament and the outer edge of an orb halo. It
  must not cover the bright orb core or enter the clear text box.
- The compositing order is: background field, far clouds, filaments and
  junction pulses, mid clouds and cloud light, orb cores and halos, near
  wisps, text clear layer and text.

## 7. Seamless loop and strip handoffs

- Every layer and every orb path repeats exactly after 55 frames. Frame 55
  equals frame 0 for the cloud field, light, halo, and drift.
- The exit cloud and filament state of `descent` must lead into the entry
  state of `resume`. The exit state of `resume` must lead into the entry
  state of `pulse`. The handoff keeps the same cadence and palette roles.
- Do not freeze clouds at a strip boundary to hide a seam.

## 8. Technical floor and implementation paths

V16 keeps the V15 technical gate unless the operator approves a new value in
this document:

- Width 2048 px. Exact sizes: `descent` 2048 x 674, `resume` 2048 x 905,
  `pulse` 2048 x 674.
- 55 frames at 50 ms, infinite loop, 64 shared colors.
- At most 3,000,000 bytes per GIF and 9,000,000 bytes for the three GIFs.
  Operator approval 2026-12-22: the V16 gate moves from the V15 2 MB / 6 MB
  values to 3 MB / 9 MB so the clouds can use several soft diffusion layers
  with real depth. The accepted V15 floor and its archives stay unchanged.
- The reduced-motion PNG poster equals frame 1 of its GIF.
- GIF remains the delivery format.

Implementation boundaries:

- Keep the V15 renderer output and release `v15` bytes unchanged. Add the V16
  renderer as a separate entry point, for example
  `scripts/render_v16_strips.py`.
- Put the cloud layer constants and orb path helpers in one deterministic
  owner module. The renderer and verifier must call the same owner.
- Add the V16 verifier and its tests before committing any candidate art. Put
  the new checks in `scripts/verify_profile_visuals.py` or a dedicated owner
  module with unit tests. Do not weaken the V15 checks.
- Do not commit candidate GIF or PNG bytes to public Git before operator
  visual acceptance. Use the private Art Evolution Lab packet for review.
- Do not add a catalog entry, archive path, or README media path for `v16`
  before operator visual acceptance.

## 9. Automated checks before release

Run these checks on every strip and all 55 frames:

1. **Layer count and order:** at least `far`, `mid`, and `near` exist with
   separate seeds, scale, opacity, color mix, and draw order.
2. **Layer motion:** each layer has nonzero periodic drift, returns at frame
   55, and satisfies `far < mid < near` drift speed.
3. **Layer visibility:** each layer adds a visible contribution in every
   strip. A hidden or zero-opacity layer fails.
4. **Orb tracking:** each orb has a bound lobe in every required layer. The
   measured lobe center compares to the full expected
   `lobe_center(layer, orb, phase)` path, including the layer drift term.
   The lag is at most 2 base pixels on every frame.
5. **Phase lock:** the cloud light for each orb uses the current frame phase.
6. **Containment:** maximum cloud excursion is 0 and minimum cloud margin is
   at least 0.20 for every orb on every frame.
7. **Text clear zone:** no orb halo enters `V16_TEXT_CLEAR` on `pulse`.
8. **Loop:** frame 55 equals frame 0. Frame 54 to frame 0 has no jump.
9. **Technical floor:** dimensions, frame count, delay, palette, byte budget,
   loop flag, and poster equality match section 8.
10. **V15 regression:** the existing V15 checks still pass on the V15
    artwork. The V15 archive and catalog entry stay unchanged.

The verifier must report the strip, frame, layer, orb, and measured value on
failure. A check that looks at only one strip fails the specification.

Unit tests must cover at least these cases:

- A lobe that stays at frame-0 center fails when its orb moves more than
  2 base pixels.
- A measured lobe center that matches `o(s, i, phase) + offset` but omits
  the layer drift term fails when the drift moves the center more than
  2 base pixels.
- A static layer or a zero-opacity layer fails.
- A wrong drift order (`near <= far`) fails.
- A frame-55 seam that does not equal frame 0 fails.
- One-frame orb escape from the cloud core fails with the frame index.
- Entry into the text clear box fails.
- A wrong image width fails.

## 10. Review and release sequence

1. Land this specification on `main` under the work issue. No art is rendered
   before this step.
2. Add the deterministic cloud/orb owner, verifier checks, and unit tests as
   separate source work. Show the local tests pass. No catalog change.
3. Render candidate strips in a private review workspace. Do not publish
   candidate bytes.
4. Review in the private Art Evolution Lab at 15 FPS and at native 2048 px.
   Check display width at 1080p (1x) and 4K-equivalent (2x OS scaling), in
   light and dark GitHub themes. Record accepted attributes and rejected
   variants.
5. Obtain operator visual acceptance for the candidate.
6. Add the immutable `v16` archive, catalog entry, and README media paths in
   separate scoped commits under the work issue.
7. Run `python scripts/profile_release.py verify --base <full main SHA>`,
   land on `main`, run `python scripts/verify_profile_visuals.py --live`, and
   open the public profile to observe light theme, dark theme, reduced motion,
   and mobile width. Record the landed commit and the observed result.
8. Back the mainline claim with
   `python scripts/provider_grounded_mainline.py`.

Host checks that remain open in issue #53 (fresh Appearance readback and the
full render matrix) stay separate from this source work. A green local check
or a merged commit is not live proof.

## 11. Rejection criteria

Reject a candidate when any of these is true:

- A cloud layer is static or invisible.
- The cloud motion does not follow the orb traversal, or the cloud light stays
  at frame 0.
- The orb-tracking check compares only to the orb center and offset, without
  the layer drift term.
- An orb halo leaves its cloud core or enters the clear text box.
- The loop jumps at the strip boundary.
- The strips look softer, more banded, or less clear than V15.
- A V15 byte, catalog entry, or README path changes.
- The palette, copy, layout, or identity changes without operator approval.

## 12. Change control

- This specification is proposed until it lands on `main` and the operator
  accepts it. Record acceptance in this document or a later issue comment.
- Change these gates only by a reviewed update to this document. Do not
  weaken a gate to make a candidate pass.
- The v01 through v15 releases stay immutable. The next archive is `v16`.
- V16 was accepted and published on 2026-12-22. Its floor-to-finish contract
  is [profile-v16-floor-to-finish.md](profile-v16-floor-to-finish.md), and its
  reusable process specification is
  [profile-v16-floor-to-finish-spec.md](profile-v16-floor-to-finish-spec.md).
  See section 13.

## 13. Acceptance and realization (2026-12-22)

- **Operator acceptance:** the operator approved the rendered V16 layered cloud
  strips and irregular light-knot orbs on 2026-12-22 ("those are visuals I can
  deploy") and confirmed the released result as the accepted floor on the same
  day. The operator also asked that the floor never regress and noted one
  visual tweak for the next release: the third strip (`pulse`) orbs still read
  like discs.
- **Gate change:** the 3 MB per GIF / 9 MB total gate in section 8 was approved
  by the operator on 2026-12-22. The accepted v15 floor (2 MB / 6 MB) and its
  archive stay unchanged.
- **Realized artifacts:** the deterministic cloud and orb owner is
  `scripts/profile_cloud_motion.py`; the separate renderer is
  `scripts/render_v16_strips.py`, reusing helpers from the reviewed
  `scripts/render_profile_motion.py`; the verifier is
  `scripts/verify_profile_visuals.py`; the reusable generator is
  `scripts/profile_art_generator.py`; the accepted floor and process are the
  v16 floor-to-finish contract and specification.
- **Measured results on the delivered bytes:** three layers (`far`, `mid`,
  `near`) in draw order; drift speeds 5.67, 14.17, and 22.09 base px per loop;
  maximum orb-tracking lobe lag 0.0000 base px over 3 strips x 55 frames; cloud
  containment minimum margin 0.5773 on every strip; orb containment margins
  descent 0.8614, resume 0.9083, pulse 0.8994 with maximum excursion 0; GIF
  sizes descent 2,611,458, resume 2,882,702, pulse 2,672,744 bytes, total
  8,166,904 bytes; 55 frames at 50 ms and 64 colors on all three strips.
- **Realized cloud and orb treatment:** layered diffusion clouds (haze, body,
  core) with fractal dome banks and bridge domes in the haze and body layers;
  orbs as wobbled bright light knots with a white-hot spark and plume; glints
  as tapered comet lenses; junction flares as wobbled blooms peaking mid-loop;
  orb and glint light dipping about 62% at phase 0 with ease-off shape motion;
  64-color palette sampling unchanged.
- **Release record:** working bytes captured as catalog `v16` (title "V16
  orbiting cloud drift and light knots — 2048 px strips") in commit `c76980f`,
  selected from immutable archive URLs in commit `f4a1b9b`, live-observed with
  `scripts/verify_profile_visuals.py --live`, and backed by
  `scripts/provider_grounded_mainline.py`.
- **Known gap for v17:** the `pulse` orb shape stays as accepted in v16. A fix
  needs its own v17 specification starting from the v16 floor; it must never
  modify v16 bytes or lower a v16 gate.

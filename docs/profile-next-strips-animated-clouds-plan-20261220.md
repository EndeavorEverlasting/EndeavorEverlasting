# Plan: next profile release with 2048 px strips and animated clouds

Date: 2026-12-20. Status: proposed; no artwork implementation in this change.
Depends on `docs/profile-strip-resolution-and-cloud-motion-spec.md`.
Owner: this repository. Catalog id and title are chosen by the owner; the
current catalog id `v14` already carries artwork titled "V15 Convergence
seam", so pick the next catalog id explicitly rather than reusing names.

## Inputs observed

- Live profile README (`origin/main` `85fe3d7`) uses the `v14` catalog assets:
  `hero.png` 2200 x 715; `stitch-descent.gif` 480 x 158;
  `stitch-resume.gif` 480 x 212; `stitch-pulse.gif` 480 x 158, all shown at
  `width="100%"`.
- `scripts/render_v15_convergence.py` produces the 480 px, 55-frame, 20 fps,
  low-color GIFs under 83,000 bytes each; verifier caps are 250,000 bytes per
  GIF and 500,000 bytes aggregate.
- Operator screenshots show: coarse, dithered strips beside a sharp hero;
  worse softness on 1080p; and an orb outside the cloud mass in the `pulse`
  strip ("Explore the projects. Build with me.").
- Operator direction: account for 4K screens; animate the clouds so orbs stay
  inside them; keep the existing identity; write the spec first to stop the
  repeated rediscovery.

## Goals

1. Render all three strips at 2048 px wide (2048 x 674 and 2048 x 904) from
   the procedural source, with crisp edges and text on 1080p and 4K displays.
2. Animate cloud layers (three depths, seamless loop) and keep every orb
   inside the cloud field and outside the text clear zone in every frame.
3. Keep the approved ontology, palette roles, copy, loop cadence and reduced
   motion poster path.
4. Make each gate objective: dimensions, bytes, frames, containment, seams,
   light/dark live observation.

## Non-goals

- No README prose, project link, or hero redesign.
- No change to existing releases `v01`-`v14`.
- No format switch away from GIF without live proof; no palette-only trick
  that keeps the blur.
- No new comparator: use the Art Evolution Lab.

## Phases

### Phase 0 - Baseline and decision packet (docs only)

- Record the current live SHA and asset table in the review packet.
- Measure actual README column width on the public profile at desktop and
  mobile, and capture 1x and 2x display renders of the current strips.
- Owner chooses: next catalog id, next release title, final GIF budget
  (provisional: <= 2 MB each, <= 5 MB total), and whether `pulse` text stays
  over animated clouds with a clear zone.

### Phase 1 - Verifier and spec gates in source

- Add new constants for the next catalog version: strip dimensions
  (2048 px wide), frame cadence, byte budget, cloud/orb containment mode.
- Implement the deterministic containment check from the spec. Keep old
  releases verifying with their old rules.
- Add unit tests with a synthetic cloud mask and orb path: inside passes,
  one-frame excursion fails, text-zone entry fails, wrong width fails.
- Update the stale renderer docstring ("21 frames x 130 ms") to match the
  actual cadence.

### Phase 2 - High-resolution renderer

- Add a new render script (for example `scripts/render_v16_strips.py`); do
  not overwrite the approved `v14` assets or silently change the old script's
  output.
- Parameterize canvas width, supersample, coordinates, text metrics, glow
  radii and orb halo with the canvas scale. Render at 2048 px wide; use
  Lanczos downsample from a supersampled canvas; render text at final size.
- Add periodic cloud layers: far/mid/near fbm fields with separate drift,
  opacity, scale and depth ordering. Clouds loop seamlessly over the frame
  count.
- Fit a shared palette over all frames; use up to 256 colors; keep dark
  gradients smooth and avoid visible dither speckle. Keep unchanged regions
  transparent between frames to reduce bytes.
- Keep 55 frames x 50 ms (or the owner-approved cadence), infinite loop;
  export the matching 2048 px static PNG poster.

### Phase 3 - Orb containment and seams

- Define deterministic orb splines per strip inside the cloud core with
  halo margin; include the `pulse` orb near the invitation text.
- Composite order: far clouds -> far orb -> filaments -> mid orbs/ribbons ->
  near cloud wisps -> text clear layer -> invitation text.
- Verify seams: exit cloud/filament state of `descent` matches `resume`
  entry; `resume` exit matches `pulse` entry.
- Run the containment verifier on all frames of all three strips until
  maximum excursion is zero.

### Phase 4 - Review

- Build the private Art Evolution Lab comparison (15 FPS preview and true
  playback) against the current `v14` strips and hero.
- Inspect at 2048 px native and at 1080p and 4K-equivalent display widths.
  Check cloud motion reads as clouds, orbs stay contained, text is readable,
  and strips are not softer than `hero.png`.
- Present the candidate, metrics and captures to the operator for visual
  acceptance. Record rejected variants and accepted attributes for the next
  cycle.

### Phase 5 - Release, land, live-observe

- Create the new immutable release folder and catalog entry; update README
  paths and reduced-motion sources to the new assets.
- Run `python scripts/profile_release.py verify --base <origin/main SHA>`
  from a clean candidate commit, and the new tests.
- Open the PR with the exact base/candidate SHA, file table, containment
  report and review captures. Merge under the existing owner authority after
  approval, then run `python scripts/verify_profile_visuals.py --live` and
  inspect the public profile in light and dark themes.
- Report the merged commit, public URL and observed result.

## Rollback

The previous `v14` folder and catalog entry remain unchanged. Revert the
README paths and catalog entry in one commit to restore the prior profile.

## Verification commands (planned)

```sh
python scripts/profile_release.py status --history
python scripts/profile_release.py verify --base <origin/main SHA>
python -m unittest scripts.test_profile_visuals scripts.test_profile_releases scripts.test_profile_scope
```

Add the new containment tests beside the existing visual tests and run them
with the same command.

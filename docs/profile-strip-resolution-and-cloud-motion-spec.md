# Profile animation strips: resolution and cloud/orb containment spec

Date: 2026-12-20. Status: proposed specification for the next profile release.
Owner: this repository (`EndeavorEverlasting/EndeavorEverlasting`). MoonWake
coordinates only; it does not own profile artwork.

This spec removes the friction seen across a long, compacted working thread.
It records facts from the live provider and checked-in sources, not memory.

## 1. Observed baseline (origin/main `85fe3d7`)

README points to the catalog release `v14` (catalog title "V15 Convergence
seam", `active: {id: "v14", archive: true}`) under
`assets/profile-releases/v14/assets/`:

| Asset | Dimensions | Role in README |
| --- | --- | --- |
| `hero.png` | 2200 x 715 | Static hero, `width="100%"` |
| `stitch-descent.gif` / `.png` | 480 x 158 | First strip below the hero |
| `stitch-resume.gif` / `.png` | 480 x 212 | Strip after the intro text |
| `stitch-pulse.gif` / `.png` | 480 x 158 | "Explore the projects. Build with me." link strip |

Renderer `scripts/render_v15_convergence.py`:

- Draws strips at 480 px wide with internal supersample `SS = 3`.
- Saves 55 frames at `duration=50` (20 fps, 2.75 s loop), starting at 64
  colors and stepping down to 32, with Floyd-Steinberg dithering and target
  under 83,000 bytes each.
- The renderer docstring still says "21 frames x 130 ms". The verifier
  (`scripts/verify_profile_visuals.py`: `SMOOTH_FRAME_COUNT = 55`,
  `SMOOTH_FRAME_MS = 50`) is authoritative. Resolve that mismatch.

Verifier budgets: `MAX_GIF_BYTES = 250_000` per GIF and
`V13_AGGREGATE_BYTES = 500_000` for the motion set.

Rendering path: GitHub renders each strip as `<img width="100%">` in the
profile README column (about 900-1012 CSS px at desktop widths). A 480 px GIF
is therefore upscaled about 2x on a 1x display and about 4x on a 2x display
(4K laptop at 150-200% scaling, or a 4K screen at 2x). This is the direct
cause of the soft, coarse, "1990s GIF" look in the operator's screenshots.
The hero already has 2200 px of source width and stays crisp beside them.

The operator's screenshots also show an orb leaving the cloud mass in the
`pulse` strip ("Explore the projects. Build with me."). The screenshots are
chat attachments re-encoded or resized by the client; use them for direction,
not for pixel measurements.

## 2. Rules that remove the friction

1. **Read the owner's live facts first.** Use the provider README, catalog
   JSON, and actual file metadata (`file`, Pillow) before planning. Do not
   trust a commit title, a docstring, or a screenshot for sizes or cadence.
   The catalog id `v14` carries artwork titled "V15", so always cite catalog
   id + title + source commit together.
2. **Use the Art Evolution Lab for comparisons.** For V14-versus-next review,
   use `assets/profile-prototypes/art-evolution-comparison-20261213/` and its
   private `build_compare.py`; do not build another comparator.
3. **Keep review and release cadence separate.** The operator prefers 15 FPS
   for review previews. That is not an automatic public-release cadence. The
   release cadence is the one the verifier enforces for that catalog version.
4. **One writer per branch and worktree.** Start from a fresh fetch of
   `origin/main` in a new worktree. Never edit the `-v14`, `-v15` or live
   worktrees. Leave the working tree clean before verification.
5. **Preserve immutable releases.** Never overwrite `v01`-`v14` assets. A new
   candidate goes in a new release path and catalog entry only after visual
   acceptance.
6. **Keep private material out of Git.** Reference images, masks, raw review
   packets, and full conversations stay outside the public repository.
7. **State dimensions are separate.** `DRAFT`, `TESTED`,
   `VISUALLY_ACCEPTED`, `PUBLISHED`, and `LIVE_OBSERVED` are not one status.
   A pushed branch or a green PR is not a live profile change.
8. **Measure, do not ask.** Run the verifier and capture display-size evidence
   yourself. Ask the operator only for aesthetic acceptance or a real
   authority boundary.
9. **Preserve unrequested design.** Keep the composition, palette roles, copy
   and ontology (navy field, cyan and ember filaments, needle-and-seam braid,
   descending signal, Fibonacci cadence). Animating clouds must not become a
   redesign of the hero or the strips.

## 3. Resolution requirements

### 3.1 Master size

The strips are shown in a column up to about 1012 CSS px wide. Plan for a
device pixel ratio up to 2 on desktop and 3 on mobile:

- Maximum desktop device width = 1012 x 2 = 2024 device px.
- Mobile = about 360 x 3 = 1080 device px.

Therefore every new strip master must be **2048 px wide**. Keep the current
aspect ratios:

- 480 x 158 -> **2048 x 674**
- 480 x 212 -> **2048 x 904**

The static reduced-motion `.png` poster for each strip must be the same
dimensions as its GIF. Do not upscale a 480 px render. Re-render the
procedural scene at 2048 px wide (scale `SS` and every coordinate, radius and
text metric with the canvas) and downsample from the supersampled canvas with
Lanczos. Keep text as real glyph rendering at final size, never scaled from
the 480 px frame.

### 3.2 Edge integrity

- Filament strands, cloud edges and text must be anti-aliased at the final
  2048 px canvas. No Gaussian blur larger than needed for glow.
- Avoid sub-pixel noise that shimmers between frames at 2048 px.
- A frame viewed at 2048 px native must show clean edges; at 1012 CSS px
  (1x) and with a 2x browser/OS scale it must remain clean.
- Verify against `hero.png` at the same display width. The strips must not be
  visibly coarser than the hero.

### 3.3 GIF palette and tone

GIF has a 256-color limit. The old 32-64 color adaptive palette plus
dithering produces the banded, dithered look seen on 1080p.

- Fit one shared palette to the whole loop (sample all frames), not only the
  first still.
- Use up to 256 colors where the budget allows. Keep the navy gradients
  smooth; use dithering only where it reduces banding without adding visible
  speckle.
- Keep the visual quality gate (clean frames, no flicker, no flash between
  frames, smooth loop). Do not hide size problems by dropping colors or
  resolution silently.
- GIF stays the delivery format because the repository already chose GIF for
  reliable GitHub and Android rendering (`2fca720`). Do not switch to
  animated WebP/AVIF/APNG without a live GitHub light/dark proof that it
  renders.

### 3.4 Size budget

At 2048 px the old 250 kB per-GIF / 500 kB aggregate budget cannot hold the
image. The resolution is the requirement; the budget must be re-derived for
the next release:

- Measure actual bytes for each 2048 px strip.
- Record a new explicit per-GIF and aggregate gate in
  `scripts/verify_profile_visuals.py` for the new catalog version, with
  operator-visible values. Provisional planning limit: each GIF <= 2 MB and
  aggregate <= 5 MB, provided the live profile still loads and animates
  normally.
- If that limit is exceeded, reduce frame count or improve frame-diff
  encoding first. Do not drop below 1920 px wide.
- Optimize by transparent unchanged regions and a shared palette; keep the
  loop duration and smooth frame timing.

## 4. Animated clouds and orb containment

The clouds and orbs are one scene. An orb that drifts over empty navy or
outside the cloud mass is a defect, as seen in the `pulse` screenshot.

### 4.1 Cloud field

- Define a cloud density field `C(x, y, t)` from layered fractal noise with
  at least three depth layers (far, mid, near). Each layer has its own
  drift speed, scale, opacity and color mix.
- Cloud motion must loop seamlessly over the GIF period. Use periodic
  coordinates or cross-faded tiles so frame 55 meets frame 1 with no jump.
- Clouds drift slowly enough to read as clouds, not smoke or TV noise.
- Keep the far field behind filaments, the mid field around them, and the
  near wisps in front where occlusion adds depth.

### 4.2 Orb constraints

- Each orb follows a deterministic periodic spline (Fibonacci cadence,
  consistent across strips). Its center and its full halo radius must stay
  inside the cloud core region: `C(x, y, t) >= C_min`, with a safety margin
  of at least 1.25 x halo radius.
- The orb may be partly occluded by a near cloud layer, but its bright core
  must never paint outside the cloud shape, and it must not cross the clear
  zone reserved for the centered invitation text.
- Clouds move with the orbs so containment holds in every frame. Do not
  freeze clouds and slide orbs over a static image.
- Keep entry and exit handoffs: the exit state of `descent` leads into the
  entry of `resume`, and `resume` leads into `pulse`. Clouds and filaments
  must meet across the strip boundary (the hero-bottom blend is already used
  by `descent`).

### 4.3 Automated containment check

Add a deterministic verifier (in `scripts/verify_profile_visuals.py` or a
dedicated owner module) that, for every frame of every strip:

1. Computes the cloud mask from the same field used by the renderer, or from
   the rendered cloud layer before orb compositing (keep that layer as a
   render artifact or deterministic seed).
2. Erodes the mask by the orb halo radius plus margin.
3. Checks every orb center is inside the eroded mask and every orb pixel is
   inside the cloud mask (occlusion by near layers excluded by design).
4. Fails with the frame index, strip name, and maximum excursion pixel.
5. Checks the clear text box has no orb pixels and contrast stays readable.
6. Checks dimensions (2048 px wide), frame count, delay, loop flag, and that
   the reduced-motion PNG equals frame 1.

A check that only looks at one strip is insufficient. Run it on `descent`,
`resume`, and `pulse`.

## 5. Acceptance evidence for the next release

Record all of these in the review packet or PR:

- Exact base `origin/main` SHA and candidate SHA.
- `python scripts/profile_release.py verify --base <base-sha>` result.
- Actual file table (dimensions, frames, frame delay, bytes, palette size)
  for every GIF and PNG in the new release.
- Containment report per strip: minimum cloud margin, maximum excursion = 0,
  text-clear-zone result.
- Review captures from Art Evolution Lab at 15 FPS and native 2048 px;
  display-width captures at 1080p (1x) and 4K-equivalent (2x OS scaling) of
  the rendered public profile.
- Live profile observation after landing: light and dark GitHub themes,
  reduced-motion poster, mobile width.

## 6. Out of scope

- Changing README prose, project links, or the selection table.
- Rewriting hero composition or replacing the approved cosmic palette.
- Replacing GIF with a new format without live provider proof.
- Touching any existing catalog release.

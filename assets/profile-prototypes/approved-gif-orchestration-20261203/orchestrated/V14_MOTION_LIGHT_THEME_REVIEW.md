# V14 motion + light-theme correction — REVIEW ONLY

**Owner:** `EndeavorEverlasting/EndeavorEverlasting`. **Live release:** V13 unchanged. This package does not authorize changing the public README, account settings, or immutable V11–V13 releases.

## Verified defect in the published V13 export path

`production_export_v13.py` loads **six original frames** per approved scene and pads them to **21 frames at 130 ms** by repeating each keyframe. The only real transition is a two-frame return blend. It also changes a nearly invisible marker pixel to keep ostensibly different encoded frames. Passing timing and 21-frame assertions did not establish smooth movement. V13 additionally exposes one very dark image treatment in both GitHub themes, while the brighter cosmic banner and light-mode white page need a theme-aware presentation.

## Preserve—do not redraw

- Source SHA-pinned Convergence Spine, Nebula Relay, and Orbit Nexus; original scene interiors and cosmic density.
- Top-down energy transfer and geometry-aligned seam bands; blue/cyan and ember/orange color identity, galaxies, clouds, optical detail, and CTA text.
- Approved V11 quality floor, original V12 banner, and immutable source/release archives. Do not substitute generic circles, simple lines, doodles, or new stock imagery.
- Profile README's existing copy, section order, links, and reduced-motion behavior.

## Candidate implementation

`production_export_v14.py` is a **non-publishing preview tool**, based on the V13 source-lock and bridge functions. It creates **34 Fibonacci frames at 40 ms (25 fps; 1.36-second continuous loop)** by computing forward/backward Farnebäck optical flow between each neighboring pair of the six original frames, including wraparound. It warps both source images toward the intermediate timestamp and blends them. It does not hold repeated frames or add fake marker pixels.

The exporter builds both **dark** (approved interior color treatment) and **light** (ice-white voids with blue/copper rendered as visible colored filaments) variants, including the two-line Orbit Nexus CTA with contrasting typography. It writes three animated GIFs and three GIF-derived PNG stills per theme plus `v14-review-manifest.json` with actual decoded frame uniqueness, motion deltas, luminance, byte sizes, and SHA-256 values. The per-GIF **250,000-byte cap remains binding**; `--allow-oversize-review` can generate a visual test candidate but **cannot authorize release**.

## Host certification

From the repository root, on a machine with approved-source binary files:

```sh
python -m pip install 'Pillow>=11,<14' 'numpy>=1.26,<3' 'scipy>=1.11,<2' 'opencv-python-headless>=4.8,<5'
python -m unittest discover -s assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated -p test_production_export_v14.py -v
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/production_export_v14.py --output /tmp/profile-v14-review --allow-oversize-review
```

On Windows replace `/tmp/profile-v14-review` with a disposable local review directory. Do not commit generated previews as an approved release. If a release candidate is under budget, re-run **without** `--allow-oversize-review` to confirm the hard export gate.

## Acceptance gates required before publication

1. **Actual movement:** Decode the exported GIFs—not merely source frames—and verify 34 frames, exactly 40 ms each, 0 infinite loop, at least 90% unique visible frames, nonzero differences at every adjacent pair, and no artificial pixel markers. The source hashes and provenance must match.
2. **Temporal appearance:** Inspect **played motion** at desktop and 255 px mobile widths. Reject wobbling geometry, optical-flow warping, ghosted filaments, discontinuous speed, palette shimmer, abrupt loop resets, or stationary-image illusions even if numeric gates pass. The halo must physically travel down the original cosmic network.
3. **Page integration:** Compare in GitHub light and dark theme alongside the **actual approved banner**, not isolated against black. Light mode must have a meaningfully luminous stage with legible blue/copper energy and no hard near-black rectangular cutouts; dark mode retains the rich cosmic void. Inspect all three transitions and the footer's repository invitation.
4. **Accessibility:** Light/dark animated versions must pair with corresponding first-frame PNG fallbacks for reduced motion. Baked CTA must remain readable at 255 px. Test actual browser behavior where GitHub theme differs from OS preference; media-query selection can vary with GitHub's renderer.
5. **Performance:** Keep source-locked scene geometry, seam equivalence across every frame, no quality-floor regression, **≤250 kB per GIF** unless operator approves a separate explicit budget decision, valid first-frame PNGs, and sensible mobile load.
6. **Integration:** Following operator visual acceptance, create an immutable **V14** release, use GitHub-supported `<picture>` color-scheme sources and reduced-motion sources in a **separately reviewed** README change, run existing scope and visual gates on the exact candidate and host, merge with head SHA protection, then visually inspect the live GitHub profile. Do not claim staged artwork is published.

## Evidence at handoff

- **Observed repository cause:** V13 source reveals six repeated phases, two blended return frames, and marker-pixel variation.
- **Synthetic proof:** Six Python motion/contrast regression tests passed locally on a corresponding optical-flow prototype. This does **not** certify the real approved-source render.
- **V14 source and tests:** Committed only on `profile/v14-smooth-light-theme-review`; binaries and true GitHub in-browser visual review remain unexecuted here because approved-source GIF bytes are not available in this execution container.
- **Release:** V13 public README and archived assets remain unchanged. A branch, test file, or PR must not be presented as a released visual improvement.

Avoid optimizing an animation into technically distinct but visually static frames to satisfy a 250 kB budget. Quality and budget are separate constraints; report conflict instead of silently reducing real motion.

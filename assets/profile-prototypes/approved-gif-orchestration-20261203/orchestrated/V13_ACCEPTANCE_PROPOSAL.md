# V13 acceptance proposal — Mapping A

This review-only package proposes versioned acceptance criteria for the next artwork release. It does not change the active release, the README, the V12 archive, the V11 quality floor, or any evaluator.

## What is preserved

- Original approved GIF interiors and their exact hashes.
- The immutable V12 UNIVERSAL banner bytes and the merged nonredundant README headline.
- `assets/profile-artwork-review.json#quality_floor` byte for byte. Its V11 measurements continue to govern v01–v12.
- The narrow prototype-path scope rule and the quality-floor immutability guard.

## What is proposed

`v13-acceptance-proposal.json` separates requirements into two groups:

1. **Universal gates** that must hold for any future artwork release: source locks, V12 banner lock, per-file 250,000-byte GIF cap, 21 frames at 130 ms, infinite loop, matching PNG fallback, exact decoded seam equality across all phases, baked readable closing CTA, and the repository invitation link.
2. **V13-specific aesthetic measurements** derived from the approved artwork itself, with explicit baselines and tolerances. The V11 density, footer-glint and aggregate-budget measurements are identified as V11-specific and are not silently changed: they stay in the untouched V11 block.

Evaluator work, if authorized, must add a separate versioned block keyed to `v13` and select it by active release id. That evaluator change belongs in its own commit, never bundled with artwork or README changes.

## Candidate evidence

- Slot mapping: Convergence Spine → Nebula Relay → Orbit Nexus.
- 48-color shared MAXCOVERAGE palette, no dithering; six approved phases held across 21 frames with a two-frame smooth return crossfade. A single dark marker pixel inside the already-adapted edge band keeps held frames distinct without touching scene interiors or seam rows.
- 21 × 130 ms; GIF sizes 142,425 / 167,100 / 138,882 bytes; aggregate 448,407 bytes.
- Zero RGB difference at both joins across every phase combination and at each loop seam.
- Baked two-line CTA in the closing GIF and its PNG, bright-pixel fraction 0.126 in both; page preview shows no wrapping at 255 px.
- `production_export_v13.py` reproduces the exact candidate hashes from the verified sources.

## Status

PROPOSAL ONLY. No release capture, merge or live publication is claimed. The strongest complete-page candidate is staged under `v13_candidate/` for final artistic and release-policy approval.

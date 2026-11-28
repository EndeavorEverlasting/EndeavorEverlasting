# Avatar Studio — generation and acceptance specification

Status: design candidate; implementation and visual approval pending. Tracking: #24. Scope: strengthen existing offline tooling before operator-directed generation. No new artwork, public profile release, or account mutation is authorized by this specification.

## Authority and privacy

Follow AGENTS.md and the existing independent revision authority contract. The public repository owns generic tools, schemas, tests and release safeguards only. Private originals, interim images, candidate images, approved masks, personal aesthetic specifications, source identifiers and populated configuration/receipt files remain outside Git. Resolve the private authority before each run. The original identity authority, last-known-good release, interim usable candidate and next candidate are distinct roles; no automatic promotion. Preserve every unrequested layer. A clipping path is not an independently approved pixel-lock mask. Missing authority or approved mask blocks protected edits.

## Existing baseline

Entry point: `python scripts/profile_release.py avatar-studio SOURCE --clip-path PATH --output STUDIO`. Retain this workflow or provide backward-compatible migration. Current studio uses a self-contained SVG preview and a 500px browser raster export. It has a seeded network and analytic spiral but draws the whole geometry group above the portrait, uses independently parameterized waves and has no native verified export in that editor. Geometry preview status is not revision acceptance.

## Proposed components

| Component | Contract |
|---|---|
| Private input/authority | Immutable source and mask hashes; native coordinate system, protected attributes, allowed delta, rejected variants, exact output dimensions; separate from candidate configuration. |
| Geometry model | Versioned deterministic configuration; explicit origin, canvas transforms, radius, arc extent, winding, transition and seed; stable node and edge identifiers, phase and amplitude tied to shared geometry. |
| Layer compositor | Background, depth-masked network/waves, inward spiral behind portrait, protected portrait, foreground rim and bounded glow. Split rendering passes may share one mathematical path; do not manufacture disconnected spirals. No visible seam or double stroke. |
| Studio | Independent controls for permitted layers, preview-only visibility, lock indicator, inspectable measurements, save/load versioned private configuration, undo/reset of source, clip and all parameters, circular small-size preview. No implicit authority changes. |
| Exporter | Native lossless RGBA PNG, 500 × 500 derived PNG using existing LANCZOS contract, editable SVG, private configuration and measured JSON receipt. Use one model for all renderers; SVG embedding is private. |
| Validator | Existing revision preflight/review with independent authority; actual native masked pixel comparison; derive geometry evidence from the rendered model, not from hand-authored claims; verify export provenance and dimensions. |

## Mathematical construction

Let phi=(1+sqrt(5))/2. Inward radius r(t)=r0*phi^(-2t/pi), with t in radians and r0>0. Each quarter-turn ratio must be 1/phi. Use an open near-circular outer arc with a tangent-matched transition to the inward logarithmic spiral. Match endpoints and unit tangent; use consistent parameterization (or demonstrate derivative continuity under reparameterization). Do not call a full closed circle or decorative overlay a golden spiral. Measure actual curve samples, join position, tangent vectors, graph anchor coordinates, edge connectivity and depth masks. A proposed engineering tolerance for normalized analytic join/ratio errors is 1e-6; retain stricter existing checks where applicable, and separately measure discretization/raster errors. Geometry, visual depth and aesthetics are independent acceptance dimensions.

Tie node spacing, edge anchors, wave scales and palette interpolation to the same versioned geometry, with deterministic seed and stable IDs. Avoid arbitrary floating nodes and unnecessary crossings. Use controlled density, stroke width, negative space and luminance hierarchy. Make all styling configurable from private authority, without hardcoding personal aesthetic data in public code.

## Verification and release gates

1. Recover private authority and source; verify hashes and native dimensions; run existing revision preflight. Confirm the mask independently; fail closed on missing evidence.
2. Generate synthetic fixtures for open topology, correct ratios, join position/tangent, graph endpoint membership, occlusion including antialias and glow, and coordinate transforms. Test multiple seeds/radii/angles and invalid parameters.
3. Use synthetic protected pixel fixtures; zero differing RGBA pixels inside approved mask at native resolution. Reject altered pixels, wrong source/mask hash, unapproved masks and attempted authority redefinition.
4. Exercise actual browser editor state roundtrip and reset, source/clip validation, deterministic rerender, native PNG, derived PNG and SVG output; inspect circular crops at 32/64/128/500px. Prohibit source/receipt outputs inside checkout. Render comparisons must use actual files, not status text.
5. Run existing `profile_release.py revision PACKET --authority AUTHORITY --review` and release verification from the exact clean candidate. Record test counts, hashes, known limitations and independent visual review status. Do not claim browser or CI proof from source inspection.
6. Operator chooses when tooling is ready and separately authorizes generation, selects the final artwork and authorizes publication. An interim adequate image is not a new master. Banner coordination is a separate output scope; no need to block the avatar-only sprint.

## Implementation order

- A: deterministic model and coordinate/mask contract.
- B: depth-safe native compositor and derived export pipeline.
- C: studio parameter persistence, lock-aware preview and receipts.
- D: synthetic regression and actual browser export verification; compatibility with existing profile release guard.
- E: operator review of tooling readiness; private generation cycle begins only after that decision.

Definition of done: A–D implemented and proven with synthetic data; existing active release unchanged; no private material in public Git; clear operator-ready entrypoint and verified candidate commit. This specification itself is not evidence of implementation.

# GitHub profile V12 — cosmic banner implementation contract

**Checkpoint:** 2026-12-03 · **Visual direction:** operator-approved DARK, LIGHT and UNIVERSAL reference banners · **Production:** universal single-image dark/light test in progress; GitHub live appearance not yet independently verified.

This is a public, non-sensitive implementation projection. **Do not use it as a replacement for the private approved image sources.** The private original “GitHub Profile — Aesthetic Polish” is the design-evidence owner. This repository is the source owner for publication, validator behavior, README release changes, and the **single active editorial source** [`assets/brand-direction.v1.json`](../../assets/brand-direction.v1.json).

## Approved direction

- The new leading phrase comes from `assets/brand-direction.v1.json`: **Turning everyday friction into robust systems.** Its display layout is two lines, with “into robust systems” dramatically larger and set in a cyan-to-mint/cream-to-orange gradient.
- On the first line of the banner, render **Turning everyday friction**. Brand header **ENDEAVOR / EVERLASTING**, supporting text **Software engineering. IT operations. Agentic automation.**, and footer **BUILD / TEST / PROVE** appear as visually approved render copy. When promoting artwork to the actual profile, reconcile any copy-contract discrepancies explicitly; do not silently fork the editorial authority.
- Composition: left-aligned high-contrast premium typography; right-side detailed **galactic** art (nebulae, stellar dust, upper-right spiral galaxy, luminous cyan and orange filaments, radiant convergence nexus). Subtle technical grid/crosshairs may support, never replace, the cosmic atmosphere.
- Brand continuity: blue/cyan energy and orange/ember accents harmonize with the existing profile avatar. Keep the distinctive hourglass mark and engineerable “complexity becoming robust systems” visual metaphor.
- Rejected regressions: flat doodles, minimalist dot-and-node diagrams, sparse schematic line art, text obscured by particles, clipped slogan, old `Threading complexity into stability` headline, or `durable systems` as the new lead.

## Three distinct approved references

1. **DARK:** near-black/navy type-safe left field, vibrant blue/coral volumetric nebula, dense galactic depth.
2. **LIGHT:** pearl/off-white atmospheric left field, dark-slate typography, airy cyan/steel-blue/peach galaxy and light convergence.
3. **UNIVERSAL:** standalone, full-bleed slate/steel cosmic art, legible bright headline, vivid converging nebula, intended as **one unchanged image** inside GitHub’s white or dark UI. UNIVERSAL is the operator’s current first upload test, not yet live-observed acceptance.

All original references are approved RGB PNGs at **2200 × 715** (40:13). Their original bytes, SHA-256 fingerprints, generation recipes, private screenshots and personal source references are maintained **outside this public repository**, with the approved original design document. Do not fabricate missing bytes or call a new generation “identical”; exact restoration requires source-byte hash equality.

## Deterministic reproduction contract

- **EXACT:** retrieve the approved original from its authorized private owner, check dimensions, full-file SHA-256, and then use those bytes unchanged. No recompression, resizing, upscaling or regeneration.
- **DERIVED:** if the target display requires a different resolution, preserve the immutable original; generate a named derivative using a deterministic image resampler, recording source and output digests. It is not pixel-identical to the source.
- **NEW RENDER:** load approved original reference image(s) from private storage and recover the full private generation packet. Render only a *candidate*. No generative prompt can guarantee identical pixels without original bytes and a controlled generator/seed.
- **PUBLIC RELEASE:** do not overwrite V11 release bytes. The current `assets/brand-direction.v1.json` still defines a native **1200 × 390 SVG** GitHub export and associated preflight. A new **2200 × 715 PNG** banner requires an explicit production-format decision and compatible release checks rather than bypassing validators. Keep account-level upload separate from repo README publication.
- **COPY OWNER:** read `assets/brand-direction.v1.json` fresh and run `python scripts/brand_copy.py audit` before constructing a new source. Avoid introducing a competing copy authority in this document.

## Acceptance / proof

- Preserve all accepted visual elements across DARK/LIGHT/UNIVERSAL, not just headline copy.
- At native size and GitHub’s actual displayed width, inspect readability, edge integration, galaxy visibility, cyan/orange balance, reduced-size behavior, and whether the one UNIVERSAL image looks intentional against both white and dark GitHub surrounding chrome.
- Compare the submitted asset against its private original SHA-256. Record the exact file identity and transformed-output digest if applicable.
- Run the repository’s `python scripts/profile_release.py status --live`, `verify --base <exact-main-SHA>` and `python scripts/verify_profile_visuals.py --live` at their appropriate stages, plus hosted checks; no hosted zero-step event counts as a test.
- Keep states separate: VISUAL_REFERENCE_APPROVED; SOURCE_PERSISTED; COMMITTED; PR_VERIFIED; MERGED; README_RENDERED; ACCOUNT_UPLOADED; LIVE_DARK_OBSERVED; LIVE_LIGHT_OBSERVED.
- The 2026-12-03 user approval covers three image concepts. It is not itself evidence of repository merge, GitHub account upload or live theme acceptance.

## P111 artifact ownership

| Artifact | Authority | Action at this checkpoint |
| --- | --- | --- |
| Private original design doc, approval decision, screenshot and PNG reference identities | DRIVE-AUTHORITATIVE | Maintain in place, protect private content |
| This public implementation contract and existing profile toolchain | REPO-AUTHORITATIVE | Readably encode publish/validation expectations |
| Three approved source PNGs | PRIVATE SOURCE / NO GENERIC PUBLIC SYNC | Persist with private specialized owner and verify hashes before any exact reuse |
| GitHub README/image release | REPO-AUTHORITATIVE | **No publication change in this specification-only step** |
| Operator’s manual universal-banner test | EXTERNAL ACCOUNT EVENT | Await actual live evidence; do not infer success |

The public specification must not include personal screenshot bytes, reference IDs, full private conversation or editable private revision packets. Use the repo’s established visual-revision authority contract before further generation or release.
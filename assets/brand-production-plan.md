# Brand generation — deterministic pre-dispatch contract

**Single active decision owner:** [`assets/brand-direction.v1.json`](brand-direction.v1.json) in `EndeavorEverlasting/EndeavorEverlasting`.

This is a **production plan and executable preflight**, not approval for new art, a replacement for the current LinkedIn account banner, or a competing wording master. Previous conversations, the already-published V11 hero, archived graphics, older PR #27, the historical LinkedIn design branch, and the generic Automation capability are *evidence or machinery*, never copy decision owners.

## Boundary and responsibilities

The operator's new decision rejects the existing headline. The contract records the most compelling of the operator-accepted alternatives as the lead **editorial candidate** and preserves the other as non-leading context. One normalized value flow applies across GitHub and LinkedIn: friction/fragmented handoffs are inputs; finding structure and connecting people/process/tools is the mechanism; robust, repeatable systems are the results. The needle and seam illustrate the mechanism rather than dictating the headline's verbs.

The existing approved image geometry, colors, proportions, LinkedIn avatar negative space and Fibonacci design are retained. V11 and previous release bytes remain immutable. The repository owns brand-copy choice and personal image tooling; Automation owns only a reusable generic rendering capability, and LinkedIn account publication is a separate permission boundary.

## Before dispatching an art agent

1. Inspect this exact repository's default branch and run `python scripts/brand_copy.py audit`. If the contract source SHA has changed, discard any old agent packet.
2. Generate separately scoped, **non-executable** copy+layout packets with `python scripts/brand_copy.py packet --platform github` and `python scripts/brand_copy.py packet --platform linkedin`. Treat `dispatch_authorized: false` as a hard STOP: do not issue a renderer or upload from this packet alone.
3. Once a subsequent operator instruction actually authorizes artistic work, inspect the existing approved banner/avatar assets; retain their geometry and required visual attributes. Do not patch artifacts by blindly replacing prose or reuse older instruction snippets.
4. Validate generated editable SVG via `python scripts/brand_copy.py validate-svg --platform github --source /path/to/candidate.svg --contract-sha256 <sha-from-packet>` (or `linkedin`). The validator rejects retired wording, missing visible/accessible headline, missing support text, wrong target dimensions, and stale packet identity. Raster exports require independent visual inspection, not claimed OCR validation.
5. Compare visual exports at native and actual cropped display sizes, including LinkedIn avatar overlap. Confirm composition, contrast and legibility independently with the operator; copy preflight never substitutes for visual approval.
6. Only after approval, follow `assets/profile-artwork.md` quality review and immutable release capture for GitHub, run full CI + live readback. Handle LinkedIn upload as a separate authorized account action with its own evidence. Record SOURCE | EDITORIAL | RENDER | QA | MERGED | LIVE states separately.

## Tests and non-regression

`python scripts/brand_copy.py audit` and `python -m unittest discover -s scripts -v` enforce copy source, rejected/superseded expressions, semantic roles, packet identity, platform dimensions and production boundary. Existing banner/release tests preserve last known good V11 until operator-approved art replaces it through the established capture mechanism. Never loosen visual baselines or fabricate digest matches to make a candidate pass.

### Source receipt

- Operator correction: 2026-11-28. V11 image and published README preserved.
- Source authority: repository contract only; explicit rejection and allowable alternate recorded there.
- Historic proposal PR #27 was closed unmerged; support checks in #28–#30 were merged as separate, test-backed governance changes.
- Upstream research library is a private research source, not a replacement branding source; it is not reproduced here.
- NEXT gate: operator-invoked generation with immutable contract digest, then native/display visual certification before any public release.

### Required synchronized README copy migration

The new headline supersedes the existing GitHub subtitle, but **is not identical to it**. A future visual release must update *both* text slots together: (1) the existing legacy H1 becomes `editorial.lead_candidate`; (2) the historical subtitle `editorial.previous_supporting_copy` becomes `editorial.existing_supporting_copy`. All three copy values are read exclusively from the one JSON owner. The scope guard must reject one-line-only edits, the retired subtitle in the new README, and any unregistered editorial changes. Existing V11 remains untouched.

### LinkedIn candidate admission rule

The original LinkedIn design SVG on the historical design branch is a **visual reference, not approved canonical copy**. Once explicitly dispatched, the authorized art agent must produce a new editable `assets/social/linkedin-banner.svg` on its candidate branch, from the pinned packet and the approved existing illustration. The repository scope guard recognizes that target only as *artwork*; the profile verification stage automatically runs `brand_copy.inspect_candidate_svg(..., "linkedin")` when the candidate exists. It refuses the rejected and assistant-only headlines, missing accessible/live text, old packet digest and wrong 1584×396 native dimensions. Never merge brand contract or generator changes in the same art revision. Passing text preflight does not certify visual appeal or authorize LinkedIn account upload.

### Editorial revision receipt — 2026-11-28: robust outcome

The operator explicitly prefers **robust** to **durable** in the headline. The selected lead, value-flow outcome, preflight validation, negative tests, and future production packet derive from the JSON decision record, not this explanatory paragraph. The former subtitle remains in `editorial.previous_supporting_copy` only to recognize the published baseline and implement the precise two-line migration; it is **not an approved future output**. No imagery has been generated and the archived releases plus public profile remain unchanged. Reissue both platform packets after this revision: earlier packet SHA-256 digests are stale and must fail candidate validation.

---

## V12 — Approved cosmic banner implementation checkpoint

**Checkpoint:** 2026-12-03 · **Visual direction:** operator-approved DARK, LIGHT and UNIVERSAL reference banners · **Production:** universal single-image dark/light test in progress; GitHub live appearance not yet independently verified.

This is a public, non-sensitive implementation projection. **Do not use it as a replacement for the private approved image sources.** The private original “GitHub Profile — Aesthetic Polish” is the design-evidence owner. This repository is the source owner for publication, validator behavior, README release changes, and the **single active editorial source** [`assets/brand-direction.v1.json`](../../assets/brand-direction.v1.json).

### Approved direction

- The new leading phrase comes from `assets/brand-direction.v1.json`: **Turning everyday friction into robust systems.** Its display layout is two lines, with “into robust systems” dramatically larger and set in a cyan-to-mint/cream-to-orange gradient.
- On the first line of the banner, render **Turning everyday friction**. Brand header **ENDEAVOR / EVERLASTING**, supporting text **Software engineering. IT operations. Agentic automation.**, and footer **BUILD / TEST / PROVE** appear as visually approved render copy. When promoting artwork to the actual profile, reconcile any copy-contract discrepancies explicitly; do not silently fork the editorial authority.
- Composition: left-aligned high-contrast premium typography; right-side detailed **galactic** art (nebulae, stellar dust, upper-right spiral galaxy, luminous cyan and orange filaments, radiant convergence nexus). Subtle technical grid/crosshairs may support, never replace, the cosmic atmosphere.
- Brand continuity: blue/cyan energy and orange/ember accents harmonize with the existing profile avatar. Keep the distinctive hourglass mark and engineerable “complexity becoming robust systems” visual metaphor.
- Rejected regressions: flat doodles, minimalist dot-and-node diagrams, sparse schematic line art, text obscured by particles, clipped slogan, old `Threading complexity into stability` headline, or `durable systems` as the new lead.

### Three distinct approved references

1. **DARK:** near-black/navy type-safe left field, vibrant blue/coral volumetric nebula, dense galactic depth.
2. **LIGHT:** pearl/off-white atmospheric left field, dark-slate typography, airy cyan/steel-blue/peach galaxy and light convergence.
3. **UNIVERSAL:** standalone, full-bleed slate/steel cosmic art, legible bright headline, vivid converging nebula, intended as **one unchanged image** inside GitHub’s white or dark UI. UNIVERSAL is the operator’s current first upload test, not yet live-observed acceptance.

All original references are approved RGB PNGs at **2200 × 715** (40:13). Their original bytes, SHA-256 fingerprints, generation recipes, private screenshots and personal source references are maintained **outside this public repository**, with the approved original design document. Do not fabricate missing bytes or call a new generation “identical”; exact restoration requires source-byte hash equality.

### Deterministic reproduction contract

- **EXACT:** retrieve the approved original from its authorized private owner, check dimensions, full-file SHA-256, and then use those bytes unchanged. No recompression, resizing, upscaling or regeneration.
- **DERIVED:** if the target display requires a different resolution, preserve the immutable original; generate a named derivative using a deterministic image resampler, recording source and output digests. It is not pixel-identical to the source.
- **NEW RENDER:** load approved original reference image(s) from private storage and recover the full private generation packet. Render only a *candidate*. No generative prompt can guarantee identical pixels without original bytes and a controlled generator/seed.
- **PUBLIC RELEASE:** do not overwrite V11 release bytes. The current `assets/brand-direction.v1.json` still defines a native **1200 × 390 SVG** GitHub export and associated preflight. A new **2200 × 715 PNG** banner requires an explicit production-format decision and compatible release checks rather than bypassing validators. Keep account-level upload separate from repo README publication.
- **COPY OWNER:** read `assets/brand-direction.v1.json` fresh and run `python scripts/brand_copy.py audit` before constructing a new source. Avoid introducing a competing copy authority in this document.

### Acceptance / proof

- Preserve all accepted visual elements across DARK/LIGHT/UNIVERSAL, not just headline copy.
- At native size and GitHub’s actual displayed width, inspect readability, edge integration, galaxy visibility, cyan/orange balance, reduced-size behavior, and whether the one UNIVERSAL image looks intentional against both white and dark GitHub surrounding chrome.
- Compare the submitted asset against its private original SHA-256. Record the exact file identity and transformed-output digest if applicable.
- Run the repository’s `python scripts/profile_release.py status --live`, `verify --base <exact-main-SHA>` and `python scripts/verify_profile_visuals.py --live` at their appropriate stages, plus hosted checks; no hosted zero-step event counts as a test.
- Keep states separate: VISUAL_REFERENCE_APPROVED; SOURCE_PERSISTED; COMMITTED; PR_VERIFIED; MERGED; README_RENDERED; ACCOUNT_UPLOADED; LIVE_DARK_OBSERVED; LIVE_LIGHT_OBSERVED.
- The 2026-12-03 user approval covers three image concepts. It is not itself evidence of repository merge, GitHub account upload or live theme acceptance.

### P111 artifact ownership

| Artifact | Authority | Action at this checkpoint |
| --- | --- | --- |
| Private original design doc, approval decision, screenshot and PNG reference identities | DRIVE-AUTHORITATIVE | Maintain in place, protect private content |
| This public implementation contract and existing profile toolchain | REPO-AUTHORITATIVE | Readably encode publish/validation expectations |
| Three approved source PNGs | PRIVATE SOURCE / NO GENERIC PUBLIC SYNC | Persist with private specialized owner and verify hashes before any exact reuse |
| GitHub README/image release | REPO-AUTHORITATIVE | **No publication change in this specification-only step** |
| Operator’s manual universal-banner test | EXTERNAL ACCOUNT EVENT | Await actual live evidence; do not infer success |

The public specification must not include personal screenshot bytes, reference IDs, full private conversation or editable private revision packets. Use the repo’s established visual-revision authority contract before further generation or release.

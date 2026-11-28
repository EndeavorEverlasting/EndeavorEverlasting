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

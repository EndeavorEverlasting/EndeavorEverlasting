# GitHub profile release

The release target is the [public profile](https://github.com/EndeavorEverlasting).
Its source is this repository's default-branch README and assets.

## Automatic execution receipt — all substantive agent work
<!-- execution-receipt-contract:v1 -->

**Default behavior, without another operator reminder:** Every agent or AI harness implementing, reviewing, verifying, coordinating or handing off substantive repository work ends its final response with the following three ordered sections. Apply this on success, partial completion and blocked runs. Prefer source links, SHAs and evidence over filler; do not force it on trivial conversation.

### CHANGED
List actual mutations and their exact state: local/uncommitted, committed, pushed, merged, released and live-observed are distinct. Name affected paths, artifacts, PRs or commit IDs when known. If no mutation happened, report "None"; a proposal or plan is not a change.

### PROVED
Name real verification: commands, tests, counts, readbacks, hashes and browser observations, separating firsthand observation from another agent's claim. A green PR or staged prototype is not live publication. If no relevant verification ran, say "Not verified"; never invent it.

### NEXT
Give the next concrete safe action, remaining blocker and owner. Continue previously authorized work without prompting again for routine commits, pushes or merges. Reserve operator decisions for material artistic judgment, release approval, credentials or genuine authority boundaries. If the outcome is completed and observed, report "Complete" instead of inventing tasks.

**Continuity and attribution:** Carry forward accepted work, corrections, rejected paths, and evidence-linked contributions across model and harness handoffs. Credit known model, agent and operator contributions when grounded; do not fabricate identities or require ceremonial thanks. Keep private conversations and personal details out of this public repository. This contract does not authorize unapproved production changes or bypass the artwork release gate.

<!-- floor-to-finish-authorship:v1 -->

**Every repository-related query and every sprint**, including read-only, failed, interrupted, blocked, and handoff work, closes automatically with a compact authorship and outcome evaluation without another operator reminder. For an interrupted turn, the authorized host adapter captures the interruption; a missing hook is NOT_INSTALLED, not a successful receipt. Evaluation itself is a bounded closeout event, not a recursive trigger.

Record **actual model ID and native effort**, with separate evidence sources, provider/harness/surface, stable opaque run/work/turn or sprint IDs, original parent digest, exact source SHA or UNPINNED, and actual attributable usage coverage. Distinguish observed provider/native metadata from AGENT_REPORTED; unavailable values are UNKNOWN, not zero or guessed. Deduplicate streamed fragments and retry events; do not sum cumulative usage snapshots or double-count cache/reasoning subsets. Keep raw prompts, sessions, private IDs and evidence outside public Git.

Within CHANGED | PROVED | NEXT, report acceptance criteria passed/total (or UNKNOWN), uncompleted parent gates, self-assessment versus independent evaluation, material operator interventions and measured recovery opportunities. Advance independently executable work before closing; do not turn a blocked dependency into a parent-wide stop. Preserve actual authorship across handoffs and maintain separate source/test/merge/publish/live/acceptance states. Missing attribution holds ranking, not safe independent engineering. No self-issued trust or release approval.

Reuse MoonWake [#1178](https://github.com/EndeavorEverlasting/Moonwake/issues/1178) / [PR #1180](https://github.com/EndeavorEverlasting/Moonwake/pull/1180) for conversation authorship and [#1175](https://github.com/EndeavorEverlasting/Moonwake/issues/1175) / [PR #1177](https://github.com/EndeavorEverlasting/Moonwake/pull/1177) for independent Stage 11 evaluation, with the existing receipt and metering owners. These are candidate contracts, not proof of installed native capture. This profile repository owns its acceptance criteria and local consumer. Track the native hook and live canaries in [#58](https://github.com/EndeavorEverlasting/EndeavorEverlasting/issues/58); a report or fixture PASS is not automatic capture. Ordinary query closeout does not require running a full eleven-stage Walker.

## Owner-native cross-harness artwork handoff

**EndeavorEverlasting/EndeavorEverlasting alone owns the profile-artwork lifecycle.** MoonWake's Closers may coordinate but are not the authority for artwork provenance, acquisition, creation, validation, or release. Do not treat a completed Drive synchronization or handoff summary as completing another harness's ability to work.

**Art Evolution Lab — reusable review entry point.** For V14-versus-next artwork comparisons, read the [Art Evolution Lab agent router](assets/profile-prototypes/art-evolution-comparison-20261213/AGENTS.md), [versioned comparison contract](assets/profile-prototypes/art-evolution-comparison-20261213/art-evolution.v1.json), and [asset-free comparator](assets/profile-prototypes/art-evolution-comparison-20261213/compare.html). Use the local/private `build_compare.py` generator to embed SHA-verified review assets in a standalone HTML outside public Git; import new art ZIPs for side-by-side 15/25 FPS, dark/light and reduced-motion comparison. The operator confirmed V14 preview functionality and prefers **15 FPS** for review, not for automatic public release. This entry point is applicable to AGY, Cursor, Claude, Codex, OpenCode, ChatGPT and other harnesses; no account-level hook activation is implied. Never replace the published V13 or publish private V14 bytes without the existing artwork approval and release gates.

For all visual/profile work, first read [the canonical artifact registry](assets/profile-artifact-sources.v1.json) and [consumer lifecycle](docs/profile-artifact-consumption.md), then run `python scripts/profile_artifacts.py status --json`. When sources are missing, run `python scripts/profile_artifacts.py fetch` with an already authenticated Drive remote, an available connected Drive provider, or locally synchronized Drive folder; validate SHA-256/size on actual local bytes. Do not request a human to forward a chat transcript, ZIP or screenshot when authorized connected sources already hold the artifacts. If private access really is unavailable, record `BLOCKED_AUTH` for acquisition only and continue all safe engineering.

The catalog, resolver and review branch must be usable by **AGY, Cursor, OpenCode, and other agents** without MoonWake, Codex or ChatGPT. Keep raw private assets, Drive file IDs, personal image evidence and credentials out of public Git; the checked-in manifest carries safe semantic keys and integrity digests. Consumer ready, tested, visually accepted, committed, merged, published, and live observed are independent facts. **Never close the parent outcome on a `SYNC_COMPLETE` receipt alone.** Preserve immutable V11–V13 history; retain draft V14 artwork and unresolved performance/visual gates until verified and explicitly accepted. For the current candidate, the review source owner is existing [PR #50](https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/50).

## MoonWake ontology and governance (adopted 2026-12-20)
<!-- moonwake-governance-adoption:v1 -->

Adopted from MoonWake on operator instruction (issue #75). These rules apply to repository work and delivery here. They do not weaken the artwork, scope, or immutability gates below.

### Terms

- **Parent objective:** the outcome the operator asked for. Keep it across the whole task.
- **Work ID:** one issue anchors each parent objective. The issue is the ledger; commits, PRs, and receipts reference it. Do not open a new issue for each step.
- **Observed vs proposed:** observed facts come from actual bytes, runs, or provider readback. Text, plans, and drafts stay labeled as proposed until observed.
- **Source revision:** name the exact commit or file revision behind each claim.
- **Proof ceiling:** name what a check proves and what it does not. Local check, hosted check, merged main, and live observation are separate facts.
- **Floor before furniture:** keep accepted facts and hashes valid before adding new work.
- **HOLD and verdict:** record a blocker as HOLD on the affected effect only. State a verdict from evidence, never from a green check alone.

### Work and landing rules

- Start from one issue work ID for the parent objective. Continue previously authorized work without asking again for routine commits.
- Verify locally first: `python scripts/profile_release.py verify --base <full main SHA>`.
- When the operator has authorized landing and checks pass, land the verified change directly on `main` with a normal fast-forward or compare-and-swap push. No PR is needed. The `main` push workflow runs the scope check, the full verification, and the live profile check.
- Use a PR only for an explicit independent-review or multi-party need. A PR is never a work tracker. Merge or close it in the same run instead of leaving it open.
- Keep artwork, copy, and evaluator or tool changes in separate commits, as the scope guard requires, but track them under the same issue work ID.
- After landing, run `python scripts/verify_profile_visuals.py --live` from the landed commit, or read the hosted `main` run, and record the landed commit and observed result.
- Keep private data, credentials, sessions, and unapproved account changes out of public Git. No completion claim without proof.

## Provider-grounded mainline terminal gate

Use `python scripts/provider_grounded_mainline.py --repository <owner/name> --path <repo path> --blob-sha <git blob sha> --head-sha <main commit sha>` to read the GitHub main head and file blob through the existing authenticated `gh` CLI. It prints `PROVIDER_MAINLINE_VERIFIED` only from live provider readback. A synthetic or injected fetch returns `SYNTHETIC_PROVIDER_DOUBLE_NO_PROOF`. This gate proves mainline file provenance only. Tests, independent review, host consumption, and mutation authority stay separate. It does not launch agents or authorize changes by itself.

## Profile release workflow

The accepted v15 floor, its GitHub style match profile, and the sign-off copy prototype are pinned in the [v15 floor-to-finish contract](docs/profile-v15-floor-to-finish.md).

- Start with `python scripts/profile_release.py status --history` for the checked-out artwork, populated scenes, independent editorial revision, and commit history. Use `--json` when another tool consumes the results. The last fetched default reference can be stale; use `status --live` from a clean checkout of GitHub's default HEAD to verify the public artwork and repository invitation.
- Run `python scripts/profile_release.py status --compare v09` to see which scenes and repository invitation would change, then use the printed `restore` preview. Artwork restores keep current README prose. The linked Nexus invitation travels with its artwork. Older original artwork commits and newer Git registration commits are recorded separately.

- From the clean candidate commit, install `Pillow>=11,<14` if needed and run `python scripts/profile_release.py verify --base <full-origin-main-sha>` before landing. Fetch the default branch first and use its commit as the base. This runs the same scope, banner, artwork, and regression checks as Actions on `main`.
- Direct `main` commits run the base commit's scope guard, the full hosted suite, and the live profile check on push. Pull requests, when used for an explicit review need, run the same checks against the exact candidate head. Entire CLI records agent sessions and checkpoints. Keep any session capture separate from this public repository.
- When the operator has approved the visual and authorized landing, land the verified change on the default branch in the same run by direct mainline push or, when a review need calls for it, a merged PR. Carry that approval forward. A draft, branch preview, or green PR check is an intermediate result.
- After landing, run `python scripts/verify_profile_visuals.py --live` from the landed checkout. For visual changes, also open the public profile and verify the image's placement and visibility in the rendered page. Record the merged commit, public URL, and observed result. Investigate stale or missing artwork before claiming completion.
- Ask the operator only for a remaining visual decision or an actual authority boundary. Keep release verification and recoverable fixes with the executing agent.

## Reference-preserving visual revisions

- For revisions to an existing profile visual, recover the actual last-known-good artifact, explicit requested delta, previously accepted attributes and rejected variants before invoking a renderer. An adequate candidate is not automatically the new master. Keep original releases immutable; never replace a source with a description or a generated approximation.
- Default to a localized edit: preserve unrequested identity, pose, silhouette, proportions, composition, palette roles, optical effects, geometry and copy. A request to alter one layer is not permission to redesign other layers. For mathematically constructed visuals, change the underlying connected geometry, not a decorative overlay; validate topology, proportions and occlusion separately from aesthetic approval.
- Compare the actual candidate against the source and accumulated acceptance criteria at native size and intended display size. Reject changes outside the edit scope. If repeated corrections reveal a failure, reset to the preserved source and switch to a bounded deterministic edit where feasible rather than repeatedly resynthesizing accepted regions. Never turn a user into a reference courier when authorized source access is available.
- Export each requested asset independently and verify the actual readable file, dimensions and delivery surface. A rendered mockup, screenshot, blank response or claimed generation is not delivery. Keep candidate, adequate, approved, released and live-observed states distinct.
- Personal source images, private reference IDs, masks, full conversations and private aesthetic records stay outside this public repository. Load them only from the authorized private owner at execution time. The profile release system owns GitHub README artwork; other platforms' live account images and portfolio visuals have separate owners and approval gates. An orchestration skill is not an artifact owner.
- Continue to use the existing immutable release catalog, artwork quality floor, scope and visual gates for README releases. Do not weaken them or change the active release in a governance-only change.

### Profile image revision gate

This repository is the sole owner of EndeavorEverlasting personal-brand image revision tooling, including avatar and banner preparation; platform account publication and portfolio application deployment remain separate actions, not additional owners of this workflow. MoonWake orchestrates only; Momus is not a dependency. Before generating or editing, keep a private local revision packet outside Git and run `python scripts/profile_release.py revision <private-packet.json>`. The packet requires schema_version 1, source {path, sha256}, source_inspected, complete baseline, requested_delta, proposed (baseline plus only the authorized delta), rejected_variants, required_outputs mapping names to exact [width, height], and preservation_mode. For a protected-pixel edit use pixel_lock and an independently approved binary native mask with path, sha256 and mask_approved; do not silently downgrade to semantic mode. For review add native_candidate when pixel_locked, attribute_review mapping every attribute to status and evidence, and outputs mapping names to path and sha256. Run the same command with --review, then independently inspect actual images against the original and all retained criteria, including structural geometry when relevant. The gate does not certify aesthetic approval or the truth of review assertions. Do not regenerate rejected protected regions. Deliver each requested file separately; no account change without explicit approval. Run existing release verification and regression tests before landing. Private image packets, source bytes and personal reference identifiers never enter public Git.

For mathematical composition, set `geometry_required: true` in the revision packet and provide a measured `geometry_receipt` at review: quarter_turn_radii, rim_end, spiral_start, rim_end_tangent and spiral_start_tangent. The gate checks the inward golden-spiral ratio and C1 join; the measurements must come from actual constructed geometry, not invented numbers. Verify nodes, edges, occlusion and exported appearance independently. This is not a geometry generator or a substitute for visual review.

### Independent revision authority (required)

The earlier revision command is superseded by `python scripts/profile_release.py revision <private-packet.json> --authority <private-authority.json>`; add `--review` after exporting. Recover the authority independently from the existing private operating contract and approved source, not from a renderer's proposed packet. Keep it outside Git, immutable during the candidate cycle. Authority schema_version 1 pins source_sha256, baseline, requested_delta, rejected_variants, required_outputs, preservation_mode, geometry_required (explicit boolean), native_output (protected export name for pixel_lock, null otherwise), and mask_sha256 for pixel_lock. Mirror the pinned semantic fields in the candidate packet. A missing approved mask blocks pixel-lock work; never invent or shrink it to pass. For the protected output, use lossless RGBA-equivalent pixels from the verified native candidate, resized only with Pillow LANCZOS to the requested dimensions. Other outputs retain independent visual review. The tool checks byte/attribute consistency, not the trustworthiness of an authority file or the truth of human-review evidence. Load the private reference and its retained corrections before selecting the mode or requesting any generation. Do not change the authority to accommodate a failed candidate.

### Private editable avatar studio

Run `python scripts/profile_release.py avatar-studio <private-square-portrait.png> --clip-path <private-svg-path.txt> --output <private-studio.html>` to build a self-contained offline editor. All three paths must be outside this public checkout. The clipping path uses the 1248-unit composition coordinate system; source art is retained as embedded bytes, displayed in a 1254-unit square. Open the studio in a browser to adjust the original portrait layer, golden geometry, network, wave field and colors separately, then export SVG or 500 × 500 PNG. The circle and inward golden spiral are one constructed path; validate the join and preserved pixels independently before visual approval. The studio creates a preview, not a certified revision packet or live profile publication. Never commit a personalized generated studio, private mask, or source image. Verify the exact candidate through the existing revision and release checks before landing.

### Canonical personal-brand copy (required for new image or wording work)

The **single active editorial authority** for GitHub and LinkedIn brand visuals is [`assets/brand-direction.v1.json`](assets/brand-direction.v1.json). The production sequence and platform boundary are in [`assets/brand-production-plan.md`](assets/brand-production-plan.md). Do not promote earlier PR wording, archived snapshots, screenshots, conversations or the generic Automation renderer into an alternate copy master. They remain historical evidence. Before issuing any generation agent, run `python scripts/brand_copy.py audit` and obtain versioned read-only packets using `python scripts/brand_copy.py packet --platform github|linkedin`; **a packet is not authorization to render**. Any new SVG source must pass `validate-svg` with the exact packet digest before human visual review. The current published V11 image is legacy compatibility only and is not a license to reuse its textual headline. No image generation, release selection or account upload is authorized by this instruction alone.

## Authenticated GitHub browser — standard agent access
<!-- authenticated-github-browser:v1 -->

For every GitHub.com UI task with a supported host/browser adapter, **open GitHub in the existing authenticated browser** before asking for credentials, staging a separate authentication prompt, or claiming the account-only UI was verified. Inspect the signed-in Settings/Appearance page and the **observed account** identity for this repository. Reuse that session: there is **no separate repository-specific login gate** when a verified authorized session or an already connected GitHub provider is available. Opening a tab alone does not certify login; if a browser is unavailable, continue independent code/CI/PR work via the **connected GitHub provider** and report browser-only evidence as NOT_OBSERVED instead of blocking the engineering sprint.

Read [the browser access contract](docs/github-browser-access.md). On a host, the reusable opener is `python scripts/github_browser_access.py open --url https://github.com/settings/appearance`; an actual local browser probe is available only with an authorized, private persistent session and Playwright. A real operator passkey, SSO, 2FA or account-sensitive reauthentication is **GitHub's own** security control, not a redundant MoonWake gate. **Do not disable** or bypass those provider controls, never store browser cookies or secrets in this public repository, and never treat authentication alone as permission to change settings or publish artwork.

For actual GitHub UI certification, retain separate BROWSER_OPENED, AUTHENTICATED, ACCOUNT_MATCHED, and LIVE_OBSERVED dimensions. The local agent verifies the running browser and then performs the requested browser-only work; a connector-side repository mutation or an automated check never substitutes for rendered browser proof. Existing profile visual, operator aesthetic approval and immutable release protections remain in force.

## GitHub theme provenance before new visual acceptance

Treat GitHub appearance as a time-versioned external UI, not a permanent light/dark binary. Before certifying a new README banner, animation or universal visual, read [the theme provenance contract](docs/github-theme-provenance.md), validate the dated [screenshot baseline](assets/github-theme-baseline.v1.json), and collect fresh read-only observations of available theme modes, variants, contrast and reduced-motion states. Use `python scripts/github_theme_provenance.py baseline` and `plan --observation <private-json>` to generate the **current** variant matrix and detect drift. A missing mode or a historical screenshot cannot prove a theme was removed. Cross-test the GitHub UI theme against the independent OS/browser color-scheme media preference, including both mismatch directions; HTML picture media may follow the OS rather than GitHub's selected theme. Measure actual full-page screenshot seams when helpful; an uninspected screenshot hash, a numeric metric, or a green CI check is not visual acceptance. Keep all personal browser captures outside public Git. Do not change live GitHub account appearance settings to enumerate variants without separate authorization; use an approved test-account/browser route for full traversal. Keep V13/V14 artwork and existing release/quality gates intact, and obtain independent visual approval before any promotion.

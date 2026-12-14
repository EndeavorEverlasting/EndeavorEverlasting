# Floor-to-finish execution receipts (#58)

The profile repository owns its actual parent acceptance criteria and artwork release gates. MoonWake #1178 / PR #1180 (conversation authorship), #1175 / PR #1177 (Stage 11 evaluation), #1110 (metering), #1000 (canonical receipts), #494 (native producer) and #855 (independent Trust Ladder) remain shared authorities. These are not replaced by a parallel ledger, score, or gear.

## Current runnable source: private export replay

From an isolated checkout, run:

```powershell
python -m unittest discover -s scripts -p test_profile_execution_receipt.py -v
python scripts/profile_execution_receipt.py --authorized <private-export.zip>
```

Use only an operator-authorized local Claude Desktop export. Keep the export and output outside the checkout and in private storage. The reader opens the three named ZIP members without extracting them; the output contains bounded metadata and evidence digests, never conversation text or raw provider IDs. The input SHA-256 is calculated from the same bytes that were parsed. The native session identity and terminal records are cross-checked. Query identity stays stable across subsequent snapshots, while the source evidence digest changes. Repeated message fragments are counted once; conflicting or foreign records are rejected. Sidechain records are explicitly excluded from the current parent-query adapter; do not report coverage as fleet-wide or subagent-inclusive.

The output gives each observed query an automatic bounded evaluation, native model and exact native effort, observed counter coverage, completion signal or unresolved/open boundary, and a separate independent-acceptance status. The last open query is not assumed interrupted. An export-level rollup is **not** a declared sprint completion. A stop-hook summary is a terminal signal, not proof that the operator's goal was accepted.

For Claude provider usage fields, input, cache-creation input and cache-read input are additive components of total input. Thinking tokens are an output subset. Repeated message fragments do not add usage. These are exported counters, not a verified bill, quota or model capability ranking. Unknown usage is null, not zero. Preserve exact native effort (including low); the current candidate shared normalizer omits LOW. Do not silently map to OTHER or lose the original. Upstream compatibility correction is tracked on [MoonWake PR #1180](https://github.com/EndeavorEverlasting/Moonwake/pull/1180#issuecomment-7683568977).

## Native producer / automatic closeout contract

The next local integration consumes **actual authorized harness event boundaries**, not text heuristics or a prompt asking for evaluation. At each query completed, failed or interrupted and sprint completed, failed or interrupted, call the bounded `assess` function as a consumer of frozen original acceptance IDs and accepted IDs, with independent evidence digest when available. Emit the receipt automatically with CHANGED | PROVED | NEXT. Missing independent acceptance yields an explicit NOT_AVAILABLE receipt and continuation, not self-certified PASS. Even all claimed criteria accepted does not grant trust or release authority.

Bind event, original parent digest, run/work, exact source SHA or UNPINNED, provider/harness/surface, actual model and effort provenance, usage coverage and interventions via the existing MoonWake conversation authorship and receipt owners. A provider's native metadata takes precedence over agent prose. Separate identity sources; a local file observation is not independently authenticated billing. Do not run a recursive evaluation on the evaluator's own terminal event. A runtime hook must deduplicate stable event IDs, keep failed and interrupted events, send to the existing private receipt owner, and fail safely when that owner is unavailable. Do not post a private receipt to the public repository.

This source does **not** install a Claude Desktop, Claude Code, Codex, AGY, Cursor, OpenCode or web chat listener. The callback port must be implemented and certified by the actual authorized harness adapter. The export reader is a reproducible recovery and regression path; it does not silently scrape provider files or change account settings. The native producer must prove a completed query, a failed query, an interrupted query, a sprint rollup, replay/deduplication, unknown effort/usage and distinct mixed-effort identities with actual private receipts. Reconcile with original task and independent reviewer rather than turning this local assessment into another trust scorer.

## Release and integration

This branch depends on governance/scope admission PR #59. Land its exact independently reviewed revision before merging the adapter against refreshed main. Run the full profile test suite and `python scripts/profile_release.py verify --base <full-current-origin-main-sha>`; preserve default-branch guard, profile README, V13, V14 draft PR #50, and all existing release criteria. Register the source candidate and actual host certification independently in the existing Feature Atlas owner. Do not claim installed capture, automatic closure, independent trust, or publication based on the offline export or synthetic tests.

# Profile v16 floor-to-finish specification

**Status:** ACTIVE process specification, written after the v16 release was accepted and live-observed on 2026-12-22.
**Owner:** EndeavorEverlasting/EndeavorEverlasting. This repository owns the artwork lifecycle; no external runtime or agent vendor is required.
**Accepted floor:** [the v16 floor-to-finish contract](profile-v16-floor-to-finish.md), catalog release `v16`, landed on `main` at `f4a1b9bfabcc4d74d7b9f87fbbad2caaba3fb132`.
**Design spec that produced v16:** [the v16 cloud-traversal specification](profile-v16-cloud-traversal-spec.md).
**Next release:** catalog id `v17` (new id, new archive, new contract). V16 bytes and floor records stay immutable.

## Purpose

This specification states the repeatable path from an accepted floor to a live finish. It applies first to v16 and is the template for v17 and every later profile artwork release. It exists so the team never has to rediscover the release sequence, the gate set, or the reusable generator, and so no later release can silently regress the accepted floor.

The floor is the set of accepted facts and minimum gates pinned in the current floor-to-finish contract. The finish is the landed, live-observed, provider-grounded release with its own contract. This document does not grant release authority by itself.

## Authority and roles

- The operator owns aesthetic acceptance, requested visual deltas, and any change to an accepted gate or floor.
- The executing agent owns engineering, tests, scope-safe commits, landing once authorized, live readback, and honest proof reporting.
- The scope guard `scripts/verify_profile_scope.py` enforces separate landing ranges for governance/specification docs, evaluator/tooling changes, and artwork/catalog/README changes.
- `scripts/verify_profile_visuals.py` enforces the technical and quality gates. `scripts/profile_release.py` owns archive capture, restore/select, and full verification.
- A test, a merged commit, and a live page observation are separate proof facts. Report each with its own evidence.

## Never regress

Never regress is a gate, not a slogan:

1. Keep every archived release byte-identical. Releases v01 through v16 are immutable.
2. Keep every existing floor record (`quality_floor`, `quality_floor_v13`, `quality_floor_v15`, `quality_floor_v16`) unchanged.
3. A later release is checked against the v16 floor as its minimum. `quality_floor_for()` in `scripts/verify_profile_visuals.py` keeps returning `quality_floor_v16` for catalog v15 and later until a newer floor is deliberately registered with its own contract and tests.
4. `scripts/test_profile_v16_floor.py` pins:
   - the delivered v16 SHA-256 digests in the archive and working tree;
   - the frozen `quality_floor_v16` digest and gate summary;
   - the 3,000,000 / 9,000,000 byte gate, 2048 px sizes, 55 x 50 ms cadence, and 64-color palette;
   - orb containment, cloud layer drift order, and orb-tracking results;
   - the floor-ratchet selection for future releases.
5. A later release may raise a gate with recorded operator approval. It may not lower or remove a v16 gate, tolerance, or measurement.
6. If a check fails, fix the cause. Do not edit the floor, the contract, or a test merely to make a candidate pass.

## Floor-to-finish stages

### Stage 0 — Recover the floor

- Fetch the default branch and pin the base commit SHA.
- Read the active floor-to-finish contract (`docs/profile-v16-floor-to-finish.md`) and the v16 design spec.
- Run `python scripts/profile_release.py status --history` and `python scripts/verify_profile_visuals.py --measure active` from a clean checkout.
- Confirm the floor: active catalog id, archive hashes, gate summary, quality floor record, and scope guard rules.
- Work on a topic branch from the pinned default-branch SHA. Keep one writer per branch/worktree.

### Stage 1 — Write the release specification

- Create a design specification for the next catalog id (for example `docs/profile-v17-...-spec.md`).
- Record the operator's requested delta, the preserved identity, the starting floor, any gate change (raises only, with operator approval), acceptance criteria, rejection criteria, and known gaps.
- Land the specification as a governance-only change, separate from artwork and release bytes. Do not render or publish candidate bytes before the specification is agreed.

### Stage 2 — Build or reuse the generator

- Use the reusable generator wrapper for accepted releases:

  ```sh
  python scripts/profile_art_generator.py verify --release v16 --input <private-dir>
  python scripts/profile_art_generator.py render --release v16 --output <private-dir>
  ```

- `verify` compares the six stitch files (`descent`, `resume`, `pulse` GIF and PNG) with the pinned digests in `assets/profile-releases.json`. `render` calls the registered renderer for that release and then runs the same digest check.
- Output directories inside the public checkout are refused. Candidate and rebuilt bytes stay in a private workspace outside Git.
- To support a new release, add a new renderer module and register it in `RENDERERS` in `scripts/profile_art_generator.py`. Do not edit an accepted renderer (`scripts/render_v16_strips.py`, `scripts/render_profile_motion.py`, `scripts/profile_cloud_motion.py`) or its archived bytes.
- Keep deterministic inputs and seeds. A release must be reproducible from source.

### Stage 3 — Verify the candidate before review

- Render the candidate into a private directory.
- Run `scripts/profile_art_generator.py verify` for the release and confirm the expected digests.
- Run the technical gates in `scripts/verify_profile_visuals.py`: dimensions, cadence, 64-color shared palette, poster equals frame 1, byte gate, loop seam, orb containment, cloud layers, orb tracking, cloud containment, and the quality floor.
- Add verifier checks and unit tests for every new gate before committing candidate art. Report strip, frame, layer, orb, and measured value on failure.
- Keep the v11, v13, v15, and v16 regression checks passing.

### Stage 4 — Private visual review

- Build the private Art Evolution Lab review packet outside public Git.
- Review at 15 FPS and native 2048 px, at 1080p (1x) and 4K-equivalent (2x OS scaling), in dark and light GitHub styles, with reduced motion and mobile width.
- Record accepted attributes, rejected variants, and any known gaps. Do not publish candidate bytes.

### Stage 5 — Operator visual acceptance

- Obtain operator visual acceptance for the exact candidate bytes, identified by SHA-256 digests.
- Record the approval date and wording in the release record or issue. An agent, test, or green check cannot supply operator visual acceptance.

### Stage 6 — Release transaction

- Add and commit the approved working bytes under `assets/`, update `assets/profile-artwork-review.json` (review hashes, observations, candidate evaluation, and any new floor key), and capture the release with `python scripts/profile_release.py capture <id> --title "<title>"`.
- Commit the capture with the archive, catalog entry, working README, and artwork together.
- Run `python scripts/profile_release.py restore <id> --apply` and commit the README archive URLs and catalog selection.
- Keep each landing range scope-clean: the scope guard rejects ranges that mix governance/contract docs, evaluator changes, and artwork/release paths. Land sequential verified commits as separate pushes when needed.
- Never modify an older archive, older catalog entry, or existing floor record.

### Stage 7 — Mainline proof and contract

- From a clean checkout, run `python scripts/profile_release.py verify --base <full default-branch SHA>`.
- Land on the default branch with a normal fast-forward or compare-and-swap push once checks pass. Do not open or create pull requests; use issues for tracking and reviews.
- Run `python scripts/verify_profile_visuals.py --live` from the landed commit, open the public profile to observe the result, and check the hosted `main` workflow run.
- Back the mainline claim with `python scripts/provider_grounded_mainline.py` for the landed commit and key file blobs.
- Write the new floor-to-finish contract using this release as the pattern, update `AGENTS.md` if the workflow changed, and add the new-floor tests. The new contract becomes the floor for the next release.

## Verification commands

```sh
python -m unittest discover -s scripts -p "test_profile_art_generator.py"
python -m unittest discover -s scripts -p "test_profile_v16_floor.py"
python -m unittest discover -s scripts -p "test_profile_scope.py"
python scripts/verify_profile_scope.py --range <base-sha> <head-sha>
python scripts/profile_release.py verify --base <full-default-branch-sha>
python scripts/verify_profile_visuals.py --live
python scripts/provider_grounded_mainline.py --repository EndeavorEverlasting/EndeavorEverlasting \
  --path <repo-path> --blob-sha <git-blob-sha> --head-sha <main-commit-sha>
```

## Stop conditions (HOLD)

Hold the affected effect and report it when any of these is true. Continue safe independent work where possible.

- A pinned floor fact, archive hash, catalog entry, or floor record would change without an operator-approved release.
- A candidate fails a v16 floor check, scope check, or regression test.
- The candidate bytes needing acceptance differ from the bytes being released.
- Private data, credentials, sessions, or private review images would enter public Git.
- A live check fails after retries, or the public page differs from the landed checkout.

## V16 instantiation record

| Item | Value |
| --- | --- |
| Design spec | `docs/profile-v16-cloud-traversal-spec.md` (accepted and realized 2026-12-22) |
| Floor contract | `docs/profile-v16-floor-to-finish.md` |
| Process specification | this document |
| Cloud/orb owner | `scripts/profile_cloud_motion.py` |
| Renderer | `scripts/render_v16_strips.py` (reuses `scripts/render_profile_motion.py`) |
| Reusable generator | `scripts/profile_art_generator.py` |
| Verifier and floor ratchet | `scripts/verify_profile_visuals.py` (`quality_floor_for`, V16 checks) |
| Release archive | `assets/profile-releases/v16/` (catalog id `v16`, active, archived) |
| Floor record | `assets/profile-artwork-review.json::quality_floor_v16` |
| Accepted floor commit | `f4a1b9bfabcc4d74d7b9f87fbbad2caaba3fb132` |
| Known gap for v17 | the third strip (`pulse`) orbs still read like discs |

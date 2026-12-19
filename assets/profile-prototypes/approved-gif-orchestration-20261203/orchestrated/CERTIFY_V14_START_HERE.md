# V14 certification — start here for any local low-cost agent

**Status:** DRAFT PR #50 / review-only. **Do not publish V14, rewrite README, alter existing released assets, or spend high-cost frontier tokens.** This file, the executable certification script, and its receipt fields are the complete agent-independent task packet.

**Goal:** certify and repair the visual quality of *approved* cosmic GIF scenes versus the published V13 shortcomings: repeated keyframes disguised as 21 motion frames, almost-black panels against light GitHub UI, and poor luminous harmony with the unchanged banner. No new source art, generic particle substitutions, or redesign of existing copy.

**Repository:** `EndeavorEverlasting/EndeavorEverlasting`.
**Review branch:** `profile/v14-smooth-light-theme-review`.
**PR:** https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/50

## Operating policy: AGY, Cursor, OpenCode, or another local harness

- Treat **this repository** as the canonical runtime, not an AI-chat transcript. Read root `AGENTS.md`, this handoff, `V14_MOTION_LIGHT_THEME_REVIEW.md`, and the V14 renderer and test source before edits. A separate MoonWake coordinator may dispatch, but the actual build/test/receipt run must work without MoonWake, Codex, Claude, ChatGPT, or a paid API.
- Prefer a free/low-cost locally available model **only for codified implementation, rendering, tests, screenshots, commits, and truthful receipts**. Do not delegate a novel visual redesign or unapproved release judgment to a cheap harness. Report a true decision HOLD for operator visual approval.
- Work in **Local mode**, not cloud, when using an app with a local/cloud switch. Follow the operator's Git/worktree safety rules. Never discard changes to switch branches. Do not silently upload source or screenshot content to other services.
- Start by running the deterministic entrypoint. When it fails, inspect the first actual failure, repair within the V14 candidate scope and rerun. Continue until machine gates pass or a real limitation is proven. Don't stop at merely reporting the failures. Never falsify receipt statuses to pass.
- Keep main and the immutable V11–V13 release artifacts unchanged while this remains an unapproved **visual candidate**. PR #50 stays draft until visual acceptance and independent integration proof.

## ENTRYPOINT — repo-owned autonomous handoff (mandatory before visual work)

From any AI harness (AGY, Cursor, OpenCode or other), after the usual safe Git checkout, read root `AGENTS.md` and the repository's [private artifact consumer contract](../../../../docs/profile-artifact-consumption.md). Run `python scripts/profile_artifacts.py status --json` and `python scripts/profile_artifacts.py fetch`. The registry pins exact private artifacts by stable name, size and SHA-256. A connected Drive provider or preconfigured authenticated rclone remote can supply bytes to a private local cache; no MoonWake repository, chat transcript, attachment courier or operator download is required when those sources are authorized and reachable. If credentials really are unavailable, mark `BLOCKED_AUTH` for **private retrieval only** and proceed with safe repo tests. Never call a Drive upload a completed cross-harness lifecycle; consumer-readiness requires validated local bytes and an executable next step.

## Open from Windows PowerShell

From the *actual checkout root* (use the folder where `git rev-parse --show-toplevel` points; do not overwrite a different repo):

```powershell
Set-Location "$HOME\dev\EndeavorEverlasting"
git status --short
git fetch origin
git switch --track origin/profile/v14-smooth-light-theme-review
```

If `git switch --track` says the branch already exists, use `git switch profile/v14-smooth-light-theme-review`. If local changes block checkout, protect them in place and use a **new Git worktree**. No reset, clean, force-push, or unrelated file deletion.

Then launch whichever local agent is available:

```powershell
agy       # Google Antigravity CLI
# OR: opencode
# OR: agent   # Cursor Agent CLI when installed
```

Use the following **same prompt** for any of them:

> Certify PR #50, the V14 motion/light-theme repair, in this local repository. Read root AGENTS.md and `assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/CERTIFY_V14_START_HERE.md`, then execute the harness-neutral certification. The current published V13 is the protected baseline. Use cheap model capacity for source-locked implementation, tests, in-browser inspection, and repairs; preserve the original geometry and blue/ember identity. Make an actual 34-frame, 40-ms animated preview, examine motion without held keyframes, GitHub light/dark backgrounds alongside the banner, mobile size and reduced motion. Repair failed machine gates, capture screenshots and receipt hashes. Do not invoke Codex or Claude, switch to cloud mode, change public README/releases, or assert visual approval. Push in-scope reviewed candidate fixes to this PR branch; report CHANGED / PROVED / NEXT with exact SHA and receipt path. If visual judgment is needed, mark HOLD for the operator rather than silently approving.

## Exact automated certification

Execute the following on the host, within the correct checkout. The first command provisions dependencies only in the active Python environment. Prefer a dedicated venv if one exists; do not install/change unrelated system packages or providers.

```powershell
python -m pip install "Pillow>=11,<14" "numpy>=1.26,<3" "scipy>=1.11,<2" "opencv-python-headless>=4.8,<5"
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/certify_profile_v14.py
```

The script intentionally creates a **new temp review directory** on each default run and prints the exact path to its `v14-certification-receipt.json`. It runs the V14 synthetic suite, exports from locked original GIF sources, verifies all six dark/light GIF and PNG pairs, hashes, actual frame cadence, distinct motion, luminance and 250 kB per-GIF budget. It records `PASS_AUTOMATED_REVIEW_ONLY`, a scoped HOLD, or a failure with causes. The exporter is invoked with the oversize-preview override **only to make inspection possible**; any over-budget GIF still fails the certification receipt. Never treat that override as release permission.

## Required visual proof (not mechanically inferred)

1. Open all six animated GIFs and PNG fallbacks **in a real browser at their intended sizes** and watch the full loop at least twice. Look for ghosting, temporal wobble, blink-like keyframes, pause-then-jump artifacts, visible wrap seam, stationary stars, or palette shimmer.
2. Compose a **local read-only preview** of the actual GitHub page structure: unchanged V12 banner followed by original three V13 slots, now with side-by-side V14 dark/light candidates. Compare bright-white/light GitHub and dark GitHub chrome and also 255 px mobile. Distinguish a successful standalone GIF from successful page integration.
3. Confirm cyan and amber remain visible on light mode and match the banner's exposure, not just their abstract hue labels. Check title text, footer invitation, source shape, flow across joins, and light-mode contrast.
4. Check reduced-motion fallbacks and GitHub's actual `<picture>` theme behavior, if possible, in local/remote browser. A local HTML mockup is NOT observed live GitHub and MUST NOT be reported as such.
5. Save **local** comparative screenshots and motion captures with SHA-256 references in the operator's review directory (do not put private screenshots or unrelated source paths in public Git).

## Evidence contract and terminal states

- **CHANGED:** only candidate branch/test/renderer fixes with exact paths and commit SHA; new assets remain preview-only.
- **PROVED:** commands, exit codes, `v14-certification-receipt.json`, source and output hashes, frame deltas, GIF byte sizes, desktop/mobile theme screenshot paths and what was actually viewed.
- **NEXT:** exact remaining failed visual/machine gate or operator artistic approval. Do not claim a clean merge, live deployment, accepted V14, GitHub light/dark behavior, or operator review if not directly observed.
- **Automatic gate PASS is not visual acceptance.** Explicitly retain `operator_visual_approval=NOT_GIVEN` and `merge=NOT_AUTHORIZED`. Once the operator accepts a complete actual rendition, follow the release workflow separately rather than retroactively treating this PR as already approved.

This document is the operational starting point for **all** harnesses. No model-specific workflow, proprietary skill, or conversation transcript is needed beyond the actual Git source and local approved artwork.

## V14B portrait-free hybrid art packet (2026-12-04 — in-scope continuation)

The operator's current art direction adds a **nonfigurative right-side celestial banner with only the existing left-sidebar portrait**, and matching animated light/dark galaxy–cyan/amber–dendritic scenes. Read [V14B_HYBRID_CELESTIAL_VISUAL_RECEIPT.md](V14B_HYBRID_CELESTIAL_VISUAL_RECEIPT.md). The animated assets and re-renderable source are **indexed by this repository's** `assets/profile-artifact-sources.v1.json` and persisted in the already-established private Drive workspace. Invoke `python scripts/profile_artifacts.py fetch` to discover and validate them through the connected Drive provider or authenticated rclone remote, without operator artifact forwarding. The public Git checkout contains verified provenance and retrieval code, not private ZIP bytes.

The repository now provides an **independently tested, exact-source pinned ZIP checker**. From this checked-out branch:

```powershell
python scripts/profile_artifacts.py status --json
python scripts/profile_artifacts.py fetch
python -m pip install 'Pillow>=11,<14' 'numpy>=1.26,<3'
python scripts/profile_artifacts.py resume
```

The repository entrypoint resolves an authenticated Drive source, downloads into a private OS cache, and calls the checker with the verified exact path. The checker writes a machine-readable receipt in the system temp directory, **verifies package/source hashes**, all 6 x 45 decoded GIF frames, 40 ms timing, unique interframes, loop closure, original artwork file hashes, light/dark exposure distinction, and exact RGB equality on *both* stage joins on *all* 45 frames. Run it and inspect the recorded `motion_gate=PASS_DECODED_REVIEW` plus **separate** `budget_gate=HOLD_OVER_250KB`, before evaluating optimization. The required artistic/visual acceptance remains `NOT_GIVEN`.

**GitHub theme caveat:** GitHub documents `<picture><source media="(prefers-color-scheme: ...)">` for README illustrations, but the browser media query may reflect **OS preference rather than the user's selected GitHub appearance**. Reports in GitHub community discussions in November 2026 describe exactly this mismatch. Before publishing, independently test all OS/GitHub light/dark combinations in the actual profile, or choose a single visually hybrid fallback whose edges and luminosity work against both page backgrounds. The local `preview.html` manual theme switch **does not prove** GitHub's automatic source selection. Do not certify dual-theme publication until this gate is resolved.

**Carry forward the largest coherent authorized sprint:** improve real playbacks and visual polish, investigate file-size vs motion/quality trade-offs, test browser/responsive/reduced-motion behavior, commit candidate improvements and keep the PR draft. Do **not** alter live README, claim operator visual approval, change the previous V13 GIF budget, or switch scarce frontier harnesses in place of local legwork.

## V14C operator correction: prevent **global horizontal sliding**, not merely visible flashing

The light GIF's most recently observed defect is a **camera-alignment error**: repeated ~14px rightward moves followed by ~41px snapbacks. The dark counterpart is accepted as the more stable motion reference. The preceding hypothesis about aggressive bright pulses **does not explain this defect** and must not be substituted for execution. Do not add more frames, dim the artwork, or trigger a photosensitivity redesign as an attempted cure for translation. Read `V14C_CAMERA_LOCK_REGRESSION.md` before any further light-frame interpolation.

**Executable regression/repair:** `profile_camera_stability.py` checks the *decoded* original and detects sawtooth global drift; it fails on the original light GIF (41.43 px) and passes on the corrected 32-frame/30-ms review GIF (0.59 px), with the dark baseline remaining unchanged at 1.29 px. `test_profile_camera_stability.py` includes deliberately shifted and locally animated synthetic scenes. For light scenes, lock global frame geometry **before** any in-between synthesis. Re-decode exported GIFs and verify global x drift remains <3px with no reset. Preserve separate subjective smoothness, optical-flow artifact, seam, theme, mobile, accessibility, size-budget, and release gates.

**Receipt is scoped:** The corrected GIF and original generated light/dark assets are held in the existing private Drive evidence workspace, referenced by the repository manifest, not presumed to exist inside public Git. Fetch and hash-verify through `scripts/profile_artifacts.py` first. Do not fabricate host execution or public publication.

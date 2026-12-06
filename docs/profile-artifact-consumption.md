# EndeavorEverlasting — owned profile-artifact handoff

**Owner:** this repository. The root `AGENTS.md`, `assets/profile-artifact-sources.v1.json`, `scripts/profile_artifacts.py`, `scripts/profile_release.py`, and the existing review branch are the operational authority. **MoonWake's Closers may coordinate; neither MoonWake, a ChatGPT thread, nor a specific agent vendor is a required runtime dependency.**

## Start in any AI harness

From a checked-out copy of **this repository**, read `AGENTS.md` and run:

```sh
python scripts/profile_artifacts.py status --json
python scripts/profile_artifacts.py fetch
```

The first command is offline, safe and records which exact source bytes are already present in the default private cache. The second **fetches the actual review artifacts automatically** from an existing authenticated `rclone` Google Drive remote, selecting the *one* remote whose exact, stable filenames **and sizes** match the pinned catalog. Every retrieved file is validated against its repository SHA-256 and byte count before atomically moving into the private cache. ZIP archives are integrity-checked and path-traversal entries rejected. Verified cached bytes are reused without downloading again. A corrupt or wrong remote artifact cannot replace a verified last-known-good copy. Only private/local cache receives raw bytes.

If an existing Google Drive folder is already synchronized locally, the agent can use it without `rclone`:

```sh
python scripts/profile_artifacts.py fetch --local-source "/path/to/Visual Design Library/02_References"
```

If several remotes legitimately contain the same scoped folder, select the authorized one with `--remote <existing-remote-name>` after inspecting its configuration. Do **not** request the operator to copy this chat's generated ZIP, paste a Drive URL, or move files manually merely because the CLI lacks a private provider token. First probe the harness's already-connected Drive provider: search the exact filenames from the JSON manifest, download the bytes to the path returned by `status --json`, and rerun `status` to assert SHA-256 and size. AGY, Cursor and OpenCode may use their own authorized provider adapters; their wrapper is **not** the source of truth. Do not expose OAuth tokens, IDs or screenshots in public commits or CI.

If no Drive connector, synchronized folder, or authenticated `rclone` remote exists, return **`BLOCKED_AUTH` for private retrieval only**. Continue all safe source-level work. This is a real capability boundary, **not** a governance ban on engineering. Credential enrollment is operator-controlled when actually required; never invent working tokens or bypass private access.

## Candidate continuation after retrieving assets

The catalog identifies the existing `profile/v14-smooth-light-theme-review` branch and draft [PR #50](https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/50). Preserve dirty work and independently owned branches; fetch and switch only when safe. On the review branch, run:

```sh
python scripts/profile_artifacts.py resume
```

This revalidates the private cache before invoking the checked-in V14B decoder. Continue the remaining review sprint: camera registration, actual inter-frame flow, seamless vertical joins, light/dark GitHub page matching, reduced-motion stills, mobile width, valid format/size budgets, true visual playback and browser verification. The current performance finding is **HOLD** (GIFs exceed the old 250 kB limit); don't hide that by repeating frames. The dark source was compositionally stable while the light source's lateral sliding was defective; do not reintroduce camera drift or mistake it for flash.

## Provenance and terminal states — no proxy completion

These are **independent state dimensions**, not a single `done` bool:

| State | Required observation |
| --- | --- |
| `FOUND` | Canonical manifest plus the intended provider entry is discoverable |
| `STORED` | Remote bytes exist at a stable provider identity |
| `VERIFIED` | Exact downloaded bytes match SHA-256 and size, with archive integrity |
| `CONSUMER_READY` | The agent has a usable local path and a runnable command, not just an owner document or citation |
| `TESTED` | Exact source/head, checks and exit codes recorded from the consuming runtime |
| `VISUALLY_ACCEPTED` | Operator has seen and accepted **this exact candidate** |
| `PUBLISHED` | Approved output merged and active on the default branch |
| `LIVE_OBSERVED` | Actual GitHub light/dark profile rendered correctly in-browser |

An artifact upload or Drive readback establishes only `STORED + VERIFIED`. It **must never** close `CONSUMER_READY`, `TESTED`, visual approval, or release. No "manual relay" as a default next step when the artifact is already under connected private ownership. Capture the exact failed execution prerequisite instead.

## Ownership / privacy / source law

- Public repo owns **manifest schema, stable content hashes, local retrieval and validators, candidate generation, release and history**.
- Private Drive owns **actual review ZIPs, original private design references and browser screenshots**. This public manifest stores neither provider file IDs nor tokens nor private screenshots' pixels. It is a dependency index, not a second visual-history master.
- The canonical brand editorial language is `assets/brand-direction.v1.json`. Immutable prior releases remain protected by `scripts/profile_release.py` and the profile scope validator. The public README remains on V13 until the operator accepts the complete new visual.
- All locally fetched files remain outside the checkout under `PROFILE_ARTIFACT_CACHE` or the default OS cache directory. No unapproved private image or conversation dump should appear in Git.
- MoonWake Closers' relevant sequence is **verify inherited claims → execute/repair missing implementation → independently validate → integrate green nonvisual ownership tooling → continue artwork review**. No separate MoonWake mutation is necessary.

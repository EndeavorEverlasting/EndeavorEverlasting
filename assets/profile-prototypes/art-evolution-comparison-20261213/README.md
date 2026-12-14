# Art Evolution Lab (review-only)

**User-confirmed baseline:** V14 works as a standalone HTML file. User prefers **15 FPS**. The original V14 private review is **not** a public profile release. Public profile still uses V13.

## What this is

A static, offline, zero-dependency viewer with side-by-side three-scene comparison, independent 15/25 FPS selectors, dark/light artwork variants, reduced-motion PNGs, optional wipe overlay, next-art ZIP/loose-file import, and downloadable JSON decision receipts. No artwork bytes are uploaded by the viewer. The checked-in `compare.html` is asset-free and safe for a public repo; user-personalized builds are **private**.

## Run in any harness / any OS

Read root `AGENTS.md` and this directory's `AGENTS.md`. Resolve the canonical private artifacts using `assets/profile-artifact-sources.v1.json` and `docs/profile-artifact-consumption.md`. For the current V14 candidate continue from [PR #50](https://github.com/EndeavorEverlasting/EndeavorEverlasting/pull/50); do not replace/merge its art.

Build after retrieving a verified private baseline ZIP:

```sh
python assets/profile-prototypes/art-evolution-comparison-20261213/build_compare.py \
  --baseline "/private/review/V14_compressed_review_candidate.zip" \
  --output "/private/review/Art_Evolution_Lab.html" \
  --version V14
```

Open the generated HTML locally in a browser. The baseline is embedded, so Windows viewing does not depend on sidecar asset extraction. Import new art into the **right pane** by selecting/dropping its ZIP. Images follow `stitch-{descent|resume|pulse}-{dark|light}[-smooth].{webp|gif|png}`. Unsuffixed animations are the 15 FPS tier; `-smooth` means 25 FPS; PNGs are reduced-motion stills. Unsupported or absent combinations show explicit empty states.

Run source and safety tests:

```sh
python -m unittest discover -s assets/profile-prototypes/art-evolution-comparison-20261213 -p 'test_public.py' -v
```

Private browser certification should additionally load generated HTML and the actual next ZIP, verify image decoding, source changes, imports, overlay, reduced-motion, light/dark and mobile. A Playwright canary is included in the separately delivered local source bundle; do not claim it ran on another host.

## New-version lifecycle

1. Recover immutable, SHA-verified baseline and current branch/PR state.
2. Create next art as a separate private candidate; preserve the last-known-good V14 and published V13.
3. Import candidate ZIP; hold both at **15 FPS** to establish a fair side-by-side comparison; optionally inspect 25 FPS.
4. Export `art-evolution-comparison-receipt.json`, attach visual/size/frame tests from the actual host and capture independent operator judgment.
5. Keep `STORED`, `VERIFIED`, `CONSUMER_READY`, `TESTED`, `VISUALLY_ACCEPTED`, `MERGED`, `PUBLISHED`, `LIVE_OBSERVED` separate.
6. Only with explicit art approval, correct budget/format gates and independent review may the release workflow advance; `scripts/profile_release.py verify` and actual GitHub browser proof remain separate gates.

**No private artifacts in GitHub.** Source code, validators and public-safe hashes only. [Tracking issue #61](https://github.com/EndeavorEverlasting/EndeavorEverlasting/issues/61).

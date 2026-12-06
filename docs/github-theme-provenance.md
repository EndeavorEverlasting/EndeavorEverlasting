# GitHub theme provenance and local certification

## Ownership and purpose

This repository owns GitHub personal-brand appearance verification, not GitHub account settings. MoonWake Sixth Gear orchestrates work but does not own profile imagery or this contract. The current public profile stays on its independently verified V13 release. The active V14 motion/light-theme review (#50) is not modified by this audit.

The immutable, dated screenshot transcription is in assets/github-theme-baseline.v1.json. It records the GitHub settings UI visible on 2026-12-06: Single theme and Sync with system; Light default, Light protanopia and deuteranopia, Light tritanopia, Dark default, Dark protanopia and deuteranopia, Dark tritanopia, and Soft dark. Screenshot-derived information is historical evidence, NOT a live API or permanent seven-theme assumption. Some choices are preview/beta. GitHub may add, remove, rename or gate themes over time.

Current provider documentation: https://docs.github.com/en/get-started/accessibility/managing-your-theme-settings ; accessibility animation controls: https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-accessibility-settings . Contrast applies independently, and animated GIF behavior can follow the operating system's reduced-motion preference.

## Four independent evidence layers

1. **Baseline provenance:** timestamped UI transcription, scope of user-provided captures, official documentation link, no public screenshots or account preferences.
2. **Current UI discovery:** authorized read-only browser inspection of the current GitHub Appearance page and mode choices. Every mode observation requires a capture digest and explicit completeness. A partial browser view can discover a new theme but CANNOT prove an old one was removed.
3. **Rendered profile compatibility:** each currently discovered variant, normal/increased contrast, allowed/reduced motion, and the independently selected OS/browser color-scheme media preference. Generate a dynamic matrix; do not assume the historic baseline is the active catalog. Capture the ACTUAL profile URL, not a themed mockup. Store screenshot files and auth/browser context only in authorized private local storage.
4. **Release and human acceptance:** evaluate brightness, text contrast, legibility, page seams, palette integration, frame continuity, flicker, reduced-motion stills, and mobile widths. The numerical seam metric is informative, not an artistic pass. Final artwork approval remains separate from provider inventory, metadata receipts, CI and merge.

## Critical dual-theme mismatch canary

A GitHub account in Single theme mode can select Dark while Windows/browser media reports light (or vice versa). HTML picture sources using the CSS media query prefers-color-scheme may select by **system media preference**, not GitHub's visual theme selector; do not assume they are equal. Test both mismatched directions and record the rendered result in each current theme variant. GitHub's documented picture media pattern is at https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github . Whether GitHub's own theme-specific image fragments respond to each variant must be established in real browser tests rather than inferred from CSS names. This is a verification risk, not authorization to rework the active README.

## Local host agent: exact follow-through

First read AGENTS.md, the current brand copy and release guards, this contract, and Sixth Gear's current canonical release. Keep all approved art source bytes and screenshots outside Git. Do not mutate GitHub's live theme choice, contrast settings or accessibility options simply to enumerate catalog alternatives. If the current account displays only one mode, record PARTIAL_CATALOG. Full exploration requires a separately approved browser/test-account route, with restoration and post-restoration readback if preferences were changed by an authorized operator.

Use a browser/DOM adapter or manual accessibility-tree capture to produce a private observation JSON with this shape:

~~~json
{
  "schema_version": "github-theme-observation/v1",
  "captured_at": "2026-12-06T21:30:00Z",
  "page_url": "https://github.com/settings/appearance",
  "read_only": true,
  "mode_observations": [
    {
      "name": "Single theme",
      "complete_options": true,
      "capture_sha256": "<sha256 of actual private capture>",
      "themes": [
        {"label": "Light default", "family": "light"},
        {"label": "Dark default", "family": "dark"}
      ]
    }
  ],
  "candidate_asset_sha256": "<sha256 of the pinned candidate asset>",
  "visual_evidence": []
}
~~~

This is an illustrative PARTIAL observation, NOT a complete theme inventory and NOT a valid digest until real captures replace the placeholders. Preserve platform-visible labels; do not invent GitHub internal identifiers. If the UI changes, update the browser adapter and characterize new labels, rather than editing the baseline to make drift disappear. Different observed modes need distinct captures.

Execute from the root of a clean authorized checkout:

~~~sh
python scripts/github_theme_provenance.py baseline
python scripts/github_theme_provenance.py plan --observation /private/github-appearance-observation.json
python scripts/github_theme_provenance.py plan --observation /private/github-appearance-observation.json --require-complete
python scripts/github_theme_provenance.py measure --screenshot /private/profile-dark-default.png --rect X Y W H
python -m unittest discover -s scripts -v
python scripts/profile_release.py verify --base <full-current-origin-main-sha>
~~~

The plan outputs a fresh theme matrix, light/dark sync pairing matrix, additions/removals relative to the 2026-12-06 evidence, missing case receipts, and evidence freshness. The initial screenshot baseline has seven variants, 56 theme/contrast/motion/OS-media cases and 12 light/dark sync pairs; new variants alter these counts dynamically. A complete browser matrix with matching digests yields REVIEW_READY_NOT_ARTISTICALLY_APPROVED, not a live certification. Stale observations and incomplete cases reject strict readiness. Full-page screenshot measurements require Pillow, are read-only and include SHA-256 of real pixels.

Do not place usernames, private browser UI, full screenshots, browser user-data directories, authenticated HTML, profile access tokens, personal source art, private image hashes, or personal settings in public Git. For review, publish only redacted/non-identifying summarized metrics and SHA-pinned code state; keep original evidence securely with the operator.

## Acceptance and transfer

- P141: parent thesis fixed as dynamic GitHub theme provenance and actual profile compatibility; no unrelated aesthetic re-render.
- P95 / P82: historical baseline, dynamic catalog contract, incomplete-observation and drift failure modes, positive/negative fixtures.
- P08: host certifier must observe actual GitHub mode catalog and rendered profile under authorized settings; this general-chat runtime has NO host/browser certification of those surfaces.
- P07 / P124: repository script, regression tests, approved path admission, PR checks and branch readback; integrate no changes into V13/V14 artwork.
- P83: independently challenge stale evidence, inconsistent screenshot digests, missing cases, false certification, and regressions before landing.

Promote only after complete local host runtime/browser evidence, independent review, passing profile scope/full test suite, authorized merge and main branch readback. A branch or PR is not a live profile update. Future renderers should consume a current observation receipt rather than a hardcoded style enumeration.

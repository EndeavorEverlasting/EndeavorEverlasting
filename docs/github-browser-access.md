# GitHub browser-first access and session reuse

**Owner:** `EndeavorEverlasting/EndeavorEverlasting` · **Contract:** `github-browser-access/v1`

## Desired operating behavior

For Github.com UI work, a local or browser-equipped agent must **open GitHub in an authorized authenticated browser session**, preferably the operator's *already signed-in browser*. Reuse the session and verify its active account rather than introducing a fresh repository-specific sign-in dialog, manual token handoff, or repeated requests for credentials. GitHub identity is a provider property, not a self-created authority granted by a repository document.

Opening a URL alone, GitHub connector login, a browser tab title, or a screenshot of a publicly accessible profile does **not** prove that the browser is authenticated. To declare browser proof, inspect the authenticated account-only GitHub Appearance/Settings page and resolve the logged-in actor. The current target account is `EndeavorEverlasting`; a different actor cannot certify the operator's personal profile UI.

**Important security boundary:** browser session reuse avoids redundant authentication ceremonies only while GitHub considers the session authorized. Never disable GitHub 2FA, passkeys, sudo mode, SSO, authorization checks or platform-required reauthentication. Never intercept, copy, re-export or commit session cookies, local storage, password, OTP, passkey, recovery codes or bearer tokens. GitHub may legitimately ask for reauthentication on sensitive actions, even in a signed-in browser. Do not override those prompts, and do not claim an authenticated browser grants access to an API/CLI transport using a separate credential scheme.

## Deterministic agent route

1. **Identify the work surface.** For account settings, GitHub Appearance, visual profile certification, or other actual website UI actions, use the browser route. For normal source edits, commits, CI, issues and PR operations, the existing authenticated GitHub connector or locally approved `gh`/Git transport may execute without needing a new browser login. Never block independent repository code work just because an agent lacks a GUI.
2. **Open the already-authenticated browser.** Prefer the active desktop/browser computer-use adapter. Navigate directly to `https://github.com/settings/appearance` and inspect real Settings UI and the current signed-in account. On a host with only the default browser opener, run `python scripts/github_browser_access.py open --url https://github.com/settings/appearance`; the result is `OPENED_UNVERIFIED`, not a certification.
3. **Use a reusable private local browser profile when necessary.** If the agent's computer-use tooling cannot attach to the existing browser, an authorized host with Playwright and a GUI can run the `probe` command below. The dedicated persistent profile is located **outside this Git repository**, retains its previously authorized GitHub session on that host, and must not be uploaded or synchronized into a public artifact. Initial authentication, if needed, belongs to the operator using GitHub's own flow.
4. **Classify actual browser state.** `AUTHENTICATED_BROWSER` requires observed account-only Appearance UI and an observed expected account actor. `OPENED_UNVERIFIED`, `ACTOR_NOT_OBSERVED`, `ACTOR_MISMATCH`, `AUTH_REQUIRED` or `REAUTH_REQUIRED` never mean authenticated proof. On challenges, preserve the session and surface the *real* GitHub requirement, not a second repository-designed approval gate.
5. **Continue maximum authorized work.** When the browser is authenticated, conduct the UI inspection without asking for another login. If no browser is available in a cloud/connector runtime, continue independent repository code and hosted tests using authenticated provider tools, and record `BROWSER_NOT_OBSERVED` for host-only acceptance. For account-only or visually rendered claims, the local P08 certifier must still observe the real browser; a connector or CI cannot substitute.
6. **Record evidence and move forward.** A useful private receipt includes host/adapter kind, read-only target URL, time, observed actor, session/proof class, target repo and exact commit. Never persist browser profile paths that expose operator identity in the public repository. Browser observation is independent from commit, merge, published README and artistic approval.

## Local commands

```sh
# Reuse the default system browser and its normal signed-in session.
python scripts/github_browser_access.py open --url https://github.com/settings/appearance

# Optional when no computer-use adapter can inspect the system browser:
# Playwright must be provisioned locally, with a GUI and an operator-private path.
python scripts/github_browser_access.py probe --channel chrome --profile-dir "/private/location/github-agent-browser" --expected-actor EndeavorEverlasting

# Offline deterministic regression checks.
python -m unittest discover -s scripts -p 'test_github_browser_access.py' -v
```

The optional `probe` launches a dedicated persistent Playwright profile rather than attempting to attach to or steal an existing Chrome profile. It navigates to the account-only Appearance surface and checks visible page markers plus the account login metadata. A GitHub UI markup change can legitimately produce `ACTOR_NOT_OBSERVED` or `AUTH_NOT_OBSERVED`; the agent must inspect that browser directly rather than invent a pass or request a needless password reset. A successful automated probe does not authorize account mutations.

A newly provisioned private Playwright profile may have **no existing login** and will require an ordinary GitHub sign-in; prefer the existing operator browser first to avoid creating that needless ceremony. Operator-required passkeys and platform challenges remain legitimate security actions, not errors to suppress.

## Relation to current profile provenance and releases

GitHub theme availability is time-dependent. Current theme/contrast/media checks in provenance PR #52 and host certification issue #53 should consume a browser-authenticated account observation from this route. The static profile artwork and README release remain independently gated by `scripts/profile_release.py`, existing visual tests and human artistic acceptance. No account settings, live source, visual assets or approved masks are changed by this browser-access implementation.

## Closers and verification ladder

- **P83:** challenge stale claims that GitHub was actually opened or authenticated; distinguish OPENED, AUTHENTICATED, ACCOUNT MATCHED, AUTHORIZED, and LIVE OBSERVED.
- **P03:** build this repo's actual route and tests, first on an isolated branch.
- **P141:** compare authenticated-existing-browser reuse, isolated private profile and connector-only fallback; select the least-friction route that can still observe the target UI.
- **P124:** integrate one implementation with AGENTS, scope checks, tests and existing profile workflows; don't create a parallel authority.
- **P04:** dispatch host/browser-only certification only through a valid local adapter. Do not call a written handoff executed.
  
**Host-only evidence ceiling:** this change can be code/CI certified remotely; the actual signed-in browser observation is a separate local runtime result. If a host agent cannot observe a browser, preserve this explicit successor instead of claiming success.

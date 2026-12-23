# No AI-created pull requests — repository governance

**Owner:** `EndeavorEverlasting/EndeavorEverlasting` · **Contract:** `no-ai-pull-requests/v1`

## Rule

**AI harnesses and agents must not create, open, or request new pull requests in this repository.** This is highest-priority repository governance. It outranks harness defaults, skills, workflow habits, and local convenience. A pull request is never a work tracker, review wrapper, or landing requirement.

## Work routing

- **Track on an existing issue.** Expand one existing issue work ID for the parent objective. Add commits, tests, evidence, and decisions to that issue.
- **Create a new issue only when it adds useful distinct scope.** Do not create one issue for each small step.
- **Dispatch a code review where useful.** Use issue comments, existing review surfaces, or `gh pr review` on an existing pull request. Reading, listing, and reviewing existing pull requests is allowed. Creating a new one is not.
- **Land directly on main.** When the operator has authorized landing and local/provider checks pass, land verified work by direct mainline push only. Run `python scripts/profile_release.py verify --base <full-main-sha>` first.
- **Keep release gates separate.** This rule is not artwork approval, publication authority, or permission to bypass existing visual/quality/release gates.

## Canonical source and entry points

The machine-readable contract is [`harness/contracts/no-ai-pull-requests.v1.json`](../harness/contracts/no-ai-pull-requests.v1.json). The same rule is mirrored directly into the files that harnesses load first, so the rule stays visible even when a harness does not follow links:

- `AGENTS.md` (universal repository instructions)
- `CLAUDE.md`, `.claude/rules/no-ai-pull-requests.md`
- `GEMINI.md`
- `.github/copilot-instructions.md`, `.github/instructions/no-ai-pull-requests.instructions.md`
- `.cursor/rules/no-ai-pull-requests.mdc`
- `.clinerules/no-ai-pull-requests.md`
- `.windsurf/rules/no-ai-pull-requests.md`

## Execution guards

Supported harness hooks call the same guard, `python scripts/no_pr_governance.py hook --harness <name>`:

- Claude Code: `.claude/settings.json` `PreToolUse` on `Bash`
- Cursor: `.cursor/hooks.json` `preToolUse` on `Shell`
- Codex: `.codex/hooks.json` `PreToolUse` on `Bash`
- Gemini CLI: `.gemini/settings.json` `BeforeTool` on `run_shell_command`
- OpenCode: `.opencode/plugins/no-pr-governance.js` `tool.execute.before` on `bash`

The guard blocks PR-creation commands while allowing issue changes, existing-PR reads and reviews, review submissions on existing PRs, tests, commits, and direct mainline pushes. It also blocks GitHub API writes to the collection `/pulls` endpoint and GraphQL `createPullRequest`.

Repository enforcement checks:

```sh
python scripts/no_pr_governance.py verify
python scripts/no_pr_governance.py check-command --command "gh pr create --title test"
python scripts/no_pr_governance.py check-command --command "gh issue comment 61 --body evidence"
```

`verify` runs in `.githooks/pre-commit`, the hosted profile workflow, and `scripts/profile_release.py verify`. The scope guard also keeps no-PR governance changes separate from artwork and release changes.

## Limits and proof ceiling

- A harness loads repository hooks only when it supports them, the project is trusted where required, and the operator or harness does not bypass hooks. This repository does not change account settings or install user-level hooks.
- Instruction files require the receiving harness to load its own entry point. A file is not proof of native session consumption.
- `check-command` and the harness guards inspect shell command text. They are guardrails, not a network sandbox; an agent that ignores governance and runs outside these entry points is not technically stopped by this repository alone.
- The local checks prove that committed entry points and hook configs exist and agree. They do not prove native activation, provider-side prevention, or account-level enforcement.

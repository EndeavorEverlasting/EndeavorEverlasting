# Repository governance — Claude Code entry point

<!-- no-ai-pull-requests:v1 -->

Read `AGENTS.md` and `harness/contracts/no-ai-pull-requests.v1.json` before acting. **Highest-priority repository governance: AI harnesses and agents must not create, open, or request new pull requests in EndeavorEverlasting/EndeavorEverlasting.**

- Expand one existing issue work ID for the parent objective. Create a new issue only when it adds useful distinct scope.
- Dispatch a code review where useful through issue comments, existing review surfaces, or `gh pr review` on an existing pull request. Do not create a pull request as a review wrapper.
- Land verified work by direct mainline push only after operator authorization and checks pass. Do not create a pull request as a landing requirement.
- The `.claude/settings.json` `PreToolUse` hook runs `python scripts/no_pr_governance.py hook --harness claude` and blocks PR-creation shell commands. `python scripts/no_pr_governance.py verify` checks all harness entry points.

@AGENTS.md

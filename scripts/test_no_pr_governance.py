"""Regression cases for the cross-harness no-AI-pull-request governance guard."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import no_pr_governance as gov

ROOT = Path(__file__).resolve().parents[1]


class NoPrGovernanceTests(unittest.TestCase):
    def test_committed_entry_points_and_hooks_agree(self):
        result = gov.verify()
        self.assertGreaterEqual(result["entry_points"], 9)
        self.assertEqual(set(gov.load_contract()["hooks"]),
                         {"claude", "cursor", "codex", "gemini", "opencode"})

    def test_json_hooks_run_from_a_subdirectory(self):
        contract = gov.load_contract()
        subdirectory = ROOT / "scripts"

        def commands(value):
            if isinstance(value, dict):
                for item in value.values():
                    yield from commands(item)
            elif isinstance(value, list):
                for item in value:
                    yield from commands(item)
            elif isinstance(value, str) and "scripts/no_pr_governance.py" in value:
                yield value

        for harness in ("claude", "cursor", "codex", "gemini"):
            with self.subTest(harness=harness):
                config = json.loads((ROOT / contract["hooks"][harness]["config"]).read_text(encoding="utf-8"))
                configured = list(commands(config))
                self.assertEqual(len(configured), 1)
                for tool_command, blocked in (("gh pr create --title x", True),
                                              ("gh issue view 61", False)):
                    payload = {"tool_name": "Bash", "tool_input": {"command": tool_command}}
                    result = subprocess.run(
                        configured[0], shell=True, cwd=subdirectory, text=True,
                        input=json.dumps(payload), capture_output=True, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertNotIn("No such file or directory", result.stderr)
                    if harness in ("claude", "codex"):
                        output = json.loads(result.stdout) if result.stdout.strip() else {}
                        decision = output.get("hookSpecificOutput", {}).get("permissionDecision")
                    elif harness == "cursor":
                        decision = json.loads(result.stdout).get("permission")
                    else:
                        decision = json.loads(result.stdout).get("decision")
                    self.assertEqual(decision, "deny" if blocked else ("allow" if harness == "cursor" else None))

    def test_blocked_pr_creation_commands(self):
        blocked = (
            "gh pr create --title AI --body change",
            "gh   pr   create --fill",
            "echo ready && gh pr create --draft",
            "gh pr new",
            "hub pull-request -m title",
            "glab mr create --title title",
            "gh api repos/EndeavorEverlasting/EndeavorEverlasting/pulls -f title=change",
            "gh api --method POST repos/EndeavorEverlasting/EndeavorEverlasting/pulls",
            "gh api graphql -f query='mutation { createPullRequest(input:{}) { pullRequest { number } } }'",
            "curl -X POST https://api.github.com/repos/EndeavorEverlasting/EndeavorEverlasting/pulls -d '{}'",
            "curl --data '{}' https://api.github.com/repos/EndeavorEverlasting/EndeavorEverlasting/pulls",
        )
        for command in blocked:
            with self.subTest(command=command):
                self.assertIsNotNone(gov.blocked_reason(command))

    def test_allowed_issue_review_and_mainline_commands(self):
        allowed = (
            "gh issue view 61",
            "gh issue comment 61 --body evidence",
            "gh issue create --title Distinct --body useful-new-scope",
            "gh pr view 50",
            "gh pr list --state open",
            "gh pr review 50 --comment --body review",
            "gh api repos/EndeavorEverlasting/EndeavorEverlasting/pulls/50/reviews -X POST -f body=review",
            "git push origin HEAD:main",
            "python scripts/profile_release.py verify --base 0123456789012345678901234567890123456789",
            "echo done",
        )
        for command in allowed:
            with self.subTest(command=command):
                self.assertIsNone(gov.blocked_reason(command))

    def test_hook_payload_shapes_and_responses(self):
        claude = {"tool_name": "Bash", "tool_input": {"command": "gh pr create --title x"}}
        self.assertEqual(gov.command_from_payload(claude), "gh pr create --title x")
        self.assertEqual(gov.command_from_payload({"tool_name": "Bash", "tool_input": {"command": "gh issue view 61"}}),
                         "gh issue view 61")
        self.assertEqual(gov.command_from_payload({"tool_input": {"args": ["gh", "pr", "create"]}}),
                         "gh pr create")
        for harness in ("claude", "codex"):
            stdout, code, _ = gov.hook_response(harness, "gh pr create")
            self.assertEqual(code, 0)
            self.assertEqual(stdout["hookSpecificOutput"]["permissionDecision"], "deny")
            allow, code, _ = gov.hook_response(harness, "gh issue view 61")
            self.assertEqual((allow, code), ({}, 0))
        cursor, code, _ = gov.hook_response("cursor", "gh pr create")
        self.assertEqual(cursor["permission"], "deny")
        self.assertEqual(code, 0)
        self.assertEqual(gov.hook_response("cursor", "gh issue view 61")[0], {"permission": "allow"})
        gemini, code, _ = gov.hook_response("gemini", "gh pr create")
        self.assertEqual(gemini["decision"], "deny")
        self.assertEqual(code, 0)
        self.assertEqual(gov.hook_response("gemini", "gh issue view 61")[0], {})
        stdout, code, stderr = gov.hook_response("generic", "gh pr create")
        self.assertIsNone(stdout)
        self.assertEqual(code, 2)
        self.assertIn("no-ai-pull-requests/v1", stderr)

    def test_verify_rejects_missing_or_weakened_entry_point(self):
        contract = gov.load_contract()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original_root = gov.ROOT
            try:
                gov.ROOT = root
                # First prove missing files fail closed.
                with self.assertRaisesRegex(ValueError, "Missing entry point"):
                    gov.verify()
                # Then copy only the current files and mutate one rule phrase.
                for relative in contract["entry_points"]:
                    destination = root / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text((ROOT / relative).read_text(encoding="utf-8"), encoding="utf-8")
                target = root / contract["entry_points"][1]
                target.write_text(target.read_text(encoding="utf-8").replace(
                    "must not create", "may create"), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "missing required rule phrase"):
                    gov.verify()
            finally:
                gov.ROOT = original_root

    def test_contract_keeps_issue_expansion_and_useful_new_issues(self):
        contract = gov.load_contract()
        self.assertIn("Expand one existing issue work ID", contract["routing"]["tracking"])
        self.assertIn("Create a new issue only when it adds useful distinct scope",
                      contract["routing"]["new_issues"])
        self.assertIn("Dispatch a code review where useful", contract["routing"]["review"])
        self.assertIn("direct mainline push only", contract["routing"]["landing"])
        self.assertIn("must not create, open, or request new pull requests", contract["rule"])

    def test_scope_guard_keeps_governance_separate_from_artwork(self):
        import verify_profile_scope as scope
        self.assertIn("scripts/no_pr_governance.py", scope.NO_PR_GOVERNANCE)
        scope.verify_changes(scope.NO_PR_GOVERNANCE | {"AGENTS.md"})
        for path in ("assets/hero.png", "assets/profile-releases/v16/assets/stitch-pulse.gif",
                     "assets/profile-prototypes/art-evolution-comparison-20261213/README.md"):
            with self.subTest(path=path), self.assertRaisesRegex(scope.ProfileScopeError, "separately"):
                scope.verify_changes(scope.NO_PR_GOVERNANCE | {path})
        scope.verify_no_pr_contract((ROOT / "AGENTS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

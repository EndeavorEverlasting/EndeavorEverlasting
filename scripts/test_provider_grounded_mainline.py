"""Synthetic provider responses cannot authenticate GitHub or claim native effects."""
from __future__ import annotations

import copy
import unittest
from provider_grounded_mainline import inspect_mainline, TerminalHold

REPO = "EndeavorEverlasting/synthetic-owner"
PATH = "docs/handoff/synthetic.md"
BLOB = "a" * 40
HEAD = "b" * 40
BRANCH = "main"
PREFIX = f"repos/{REPO}"


def responses():
    return {PREFIX: {"full_name": REPO, "default_branch": BRANCH},
            f"{PREFIX}/branches/{BRANCH}": {"commit": {"sha": HEAD}},
            f"{PREFIX}/contents/{PATH}?ref={HEAD}":
                {"type": "file", "path": PATH, "sha": BLOB}}


def check(mock=None, **kwargs):
    snapshots = responses() if mock is None else mock
    return inspect_mainline(REPO, PATH, BLOB,
                            fetch=lambda endpoint: copy.deepcopy(snapshots[endpoint]),
                            **kwargs)


class MainlineTerminalTests(unittest.TestCase):
    def test_fixture_never_becomes_live_proof(self):
        result = check()
        self.assertEqual(result["state"], "SYNTHETIC_PROVIDER_DOUBLE_NO_PROOF")
        self.assertFalse(result["provider_verified"])
        for key in ("tests_executed_proved", "independent_review_proved",
                    "host_agent_consumed", "native_external_effects_proved",
                    "mutation_authorized"):
            self.assertFalse(result[key])

    def test_exact_blob_mismatch_hold(self):
        p = responses(); p[f"{PREFIX}/contents/{PATH}?ref={HEAD}"]["sha"] = "c" * 40
        with self.assertRaisesRegex(TerminalHold, "BLOB_MISMATCH"):
            check(p)

    def test_file_identity_wrong_hold(self):
        for replacement in ({"type": "dir", "path": PATH, "sha": BLOB},
                            {"type": "file", "path": "docs/handoff/other.md", "sha": BLOB}):
            p = responses(); p[f"{PREFIX}/contents/{PATH}?ref={HEAD}"] = replacement
            with self.assertRaisesRegex(TerminalHold, "FILE_IDENTITY_MISMATCH"):
                check(p)

    def test_fake_repo_and_head_hold(self):
        p = responses(); p[PREFIX]["full_name"] = "Other/repo"
        with self.assertRaisesRegex(TerminalHold, "REPOSITORY_IDENTITY_MISMATCH"):
            check(p)
        with self.assertRaisesRegex(TerminalHold, "EXPECTED_HEAD_MISMATCH"):
            check(expected_head_sha="f" * 40)

    def test_bad_inputs_hold_before_api(self):
        for path in ("../secret", "docs/../x", "/tmp/a", "a\\b", "https://other.invalid/a"):
            with self.assertRaisesRegex(TerminalHold, "REPOSITORY_PATH_INVALID"):
                inspect_mainline(REPO, path, BLOB, fetch=lambda _: {})
        for repository in ("other", "../a", "a/b/c"):
            with self.assertRaisesRegex(TerminalHold, "REPOSITORY_INVALID"):
                inspect_mainline(repository, PATH, BLOB, fetch=lambda _: {})

    def test_invalid_content_identity_not_finalized(self):
        p = responses(); p[f"{PREFIX}/contents/{PATH}?ref={HEAD}"] = None
        with self.assertRaisesRegex(TerminalHold, "FILE_IDENTITY_MISMATCH"):
            check(p)

    def test_head_change_between_reads_is_hold(self):
        p = responses(); attempts = [0]
        def fetch(path):
            if path == f"{PREFIX}/branches/{BRANCH}":
                attempts[0] += 1
                if attempts[0] == 2:
                    return {"commit": {"sha": "f" * 40}}
            return copy.deepcopy(p[path])
        with self.assertRaisesRegex(TerminalHold, "HEAD_MOVED"):
            inspect_mainline(REPO, PATH, BLOB, fetch=fetch)

    def test_alternate_default_branch_admitted(self):
        p = responses(); p[PREFIX]["default_branch"] = "trunk"
        p[f"{PREFIX}/branches/trunk"] = p.pop(f"{PREFIX}/branches/main")
        p[f"{PREFIX}/contents/{PATH}?ref={HEAD}"] = {"type":"file", "path":PATH,"sha":BLOB}
        self.assertEqual(check(p)["default_branch"], "trunk")

    def test_malformed_default_branch_rejected(self):
        p = responses(); p[PREFIX]["default_branch"] = "../main"
        with self.assertRaisesRegex(TerminalHold, "DEFAULT_BRANCH_INVALID"):
            check(p)


if __name__ == "__main__":
    unittest.main()

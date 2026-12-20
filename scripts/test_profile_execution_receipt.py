import unittest
from profile_execution_receipt import assess, consume


def user(key):
    return {"type": "user", "turnPromptId": key, "message": {"content": "PRIVATE"}}


def assistant(key, effort="low", model="claude-synthetic", usage=True):
    counts = dict(input_tokens=2, cache_creation_input_tokens=3, cache_read_input_tokens=5, output_tokens=7, output_tokens_details={"thinking_tokens": 4}) if usage else None
    return {"type": "assistant", "perTurnEffort": effort, "effort": effort, "requestedModel": model,
            "message": {"id": key, "model": model, "usage": counts, "content": "PRIVATE"}}


STOP = {"type": "system", "subtype": "stop_hook_summary", "preventedContinuation": False}


class ReceiptTests(unittest.TestCase):
    def run_rows(self, rows, running=False, completed=1):
        return consume([{"sessionId": "synthetic", **row} for row in rows], {"model": "claude-synthetic", "effort": "low", "completedTurns": completed, "cliSessionId": "synthetic"}, {"isRunning": running, "cliSessionId": "synthetic"}, "a" * 64)

    def test_dedup_and_native_low(self):
        r = self.run_rows([user("u"), assistant("m"), assistant("m"), STOP])
        q = r["queries"][0]
        self.assertEqual(q["message_count"], 1)
        self.assertEqual(q["native_identities"][0]["native_effort"], "low")
        self.assertEqual((q["input_total"], q["output_total"], q["reasoning_output_subset"]), (10, 7, 4))
        self.assertNotIn("PRIVATE", str(r))
        self.assertFalse(r["automatic_capture_installed"])
        self.assertFalse(q["ranking_authorized"])

    def test_open_at_capture_not_interrupted_or_complete(self):
        r = self.run_rows([user("u"), assistant("m"), STOP, user("v"), assistant("n")], True)
        self.assertEqual(r["query_coverage"]["completed_stop_events"], 1)
        self.assertEqual(r["queries"][1]["evaluation"]["boundary"], "OPEN_AT_CAPTURE")
        self.assertEqual(r["sprint_boundary"], "NOT_DECLARED_BY_EXPORT")

    def test_missing_metadata_stays_unknown(self):
        q = self.run_rows([user("u"), assistant("m", None, None, False), STOP])["queries"][0]
        self.assertEqual(q["native_identities"][0]["native_effort"], "UNKNOWN")
        self.assertIsNone(q["input_total"])
        self.assertIsNone(q["output_total"])

    def test_partial_meter_does_not_claim_full_total(self):
        q = self.run_rows([user("u"), assistant("m"), assistant("n", usage=False), STOP])["queries"][0]
        self.assertEqual(q["usage_coverage"], {"observed": 1, "total": 2})
        self.assertIsNone(q["input_total"])

    def test_mixed_effort_is_not_collapsed(self):
        q = self.run_rows([user("u"), assistant("m"), assistant("n", "high"), STOP])["queries"][0]
        self.assertEqual({i["native_effort"] for i in q["native_identities"]}, {"low", "high"})

    def test_conflicting_and_replayed_message(self):
        for rows in ([user("u"), assistant("m"), assistant("m", "high")], [user("u"), assistant("m"), STOP, user("v"), assistant("m")]):
            with self.assertRaisesRegex(ValueError, "CONFLICTING_OR_REPLAYED"):
                self.run_rows(rows)

    def test_orphan_and_duplicate_stop(self):
        for rows in ([assistant("m")], [user("u"), STOP, STOP], [user("u"), user("u")]):
            with self.assertRaises(ValueError):
                self.run_rows(rows)

    def test_missing_stop_is_not_completion(self):
        q = self.run_rows([user("u"), assistant("m")])["queries"][0]
        self.assertEqual(q["evaluation"]["boundary"], "TERMINAL_EVENT_MISSING")

    def test_stable_query_identity_across_export_snapshots(self):
        rows = [{"sessionId": "synthetic", **row} for row in [user("u"), assistant("m"), STOP]]
        meta = {"cliSessionId": "synthetic", "completedTurns": 1}
        state = {"cliSessionId": "synthetic"}
        a = consume(rows, meta, state, "a" * 64)
        b = consume(rows, meta, state, "b" * 64)
        self.assertEqual(a["queries"][0]["query_digest"], b["queries"][0]["query_digest"])
        self.assertNotEqual(a["export_sha256"], b["export_sha256"])
        with self.assertRaisesRegex(ValueError, "FOREIGN_SESSION"):
            consume([dict(rows[0], sessionId="foreign")], meta, state, "a" * 64)
        with self.assertRaisesRegex(ValueError, "UNBOUND_SESSION"):
            consume(rows, meta, {"cliSessionId": "foreign"}, "a" * 64)

    def test_evaluation_at_query_and_sprint_boundaries(self):
        for boundary in ("QUERY_COMPLETED", "QUERY_FAILED", "QUERY_INTERRUPTED", "SPRINT_COMPLETED", "SPRINT_FAILED", "SPRINT_INTERRUPTED"):
            r = assess(boundary, ["a", "b"], ["a"], "a" * 64)
            self.assertEqual((r["accepted_claimed"], r["total"]), (1, 2))
            self.assertTrue(r["continue_safe_work"])
            self.assertFalse(r["trust_promotion"])
        with self.assertRaises(ValueError):
            assess("SPRINT_COMPLETED", ["a"], ["b"], "a" * 64)
        with self.assertRaises(ValueError):
            assess("QUERY_COMPLETED", ["a"], ["a"], None)


if __name__ == "__main__":
    unittest.main()

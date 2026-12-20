"""Regression tests: catalog drift is not mistaken for verified visual release."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from github_theme_provenance import (ThemeEvidenceError, evaluate, make_matrix,
                                     make_sync_pairs, measure_seam, validate_baseline)


BASELINE = json.loads(
    (Path(__file__).resolve().parents[1] / "assets/github-theme-baseline.v1.json").read_text(encoding="utf-8")
)
NOW = datetime(2026, 12, 6, 22, 0, tzinfo=timezone.utc)
DIGEST = "a" * 64


def observed(names=("Single theme", "Sync with system"), *, complete=True, variants=None):
    themes = variants if variants is not None else BASELINE["variants"]
    return {
        "schema_version": "github-theme-observation/v1",
        "captured_at": "2026-12-06T21:30:00Z",
        "page_url": "https://github.com/settings/appearance",
        "read_only": True,
        "mode_observations": [
            {"name": name, "complete_options": complete, "capture_sha256": sha256(name.encode()).hexdigest(),
             "themes": json.loads(json.dumps(themes))}
            for name in names
        ],
        "visual_evidence": [],
    }


class ThemeProvenanceTests(unittest.TestCase):
    def test_initial_screenshot_baseline_is_not_a_live_catalog(self):
        variants = validate_baseline(BASELINE)
        self.assertEqual(len(variants), 7)
        self.assertEqual(len(make_matrix(variants)), 56)
        self.assertEqual(len(make_sync_pairs(variants)), 12)

    def test_complete_catalog_still_requires_actual_rendered_receipts(self):
        result = evaluate(BASELINE, observed(), now=NOW)
        self.assertTrue(result["catalog_complete"])
        self.assertEqual(result["status"], "VISUAL_EVIDENCE_INCOMPLETE")
        self.assertEqual(result["matrix_total"], 56)
        self.assertEqual(len(result["missing_visual_cases"]), 56)
        self.assertIn("independent", result["proof_ceiling"])

    def test_os_color_scheme_is_not_assumed_to_match_selected_github_theme(self):
        matrix = make_matrix(validate_baseline(BASELINE))
        mismatches = [c for c in matrix if c["family"] != c["system_color_scheme"]]
        self.assertEqual(len(mismatches), 28)
        self.assertTrue(any(c["family"] == "dark" and c["system_color_scheme"] == "light"
                            for c in mismatches))
        self.assertTrue(any(c["family"] == "light" and c["system_color_scheme"] == "dark"
                            for c in mismatches))

    def test_new_theme_expands_live_matrix_without_manual_hardcoding(self):
        themes = BASELINE["variants"] + [{"label": "New dark theme", "family": "dark"}]
        result = evaluate(BASELINE, observed(variants=themes), now=NOW)
        self.assertEqual(result["catalog_drift"]["added"], ["New dark theme"])
        self.assertEqual(result["matrix_total"], 64)
        self.assertEqual(len(result["sync_pairs"]), 15)
        self.assertTrue(result["catalog_complete"])

    def test_partial_inspection_must_not_assert_removed_themes(self):
        subset = BASELINE["variants"][:2]
        result = evaluate(BASELINE, observed(names=("Single theme",), variants=subset), now=NOW)
        self.assertEqual(result["status"], "PARTIAL_CATALOG")
        self.assertFalse(result["catalog_drift"]["removal_assertion_permitted"])
        self.assertEqual(result["catalog_drift"]["possibly_removed"], [])
        self.assertEqual(result["mode_coverage"]["missing_baseline_modes"], ["Sync with system"])

    def test_full_inspection_may_report_variant_removed_not_silently_pass(self):
        result = evaluate(BASELINE, observed(variants=BASELINE["variants"][:-1]), now=NOW)
        self.assertEqual(result["catalog_drift"]["possibly_removed"], ["Soft dark"])

    def test_untrusted_mutations_and_missing_capture_are_rejected(self):
        changed = observed()
        changed["read_only"] = False
        with self.assertRaisesRegex(ThemeEvidenceError, "Account-mutating"):
            evaluate(BASELINE, changed, now=NOW)
        changed = observed()
        changed["mode_observations"][0]["capture_sha256"] = "not-a-digest"
        with self.assertRaisesRegex(ThemeEvidenceError, "capture digest"):
            evaluate(BASELINE, changed, now=NOW)
        changed = observed()
        changed["mode_observations"][1]["themes"][0]["family"] = "dark"
        with self.assertRaisesRegex(ThemeEvidenceError, "Conflicting"):
            evaluate(BASELINE, changed, now=NOW)

    def test_stale_capture_is_not_current_state(self):
        later = datetime(2026, 12, 9, tzinfo=timezone.utc)
        result = evaluate(BASELINE, observed(), now=later)
        self.assertEqual(result["status"], "STALE")

    def test_declarations_cannot_pretend_to_be_artistic_approval(self):
        packet = observed()
        packet["candidate_asset_sha256"] = "b" * 64
        for case in make_matrix(validate_baseline(BASELINE)):
            packet["visual_evidence"].append({
                **case, "screenshot_sha256": sha256((case["theme"] + case["contrast"]).encode()).hexdigest(), "asset_sha256": "b" * 64,
                "page_url": "https://github.com/EndeavorEverlasting"
            })
        result = evaluate(BASELINE, packet, now=NOW)
        self.assertEqual(result["visual_evidence_count"], 56)
        self.assertEqual(result["status"], "REVIEW_READY_NOT_ARTISTICALLY_APPROVED")
        self.assertEqual(result["missing_visual_cases"], [])
        packet["visual_evidence"][0]["asset_sha256"] = "c" * 64
        with self.assertRaisesRegex(ThemeEvidenceError, "differs"):
            evaluate(BASELINE, packet, now=NOW)

    def test_seam_measurement_uses_actual_screenshot_pixels(self):
        from PIL import Image
        with TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.png"
            image = Image.new("RGB", (16, 16), (20, 20, 20))
            for y in range(4, 12):
                for x in range(4, 12):
                    image.putpixel((x, y), (220, 220, 220))
            image.save(path)
            measured = measure_seam(path, (4, 4, 8, 8))
            self.assertEqual(measured["sample_count"], 32)
            self.assertGreater(measured["p95_normalized_seam_jump"], 0.7)
            self.assertEqual(len(measured["screenshot_sha256"]), 64)


if __name__ == "__main__":
    unittest.main()

"""Deterministic brand-decision and generator preflight regression suite."""
import json
from pathlib import Path
import unittest
from xml.sax.saxutils import escape

from brand_copy import (BrandContractError, MANIFEST, contains_words, inspect_candidate_svg,
                        load_contract, packet)

class BrandCopyTests(unittest.TestCase):
    def test_single_canonical_direction_and_gate_state(self):
        data, digest = load_contract()
        self.assertEqual(len(digest), 64)
        self.assertEqual(data["editorial"]["lead_candidate"],
                         "Turning everyday friction into robust systems.")
        self.assertEqual(data["editorial"]["profile_body_heading"], "Threading cohesion through chaos.")
        self.assertNotEqual(data["editorial"]["profile_body_heading"],
                            data["editorial"]["lead_candidate"])
        self.assertEqual(data["editorial"]["previous_supporting_copy"],
                         "Turning everyday friction into durable systems.")
        self.assertIn("robust systems", data["value_flow"]["outcome"])
        self.assertNotIn("durable systems", data["value_flow"]["outcome"])
        self.assertEqual(data["editorial"]["acceptable_but_not_lead"],
                         "Finding the structure beneath the chaos.")
        self.assertIn("Threading complexity into stability", data["editorial"]["explicitly_rejected"])
        self.assertIn("Threading stability through complexity", data["editorial"]["unapproved_superseded"])
        self.assertEqual(data["visual"]["protected_baseline"], "v11")
        self.assertEqual(data["visual"]["outputs"]["github"]["format"], "png")
        self.assertEqual(data["visual"]["outputs"]["github"]["width"], 2200)
        self.assertEqual(data["visual"]["outputs"]["github"]["height"], 715)
        self.assertEqual(data["gates"]["visual_approval"], "approved")
        self.assertEqual(data["gates"]["release_promotion"], "authorized_exact_approved_universal_png")
        self.assertEqual(data["gates"]["art_generation_dispatch"], "not_issued")
        self.assertEqual(data["gates"]["account_upload"], "not_authorized")

    def test_copy_packet_deterministic_and_never_dispatches(self):
        for platform, size in (("github", (2200, 715)), ("linkedin", (1584, 396))):
            with self.subTest(platform=platform):
                first = packet(platform)
                self.assertEqual(first, packet(platform))
                self.assertEqual((first["target"]["width"], first["target"]["height"]), size)
                self.assertFalse(first["dispatch_authorized"])
                self.assertTrue(first["visual_approved"])
                self.assertFalse(first["publish_authorized"])
                self.assertEqual(first["exact_bytes_required"], platform == "github")
                self.assertEqual(first["source_path"], "assets/brand-direction.v1.json")

    def test_contract_tampering_and_dead_phrases_fail_closed(self):
        base = json.loads(MANIFEST.read_text())
        for changed in (
            {"editorial": {**base["editorial"], "lead_candidate": "Threading complexity into stability"}},
            {"editorial": {**base["editorial"], "lead_candidate": "Threading stability through complexity"}},
            {"editorial": {**base["editorial"], "explicitly_rejected": []}},
            {"editorial": {**base["editorial"], "previous_supporting_copy": base["editorial"]["lead_candidate"]}},
            {"editorial": {**base["editorial"], "previous_supporting_copy": ""}},
            {"editorial": {**base["editorial"], "lead_candidate": base["editorial"]["previous_supporting_copy"]}},
            {"visual": {**base["visual"], "protected_baseline": "v10"}},
            {"gates": {**base["gates"], "art_generation_dispatch": "issued"}},
            {"gates": {**base["gates"], "visual_approval": "pending"}},
            {"visual": {**base["visual"], "outputs": {
                **base["visual"]["outputs"],
                "github": {**base["visual"]["outputs"]["github"], "format": "svg",
                           "width": 1200, "height": 390},
            }}},
        ):
            source = {**base, **changed}
            from tempfile import TemporaryDirectory
            with TemporaryDirectory() as directory:
                path = Path(directory) / "brand.json"
                path.write_text(json.dumps(source), encoding="utf-8")
                with self.assertRaises(BrandContractError):
                    load_contract(path)

    @staticmethod
    def sample(platform):
        p = packet(platform)
        headline = p["headline"]
        support = p["supporting_copy"]
        w, h = p["target"]["width"], p["target"]["height"]
        # Line splitting is allowed, not a semantic rewrite.
        first, second = headline.split(" into ", 1)
        second = "into " + second
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">'
                f'<title>Endeavor Everlasting — {escape(headline)}</title>'
                f'<desc>Brand: {escape(headline)}. Needle connects fragmented handoffs.</desc>'
                f'<text>{first}</text><text>{second}</text><text>{escape(support)}</text></svg>')

    def test_candidate_svg_canonical_copy_and_accessibility(self):
        with self.assertRaisesRegex(BrandContractError, "SVG textual preflight"):
            inspect_candidate_svg(self.sample("linkedin").replace('width="1584"', 'width="2200"')
                                  .replace('height="396"', 'height="715"'), "github")
        platform = "linkedin"
        good = self.sample(platform)
        receipt = inspect_candidate_svg(good, platform)
        self.assertEqual(receipt["copy_preflight"], "pass")
        self.assertEqual(receipt["visual_review"], "still_required")
        self.assertFalse(receipt["publish_authorized"])
        self.assertRaises(BrandContractError, inspect_candidate_svg, good, platform, "0"*64)
        for invalid in (
            good.replace("<text>into robust systems.</text>", "<text>into stability.</text>"),
            good.replace("<text>into robust systems.</text>", "<text>into durable systems.</text>"),
            good.replace("<desc>Brand:",
                         "<desc>Turning everyday friction into durable systems. Brand:"),
            good.replace("Turning everyday friction", "Threading complexity"),
            good.replace("<title>Endeavor", "<title>Threading complexity into stability. Endeavor"),
            good.replace("<desc>Brand:", "<desc>Threading stability through complexity. Brand:"),
            good.replace("<text>" + "I connect", "<text>" + "Bad connect"),
            good.replace('width="'+str(packet(platform)["target"]["width"])+'"', 'width="999"'),
        ):
            with self.subTest(invalid=invalid[:75]), self.assertRaises(BrandContractError):
                inspect_candidate_svg(invalid, platform)

    def test_legacy_public_art_and_copy_are_not_rewritten_by_preflight(self):
        source = Path(__file__).resolve().parents[1] / "assets/profile-releases/v11/assets/hero.svg"
        current = Path(__file__).resolve().parents[1] / "assets/hero.svg"
        self.assertEqual(source.read_bytes(), current.read_bytes())
        with self.assertRaises(BrandContractError):
            inspect_candidate_svg(current.read_bytes(), "github")
        self.assertTrue(contains_words("Threading\n complexity INTO stability!", 
                                       "Threading complexity into stability"))

if __name__ == "__main__":
    unittest.main()

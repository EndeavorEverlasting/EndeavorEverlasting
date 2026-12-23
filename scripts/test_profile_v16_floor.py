import hashlib
import json
import re
import sys
import unittest
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import verify_profile_visuals as visuals
from render_profile_motion import V16_COLORS

V16_TITLE = "V16 orbiting cloud drift and light knots — 2048 px strips"
V16_CONTRACT = ROOT / "docs/profile-v16-floor-to-finish.md"
V16_SPEC = ROOT / "docs/profile-v16-floor-to-finish-spec.md"
V16_HASHES = {
    "assets/hero.png": "76fcce6469819a2d6f428743269aa27c077a48b616fcb9771a4f45b23273c987",
    "assets/stitch-descent.gif": "64940aba1d504b7f751df07cda87efaaf185029f3c5712d68dabaf6422307b53",
    "assets/stitch-descent.png": "8e4b8497cc721a5508e5597fe93c996ee9f041a4c40fc687a484deddd50f4c9c",
    "assets/stitch-resume.gif": "23aaae32c8510dbc83cbb82ae2218e7ba3361e35a6241aa463a2a0cc4f32750a",
    "assets/stitch-resume.png": "ef139d89daddc796419ac73b18b754564cba91b4e073d53e4d16ae9eba6ebeef",
    "assets/stitch-pulse.gif": "c911849cd3ac8d74f0633bded14051d759600b4d0bc9278af566f76d7c4c1c62",
    "assets/stitch-pulse.png": "cb13795dabf0030b1caaa22eb097ec7b4543f6e9b6be745665794617c59e0c97",
}
V16_GATE_SUMMARY = {
    "width_px": 2048,
    "dimensions": {"opening": [2048, 674], "continuation": [2048, 905], "pulse": [2048, 674]},
    "gif_bytes_per_file_max": 3000000,
    "gif_aggregate_bytes_max": 9000000,
    "frame_count": 55,
    "frame_ms": 50,
    "colors": 64,
    "version_specific": True,
    "v11_floor_unchanged": True,
    "contained_orb_gate": True,
    "poster_equals_frame_1": True,
}
# Frozen digest of assets/profile-artwork-review.json::quality_floor_v16.
# Change only with a reviewed floor update and matching contract change.
V16_FLOOR_SHA256 = "3c1afe4ed8bf0af7baa4a823c98ee7ae8746f7c95e8cc9bec222b3b07d1c5129"
V16_DRIFT_SPEEDS = {"far": 5.669249580201913, "mid": 14.173123950504781, "near": 22.091474687532855}
V16_BYTES = {
    "stitch-descent.gif": 2611458,
    "stitch-resume.gif": 2882702,
    "stitch-pulse.gif": 2672744,
}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class V16FloorTests(unittest.TestCase):
    def test_v16_contract_pins_accepted_release_bytes(self):
        contract = V16_CONTRACT.read_text(encoding="utf-8")
        rows = dict(re.findall(
            r"^\| `assets/profile-releases/v16/assets/([^`]+)` \| `([0-9a-f]{64})` \|$",
            contract, re.MULTILINE))
        self.assertEqual(rows, {Path(path).name: digest for path, digest in V16_HASHES.items()})
        catalog = json.loads((ROOT / "assets/profile-releases.json").read_text(encoding="utf-8"))
        self.assertTrue(catalog["active"]["archive"])
        self.assertGreaterEqual(int(catalog["active"]["id"][1:]), 16)
        self.assertEqual(catalog["versions"]["v16"]["title"], V16_TITLE)
        self.assertIn(V16_TITLE, contract)
        for asset, digest in V16_HASHES.items():
            self.assertEqual(sha256_file(ROOT / "assets/profile-releases/v16" / asset), digest)
            self.assertEqual(catalog["versions"]["v16"]["files"][asset], digest)
            if catalog["active"]["id"] == "v16":
                self.assertEqual(sha256_file(ROOT / asset), digest)
        self.assertEqual(
            sha256_file(ROOT / "assets/profile-releases/v16/README.md"),
            catalog["versions"]["v16"]["files"]["README.md"])

    def test_v16_floor_record_is_pinned_and_gate_unchanged(self):
        review = json.loads((ROOT / "assets/profile-artwork-review.json").read_text(encoding="utf-8"))
        floor = review["quality_floor_v16"]
        self.assertEqual(floor["gate_summary"], V16_GATE_SUMMARY)
        canonical = json.dumps(floor, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        self.assertEqual(hashlib.sha256(canonical.encode("utf-8")).hexdigest(), V16_FLOOR_SHA256)
        self.assertEqual(floor["release"], "v15")
        self.assertEqual(review["quality_floor"]["release"], "v11")
        self.assertEqual(review["quality_floor_v13"]["release"], "v13")
        self.assertEqual(review["quality_floor_v15"]["release"], "v14")
        contract = V16_CONTRACT.read_text(encoding="utf-8")
        for token in ("3,000,000", "9,000,000", "2048 x 674", "2048 x 905",
                      "55 frames at 50 ms", "64-color", "2,611,458", "2,882,702",
                      "2,672,744", "8,166,904", "5.67", "14.17", "22.09"):
            self.assertIn(token, contract)

    def test_v16_technical_and_cloud_gates_hold_for_delivered_bytes(self):
        self.assertEqual(visuals.V16_GIF_BYTES, 3_000_000)
        self.assertEqual(visuals.V16_AGGREGATE_BYTES, 9_000_000)
        self.assertEqual(visuals.V16_WIDTH, 2048)
        self.assertEqual(visuals.V16_DIMENSIONS, {
            "assets/stitch-descent.gif": (2048, 674),
            "assets/stitch-resume.gif": (2048, 905),
            "assets/stitch-pulse.gif": (2048, 674),
        })
        self.assertEqual(visuals.SMOOTH_FRAME_COUNT, 55)
        self.assertEqual(visuals.SMOOTH_FRAME_MS, 50)
        self.assertEqual(V16_COLORS, 64)
        total = 0
        dimensions = {"descent": (2048, 674), "resume": (2048, 905), "pulse": (2048, 674)}
        for name, expected_size in dimensions.items():
            gif_path = ROOT / "assets/profile-releases/v16/assets" / f"stitch-{name}.gif"
            self.assertEqual(gif_path.stat().st_size, V16_BYTES[gif_path.name])
            total += gif_path.stat().st_size
            with Image.open(gif_path) as gif:
                self.assertEqual(gif.size, expected_size)
                self.assertEqual(gif.n_frames, 55)
                self.assertEqual(gif.info.get("loop"), 0)
                for frame_index in range(gif.n_frames):
                    gif.seek(frame_index)
                    self.assertEqual(gif.info.get("duration"), 50)
                gif.seek(0)
                colors = gif.convert("RGB").getcolors(1 << 24)
                self.assertLessEqual(len(colors), 64)
        self.assertLessEqual(total, 9_000_000)
        self.assertEqual(total, 8_166_904)
        asset_bytes = {path: (ROOT / "assets/profile-releases/v16" / path).read_bytes()
                       for path in V16_HASHES if path.endswith((".gif", ".png"))}
        visuals.check_v16_posters(asset_bytes)
        margins = visuals.check_v16_containment()
        self.assertEqual(set(margins), {"descent", "resume", "pulse"})
        for margin in margins.values():
            self.assertGreaterEqual(margin, 0.20)
        layers = visuals.check_v16_cloud_layers()
        self.assertEqual(layers["layers"], ("far", "mid", "near"))
        for name, speed in V16_DRIFT_SPEEDS.items():
            self.assertAlmostEqual(layers["drift_speeds"][name], speed, places=9)
        self.assertLess(layers["drift_speeds"]["far"], layers["drift_speeds"]["mid"])
        self.assertLess(layers["drift_speeds"]["mid"], layers["drift_speeds"]["near"])
        motion = visuals.check_v16_cloud_motion()
        self.assertLess(motion["orb_tracking"]["max_lobe_lag_base"], 2.0)
        for margin in motion["containment"].values():
            self.assertGreaterEqual(margin, 0.20)

    def test_quality_floor_ratchet_keeps_v16_floor_and_registers_v17(self):
        for release in ("v15", "v16"):
            with self.subTest(release=release):
                self.assertEqual(visuals.quality_floor_for(release), ("quality_floor_v16", "v15"))
        for release in ("v17", "v25", "v100"):
            with self.subTest(release=release):
                self.assertEqual(visuals.quality_floor_for(release), ("quality_floor_v17", "v17"))
        self.assertEqual(visuals.quality_floor_for("v14"), ("quality_floor_v15", "v14"))
        self.assertEqual(visuals.quality_floor_for("v13"), ("quality_floor_v13", "v13"))
        self.assertEqual(visuals.quality_floor_for("v12"), ("quality_floor", "v11"))

    def test_floor_to_finish_spec_names_the_reusable_generator_and_floor(self):
        specification = V16_SPEC.read_text(encoding="utf-8")
        for token in ("scripts/profile_art_generator.py", "docs/profile-v16-floor-to-finish.md",
                      "quality_floor_v16", "Never regress", "operator visual acceptance"):
            self.assertIn(token, specification)


if __name__ == "__main__":
    unittest.main()

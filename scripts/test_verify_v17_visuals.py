#!/usr/bin/env python3
"""Negative and structural tests for verify_v17_visuals.py."""
from io import BytesIO
from pathlib import Path
import unittest

import test_profile_v16_floor as v16floor
import verify_v17_visuals as v17

ROOT = Path(__file__).resolve().parents[1]


def _v16_assets():
    names = ("stitch-descent.gif", "stitch-descent.png",
             "stitch-resume.gif", "stitch-resume.png",
             "stitch-pulse.gif", "stitch-pulse.png")
    return {name: (ROOT / "assets/profile-releases/v16/assets" / name).read_bytes()
            for name in names}


class V17CandidateStructureTests(unittest.TestCase):
    def test_v16_accepted_bytes_pass_structure_and_bytes(self):
        result = v17.check_candidate_strips(_v16_assets())
        self.assertEqual(result["total_gif_bytes"], sum(v16floor.V16_BYTES.values()))
        self.assertEqual(len(result["gif_bytes"]), 3)

    def test_missing_candidate_file_fails(self):
        assets = _v16_assets()
        del assets["stitch-pulse.png"]
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_candidate_strips(assets)

    def test_oversize_gif_fails(self):
        assets = _v16_assets()
        assets["stitch-descent.gif"] = assets["stitch-descent.gif"] + b"\x00" * 3_000_000
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_candidate_strips(assets)

    def test_wrong_gif_dimensions_fail(self):
        assets = _v16_assets()
        gif = bytearray(assets["stitch-descent.gif"])
        gif[6:10] = (2047).to_bytes(2, "little") + (674).to_bytes(2, "little")
        assets["stitch-descent.gif"] = bytes(gif)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_candidate_strips(assets)

    def test_wrong_png_dimensions_fail(self):
        assets = _v16_assets()
        png = bytearray(assets["stitch-descent.png"])
        png[16:24] = (2048).to_bytes(4, "big") + (675).to_bytes(4, "big")
        assets["stitch-descent.png"] = bytes(png)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_candidate_strips(assets)

    def test_poster_must_equal_first_gif_frame(self):
        from PIL import Image
        assets = _v16_assets()
        with Image.open(BytesIO(assets["stitch-descent.png"])) as poster:
            changed = poster.convert("RGB")
            changed.putpixel((0, 0), (255, 0, 255))
            buffer = BytesIO()
            changed.save(buffer, format="PNG")
            assets["stitch-descent.png"] = buffer.getvalue()
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_candidate_strips(assets)

    def test_candidate_must_stay_outside_checkout(self):
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_candidate(ROOT / "assets")

    def test_v16_floor_check_passes(self):
        result = v17.check_v16_floor_unchanged()
        self.assertEqual(result["quality_floor_v16_sha256"], v16floor.V16_FLOOR_SHA256)

    def test_cli_owner_only_returns_zero(self):
        self.assertEqual(v17.main(["--owner-only"]), 0)


if __name__ == "__main__":
    unittest.main()

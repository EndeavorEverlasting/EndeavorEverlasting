import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import profile_art_generator as generator


def fake_renderer(target):
    for asset in generator.MEDIA:
        (Path(target) / Path(asset).name).write_bytes(b"v99:" + asset.encode())


def bad_renderer(target):
    for asset in generator.MEDIA:
        (Path(target) / Path(asset).name).write_bytes(b"unreviewed:" + asset.encode())


class ArtGeneratorTests(unittest.TestCase):
    def test_v16_expected_media_matches_catalog_and_archive(self):
        catalog = json.loads((ROOT / "assets/profile-releases.json").read_text(encoding="utf-8"))
        expected = generator.expected_media("v16")
        self.assertEqual(set(expected), set(generator.MEDIA))
        for asset, digest in expected.items():
            self.assertEqual(digest, catalog["versions"]["v16"]["files"][asset])
            archive_bytes = (ROOT / "assets/profile-releases/v16" / asset).read_bytes()
            self.assertEqual(generator.sha256_bytes(archive_bytes), digest)

    def test_v17_renderer_registered_and_cataloged_media_matches_archive(self):
        self.assertEqual(generator.RENDERERS["v17"], ("render_v17_strips", "render_v17_strips"))
        self.assertEqual(generator.RENDERERS["v16"], ("render_v16_strips", "render_v16_strips"))
        catalog = json.loads((ROOT / "assets/profile-releases.json").read_text(encoding="utf-8"))
        if "v17" not in catalog["versions"]:
            return
        expected = generator.expected_media("v17")
        self.assertEqual(set(expected), set(generator.MEDIA))
        for asset, digest in expected.items():
            self.assertEqual(digest, catalog["versions"]["v17"]["files"][asset])
            archive_bytes = (ROOT / "assets/profile-releases/v17" / asset).read_bytes()
            self.assertEqual(generator.sha256_bytes(archive_bytes), digest)

    def test_verify_accepts_matching_files_and_reports_mismatch_and_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            expected = {}
            for asset in generator.MEDIA:
                target = directory / Path(asset).name
                target.write_bytes(b"generated:" + asset.encode())
                expected[asset] = hashlib.sha256(target.read_bytes()).hexdigest()
            result = generator.verify_dir(directory, expected)
            self.assertTrue(result["ok"])
            self.assertEqual(len(result["checked"]), 6)
            self.assertEqual(result["missing"], [])
            self.assertEqual(result["mismatched"], {})

            (directory / "stitch-resume.gif").write_bytes(b"changed")
            result = generator.verify_dir(directory, expected)
            self.assertFalse(result["ok"])
            self.assertEqual(set(result["mismatched"]), {"assets/stitch-resume.gif"})

            (directory / "stitch-pulse.png").unlink()
            result = generator.verify_dir(directory, expected)
            self.assertFalse(result["ok"])
            self.assertEqual(result["missing"], ["assets/stitch-pulse.png"])

    def test_refuses_output_inside_checkout(self):
        for target in (ROOT, ROOT / "private-review", ROOT / "assets" / "candidate"):
            with self.subTest(target=target), self.assertRaisesRegex(
                    generator.GeneratorError, "outside the public checkout"):
                generator.private_output_dir(target)
        with tempfile.TemporaryDirectory() as temporary:
            outside = Path(temporary) / "candidate"
            self.assertEqual(generator.private_output_dir(outside), outside)

    def test_render_dispatch_uses_registered_renderer_and_verifies(self):
        expected = {asset: hashlib.sha256(b"v99:" + asset.encode()).hexdigest()
                    for asset in generator.MEDIA}
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "out"
            result = generator.render_release(
                "v99", output,
                renderers={"v99": ("test_profile_art_generator", "fake_renderer")},
                expected=expected, root=ROOT)
            self.assertTrue(result["ok"])
            self.assertEqual(len(result["checked"]), 6)
            self.assertEqual((output / "stitch-descent.gif").read_bytes(),
                             b"v99:assets/stitch-descent.gif")

            bad = generator.render_release(
                "v99", Path(temporary) / "bad",
                renderers={"v99": ("test_profile_art_generator", "bad_renderer")},
                expected=expected, root=ROOT)
            self.assertFalse(bad["ok"])
            self.assertEqual(set(bad["mismatched"]), set(generator.MEDIA))

    def test_unknown_release_or_unregistered_renderer_fails(self):
        with self.assertRaises(generator.GeneratorError):
            generator.expected_media("v999")
        with self.assertRaises(generator.GeneratorError):
            generator.load_renderer("v99", {})


if __name__ == "__main__":
    unittest.main()

"""Owner-native artifact handoff: synthetic consumer-side and failure-path tests.

No Google Drive token, private artifact bytes, MoonWake or external service needed.
"""
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from hashlib import sha256
from unittest.mock import patch

import profile_artifacts as service


class ArtifactHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = self.root / "synced-drive"
        self.cache = self.root / "cache"
        self.remote.mkdir()
        archive = self._zip({"visual-certification.json": b'{"frames":45,"frame_ms":40}'})
        self.record = {
            "key": "review", "file_name": "review.zip", "sha256": sha256(archive).hexdigest(),
            "size_bytes": len(archive), "role": "review_zip", "state": "DERIVED_REVIEW_ONLY"
        }
        (self.remote / "review.zip").write_bytes(archive)
        self.manifest = {
            "schema_version": 1,
            "owner_repository": "EndeavorEverlasting/EndeavorEverlasting",
            "privacy": {"artifact_bytes_in_public_git": False},
            "artifacts": [self.record],
        }

    @staticmethod
    def _zip(entries):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as handle:
            for name, body in entries.items():
                handle.writestr(name, body)
        return buffer.getvalue()

    def test_real_catalog_has_stable_identity_no_drive_file_ids(self):
        catalog = service.read_catalog()
        self.assertEqual(catalog["owner_repository"], "EndeavorEverlasting/EndeavorEverlasting")
        self.assertEqual(len(catalog["artifacts"]), 4)
        self.assertEqual(catalog["active_candidate"]["pull_request"], 50)
        self.assertFalse(catalog["privacy"]["drive_file_ids_in_public_git"])
        for artifact in catalog["artifacts"]:
            self.assertEqual(len(artifact["sha256"]), 64)
            self.assertFalse(any(k in artifact for k in ("drive_id", "url", "access_token")))

    def test_consumer_fetch_and_offline_cache_without_chat_or_moonwake(self):
        initial = service.sync([self.record], self.cache, self.remote, "unused", None)
        self.assertEqual(initial["review"]["status"], "FETCHED_VERIFIED")
        expected = self.cache / "review.zip"
        self.assertTrue(service.validate(expected, self.record))
        (self.remote / "review.zip").unlink()
        again = service.sync([self.record], self.cache, None, "unused", None)
        self.assertEqual(again["review"]["status"], "CACHED_VERIFIED")

    def test_mismatch_rejected_without_cache_poisoning(self):
        self.remote.joinpath("review.zip").write_bytes(b"wrong source")
        with self.assertRaisesRegex(service.HandoffError, "INTEGRITY_FAILURE"):
            service.sync([self.record], self.cache, self.remote, "unused", None)
        self.assertFalse((self.cache / "review.zip").exists())
        self.assertFalse(list(self.cache.glob("*.part")))

    def test_does_not_replace_last_known_good_with_corrupt_remote(self):
        service.sync([self.record], self.cache, self.remote, "unused", None)
        (self.remote / "review.zip").write_bytes(b"bad")
        again = service.sync([self.record], self.cache, self.remote, "unused", None)
        self.assertEqual(again["review"]["status"], "CACHED_VERIFIED")
        self.assertTrue(service.validate(self.cache / "review.zip", self.record))

    def test_manifest_rejects_traversal_and_duplicate_identity(self):
        for filename in ("../private.zip", "/tmp/private.zip", "review.zip/.."):
            bad = json.loads(json.dumps(self.manifest))
            bad["artifacts"][0]["file_name"] = filename
            manifest = self.root / "manifest.json"
            manifest.write_text(json.dumps(bad), encoding="utf-8")
            with self.subTest(filename=filename), self.assertRaises(service.HandoffError):
                service.read_catalog(manifest)
        bad = json.loads(json.dumps(self.manifest))
        bad["artifacts"].append(self.record.copy())
        (self.root / "manifest.json").write_text(json.dumps(bad))
        with self.assertRaises(service.HandoffError):
            service.read_catalog(self.root / "manifest.json")

    def test_archive_traversal_fails_closed_even_when_archive_checksum_matches(self):
        trap = self._zip({"../outside": b"test"})
        record = {**self.record, "size_bytes": len(trap), "sha256": sha256(trap).hexdigest()}
        (self.remote / "review.zip").write_bytes(trap)
        with self.assertRaisesRegex(service.HandoffError, "INTEGRITY_FAILURE"):
            service.sync([record], self.cache, self.remote, "unused", None)

    def test_missing_auth_is_explicit_not_a_fake_delivery(self):
        with patch.object(service, "rclone_remotes", return_value=[]):
            with self.assertRaisesRegex(service.HandoffError, "BLOCKED_AUTH"):
                service.resolve_remote("Visual Design Library/02_References", [self.record], None)
        self.assertFalse((self.cache / "review.zip").exists())

    def test_unknown_artifact_has_no_fallback_guess(self):
        with self.assertRaises(service.HandoffError):
            service.select(self.manifest, ["imagined-artifact"])


if __name__ == "__main__":
    unittest.main()

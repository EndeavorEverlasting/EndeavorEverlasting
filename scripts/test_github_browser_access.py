"""Host-browser preflight regression tests. No network, auth or GUI needed in CI."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock
import unittest

from github_browser_access import (
    APPEARANCE_URL, BrowserAccessError, EXPECTED_ACTOR,
    actor_from_account_ui, classify_browser_view, open_existing, private_profile_path,
    record, validate_github_url,
)


VISIBLE = "GitHub Settings  Theme preferences  Theme mode  Appearance"


class BrowserAccessTests(unittest.TestCase):
    def test_visible_settings_account_can_prove_actor_without_meta(self):
        body = "Richard Perez (EndeavorEverlasting)\nYour personal account\nTheme preferences"
        self.assertEqual(actor_from_account_ui(None, body), EXPECTED_ACTOR)
        self.assertEqual(actor_from_account_ui("other-user", body), "other-user")
        self.assertIsNone(actor_from_account_ui(None, "Other user (Somebody)\nPublic profile"))
        self.assertEqual(
            classify_browser_view(APPEARANCE_URL, VISIBLE, actor_from_account_ui(None, body)),
            "AUTHENTICATED_BROWSER",
        )

    def test_signed_in_appearance_requires_actor_and_real_ui(self):
        self.assertEqual(
            classify_browser_view(APPEARANCE_URL, VISIBLE, EXPECTED_ACTOR),
            "AUTHENTICATED_BROWSER",
        )
        self.assertEqual(
            classify_browser_view(APPEARANCE_URL, "", EXPECTED_ACTOR),
            "AUTH_NOT_OBSERVED",
        )
        self.assertEqual(
            classify_browser_view(APPEARANCE_URL, VISIBLE, None),
            "ACTOR_NOT_OBSERVED",
        )
        self.assertEqual(
            classify_browser_view(APPEARANCE_URL, VISIBLE, "different-user"),
            "ACTOR_MISMATCH",
        )

    def test_login_and_sensitive_reauthentication_cannot_be_bypassed(self):
        cases = (
            ("https://github.com/login?return_to=%2Fsettings%2Fappearance", VISIBLE, "AUTH_REQUIRED"),
            ("https://github.com/sessions/verified-device", VISIBLE, "AUTH_REQUIRED"),
            (APPEARANCE_URL, VISIBLE + " Verify your identity", "REAUTH_REQUIRED"),
            (APPEARANCE_URL, VISIBLE + " Enter your authentication code", "REAUTH_REQUIRED"),
        )
        for url, text, expected in cases:
            with self.subTest(url=url, expected=expected):
                self.assertEqual(classify_browser_view(url, text, EXPECTED_ACTOR), expected)

    def test_an_address_bar_alone_never_proves_browser_auth(self):
        self.assertEqual(
            classify_browser_view("https://github.com/EndeavorEverlasting", VISIBLE, EXPECTED_ACTOR),
            "AUTH_NOT_OBSERVED",
        )
        self.assertEqual(
            classify_browser_view("https://github.com/settings/profile", VISIBLE, EXPECTED_ACTOR),
            "AUTH_NOT_OBSERVED",
        )

    def test_url_validation_rejects_non_github_or_credentialed_destinations(self):
        for url in (
            "http://github.com/settings/appearance",
            "https://github.com.evil.test/settings/appearance",
            "https://evil.test/github.com",
            "https://user:secret@github.com/settings/appearance",
            "https://github.com:8443/settings/appearance",
            "https://github.com//evil",
            "https://github.com/settings/appearance#token",
        ):
            with self.subTest(url=url), self.assertRaises(BrowserAccessError):
                validate_github_url(url)
        self.assertEqual(validate_github_url(APPEARANCE_URL), APPEARANCE_URL)

    def test_existing_browser_open_is_not_authentication_evidence(self):
        with mock.patch("github_browser_access.webbrowser.open", return_value=True) as opener:
            result, code = open_existing(APPEARANCE_URL)
        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "OPENED_UNVERIFIED")
        self.assertIsNone(result["actor"])
        opener.assert_called_once()
        with mock.patch("github_browser_access.webbrowser.open", return_value=False):
            result, code = open_existing(APPEARANCE_URL)
        self.assertEqual((result["status"], code), ("BROWSER_OPEN_FAILED", 3))

    def test_local_browser_profiles_cannot_live_in_public_checkout(self):
        repo = Path(__file__).resolve().parents[1]
        with self.assertRaisesRegex(BrowserAccessError, "outside the public repository"):
            private_profile_path(repo / ".private" / "chrome")
        with TemporaryDirectory() as folder:
            private = private_profile_path(Path(folder) / "chrome" / "github")
            self.assertFalse(private.is_relative_to(repo))
            self.assertFalse(private.exists())

    def test_browser_receipt_redacts_query_material(self):
        result = record(
            "AUTH_REQUIRED",
            "https://github.com/login?token=secret-value",
            browser_url="https://github.com/sessions/verified-device?otp=hidden",
        )
        self.assertEqual(result["target_url"], "https://github.com/login")
        self.assertEqual(result["observed_url"], "https://github.com/sessions/verified-device")
        self.assertNotIn("secret-value", str(result))
        self.assertNotIn("otp=hidden", str(result))

    def test_receipt_never_contains_cookies_credentials_or_auth_claim_from_open(self):
        result = record("OPENED_UNVERIFIED", APPEARANCE_URL, actor="EndeavorEverlasting")
        self.assertIsNone(result["actor"])
        self.assertEqual(result["schema_version"], "github-browser-access/v1")
        self.assertNotIn("cookies", result)
        self.assertNotIn("token", result)
        self.assertIn("2FA", result["limits"])


if __name__ == "__main__":
    unittest.main()

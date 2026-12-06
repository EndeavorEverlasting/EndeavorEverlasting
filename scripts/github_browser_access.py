#!/usr/bin/env python3
"""Open GitHub in an existing browser, or inspect a reusable private browser session.

Opening a URL is not proof of login. A browser session never waives GitHub's
authentication, reauthentication, 2FA, passkey or authorization requirements.
This tool does not read cookies, credentials, local storage, or auth tokens.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import webbrowser

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_URL = "https://github.com/EndeavorEverlasting/EndeavorEverlasting"
APPEARANCE_URL = "https://github.com/settings/appearance"
EXPECTED_ACTOR = "EndeavorEverlasting"
CONTRACT = "github-browser-access/v1"


class BrowserAccessError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise BrowserAccessError(message)


def validate_github_url(url):
    require(isinstance(url, str), "GitHub URL is required")
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname == "github.com"
            and parsed.port is None and not parsed.username and not parsed.password,
            "Only https://github.com browser destinations are admitted")
    require(not parsed.fragment, "Fragments cannot be part of a browser receipt")
    require(not parsed.path.startswith("//"), "Ambiguous GitHub URL path")
    return url


def private_profile_path(value):
    require(value, "Choose an operator-owned private browser profile path")
    raw = Path(value).expanduser()
    require(not raw.is_symlink(), "Browser profile symlinks are not admitted")
    absolute = raw.resolve()
    require(absolute != REPOSITORY_ROOT and not absolute.is_relative_to(REPOSITORY_ROOT),
            "Browser session profile must remain outside the public repository")
    require(absolute != Path.home().resolve() and len(absolute.parts) >= 3,
            "Use a dedicated private profile directory, not the home or filesystem root")
    return absolute


def actor_from_account_ui(meta_actor, body):
    """Read the account label in Settings when GitHub omits login metadata."""
    if meta_actor:
        return meta_actor
    # GitHub Settings exposes 'Display Name (login)' above 'Your personal account'.
    # Do not infer an actor from a public profile URL, avatar or unrelated text.
    match = re.search(r"\\(([A-Za-z0-9][A-Za-z0-9-]*)\\)\\s*\\n\\s*Your personal account\\b", body)
    return match.group(1) if match else None


def classify_browser_view(page_url, body, actor, expected_actor=EXPECTED_ACTOR):
    """Classify observable UI proof without treating a URL redirect as login."""
    try:
        validate_github_url(page_url)
    except (BrowserAccessError, ValueError):
        return "UNTRUSTED_ORIGIN"
    path = urlsplit(page_url).path.rstrip("/").lower()
    if path in {"/login", "/signup", "/sessions/verified-device"} or path.startswith("/sessions/"):
        return "AUTH_REQUIRED"
    if not path.startswith("/settings/"):
        return "AUTH_NOT_OBSERVED"
    if any(marker in body.lower() for marker in (
            "verify your identity", "confirm your password",
            "two-factor authentication", "enter your authentication code"
    )):
        return "REAUTH_REQUIRED"
    # GitHub's actual Appearance UI is the evidence; URLs alone do not prove login.
    if path != "/settings/appearance" or not all(
            marker in body.lower() for marker in ("theme preferences", "theme mode")
    ):
        return "AUTH_NOT_OBSERVED"
    if not actor:
        return "ACTOR_NOT_OBSERVED"
    if actor.casefold() != expected_actor.casefold():
        return "ACTOR_MISMATCH"
    return "AUTHENTICATED_BROWSER"


def public_url_only(url):
    """Avoid writing a browser URL's query (including possible auth material) to logs."""
    if not url:
        return None
    parsed = urlsplit(url)
    return f"{parsed.scheme}://{parsed.hostname}{parsed.path}"


def record(status, target_url, actor=None, browser_url=None, source="local-browser"):
    return {
        "schema_version": CONTRACT,
        "status": status,
        "target_url": public_url_only(target_url),
        "observed_url": public_url_only(browser_url),
        "actor": actor if status == "AUTHENTICATED_BROWSER" else None,
        "source": source,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "limits": (
            "Browser-page observation only. Does not prove authority for sensitive actions,"
            " authorize changes, or waive GitHub 2FA, passkeys, sudo mode or reauthentication."
        ),
    }


def open_existing(url):
    """Open the operator's default browser, keeping its current signed-in profile."""
    validate_github_url(url)
    opened = webbrowser.open(url, new=2, autoraise=True)
    return record("OPENED_UNVERIFIED" if opened else "BROWSER_OPEN_FAILED",
                  url, source="default-system-browser"), (0 if opened else 3)


def probe_private_profile(profile_dir, url, actor=EXPECTED_ACTOR, channel="chromium"):
    """Read-only navigation using a persistently authenticated *private* Playwright profile.

    The profile must be outside Git. First-time GitHub authentication belongs
    to the operator; never export browser state or automatically solve challenges.
    """
    validate_github_url(url)
    profile = private_profile_path(profile_dir)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise BrowserAccessError(
            "Playwright is unavailable on this host; use an existing authenticated "
            "computer-use browser, or install Playwright in the local host environment."
        ) from error
    profile.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        profile.chmod(0o700)
    with sync_playwright() as playwright:
        kwargs = {"headless": False, "accept_downloads": False}
        if channel == "chrome":
            kwargs["channel"] = "chrome"
        context = playwright.chromium.launch_persistent_context(str(profile), **kwargs)
        try:
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(APPEARANCE_URL, wait_until="domcontentloaded")
            text = page.locator("body").inner_text(timeout=15000)
            meta = page.locator('meta[name="user-login"]')
            observed_actor = meta.first.get_attribute("content") if meta.count() else None
            observed_actor = actor_from_account_ui(observed_actor, text)
            status = classify_browser_view(page.url, text, observed_actor, actor)
            # An authenticated appearance-page probe can inspect a second GitHub URL.
            # It never clicks controls, submits forms, or changes account settings.
            if status == "AUTHENTICATED_BROWSER" and url != APPEARANCE_URL:
                page.goto(url, wait_until="domcontentloaded")
                validate_github_url(page.url)
                destination_path = urlsplit(page.url).path.lower()
                if destination_path.startswith(("/login", "/sessions/", "/signup")):
                    status = "REAUTH_REQUIRED"
            result = record(status, url, observed_actor, page.url,
                            source="private-playwright-persistent-profile")
            return result, (0 if status == "AUTHENTICATED_BROWSER" else 3)
        finally:
            context.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    default = sub.add_parser("open", help="Open existing system browser (not proof of authentication)")
    default.add_argument("--url", default=DEFAULT_URL)
    probe = sub.add_parser("probe", help="Inspect a reusable private Playwright browser session")
    probe.add_argument("--url", default=APPEARANCE_URL)
    probe.add_argument("--profile-dir", required=True)
    probe.add_argument("--expected-actor", default=EXPECTED_ACTOR)
    probe.add_argument("--channel", choices=("chromium", "chrome"), default="chromium")
    args = parser.parse_args(argv)
    try:
        result, exit_code = (open_existing(args.url) if args.command == "open" else
                             probe_private_profile(args.profile_dir, args.url,
                                                   args.expected_actor, args.channel))
    except (BrowserAccessError, ValueError, OSError) as error:
        print("GitHub browser access error: " + str(error), file=sys.stderr)
        return 3
    print(json.dumps(result, indent=2, sort_keys=True))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

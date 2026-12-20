#!/usr/bin/env python3
"""Exact GitHub mainline file readback, with no merge or host side effects.

This is a terminal proof adapter, NOT an agent-launch admission gate.
Injected fetch functions are test doubles and never certify provider truth.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from urllib.parse import quote

SCHEMA = "cross-harness.github-mainline-terminal/v1"
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
BRANCH = re.compile(r"[A-Za-z0-9._/-]{1,150}\Z")

class TerminalHold(ValueError):
    """A reason-coded terminal gate; never print private provider responses."""


def _need(condition: bool, reason: str) -> None:
    if not condition:
        raise TerminalHold(reason)


def _path_ok(path: object) -> bool:
    return (isinstance(path, str) and 1 <= len(path) <= 250
            and not path.startswith(("/", "\\")) and "\\" not in path
            and ":" not in path and "?" not in path and "#" not in path
            and all(part not in ("", ".", "..") for part in path.split("/"))
            and not any(ord(char) < 32 for char in path))


def _provider_json(endpoint: str) -> dict:
    """Read only, through an existing authenticated GitHub CLI installation."""
    env = {**os.environ, "GH_PROMPT_DISABLED": "1", "GIT_TERMINAL_PROMPT": "0"}
    try:
        proc = subprocess.run(
            ["gh", "api", "--hostname", "github.com", "--method", "GET",
             "-H", "Accept: application/vnd.github+json", endpoint],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=30, check=False, env=env)
    except (OSError, subprocess.TimeoutExpired):
        raise TerminalHold("GITHUB_READ_CAPABILITY_UNAVAILABLE") from None
    _need(proc.returncode == 0, "GITHUB_PROVIDER_READ_FAILED")
    _need(len(proc.stdout) <= 3_000_000, "GITHUB_RESPONSE_TOO_LARGE")
    try:
        result = json.loads(proc.stdout)
    except ValueError:
        raise TerminalHold("GITHUB_RESPONSE_INVALID") from None
    _need(isinstance(result, dict), "GITHUB_PROVIDER_OBJECT_REQUIRED")
    return result


def inspect_mainline(repository: str, path: str, expected_blob_sha: str,
                     *, expected_head_sha: str | None = None,
                     fetch=None) -> dict:
    """Read repo, pinned default head, file SHA, then recheck head.

    Only the actual noninjected gh API transport can return VERIFIED.
    This authenticates GitHub file provenance, not tests/review/host dispatch.
    """
    _need(isinstance(repository, str) and bool(REPOSITORY.fullmatch(repository))
          and all(part not in (".", "..") for part in repository.split("/")),
          "REPOSITORY_INVALID")
    _need(_path_ok(path), "REPOSITORY_PATH_INVALID")
    _need(isinstance(expected_blob_sha, str) and bool(SHA.fullmatch(expected_blob_sha)),
          "EXPECTED_FILE_BLOB_REQUIRED")
    _need(expected_head_sha is None or
          (isinstance(expected_head_sha, str) and SHA.fullmatch(expected_head_sha)),
          "EXPECTED_HEAD_INVALID")
    live = fetch is None
    get = _provider_json if live else fetch
    prefix = f"repos/{repository}"
    try:
        metadata = get(prefix)
        _need(isinstance(metadata, dict) and metadata.get("full_name") == repository,
              "GITHUB_REPOSITORY_IDENTITY_MISMATCH")
        branch = metadata.get("default_branch")
        _need(isinstance(branch, str) and BRANCH.fullmatch(branch)
              and not any(part in ("", ".", "..") for part in branch.split("/")),
              "GITHUB_DEFAULT_BRANCH_INVALID")
        branch_path = f"{prefix}/branches/{quote(branch, safe='/')}"
        before = get(branch_path)
        head = before.get("commit", {}).get("sha")
        _need(isinstance(head, str) and SHA.fullmatch(head), "GITHUB_MAIN_HEAD_INVALID")
        _need(expected_head_sha is None or expected_head_sha == head,
              "GITHUB_EXPECTED_HEAD_MISMATCH")
        file_path = f"{prefix}/contents/{quote(path, safe='/')}?ref={head}"
        file_info = get(file_path)
        _need(isinstance(file_info, dict) and file_info.get("type") == "file"
              and file_info.get("path") == path,
              "GITHUB_FILE_IDENTITY_MISMATCH")
        _need(file_info.get("sha") == expected_blob_sha,
              "GITHUB_FILE_BLOB_MISMATCH")
        after = get(branch_path)
        _need(after.get("commit", {}).get("sha") == head,
              "GITHUB_DEFAULT_HEAD_MOVED_DURING_READ")
    except (KeyError, AttributeError, TypeError):
        raise TerminalHold("GITHUB_PROVIDER_RESPONSE_SHAPE_INVALID") from None
    return {
        "schema": SCHEMA,
        "state": "PROVIDER_MAINLINE_VERIFIED" if live else "SYNTHETIC_PROVIDER_DOUBLE_NO_PROOF",
        "provider_verified": live,
        "repository": repository,
        "repository_path": path,
        "default_branch": branch,
        "main_head_sha": head,
        "file_blob_sha": expected_blob_sha,
        "tests_executed_proved": False,
        "independent_review_proved": False,
        "host_agent_consumed": False,
        "native_external_effects_proved": False,
        "mutation_authorized": False,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--blob-sha", required=True)
    parser.add_argument("--head-sha")
    args = parser.parse_args(argv)
    try:
        result = inspect_mainline(args.repository, args.path, args.blob_sha,
                                  expected_head_sha=args.head_sha)
    except TerminalHold as exc:
        print(json.dumps({"schema": SCHEMA, "state": "HOLD", "reason": str(exc),
                          "provider_verified": False, "host_agent_consumed": False,
                          "mutation_authorized": False}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["provider_verified"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

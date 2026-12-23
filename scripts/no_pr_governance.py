#!/usr/bin/env python3
"""Enforce the repository no-AI-pull-request governance contract.

The same rule is written into instruction entry points and native harness hooks.
This script verifies that parity, checks a shell command for PR creation, and
acts as the hook adapter for Claude, Cursor, Codex, Gemini, and generic callers.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_REL = "harness/contracts/no-ai-pull-requests.v1.json"
CONTRACT_PATH = ROOT / CONTRACT_REL
DENY_MESSAGE = (
    "BLOCKED by repository governance (no-ai-pull-requests/v1): AI harnesses and agents "
    "must not create pull requests in EndeavorEverlasting/EndeavorEverlasting. Expand the "
    "existing issue work ID, create a new issue only when it adds useful distinct scope, "
    "dispatch a code review where useful, or land verified work by direct mainline push "
    "only after operator authorization and checks. See harness/contracts/no-ai-pull-requests.v1.json."
)

GH_PR_CREATE = re.compile(r"\bgh\s+pr\s+(?:create|new)\b", re.I)
OTHER_PR_CREATE = re.compile(r"\b(?:hub\s+pull-request|glab\s+mr\s+create)\b", re.I)
CREATE_PULL_REQUEST_MUTATION = re.compile(r"\bcreatepullrequest\b", re.I)
PULLS_ENDPOINT = re.compile(
    r"(?:https?://[^\s\"']+/pulls|repos/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pulls)(?=$|[\s\"'?])",
    re.I,
)
API_WRITE = re.compile(
    r"(?:^|\s)(?:(?:-X|--method)(?:\s+|=)?['\"]?post\b"
    r"|(?:-f|--field|--raw-field|--input|-d|--data(?:-raw|-binary)?|--post-data|--post-file)(?:\s|=|$)"
    r"|(?:-f|--field|--raw-field)\S*=)",
    re.I,
)
HTTP_CLIENT = re.compile(r"\b(?:curl|wget|invoke-restmethod|irm)\b", re.I)


def load_contract(path: Path = CONTRACT_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ValueError("Unsupported no-AI-pull-request contract schema.")
    if data.get("contract") != "no-ai-pull-requests/v1":
        raise ValueError("Unknown no-AI-pull-request contract identity.")
    if data.get("authority") != "EndeavorEverlasting/EndeavorEverlasting":
        raise ValueError("Unknown no-AI-pull-request contract authority.")
    if not isinstance(data.get("entry_points"), list) or not isinstance(data.get("hooks"), dict):
        raise ValueError("No-AI-pull-request contract is missing entry points or hooks.")
    return data


def blocked_reason(command: str) -> str | None:
    """Return the governance denial message when a shell command creates a PR."""
    if not isinstance(command, str) or not command.strip():
        return None
    text = command.replace("\\\r\n", " ").replace("\\\n", " ")
    if GH_PR_CREATE.search(text) or OTHER_PR_CREATE.search(text):
        return DENY_MESSAGE
    if CREATE_PULL_REQUEST_MUTATION.search(text):
        return DENY_MESSAGE
    if API_WRITE.search(text) and PULLS_ENDPOINT.search(text):
        # REST writes to an existing PR sub-resource such as /pulls/50/reviews are
        # intentionally allowed; PULLS_ENDPOINT only matches the collection.
        return DENY_MESSAGE
    if HTTP_CLIENT.search(text) and API_WRITE.search(text) and PULLS_ENDPOINT.search(text):
        return DENY_MESSAGE
    return None


def command_from_payload(payload: object) -> str:
    """Extract the shell command from common harness hook payload shapes."""
    if not isinstance(payload, dict):
        return ""
    for key in ("tool_input", "toolInput", "input", "args"):
        value = payload.get(key)
        if isinstance(value, dict):
            for name in ("command", "cmd", "script", "command_line"):
                if isinstance(value.get(name), str):
                    return value[name]
            argv = value.get("args")
            if isinstance(argv, list) and all(isinstance(item, str) for item in argv):
                return " ".join(argv)
    for key in ("command", "cmd"):
        if isinstance(payload.get(key), str):
            return payload[key]
    return ""


def hook_response(harness: str, command: str) -> tuple[dict | None, int, str]:
    """Return (stdout_object, exit_code, stderr_message) for a hook invocation."""
    reason = blocked_reason(command)
    if harness == "cursor":
        if reason:
            return {"permission": "deny", "user_message": reason, "agent_message": reason}, 0, ""
        return {"permission": "allow"}, 0, ""
    if harness in ("claude", "codex"):
        if reason:
            return {"hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }}, 0, ""
        return {}, 0, ""
    if harness == "gemini":
        if reason:
            return {"decision": "deny", "reason": reason}, 0, ""
        return {}, 0, ""
    if reason:
        return None, 2, reason
    return None, 0, ""


def _contains_hook_command(value: object, harness: str) -> bool:
    if isinstance(value, dict):
        return any(_contains_hook_command(item, harness) for item in value.values())
    if isinstance(value, list):
        return any(_contains_hook_command(item, harness) for item in value)
    if isinstance(value, str):
        if "scripts/no_pr_governance.py" not in value:
            return False
        return bool(re.search(
            r"--harness(?:[\"']?\s*,\s*[\"']?|\s+|=)" + re.escape(harness)
            + r"(?:\b|[\"'])", value))
    return False


def verify_entry_points(contract: dict) -> dict:
    marker = contract.get("marker")
    phrases = contract.get("required_phrases")
    if not isinstance(marker, str) or not marker or not isinstance(phrases, list) or not phrases:
        raise ValueError("No-AI-pull-request contract is missing marker or required phrases.")
    errors = []
    checked = 0
    for relative in contract["entry_points"]:
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"Missing entry point: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        if text.count(marker) != 1:
            errors.append(f"{relative}: marker must appear exactly once.")
        for phrase in phrases:
            if phrase.lower() not in lowered:
                errors.append(f"{relative}: missing required rule phrase {phrase!r}.")
        checked += 1
    return {"entry_points": checked, "errors": errors}


def verify_hooks(contract: dict) -> dict:
    errors = []
    checked = 0
    for harness, spec in contract["hooks"].items():
        relative = spec.get("config") if isinstance(spec, dict) else None
        if not isinstance(relative, str):
            errors.append(f"{harness}: missing hook config path.")
            continue
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"Missing hook config for {harness}: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        if harness == "opencode":
            if "no-ai-pull-requests/v1" not in text:
                errors.append(f"{relative}: missing no-ai-pull-requests marker.")
            for token in ("tool.execute.before", "gh", "pull", "deny"):
                if token.lower() not in text.lower():
                    errors.append(f"{relative}: missing OpenCode guard token {token!r}.")
            checked += 1
            continue
        try:
            config = json.loads(text)
        except ValueError as error:
            errors.append(f"{relative}: invalid JSON ({error}).")
            continue
        event = spec.get("event")
        if not isinstance(event, str) or event not in config.get("hooks", {}):
            errors.append(f"{relative}: missing hook event {event!r}.")
        if not _contains_hook_command(config, harness):
            errors.append(f"{relative}: does not invoke scripts/no_pr_governance.py --harness {harness}.")
        checked += 1
    return {"hooks": checked, "errors": errors}


def verify(contract_path: Path = CONTRACT_PATH) -> dict:
    contract = load_contract(contract_path)
    entry = verify_entry_points(contract)
    hooks = verify_hooks(contract)
    errors = entry["errors"] + hooks["errors"]
    if errors:
        raise ValueError("No-AI-pull-request governance drift: " + " ".join(errors))
    return {"entry_points": entry["entry_points"], "hooks": hooks["hooks"], "errors": []}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    verify_parser = sub.add_parser("verify", help="Check all committed governance entry points and hooks.")
    verify_parser.add_argument("--contract", type=Path, default=CONTRACT_PATH)
    check = sub.add_parser("check-command", help="Check one shell command for PR creation.")
    check.add_argument("--command", required=True)
    hook = sub.add_parser("hook", help="Read a harness hook payload from stdin and decide allow/deny.")
    hook.add_argument("--harness", required=True, choices=("claude", "cursor", "codex", "gemini", "generic"))
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.operation == "verify":
        try:
            result = verify(args.contract)
        except (OSError, ValueError) as error:
            parser.exit(1, f"FAIL: {error}\n")
        print(f"PASS no-AI-pull-request governance: {result['entry_points']} entry points, "
              f"{result['hooks']} harness hooks.")
        return 0
    if args.operation == "check-command":
        reason = blocked_reason(args.command)
        if reason:
            print(reason, file=sys.stderr)
            return 2
        print("ALLOWED: no pull-request creation detected.")
        return 0
    raw = sys.stdin.buffer.read(2_000_000)
    try:
        payload = json.loads(raw.decode("utf-8-sig")) if raw.strip() else {}
    except (UnicodeError, ValueError):
        payload = {}
    stdout, code, stderr = hook_response(args.harness, command_from_payload(payload))
    if stderr:
        print(stderr, file=sys.stderr)
    if stdout is not None:
        print(json.dumps(stdout, separators=(",", ":")))
    return code


if __name__ == "__main__":
    raise SystemExit(main())

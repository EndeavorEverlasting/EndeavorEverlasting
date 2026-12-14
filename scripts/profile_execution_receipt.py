#!/usr/bin/env python3
"""Private, read-only Claude Desktop export adapter for profile closeout.

An export is evidence, not an installed hook or independent acceptance.
No raw conversation text, paths or provider IDs are emitted.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

LIMIT = 64 * 1024 * 1024
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z")
SHA = re.compile(r"[a-f0-9]{64}\Z")
COUNTERS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
BOUNDARIES = {"QUERY_COMPLETED", "QUERY_FAILED", "QUERY_INTERRUPTED", "SPRINT_COMPLETED", "SPRINT_FAILED", "SPRINT_INTERRUPTED"}


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def label(value):
    return value if isinstance(value, str) and LABEL.fullmatch(value) else "UNKNOWN"


def snapshot(row):
    msg = row.get("message", {})
    model = label(msg.get("model"))
    requested = label(row.get("requestedModel"))
    effort = label(row.get("perTurnEffort"))
    configured = label(row.get("effort"))
    usage = msg.get("usage") or {}
    counts = tuple(usage.get(k) for k in COUNTERS)
    counts = counts if all(type(v) is int and v >= 0 for v in counts) else None
    reasoning = (usage.get("output_tokens_details") or {}).get("thinking_tokens")
    if counts is None or type(reasoning) is not int or not 0 <= reasoning <= counts[3]:
        reasoning = None
    return (model, requested, effort, configured, counts, reasoning)


def summarize(messages):
    identities = sorted({m[:4] for m in messages})
    known = [m for m in messages if m[4] is not None]
    totals = dict(zip(COUNTERS, map(sum, zip(*(m[4] for m in known))))) if known else None
    return {"message_count": len(messages), "native_identities": [dict(zip(("model", "requested_model", "native_effort", "configured_effort"), v)) for v in identities],
            "identity_source": "NATIVE_EXPORT_REPORTED_PENDING_INDEPENDENT_READER" if identities else "UNKNOWN",
            "usage_coverage": {"observed": len(known), "total": len(messages)},
            "usage_source": "EXPORTED_PROVIDER_COUNTERS_NOT_BILLING_PROOF" if known else "UNKNOWN",
            "observed_counter_sums": totals,
            "reasoning_output_subset": sum(m[5] for m in messages) if messages and all(m[5] is not None for m in messages) else None,
            "input_total": sum(totals[k] for k in COUNTERS[:3]) if totals is not None and len(known) == len(messages) else None,
            "output_total": totals[COUNTERS[3]] if totals is not None and len(known) == len(messages) else None,
            "ranking_authorized": False}


def assess(boundary, criteria=None, accepted=None, evidence_digest=None):
    """Automatic bounded evaluation; no self-issued independent acceptance."""
    if boundary not in BOUNDARIES | {"OPEN_AT_CAPTURE", "TERMINAL_EVENT_MISSING"}:
        raise ValueError("INVALID_BOUNDARY")
    if criteria is None and accepted is None and evidence_digest is None:
        return {"boundary": boundary, "accepted": None, "total": None, "evaluation": "INDEPENDENT_ACCEPTANCE_NOT_AVAILABLE", "continue_safe_work": True, "trust_promotion": False}
    if not isinstance(criteria, list) or not isinstance(accepted, list) or not isinstance(evidence_digest, str) or not SHA.fullmatch(evidence_digest):
        raise ValueError("INVALID_ACCEPTANCE_EVIDENCE")
    if any(label(v) != v or v == "UNKNOWN" for v in criteria + accepted) or len(set(criteria)) != len(criteria) or len(set(accepted)) != len(accepted) or not set(accepted) <= set(criteria):
        raise ValueError("INVALID_CRITERIA")
    return {"boundary": boundary, "accepted_claimed": len(accepted), "total": len(criteria), "unaccepted": sorted(set(criteria) - set(accepted)), "evidence_digest": evidence_digest, "evaluation": "CALLER_ACCEPTANCE_CLAIM_PENDING_INDEPENDENT_READER", "continue_safe_work": True, "trust_promotion": False}


def consume(rows, metadata, state, export_digest):
    if not isinstance(export_digest, str) or not SHA.fullmatch(export_digest):
        raise ValueError("INVALID_EXPORT_DIGEST")
    session = metadata.get("cliSessionId")
    if not isinstance(session, str) or not session or state.get("cliSessionId") != session:
        raise ValueError("UNBOUND_SESSION")
    turns, seen, current, prompt_keys = [], {}, None, set()
    excluded_sidechain = 0
    for row in rows:
        if row.get("isSidechain") is True:
            excluded_sidechain += row.get("type") == "assistant"
            continue
        kind = row.get("type")
        if kind == "assistant" or (kind == "user" and "turnPromptId" in row) or (kind == "system" and row.get("subtype") == "stop_hook_summary"):
            if row.get("sessionId") != session:
                raise ValueError("FOREIGN_SESSION_RECORD")
        if kind == "user" and isinstance(row.get("turnPromptId"), str) and row["turnPromptId"]:
            key = row["turnPromptId"]
            if key in prompt_keys:
                raise ValueError("DUPLICATE_QUERY_START")
            prompt_keys.add(key)
            current = {"query_digest": digest(session + ":" + key), "boundary": "TERMINAL_EVENT_MISSING", "messages": []}
            turns.append(current)
        elif kind == "assistant":
            if current is None or current["boundary"] == "QUERY_COMPLETED":
                raise ValueError("UNATTRIBUTED_ASSISTANT_RECORD")
            mid = row.get("message", {}).get("id")
            if not isinstance(mid, str) or not mid:
                raise ValueError("MISSING_MESSAGE_ID")
            snap = snapshot(row)
            if mid in seen:
                if seen[mid] != (current["query_digest"], snap):
                    raise ValueError("CONFLICTING_OR_REPLAYED_MESSAGE")
                continue
            seen[mid] = (current["query_digest"], snap)
            current["messages"].append(snap)
        elif kind == "system" and row.get("subtype") == "stop_hook_summary" and row.get("preventedContinuation") is False and not row.get("hookErrors"):
            if current is None or current["boundary"] == "QUERY_COMPLETED":
                raise ValueError("UNBOUND_STOP_EVENT")
            current["boundary"] = "QUERY_COMPLETED"
    if turns and turns[-1]["boundary"] != "QUERY_COMPLETED" and state.get("isRunning") is True:
        turns[-1]["boundary"] = "OPEN_AT_CAPTURE"
    results = [{"query_digest": t["query_digest"], **summarize(t["messages"]), "evaluation": assess(t["boundary"])} for t in turns]
    completed = sum(t["boundary"] == "QUERY_COMPLETED" for t in turns)
    reported = metadata.get("completedTurns")
    return {"schema_version": "profile.execution-export/v1", "source": "CLAUDE_DESKTOP_EXPORT", "export_sha256": export_digest, "session_digest": digest(session),
            "session_configuration": {"model": label(metadata.get("model")), "native_effort": label(metadata.get("effort"))},
            "queries": results, "query_coverage": {"completed_stop_events": completed, "query_starts": len(turns), "metadata_completed_turns": reported if type(reported) is int and reported >= 0 else None, "completed_count_matches": type(reported) is int and reported == completed},
            "session_summary": summarize([v[1] for v in seen.values()]), "excluded_sidechain_records": excluded_sidechain, "sprint_boundary": "NOT_DECLARED_BY_EXPORT",
            "automatic_capture_installed": False, "independent_acceptance": "NOT_ESTABLISHED", "trust_promotion": False}


def from_export(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError("INVALID_EXPORT")
    root = Path(__file__).resolve().parents[1]
    if (root / ".git").exists() and path.resolve().is_relative_to(root):
        raise ValueError("PRIVATE_EXPORT_INSIDE_CHECKOUT")
    raw = path.read_bytes()
    if len(raw) > LIMIT:
        raise ValueError("INVALID_EXPORT")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = ("transcript.jsonl", "metadata.json", "local-session-state.json")
        for name in names:
            matches = [v for v in archive.infolist() if v.filename == name]
            if len(matches) != 1 or matches[0].file_size > LIMIT:
                raise ValueError("INVALID_EXPORT_MEMBER")
        rows = [json.loads(line) for line in archive.read(names[0]).splitlines() if line.strip()]
        metadata, state = (json.loads(archive.read(name)) for name in names[1:])
    return consume(rows, metadata, state, hashlib.sha256(raw).hexdigest())


def main():
    import sys
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--authorized", action="store_true", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(from_export(args.export), sort_keys=True))
        return 0
    except (ValueError, TypeError, AttributeError, OSError, zipfile.BadZipFile, KeyError, RecursionError):
        print("RECEIPT_REJECTED", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

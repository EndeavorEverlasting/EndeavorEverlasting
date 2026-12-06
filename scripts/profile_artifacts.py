#!/usr/bin/env python3
"""EndeavorEverlasting-owned, harness-neutral private-artifact discovery.

Never commits private bytes, secrets or provider IDs to public Git.
Uses an already authenticated rclone Drive remote, a local synchronized
Drive folder, or a previously verified local cache. No MoonWake dependency.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets" / "profile-artifact-sources.v1.json"
SHA = re.compile(r"^[a-f0-9]{64}$")


class HandoffError(RuntimeError):
    pass


def read_catalog(path: Path = MANIFEST) -> dict:
    catalog = json.loads(path.read_text(encoding="utf-8"))
    if catalog.get("schema_version") != 1 or catalog.get("owner_repository") != "EndeavorEverlasting/EndeavorEverlasting":
        raise HandoffError("Unrecognized EndeavorEverlasting ownership contract")
    records = catalog.get("artifacts", [])
    keys, names = set(), set()
    if not records:
        raise HandoffError("No artifact records")
    for item in records:
        key, name, digest, size = (item.get(k) for k in ("key", "file_name", "sha256", "size_bytes"))
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key) or key in keys:
            raise HandoffError("Unsafe/duplicate artifact key")
        if not isinstance(name, str) or Path(name).name != name or name in names or name in (".", ".."):
            raise HandoffError("Unsafe/duplicate artifact filename")
        if not isinstance(digest, str) or not SHA.fullmatch(digest) or not isinstance(size, int) or size <= 0:
            raise HandoffError("Invalid artifact digest/size")
        keys.add(key)
        names.add(name)
    if catalog.get("privacy", {}).get("artifact_bytes_in_public_git") is not False:
        raise HandoffError("Public/private artifact boundary missing")
    return catalog


def cache_directory() -> Path:
    override = os.environ.get("PROFILE_ARTIFACT_CACHE")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "EndeavorEverlasting" / "profile-artifacts"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "EndeavorEverlasting" / "profile-artifacts"


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate(path: Path, item: dict) -> bool:
    return path.is_file() and path.stat().st_size == item["size_bytes"] and checksum(path) == item["sha256"]


def safe_archive(path: Path, is_zip: bool = False) -> bool:
    if not is_zip:
        return True
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            return False
        for info in archive.infolist():
            parts = info.filename.replace("\\", "/").split("/")
            if info.filename.startswith(("/", "\\")) or ".." in parts:
                return False
    return True


def rclone_remotes() -> list[str]:
    if not shutil.which("rclone"):
        return []
    try:
        run = subprocess.run(["rclone", "listremotes"], capture_output=True,
                             text=True, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return []
    if run.returncode:
        return []
    return [s.strip() for s in run.stdout.splitlines() if re.fullmatch(r"[\w.-]+:", s.strip())]


def resolve_remote(folder: str, records: list[dict], preferred: str | None) -> str:
    remotes = rclone_remotes()
    if preferred:
        named = preferred.rstrip(":") + ":"
        if named not in remotes:
            raise HandoffError("Configured rclone remote unavailable: check local authentication")
        remotes = [named]
    if not remotes:
        raise HandoffError("BLOCKED_AUTH: no authenticated rclone Drive remote; use an already-connected Drive provider or local sync. No operator artifact forwarding is required.")
    matches = []
    for remote in remotes:
        root = remote + folder.strip("/")
        try:
            p = subprocess.run(["rclone", "lsjson", "--files-only", root],
                               capture_output=True, text=True, timeout=60, check=False)
            if p.returncode:
                continue
            listed = json.loads(p.stdout)
            names = {x.get("Name"): x.get("Size") for x in listed}
            if all(names.get(a["file_name"]) == a["size_bytes"] for a in records):
                matches.append(remote)
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
            continue
    if len(matches) != 1:
        label = "BLOCKED_AUTH" if not matches else "AMBIGUOUS_REMOTE"
        raise HandoffError(f"{label}: expected one preconfigured private Drive folder with matching filenames and sizes; found {len(matches)}. Set --remote to select an existing authorized remote.")
    return matches[0]


def atomic_retrieve(item: dict, destination: Path, source: Path | None, remote_root: str | None) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name("." + item["key"] + "-" + uuid.uuid4().hex + ".part")
    try:
        if source is not None:
            candidate = source / item["file_name"]
            if not candidate.is_file():
                raise HandoffError(f"SOURCE_MISSING: {item['key']} in connected local Drive folder")
            shutil.copyfile(candidate, tmp)
        elif remote_root is not None:
            task = subprocess.run(["rclone", "copyto", "--", remote_root + "/" + item["file_name"], str(tmp)],
                                  capture_output=True, text=True, timeout=300, check=False)
            if task.returncode:
                raise HandoffError(f"PROVIDER_FETCH_FAILED: {item['key']} (rclone exit {task.returncode})")
        else:
            raise HandoffError("No source resolver")
        if not validate(tmp, item) or not safe_archive(tmp, item["file_name"].lower().endswith(".zip")):
            raise HandoffError(f"INTEGRITY_FAILURE: {item['key']}; existing cached version retained")
        os.replace(tmp, destination)
    finally:
        tmp.unlink(missing_ok=True)


def select(catalog: dict, requested: list[str] | None) -> list[dict]:
    records = catalog["artifacts"]
    if not requested or "all" in requested:
        return records
    found = [r for r in records if r["key"] in requested]
    if set(requested) != {r["key"] for r in found}:
        raise HandoffError("Unknown artifact key; use status --json to enumerate")
    return found


def sync(records: list[dict], cache: Path, local_source: Path | None, folder: str,
         remote: str | None) -> dict:
    state = {r["key"]: {"path": str(cache / r["file_name"]), "status": "CACHED_VERIFIED" if validate(cache / r["file_name"], r) else "MISSING_OR_INVALID"}
             for r in records}
    needed = [r for r in records if state[r["key"]]["status"] != "CACHED_VERIFIED"]
    if needed:
        root = None
        if local_source is None:
            chosen = resolve_remote(folder, records, remote)
            root = chosen + folder.strip("/")
        for item in needed:
            atomic_retrieve(item, cache / item["file_name"], local_source, root)
            state[item["key"]]["status"] = "FETCHED_VERIFIED"
    return state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "fetch", "resume"])
    parser.add_argument("--artifact", action="append", dest="artifacts", help="Artifact key, repeat or omit for all")
    parser.add_argument("--cache", type=Path, default=cache_directory())
    parser.add_argument("--local-source", type=Path, help="Existing synchronized Drive folder, never a public URL")
    parser.add_argument("--remote", help="Existing authenticated rclone remote (optional autodetection)")
    parser.add_argument("--drive-folder", help="Folder relative to remote root (default from manifest)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        catalog = read_catalog()
        records = select(catalog, args.artifacts)
        if args.command == "resume" and not any(a["key"] == "v14b_animation_study" for a in records):
            raise HandoffError("REVIEW_SOURCE_REQUIRED: resume requires the pinned V14B animation study")
        cache = args.cache.expanduser().resolve()
        states = {r["key"]: {"path": str(cache / r["file_name"]),
                             "status": "CACHED_VERIFIED" if validate(cache / r["file_name"], r)
                             else "MISSING_OR_INVALID"}
                  for r in records}
        if args.command != "status":
            states = sync(records, cache, args.local_source.expanduser().resolve() if args.local_source else None,
                          args.drive_folder or catalog["artifact_root_hint"], args.remote)
            if args.command == "resume":
                validator = ROOT / "assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/certify_v14b_package.py"
                if not validator.is_file():
                    raise HandoffError("REVIEW_BRANCH_REQUIRED: switch safely to existing PR #50 branch to run V14 certification")
                package = cache / next(a["file_name"] for a in records if a["key"] == "v14b_animation_study")
                result = subprocess.run([sys.executable, str(validator), "--package", str(package)],
                                        cwd=ROOT, check=False)
                if result.returncode:
                    raise HandoffError(f"CERTIFICATION_HOLD: V14B checker exited {result.returncode}")
        complete = all(item["status"] in ("CACHED_VERIFIED", "FETCHED_VERIFIED") for item in states.values())
        result = {"owner": catalog["owner_repository"], "candidate": catalog["active_candidate"],
                  "cache": str(cache), "artifacts": states,
                  "handoff": ("MISSING_ARTIFACTS" if not complete else
                              "AUTOMATED_REVIEW_RAN_VISUAL_HOLD" if args.command == "resume" else
                              "CONSUMER_READY")}
        print(json.dumps(result, indent=2))
        return 0
    except (HandoffError, OSError, ValueError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(json.dumps({"owner": "EndeavorEverlasting/EndeavorEverlasting",
                          "status": "HOLD", "reason": str(exc),
                          "next": "Use an authenticated Drive provider or local Drive sync, never copy the chat transcript."}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

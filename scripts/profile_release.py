#!/usr/bin/env python3
"""Inspect, verify, capture and restore profile expression snapshots."""
import argparse
from difflib import unified_diff
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from verify_profile_scope import FOOTER_INVITATION, MEDIA_FILENAME, NEXUS_MEDIA
from verify_profile_scope import PROFILE_MEDIA, RELEASE_ID, readme_copy

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "assets/profile-releases.json"
ARCHIVES = "assets/profile-releases"
REPO = "https://github.com/EndeavorEverlasting/EndeavorEverlasting"
CONTENT_PATH = re.compile(rf"assets/{MEDIA_FILENAME}")
REF = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"[0-9a-f]{64}")
MEDIA_ATTR = re.compile(r'\b(?:src|srcset)="([^"]+)"')
SLOTS = ("top", "after_intro", "before_work", "bottom")
VERIFICATION_SCRIPTS = ("scripts/profile_release.py", "scripts/verify_profile_scope.py",
                        "scripts/verify_profile_visuals.py")
CLEAN_LIVE_CHECKOUT = "Live status needs a clean profile checkout. Run status for local state."


class ReleaseError(ValueError):
    pass


def require(value, message):
    if not value:
        raise ReleaseError(message)


def git(root, *args, input=None):
    process = subprocess.run(["git", *args], cwd=root, input=input, capture_output=True)
    if process.returncode:
        raise ReleaseError(process.stderr.decode("utf-8", "replace").strip() or "Git command failed.")
    return process.stdout


def encode(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def read_blob(root, path):
    target = root / path
    require(target.is_file() and target.resolve().is_relative_to(root.resolve())
            and target.resolve() == root.resolve() / path, f"Missing or relocated file: {path}")
    return target.read_bytes()


def catalog(root):
    data = json.loads(read_blob(root, CATALOG))
    require(isinstance(data, dict) and data.get("schema") == 1, "Unrecognized profile release catalog.")
    versions = data.get("versions")
    active = data.get("active")
    require(isinstance(versions, dict) and versions and isinstance(active, dict) and
            isinstance(active.get("id"), str) and active["id"] in versions and
            type(active.get("archive")) is bool, "Choose a known active profile release.")
    for name, entry in versions.items():
        require(re.fullmatch(RELEASE_ID, name) and isinstance(entry, dict), f"Invalid release: {name}")
        title = entry.get("title")
        source = entry.get("source_commit")
        files = entry.get("files")
        require(isinstance(title, str) and title.strip(), f"Missing title for {name}.")
        require(source is None or isinstance(source, str) and REF.fullmatch(source),
                f"Invalid source commit for {name}.")
        require(isinstance(files, dict) and "README.md" in files and len(files) > 1 and
                all((path == "README.md" or CONTENT_PATH.fullmatch(path)) and
                    isinstance(digest, str) and DIGEST.fullmatch(digest)
                    for path, digest in files.items()), f"Invalid archive file list for {name}.")
    return data


def layout(text):
    """Read the supported, visibly separate media blocks in presentation order."""
    from verify_profile_visuals import ProfileImages, require as check

    blocks = {slot: [] for slot in SLOTS}
    for match in PROFILE_MEDIA.finditer(text):
        before = PROFILE_MEDIA.sub("", text[:match.start()])
        after = PROFILE_MEDIA.sub("", text[match.end():]).lstrip()
        before = re.sub(r"\A(?:\s*<!--[^\n]*-->)*\s*", "", before)
        if not before:
            slot = "top"
        elif after.startswith("I care about what happens"):
            slot = "after_intro"
        elif after.startswith("### Selected work"):
            slot = "before_work"
        elif not after or (not NEXUS_MEDIA.fullmatch(match.group())
                           and FOOTER_INVITATION.fullmatch(after)):
            slot = "bottom"
        else:
            raise ReleaseError("A profile image is outside the supported layout positions.")
        blocks[slot].append(match.group().rstrip())
    flat = [block for group in blocks.values() for block in group]
    media = ProfileImages(text, False)
    check(flat and len(media.images) == len(flat), "Use one image per visible profile media block.")
    require(all(len(MEDIA_ATTR.findall(block)) in (1, 2) for block in flat), "Invalid media URLs.")
    return blocks


def archive_prefix(name):
    return f"{ARCHIVES}/{name}"


def read_archive(root, name, entry):
    prefix = archive_prefix(name)
    files = {}
    for path, digest in entry["files"].items():
        content = read_blob(root, f"{prefix}/{path}")
        require(sha256(content).hexdigest() == digest, f"Archive checksum mismatch: {name}/{path}")
        files[path] = content
    blocks = layout(files["README.md"].decode("utf-8"))
    media_paths = {path for group in blocks.values() for block in group
                   for path in MEDIA_ATTR.findall(block)}
    require(media_paths == set(files) - {"README.md"}, f"Archive media mismatch: {name}")
    return blocks, files


def archive_layout(blocks, name):
    prefix = archive_prefix(name)
    return {slot: [re.sub(r'\b(src|srcset)="(assets/[^"]+)"',
                          lambda m: f'{m[1]}="{prefix}/{m[2]}"', block)
                   for block in group] for slot, group in blocks.items()}


def verify_inventory(root, versions):
    expected = {f"{archive_prefix(name)}/{path}" for name, entry in versions.items() for path in entry["files"]}
    observed = {path.relative_to(root).as_posix() for path in (root / ARCHIVES).rglob("*")
                if path.is_symlink() or not path.is_dir()}
    require(observed == expected, "Archive inventory differs from the release catalog.")



def next_release_id(versions):
    return f"v{max(int(name[1:]) for name in versions) + 1:02d}"


def current_version(root, base=None):
    data = catalog(root)
    verify_inventory(root, data["versions"])
    selected = data["active"]
    additions = set()
    if base:
        require(REF.fullmatch(base), "Use a full base commit SHA.")
        git(root, "cat-file", "-e", f"{base}^{{commit}}")
        owner = git(root, "ls-tree", "--name-only", base, "--", CATALOG)
        if owner:
            baseline = json.loads(git(root, "show", f"{base}:{CATALOG}"))
            original = baseline["versions"]
            require(all(data["versions"].get(name) == entry for name, entry in original.items()),
                    "Existing profile versions are immutable. Capture a new version.")
            additions = set(data["versions"]) - set(original)
            require(not additions or additions == {selected["id"]},
                    "Publish one newly captured working expression at a time.")
            if additions:
                expected_id = next_release_id(original)
                require(additions == {expected_id}, f"Use the next version ID: {expected_id}.")
            if selected["archive"] and not additions and selected != baseline["active"]:
                paths = set(git(root, "diff", "--name-only", "--no-renames", "-z", base, "--")
                            .decode("utf-8").split("\0")) - {""}
                require(paths <= {"README.md", CATALOG},
                        "A rollback may only change README media and the active version.")
    # Verify every archive, including inactive versions, before trusting the catalog.
    for name, entry in data["versions"].items():
        blocks, files = read_archive(root, name, entry)
        if name == selected["id"]:
            expected = archive_layout(blocks, name) if selected["archive"] else blocks
            active_files = files
    readme = read_blob(root, "README.md").decode("utf-8")
    require(layout(readme) == expected, "Published media and layout must match the active version.")
    if not selected["archive"] or additions:
        for path, content in active_files.items():
            if path != "README.md":
                require(read_blob(root, path) == content, f"Capture the changed artwork before publishing: {path}")
    return selected, expected, active_files


def insert_layout(current, blocks):
    # Remove only owned media blocks and one neighboring blank line per block.
    strip_media = re.compile(PROFILE_MEDIA.pattern.replace("(?m)", rf"(?m)(?:") + r")(?:\n[ \t]*\n)?")
    plain = strip_media.sub("", current)
    for slot in SLOTS:
        group = blocks[slot]
        if not group:
            continue
        rendered = "\n\n".join(group) + "\n\n"
        if slot == "top":
            start = re.match(r"\A(?:[ \t]*<!--[^\n]*-->[ \t]*\n)?\n*", plain).end()
        elif slot == "bottom":
            invitation = FOOTER_INVITATION.search(plain)
            if not invitation:
                plain = plain.rstrip("\n") + "\n\n" + rendered.rstrip("\n") + "\n"
                continue
            start = invitation.start()
        else:
            anchor = {"after_intro": "I care about what happens", "before_work": "### Selected work"}[slot]
            candidates = list(re.finditer(rf"(?m)^{re.escape(anchor)}", plain))
            require(len(candidates) == 1, f"Restore needs exactly one section beginning with {anchor!r}.")
            start = candidates[0].start()
        plain = plain[:start] + rendered + plain[start:]
    require(readme_copy(current) == readme_copy(plain), "Restore changed profile prose.")
    require(layout(plain) == blocks, "Could not place the selected version.")
    return plain


def restore(root, name, apply):
    if apply:
        require(not git(root, "status", "--porcelain", "--", "README.md", CATALOG),
                "Commit or stash pending README and catalog edits before restoring.")
    data = catalog(root)
    require(name in data["versions"], f"Unknown version {name!r}. Run the list command.")
    current_version(root)
    if data["active"] == {"id": name, "archive": True}:
        return "This profile version is already selected."
    blocks, _ = read_archive(root, name, data["versions"][name])
    readme = read_blob(root, "README.md").decode("utf-8")
    recovered = insert_layout(readme, archive_layout(blocks, name))
    old_catalog = read_blob(root, CATALOG).decode("utf-8")
    data["active"] = {"id": name, "archive": True}
    new_catalog = encode(data).decode("utf-8")
    patch = "".join(line for path, old, new in (
        ("README.md", readme, recovered), (CATALOG, old_catalog, new_catalog))
        for line in unified_diff(old.splitlines(keepends=True), new.splitlines(keepends=True),
                                 f"a/{path}", f"b/{path}"))
    if apply:
        git(root, "apply", "--check", "-", input=patch.encode("utf-8"))
        git(root, "apply", "-", input=patch.encode("utf-8"))
        current_version(root)
        return f"Selected {name} in the checkout. Review the diff, then commit and use your normal PR."
    return patch


def archive_entry(root, name, title, source_commit, files):
    """Write the exact expression once and return its immutable catalog entry."""
    destination = root / archive_prefix(name)
    destination.mkdir(parents=True, exist_ok=False)
    try:
        for path, data in files.items():
            target = destination / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    except OSError:
        shutil.rmtree(destination)
        raise
    return {"title": title, "source_commit": source_commit,
            "files": {path: sha256(content).hexdigest() for path, content in sorted(files.items())}}


def capture(root, name, title):
    from verify_profile_visuals import ASSETS, ARTWORK_REVIEW, RENDERER, checked_images
    from verify_profile_visuals import check_artwork, check_motion_pixels, check_quality_floor, check_review

    data = catalog(root)
    next_name = next_release_id(data["versions"])
    require(name == next_name, f"Use the next version ID: {next_name}.")
    verify_inventory(root, data["versions"])
    for existing, entry in data["versions"].items():
        read_archive(root, existing, entry)
    require(title.strip(), "Provide a release title.")
    raw_readme = read_blob(root, "README.md")
    markup = raw_readme.decode("utf-8")
    checked_images(markup)
    nexus = bool(NEXUS_MEDIA.search(markup))
    artwork = {path: read_blob(root, path) for path in ASSETS}
    check_artwork(artwork, nexus=nexus)
    measurements = check_motion_pixels(artwork, nexus=nexus)
    require(nexus, "New profile artwork must preserve the V11 Nexus layout.")
    evaluation = check_quality_floor(root, artwork, measurements, capturing=True)
    check_review(json.loads(read_blob(root, ARTWORK_REVIEW)),
                 {**artwork, RENDERER: read_blob(root, RENDERER)})
    require(not git(root, "status", "--porcelain", "--", CATALOG), "Commit pending catalog edits before capturing.")
    data["versions"][name] = archive_entry(root, name, title.strip(), None, {"README.md": raw_readme, **artwork})
    data["versions"][name]["quality_evaluation"] = evaluation
    data["active"] = {"id": name, "archive": False}
    temp = None
    try:
        with NamedTemporaryFile(dir=root / "assets", prefix=".profile-releases-", delete=False) as handle:
            temp = Path(handle.name)
            handle.write(encode(data))
        temp.chmod(0o644)
        temp.replace(root / CATALOG)
    except OSError:
        shutil.rmtree(root / archive_prefix(name))
        raise
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return f"Captured and selected {name}. Commit the catalog, snapshot and approved artwork together."


def committed_catalog(root, commit):
    paths = git(root, "ls-tree", "--name-only", commit, "--", CATALOG).decode("utf-8").splitlines()
    return json.loads(git(root, "show", f"{commit}:{CATALOG}")) if CATALOG in paths else None


def profile_history(root):
    """Classify first-parent events since the immutable catalog was introduced."""
    commits = git(root, "log", "--first-parent", "--reverse", "--format=%H%x09%s",
                  "--", "README.md", CATALOG).decode("utf-8").splitlines()
    shallow = git(root, "rev-parse", "--is-shallow-repository").strip() == b"true"
    events = []
    previous_prose = previous_selection = editorial = baseline = None
    known_versions = set()
    registrations = {}
    for index, row in enumerate(commits):
        commit, subject = row.split("\t", 1)
        registry = committed_catalog(root, commit)
        if registry is None:
            continue
        prose = readme_copy(git(root, "show", f"{commit}:README.md").decode("utf-8"))
        selection = registry["active"]
        versions = set(registry["versions"])
        additions = versions - known_versions
        copy_changed = previous_prose is not None and prose != previous_prose
        selection_changed = selection != previous_selection
        previous_prose, previous_selection, known_versions = prose, selection, versions
        if shallow and index == 0:
            continue
        if baseline is None:
            baseline = commit
        if copy_changed:
            editorial = commit
        registrations.update(dict.fromkeys(additions, commit))
        if additions or copy_changed or selection_changed:
            events.append({"commit": commit, "subject": subject, "active": selection,
                           "registered": sorted(additions, key=lambda name: int(name[1:])),
                           "artwork_selection_changed": selection_changed, "editorial_changed": copy_changed})
    return events, editorial, baseline, registrations, shallow


def scene_files(blocks, files):
    return {slot: {path: sha256(files[path]).hexdigest()
                   for block in blocks[slot] for path in MEDIA_ATTR.findall(block)}
            for slot in SLOTS}


def invitation_medium(readme):
    if NEXUS_MEDIA.search(readme):
        return "artwork"
    return "text" if FOOTER_INVITATION.search(readme) else None


def compare_artwork(root, data, current, target, readme, checkout_layout):
    require(target in data["versions"], f"Unknown release {target!r}. Run the list command.")
    current_blocks, current_files = read_archive(root, current, data["versions"][current])
    target_blocks, target_files = read_archive(root, target, data["versions"][target])
    before, after = scene_files(current_blocks, current_files), scene_files(target_blocks, target_files)
    scenes = {}
    for slot in SLOTS:
        original, replacement = before[slot], after[slot]
        placement_changed = current_blocks[slot] != target_blocks[slot]
        if original != replacement or placement_changed:
            scenes[slot] = {
                "added": sorted(replacement.keys() - original.keys()),
                "removed": sorted(original.keys() - replacement.keys()),
                "changed": sorted(path for path in original.keys() & replacement.keys()
                                  if original[path] != replacement[path]),
                "markup_changed": placement_changed,
            }
    target_layout = archive_layout(target_blocks, target)
    url_changes = [slot for slot in SLOTS
                   if MEDIA_ATTR.findall("\n".join(checkout_layout[slot])) !=
                      MEDIA_ATTR.findall("\n".join(target_layout[slot]))]
    blocker = None
    invitation_change = None
    try:
        restored = insert_layout(readme, target_layout)
    except ValueError as error:
        blocker = str(error)
    else:
        current_invitation = invitation_medium(readme)
        restored_invitation = invitation_medium(restored)
        if current_invitation != restored_invitation:
            invitation_change = {"from": current_invitation, "to": restored_invitation}
    return {"from": current, "to": target, "changed_scenes": scenes,
            "media_url_scenes": url_changes, "invitation_change": invitation_change,
            "restore_blocker": blocker,
            "preview_command": f"python scripts/profile_release.py restore {target}"}


def github_default_head(root):
    provider = subprocess.run(["git", "ls-remote", "--symref", f"{REPO}.git", "HEAD"],
                              cwd=root, capture_output=True, text=True, timeout=20)
    require(provider.returncode == 0, f"Cannot read GitHub default HEAD: {provider.stderr.strip()}")
    return next((line.split()[0] for line in provider.stdout.splitlines()
                 if re.fullmatch(r"[0-9a-f]{40}\tHEAD", line)), None)


def verify_live_checkout(root, head, pending):
    require(not pending, CLEAN_LIVE_CHECKOUT)
    from verify_profile_visuals import PROFILE

    require(github_default_head(root) == head,
            "Checkout does not match GitHub's current default HEAD. Fetch and check out that commit.")
    check = subprocess.run([sys.executable, "-B", str(root / "scripts/verify_profile_visuals.py"), "--live"],
                           cwd=root, capture_output=True, text=True, timeout=90)
    require(check.returncode == 0, (check.stderr or check.stdout).strip())
    require(github_default_head(root) == head, "GitHub default HEAD changed during verification. Fetch and retry.")
    return {"url": PROFILE, "default_commit": head, "artwork_and_invitation_verified": True}


def canonical_origin(root):
    """Use only a recognized GitHub origin when linking fetched archive bytes."""
    urls = {line.split()[1].lower().removesuffix(".git")
            for line in git(root, "remote", "-v").decode("utf-8").splitlines()
            if line.startswith("origin\t") and line.endswith("(fetch)")}
    slug = REPO.removeprefix("https://github.com/").lower()
    return bool(urls) and urls <= {REPO.lower(), f"git@github.com:{slug}",
                                  f"ssh://git@github.com/{slug}"}


def profile_status(root, *, compare=None, live=False):
    """Report checkout artwork and copy, with optional comparison or live proof."""
    scripts_pending = bool(git(root, "status", "--porcelain", "--", *VERIFICATION_SCRIPTS))
    if live:
        require(not scripts_pending, CLEAN_LIVE_CHECKOUT)
    selected, checkout_layout, _ = current_version(root)
    data = catalog(root)
    events, editorial, baseline, registrations, shallow = profile_history(root)
    head = git(root, "rev-parse", "HEAD").decode("utf-8").strip()
    branch = git(root, "branch", "--show-current").decode("utf-8").strip()
    tracking = git(root, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD").decode("utf-8").strip()
    tracked_head = git(root, "rev-parse", tracking).decode("utf-8").strip() if tracking else None
    pending = scripts_pending or bool(git(
        root, "status", "--porcelain", "--", "README.md", CATALOG, ARCHIVES,
        *[path for path in data["versions"][selected["id"]]["files"] if path != "README.md"]))
    remote = committed_catalog(root, tracked_head) if tracked_head else None
    canonical = canonical_origin(root)
    registered_remote = remote["versions"] if remote and canonical else {}
    versions = {}
    for name, entry in data["versions"].items():
        path = archive_prefix(name)
        published_path = f"{REPO}/tree/{tracked_head}/{path}" if registered_remote.get(name) == entry else None
        versions[name] = {"title": entry["title"], "original_commit": entry["source_commit"],
                          "registered_commit": registrations.get(name),
                          "archive_path": path, "archive_url": published_path}
    blocks, files = read_archive(root, selected["id"], data["versions"][selected["id"]])
    readme = read_blob(root, "README.md").decode("utf-8")
    invitation = invitation_medium(readme)
    result = {
        "schema": 1,
        "checkout": {"commit": head, "branch": branch or None, "profile_changes_pending": pending},
        "last_fetched_default": {"ref": tracking or None, "commit": tracked_head,
                                 "artwork": remote["active"] if remote else None, "canonical_origin": canonical},
        "artwork": {**selected, **versions[selected["id"]], "scenes": scene_files(blocks, files)},
        "editorial": {"last_commit": editorial, "registry_baseline": baseline,
                      "invitation_present": invitation is not None,
                      "invitation_medium": invitation},
        "versions": versions, "next_artwork_version": next_release_id(versions),
        "history": events, "history_is_shallow": shallow,
    }
    if compare:
        result["comparison"] = compare_artwork(root, data, selected["id"], compare, readme, checkout_layout)
    if live:
        result["live"] = verify_live_checkout(root, head, pending)
    return result


def format_status(data, history):
    artwork, checkout, editorial = (data[key] for key in ("artwork", "checkout", "editorial"))
    dirty = " (pending profile edits)" if checkout["profile_changes_pending"] else ""
    origin = data["last_fetched_default"]
    copy_revision = editorial["last_commit"] or (
        f"{editorial['registry_baseline']} (registry baseline)" if editorial["registry_baseline"] else "unknown")
    remote_art = f" (artwork {origin['artwork']['id']})" if origin["artwork"] else ""
    lines = [
        f"Checkout {checkout['branch'] or 'detached HEAD'} at {checkout['commit']}{dirty}",
        (f"Last fetched origin default {origin['ref'] or 'unknown'} {origin['commit'] or ''}" + remote_art).rstrip(),
        f"Artwork {artwork['id']} — {artwork['title']} ({'archive URLs' if artwork['archive'] else 'working URLs'})",
        f"Original artwork commit {artwork['original_commit'] or 'unknown'}",
        f"Archive registered in {artwork['registered_commit'] or 'unknown'} | "
        f"{artwork['archive_url'] or artwork['archive_path']}",
        f"Editorial revision {copy_revision} | "
        f"repository invitation {editorial['invitation_medium'] or 'absent'}",
    ]
    for slot, paths in artwork["scenes"].items():
        lines.append(f"  {slot}: {', '.join(Path(path).name for path in paths) or 'none'}")
    lines.append(f"{len(data['versions'])} snapshots | next artwork ID {data['next_artwork_version']}.")
    lines.append("Run list to browse all versions.")
    if data["history_is_shallow"]:
        lines.append("Shallow history. Older provenance may be unavailable.")
    if "live" in data:
        lines.append(f"Live artwork and invitation verified against GitHub default HEAD. {data['live']['url']}")
    if comparison := data.get("comparison"):
        lines.append(f"Compare {comparison['from']} → {comparison['to']}")
        for slot, changes in comparison["changed_scenes"].items():
            parts = [f"{operation} {', '.join(Path(path).name for path in changes[operation])}"
                     for operation in ("added", "removed", "changed") if changes[operation]]
            if changes["markup_changed"]:
                parts.append("scene markup changes")
            lines.append(f"  {slot}: {' | '.join(parts)}")
        if not comparison["changed_scenes"]:
            lines.append("  Artwork bytes and scene markup match.")
        if comparison["media_url_scenes"]:
            lines.append("  Media URLs would change in " + ", ".join(comparison["media_url_scenes"]))
        if comparison["restore_blocker"]:
            lines.append(f"Restore blocked: {comparison['restore_blocker']}")
        else:
            if change := comparison["invitation_change"]:
                before, after = change["from"] or "none", change["to"] or "none"
                lines.append(f"  Repository invitation would change from {before} to {after}.")
            lines.append("Artwork restore preserves current editorial copy.")
            lines.append(comparison["preview_command"])
    if history:
        lines.append("Committed profile history (newest first)")
        for event in reversed(data["history"]):
            changes = []
            if event["registered"]:
                changes.append("registered " + ", ".join(event["registered"]))
            if event["artwork_selection_changed"] and event["active"]:
                selection = event["active"]
                changes.append(f"selected {selection['id']} ({'archive' if selection['archive'] else 'working'})")
            if event["editorial_changed"]:
                changes.append("editorial")
            lines.append(f"  {event['commit'][:7]} | {', '.join(changes)} | {event['subject']}")
    return "\n".join(lines)


def validate_revision_geometry(g):
    import math
    PHI = (1 + math.sqrt(5)) / 2
    TOL = 1e-6
    if not isinstance(g, dict):
        return ["Missing geometry evidence"]
    errors = []
    radii = g.get("quarter_turn_radii", [])
    if not isinstance(radii, list) or len(radii) < 4 or any(type(r) not in (float, int) or not math.isfinite(r) or r <= 0 for r in radii):
        errors.append("Need at least four finite positive measured quarter-turn radii")
    elif any(abs(b/a - 1/PHI) > TOL for a, b in zip(radii, radii[1:])):
        errors.append("Inward quarter-turn ratio is not 1/phi")
    def vec(key):
        v = g.get(key, [])
        if not isinstance(v, list) or len(v) != 2 or any(type(x) not in (float, int) or not math.isfinite(x) for x in v):
            raise ValueError(key)
        return v
    try:
        a, b = vec("rim_end"), vec("spiral_start")
        if math.dist(a, b) > TOL:
            errors.append("Rim-to-spiral join is disconnected")
        a, b = vec("rim_end_tangent"), vec("spiral_start_tangent")
        if min(math.hypot(*a), math.hypot(*b)) <= TOL:
            errors.append("Join tangents must be nonzero")
        elif math.dist(a, b) > TOL * max(1, math.hypot(*a), math.hypot(*b)):
            errors.append("Join derivatives differ: not C1 in declared parameterization")
    except (ValueError, TypeError):
        errors.append("Missing or malformed join evidence")
    return errors


def verify_revision(packet_path, *, authority_path, review=False):
    """Validate a private revision packet; never infer visual approval from a receipt."""
    from PIL import Image, ImageChops

    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    require(isinstance(packet, dict) and packet.get("schema_version") == 1,
            "Unsupported profile revision packet.")

    require(authority_path.resolve() != packet_path.resolve(),
            "Revision authority must be a separate private source.")
    authority = json.loads(authority_path.read_text(encoding="utf-8"))
    require(isinstance(authority, dict) and authority.get("schema_version") == 1,
            "Unsupported revision authority.")
    # The authority is recovered independently of the candidate from the private
    # operator-approved source; this checks equality, not the approval itself.
    fields = ("baseline", "requested_delta", "rejected_variants", "required_outputs",
              "preservation_mode", "geometry_required", "native_output")
    require(all(key in authority and key in packet and authority[key] == packet[key]
                for key in fields), "Revision packet contradicts private authority.")
    require(type(authority["geometry_required"]) is bool,
            "Geometry requirement must be explicit.")
    require(isinstance(packet.get("source"), dict)
            and packet["source"].get("sha256") == authority.get("source_sha256"),
            "Source differs from private authority.")

    def asset(record):
        require(isinstance(record, dict) and isinstance(record.get("path"), str)
                and isinstance(record.get("sha256"), str) and DIGEST.fullmatch(record["sha256"]),
                "Every asset needs a path and SHA-256.")
        path = (packet_path.parent / record["path"]).resolve(strict=True)
        require(path.is_file() and sha256(path.read_bytes()).hexdigest() == record["sha256"],
                "Asset is missing or its hash differs.")
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            require(getattr(image, "n_frames", 1) == 1, "Expected a static image.")
            image.load()
        return path

    source = asset(packet.get("source"))
    require(packet.get("source_inspected") is True, "Inspect the actual source first.")
    baseline, delta, proposed = (packet.get(k) for k in ("baseline", "requested_delta", "proposed"))
    require(all(isinstance(x, dict) and x for x in (baseline, delta, proposed)),
            "Provide the complete baseline, explicit delta and resolved proposed attributes.")
    require(delta.keys() <= baseline.keys() and proposed == baseline | delta,
            "Requested delta is unmapped, or protected attributes have drifted.")
    rejected = packet.get("rejected_variants")
    require(isinstance(rejected, list) and all(isinstance(x, str) and x.strip() for x in rejected),
            "Record rejected variants or an explicit empty list.")
    targets = packet.get("required_outputs")
    require(isinstance(targets, dict) and targets and all(
        isinstance(k, str) and k and isinstance(v, list) and len(v) == 2
        and all(type(n) is int and n > 0 for n in v) for k, v in targets.items()),
        "Declare independent output names and exact dimensions.")
    mode = packet.get("preservation_mode")
    require(mode in ("semantic", "pixel_lock"), "Declare the preservation mode explicitly.")
    if mode == "pixel_lock":
        require(isinstance(packet.get("approved_mask"), dict)
                and isinstance(authority.get("mask_sha256"), str)
                and packet["approved_mask"].get("sha256") == authority["mask_sha256"],
                "Protected mask is not independently pinned.")
        require(packet["native_output"] in targets, "Declare the protected native export name.")
        mask = asset(packet.get("approved_mask"))
        require(packet.get("mask_approved") is True, "Pixel lock requires an independently approved mask.")
        with Image.open(source) as original, Image.open(mask) as protected:
            require(protected.mode == "L" and protected.size == original.size
                    and protected.getbbox() and not (set(protected.getdata()) - {0, 255}),
                    "Protected mask must be nonempty binary grayscale in native coordinates.")
    else:
        require(packet["native_output"] is None, "Semantic mode cannot claim pixel-locked exports.")
    if not review:
        return
    if packet.get("geometry_required") is True:
        errors = validate_revision_geometry(packet.get("geometry_receipt"))
        require(not errors, "; ".join(errors))
    checks = packet.get("attribute_review")
    require(isinstance(checks, dict) and checks.keys() == baseline.keys() and all(
        isinstance(v, dict) and v.get("status") == "PASS" and isinstance(v.get("evidence"), str)
        and v["evidence"].strip() for v in checks.values()),
        "Review every retained and changed attribute with evidence.")
    outputs = packet.get("outputs")
    require(isinstance(outputs, dict) and outputs.keys() == targets.keys(),
            "Missing or unexpected output files.")
    seen = {source}
    for name, record in outputs.items():
        path = asset(record)
        require(path not in seen, "Output paths must be distinct from each other and the source.")
        seen.add(path)
        with Image.open(path) as image:
            require(list(image.size) == targets[name], f"Incorrect dimensions: {name}.")
    if mode == "pixel_lock":
        native = asset(packet.get("native_candidate"))
        with Image.open(source) as original, Image.open(mask) as protected, Image.open(native) as candidate:
            require(candidate.size == original.size, "Native candidate dimensions changed.")
            diff = ImageChops.difference(original.convert("RGBA"), candidate.convert("RGBA"))
            require(not any(ImageChops.multiply(channel, protected).getbbox() for channel in diff.split()),
                    "Protected native pixels changed.")
            output = asset(outputs[packet["native_output"]])
            with Image.open(output) as exported:
                expected = candidate.convert("RGBA").resize(exported.size, Image.Resampling.LANCZOS)
                difference = ImageChops.difference(expected, exported.convert("RGBA"))
                require(not any(channel.getbbox() for channel in difference.split()),
                        "Protected export is not derived from the validated native candidate.")


# Headless deterministic composition engine. The browser studio remains preview-only.
AVATAR_ENGINE_DEFAULTS = {
    "seed": 421, "join_angle": 22.0, "arc_coverage": 0.97,
    "spiral_radius": 0.19, "turns": 3.0, "density": 0.55,
    "wave_density": 0.45, "stroke": 0.35, "glow": 0.30,
    "brightness": 0.85, "detail": 0.6,
    "warm": "#ff9a25", "cool": "#13e8ff", "background": "#050a12",
}



AVATAR_ENGINE_BOUNDS = {
    "seed": (0, 2**32 - 1), "join_angle": (-180, 180),
    "arc_coverage": (.75, .995), "spiral_radius": (.08, .30), "turns": (1, 5),
}
AVATAR_ENGINE_LABELS = {
    "seed": "Reproducible network arrangement",
    "join_angle": "Rim-to-spiral join angle in degrees",
    "arc_coverage": "Fraction of a complete outer revolution",
    "spiral_radius": "Initial spiral radius as fraction of canvas width",
    "turns": "Inward spiral revolutions",
    "density": "Network node density",
    "wave_density": "Wave field line density",
    "stroke": "Procedural path weight",
    "glow": "Procedural halo radius",
    "brightness": "Procedural color intensity",
    "detail": "Curve tessellation samples",
    "warm": "Warm end of the procedural color gradient",
    "cool": "Cool end of the procedural color gradient",
    "background": "Background color outside the protected source",
}


def avatar_parameter_schema():
    """Machine-readable discovery; no private inputs or rendering required."""
    return {"engine_version": 1, "parameters": {
        name: {"default": default, "description": AVATAR_ENGINE_LABELS[name],
               **({"format": "#RRGGBB"} if isinstance(default, str) else
                  {"type": "integer" if name == "seed" else "number",
                   "minimum": AVATAR_ENGINE_BOUNDS.get(name, (0, 1))[0],
                   "maximum": AVATAR_ENGINE_BOUNDS.get(name, (0, 1))[1]})}
        for name, default in AVATAR_ENGINE_DEFAULTS.items()}}


def avatar_parameters(values):
    """Strict, versioned physical controls; reject unknown or non-finite inputs."""
    import math
    require(isinstance(values, dict) and set(values) <= AVATAR_ENGINE_DEFAULTS.keys(),
            "Unknown avatar engine parameter.")
    cfg = AVATAR_ENGINE_DEFAULTS | values
    for name, value in cfg.items():
        if name in ("warm", "cool", "background"):
            require(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value),
                    f"Invalid RGB color: {name}.")
        elif name == "seed":
            require(type(value) is int and 0 <= value < 2**32, "Invalid seed.")
        else:
            low, high = AVATAR_ENGINE_BOUNDS.get(name, (0, 1))
            require(type(value) in (int, float) and math.isfinite(value)
                    and low <= value <= high, f"Out-of-range parameter: {name}.")
    return cfg


def avatar_geometry(cfg):
    """One open arc-to-spiral path, sampled in normalized native coordinates."""
    import math
    phi = (1 + math.sqrt(5)) / 2
    k = 2 * math.log(phi) / math.pi
    angle = math.radians(cfg["join_angle"])
    extent = 2 * math.pi * cfg["arc_coverage"]
    center = complex(.5, .5)
    radius = .45
    unit = complex(math.cos(angle), math.sin(angle))
    end = center + radius * unit
    tangent = 1j * unit
    r0 = cfg["spiral_radius"]
    radial = r0 * tangent / complex(-k, 1)
    radial *= r0 / abs(radial)
    spiral_center = end - radial

    def point(t):
        return spiral_center + radial * math.exp(-k * t) * complex(math.cos(t), math.sin(t))

    count = 128 + round(384 * cfg["detail"])
    arc = [center + radius * complex(math.cos(a), math.sin(a))
           for i in range(count + 1)
           for a in [angle - extent + extent * i / count]]
    spiral = [point(2 * math.pi * cfg["turns"] * i / count) for i in range(count + 1)]
    derivative = radial * complex(-k, 1)
    derivative /= abs(derivative)
    vec = lambda z: [z.real, z.imag]
    require(all(abs(z - center) <= radius + 1e-9 for z in spiral),
            "Spiral must remain inside the outer rim.")
    receipt = {"join_parameterization": "arc_length",
               "quarter_turn_radii": [abs(point(i * math.pi / 2) - spiral_center)
                                      for i in range(5)],
               "rim_end": vec(arc[-1]), "spiral_start": vec(spiral[0]),
               "rim_end_tangent": vec(tangent), "spiral_start_tangent": vec(derivative)}
    require(not validate_revision_geometry(receipt), "Invalid constructed geometry.")
    return arc, spiral, receipt


def render_avatar_layers(original, protected, cfg):
    """Render procedural layers, then restore independently protected native pixels."""
    import math
    import random
    from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter

    size = original.width
    require(original.size == protected.size and original.height == size and 64 <= size <= 4096,
            "Expected matching square native source and mask (64–4096 pixels).")
    require(protected.mode == "L" and protected.getbbox()
            and not (set(protected.getdata()) - {0, 255}), "Invalid binary protection mask.")
    original = original.convert("RGBA")
    arc, spiral, receipt = avatar_geometry(cfg)
    rng = random.Random(cfg["seed"])
    warm, cool, bg = [ImageColor.getrgb(cfg[key]) for key in ("warm", "cool", "background")]

    def rgb(z, alpha=255):
        t = max(0., min(1., z.real))
        return tuple(round((a * (1 - t) + b * t) * cfg["brightness"])
                     for a, b in zip(warm, cool)) + (alpha,)

    def xy(z):
        return (round(z.real * (size - 1)), round(z.imag * (size - 1)))

    def line(draw, points, width, alpha=255):
        for a, b in zip(points, points[1:]):
            draw.line([xy(a), xy(b)], fill=rgb((a + b) / 2, alpha), width=width)

    background = Image.new("RGBA", original.size, bg + (255,))
    detail = Image.new("RGBA", original.size)
    draw = ImageDraw.Draw(detail)
    n = round(64 * cfg["density"])
    nodes = []
    if n:
        for i in range(n):
            a = arc[round(i * (len(arc) - 1) / max(1, n - 1))]
            nodes.append(.5 + .5j + (a - (.5 + .5j)) * (.62 + .34 * rng.random()))
        nodes.extend(spiral[round(i * (len(spiral) - 1) / max(1, n // 3))]
                     for i in range(n // 3 + 1))
    edges = set()
    for i, a in enumerate(nodes):
        nearest = sorted((abs(a - b), j) for j, b in enumerate(nodes) if j != i)[:2]
        for distance, j in nearest:
            if .012 < distance < .22:
                edges.add(tuple(sorted((i, j))))
    for i, j in sorted(edges):
        line(draw, [nodes[i], nodes[j]], max(1, round(size / 900)), 115)
    for a in nodes:
        x, y = xy(a)
        r = max(1, round(size * .0025))
        draw.ellipse((x-r, y-r, x+r, y+r), fill=rgb(a, 220))
    for row in range(round(24 * cfg["wave_density"])):
        points = []
        for i, a in enumerate(arc[::4]):
            factor = .43 + row * .021 + .035 * math.sin(i / 7 + row / 4)
            points.append(.5 + .5j + (a - (.5 + .5j)) * factor)
        line(draw, points, 1, 50)
    background = Image.alpha_composite(background, detail)

    width = max(1, round(size * (.001 + .010 * cfg["stroke"])))
    paths = Image.new("RGBA", original.size)
    draw = ImageDraw.Draw(paths)
    line(draw, spiral, width)
    line(draw, arc, width)
    if cfg["glow"]:
        halo = paths.filter(ImageFilter.GaussianBlur(size * .009 * cfg["glow"]))
        background = Image.alpha_composite(background, halo)
    background = Image.alpha_composite(background, paths)
    candidate = Image.composite(original, background, protected)
    diff = ImageChops.difference(candidate, original)
    require(not any(ImageChops.multiply(c, protected).getbbox() for c in diff.split()),
            "Protected pixel regression.")
    return candidate, receipt, {"nodes": len(nodes), "edges": len(edges),
                                "protected_pixels": protected.histogram()[255],
                                "protected_changed_pixels": 0}


def generate_avatar(packet_path, authority_path, output):
    """Preflight independent authority, generate private lossless exports and receipt."""
    from PIL import Image, __version__ as pillow_version
    from io import BytesIO
    import platform
    packet_path, authority_path, output = (Path(p).resolve()
                                           for p in (packet_path, authority_path, output))
    require(all(not p.is_relative_to(ROOT.resolve()) for p in
                (packet_path, authority_path, output)), "Private inputs and outputs stay outside Git.")
    packet_bytes, authority_bytes = packet_path.read_bytes(), authority_path.read_bytes()
    verify_revision(packet_path, authority_path=authority_path)
    require(packet_path.read_bytes() == packet_bytes and authority_path.read_bytes() == authority_bytes,
            "Private packet or authority changed during preflight.")
    packet = json.loads(packet_bytes)
    require(packet["preservation_mode"] == "pixel_lock" and packet["geometry_required"],
            "The avatar engine requires independent pixel lock and geometry authority.")
    cfg = avatar_parameters(packet["proposed"].get("avatar_parameters"))
    source, mask = [(packet_path.parent / packet[key]["path"]).resolve(strict=True)
                    for key in ("source", "approved_mask")]
    require(all(not p.is_relative_to(ROOT.resolve()) for p in (source, mask)),
            "Private source and mask stay outside Git.")
    targets = packet["required_outputs"]
    reserved = {"native-candidate", "receipt", "con", "prn", "aux", "nul"} | {
        f"{prefix}{i}" for prefix in ("com", "lpt") for i in range(1, 10)}
    require(1 <= len(targets) <= 8 and sum(w*h for w, h in targets.values()) <= 64_000_000
            and all(re.fullmatch(r"[a-zA-Z0-9_-]{1,50}", name)
                and name.lower() not in reserved
                and dims[0] == dims[1] and 32 <= dims[0] <= 4096
                for name, dims in targets.items())
            and len({name.lower() for name in targets}) == len(targets),
            "Use distinct safe square export names and sizes.")
    require(not output.exists(), "Choose a new output directory; never overwrite a checkpoint.")
    source_bytes, mask_bytes = source.read_bytes(), mask.read_bytes()
    require(sha256(source_bytes).hexdigest() == packet["source"]["sha256"]
            and sha256(mask_bytes).hexdigest() == packet["approved_mask"]["sha256"],
            "Source or mask changed after independent preflight.")
    with Image.open(BytesIO(source_bytes)) as original, Image.open(BytesIO(mask_bytes)) as protected:
        candidate, geometry, metrics = render_avatar_layers(original, protected, cfg)
    output.mkdir()
    native = output / "native-candidate.png"
    candidate.save(native, format="PNG", compress_level=9)
    with Image.open(native) as exported:
        require(exported.convert("RGBA").tobytes() == candidate.tobytes(),
                "Native export readback differs from candidate.")
    def record(path):
        return {"path": path.name, "sha256": sha256(path.read_bytes()).hexdigest()}
    exports = {}
    for name, dims in sorted(targets.items()):
        path = output / (name + ".png")
        derived = candidate.resize(tuple(dims), Image.Resampling.LANCZOS)
        derived.save(path, format="PNG", compress_level=9)
        with Image.open(path) as exported:
            require(exported.convert("RGBA").tobytes() == derived.tobytes(),
                    f"Derived export readback differs: {name}.")
        exports[name] = record(path) | {"dimensions": dims}
    receipt = {"engine_version": 1, "python": platform.python_version(),
               "pillow": pillow_version, "source_sha256": packet["source"]["sha256"],
               "mask_sha256": packet["approved_mask"]["sha256"], "parameters": cfg,
               "geometry_receipt": geometry, "metrics": metrics,
               "native_candidate": record(native), "outputs": exports,
               "visual_approval": "NOT_REVIEWED"}
    (output / "receipt.json").write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n",
                                         encoding="utf-8")
    return receipt


def write_avatar_studio(source, clip_path, output):
    """Create a self-contained private editing surface, never a public release."""
    import base64
    from PIL import Image

    source, clip_path, output = (Path(p).resolve() for p in (source, clip_path, output))
    require(all(not p.is_relative_to(ROOT.resolve()) for p in (source, clip_path, output)),
            "Private portrait, mask and studio must stay outside the public checkout.")
    require(len({source, clip_path, output}) == 3, "Source, mask and output must be distinct.")
    with Image.open(source) as image:
        require(image.format in ("PNG", "JPEG", "WEBP") and image.width == image.height
                and getattr(image, "n_frames", 1) == 1, "Provide a static square PNG, JPEG or WEBP.")
        mime = Image.MIME[image.format]
        image.verify()
    clip = clip_path.read_text(encoding="utf-8").strip()
    require(0 < len(clip) <= 100000 and clip[0] in "Mm"
            and re.fullmatch(r"[MmZzLlHhVvCcSsQqTtAa0-9eE+., \t\r\n-]+", clip),
            "Provide an SVG clipping path in the 1248-unit composition coordinates.")
    source_uri = "data:" + mime + ";base64," + base64.b64encode(source.read_bytes()).decode("ascii")
    document = AVATAR_STUDIO_TEMPLATE.replace("__SOURCE_JSON__", json.dumps(source_uri)).replace(
        "__CLIP_JSON__", json.dumps(clip))
    with output.open("x", encoding="utf-8", newline="\n") as file:
        file.write(document)
    return output


AVATAR_STUDIO_TEMPLATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Endeavor Everlasting — Avatar Studio</title>
<style>*{box-sizing:border-box}body{margin:0;background:#080f19;color:#e8f5fa;font:15px system-ui,sans-serif}header{padding:24px 30px;border-bottom:1px solid #263849}header h1{font-size:23px;margin:0 0 5px}header p{margin:0;color:#9bb4c3}main{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:24px;padding:24px;max-width:1300px;margin:auto}.stage{background:#050a10;border:1px solid #253443;border-radius:16px;display:grid;place-items:center;min-width:0;padding:12px}.stage svg{width:100%;max-height:78vh;display:block}aside{background:#101d2a;padding:20px;border:1px solid #283e50;border-radius:16px;align-self:start}h2{font-size:14px;text-transform:uppercase;letter-spacing:.08em;margin:0 0 14px;color:#a6c3d1}label{display:block;margin:15px 0 5px}input[type=range]{width:100%;accent-color:#20ddeb}input[type=color]{width:100%;height:35px;border:0;background:transparent}input[type=checkbox]{accent-color:#20ddeb}input[type=file]{width:100%;color:#aac0cc}button{font:inherit;border:1px solid #3e6575;background:#172d3a;color:#e8f5fa;border-radius:8px;padding:10px 14px;cursor:pointer;width:100%;margin-top:9px}button.primary{background:#1bd8e8;color:#05212b;font-weight:700;border-color:#1bd8e8}.muted{font-size:12px;color:#9bb4c3;line-height:1.5}.status{padding:10px 0;color:#a0e7d3;font-size:12px}hr{border:0;border-top:1px solid #304354;margin:18px 0}details textarea{width:100%;height:100px;background:#09131d;color:#c3e5e8;border:1px solid #39536a}summary{cursor:pointer}@media(max-width:760px){main{grid-template-columns:1fr;padding:12px}header{padding:18px}.stage svg{max-height:none}}</style>
<header><h1>Endeavor Everlasting · Avatar Studio</h1><p>Original portrait · continuous golden-ratio geometry · independently editable layers</p></header><main><div class="stage" id="stage"></div><aside><h2>Composition</h2><label><input type="checkbox" id="portrait" checked> Original portrait</label><label><input type="checkbox" id="network" checked> Network</label><label><input type="checkbox" id="wave" checked> Wave field</label><label><input type="checkbox" id="geometry" checked> Rim and spiral</label><label>Spiral radius <output id="radiusValue"></output></label><input type="range" id="radius" min="160" max="280" value="240"><label>Rim join angle <output id="angleValue"></output></label><input type="range" id="angle" min="-20" max="38" value="22"><label>Network opacity</label><input type="range" id="opacity" min="0" max="100" value="80"><label>Line weight</label><input type="range" id="weight" min="2" max="17" value="10"><label>Warm color</label><input type="color" id="warm" value="#ff9a25"><label>Cool color</label><input type="color" id="cool" value="#13e8ff"><hr><details><summary>Original portrait / clipping path</summary><p class="muted">The source remains embedded and unchanged. The clipping path is editable, non-destructive, and independent of the mathematical layers.</p><input type="file" id="source" accept="image/png,image/jpeg,image/webp"><label>Portrait clipping path</label><textarea id="clip"></textarea><button id="applyClip">Apply path</button></details><div class="status" id="status"></div><button class="primary" id="exportPng">Export 500 × 500 PNG</button><button id="exportSvg">Export editable SVG</button><button id="reset">Reset composition</button><p class="muted">Works offline. No upload or account changes. The source portrait is embedded in the SVG; keep private working files private.</p></aside></main>
<script>
const N=1248,C={x:620,y:599},R=565,phi=(1+Math.sqrt(5))/2,k=Math.log(phi)/(Math.PI/2),TAU=2*Math.PI;
let source=__SOURCE_JSON__;
const originalClip=__CLIP_JSON__;
const $=id=>document.getElementById(id); $('clip').value=originalClip;let clipping=originalClip;
const f=n=>Number(n.toFixed(6)),xy=p=>`${f(p.x)} ${f(p.y)}`;
function geometry(angle,r){const a=angle*Math.PI/180, p={x:C.x+R*Math.cos(a),y:C.y+R*Math.sin(a)}, t={x:Math.sin(a),y:-Math.cos(a)};const s=-1, beta=Math.atan2(t.y,t.x)-Math.atan2(s,-k), center={x:p.x-r*Math.cos(beta),y:p.y-r*Math.sin(beta)};
 const point=q=>{const v=r*Math.exp(-k*q),b=beta+s*q;return {x:center.x+v*Math.cos(b),y:center.y+v*Math.sin(b)}};
 const derivative=q=>{const v=r*Math.exp(-k*q),b=beta+s*q;return{x:v*(-k*Math.cos(b)-s*Math.sin(b)),y:v*(-k*Math.sin(b)+s*Math.cos(b))}};
 const middle={x:2*C.x-p.x,y:2*C.y-p.y};let path=`M ${xy(p)} A ${R} ${R} 0 1 0 ${xy(middle)} A ${R} ${R} 0 1 0 ${xy(p)}`;
 const end=5*TAU, count=240,h=end/count;for(let i=0;i<count;i++){const q=i*h,a=point(q),b=point(q+h),d=derivative(q),e=derivative(q+h);path+=` C ${xy({x:a.x+d.x*h/3,y:a.y+d.y*h/3})} ${xy({x:b.x-e.x*h/3,y:b.y-e.y*h/3})} ${xy(b)}`};
 const v=derivative(0),mag=Math.hypot(v.x,v.y),unit={x:v.x/mag,y:v.y/mag};return {path,point,join:p,center,tangent:t,spiralTangent:unit,joinError:Math.hypot(p.x-point(0).x,p.y-point(0).y),tangentError:Math.hypot(t.x-unit.x,t.y-unit.y),radii:[0,1,2,3,4].map(i=>r*Math.exp(-k*i*Math.PI/2))};}
function rand(seed){let s=seed;return ()=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s/4294967296}}
function render(){const g=geometry(+$('angle').value,+$('radius').value),warm=$('warm').value,cool=$('cool').value,weight=+$('weight').value,op=+$('opacity').value/100;const rnd=rand(421);const nodes=[];for(let i=0;i<26;i++){const a=TAU*i/26;const r=R*(i%4===0?.99:.76+.18*rnd());nodes.push({x:C.x+r*Math.cos(a),y:C.y+r*Math.sin(a)})}for(let i=0;i<15;i++)nodes.push(g.point(i*Math.PI/3));let wires='',dots='',waves='';for(let i=0;i<nodes.length;i++){const a=nodes[i];for(let j=i+1;j<nodes.length;j++){const b=nodes[j],d=Math.hypot(a.x-b.x,a.y-b.y);if(d<245&&d>45)wires+=`<path d="M ${xy(a)} L ${xy(b)}" stroke="url(#spectrum)" stroke-width="1.5" opacity="${f(.42+.35*rnd())}"/>`}dots+=`<circle cx="${f(a.x)}" cy="${f(a.y)}" r="${i%5===0?7:3}" fill="${a.x<C.x?warm:cool}"/>`}
 for(let row=0;row<19;row++){let d='';for(let x=55;x<1194;x+=9){const y=180+row*10+76*Math.sin(x/185+row/9)+.10*(x-624);d+=(d?' L ':'M ')+`${x} ${f(y)}`}waves+=`<path d="${d}" stroke="url(#spectrum)" stroke-width="1.4" stroke-dasharray="1 8" stroke-linecap="round" opacity=".5"/>`;d='';for(let x=55;x<1194;x+=9){const y=1050-row*9+64*Math.sin(x/160+row/8);d+=(d?' L ':'M ')+`${x} ${f(y)}`}waves+=`<path d="${d}" stroke="url(#spectrum)" stroke-width="1.4" stroke-dasharray="1 8" stroke-linecap="round" opacity=".45"/>`}
 const esc=s=>s.replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;');const display=id=>$(id).checked?'':' display="none"';$('stage').innerHTML=`<svg id="art" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1248" height="1248" viewBox="-4 -25 1248 1248"><title>Endeavor Everlasting — Fibonacci avatar</title><defs><radialGradient id="background"><stop stop-color="#0e243a"/><stop offset="1" stop-color="#050a12"/></radialGradient><linearGradient id="spectrum" gradientUnits="userSpaceOnUse" x1="60" y1="600" x2="1188" y2="600"><stop stop-color="${warm}"/><stop offset=".47" stop-color="#ffecc8"/><stop offset=".61" stop-color="#a7f8ff"/><stop offset="1" stop-color="${cool}"/></linearGradient><clipPath id="disc"><circle cx="620" cy="599" r="552"/></clipPath><clipPath id="portrait-mask"><path d="${esc(clipping)}" transform="scale(1.0048076923076923)"/></clipPath><filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="9"/></filter></defs><g id="background-layer"><rect x="-4" y="-25" width="1248" height="1248" fill="#050a12"/><circle cx="620" cy="599" r="565" fill="url(#background)"/></g><g id="wave-layer"${display('wave')} clip-path="url(#disc)" fill="none">${waves}</g><g id="network-layer"${display('network')} clip-path="url(#disc)" opacity="${op}" fill="none">${wires}${dots}</g><g id="portrait-layer"${display('portrait')} clip-path="url(#disc)"><g clip-path="url(#portrait-mask)"><image href="${source}" x="0" y="0" width="1254" height="1254"/></g></g><g id="golden-geometry-layer"${display('geometry')} fill="none" stroke="url(#spectrum)" stroke-linejoin="round" stroke-linecap="round"><path d="${g.path}" stroke-width="${weight*2.5}" opacity=".65" filter="url(#glow)"/><path id="continuous-curve" d="${g.path}" stroke-width="${weight}"/></g></svg>`;
 $('radiusValue').textContent=$('radius').value+' px';$('angleValue').textContent=$('angle').value+'°';const ratioError=Math.max(...g.radii.slice(1).map((r,i)=>Math.abs(r/g.radii[i]-1/phi)));$('status').textContent=`Continuous join · ratio ${(1/phi).toFixed(8)} · ${ratioError<1e-8?'geometry verified':'geometry error'}`;return g;}
function serialized(){return new XMLSerializer().serializeToString($('art'))}function save(blob,name){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
$('exportSvg').onclick=()=>save(new Blob([serialized()],{type:'image/svg+xml'}),'Endeavor-Fibonacci.svg');$('exportPng').onclick=async()=>{const img=new Image(),url=URL.createObjectURL(new Blob([serialized()],{type:'image/svg+xml'}));try{img.src=url;await img.decode();const c=document.createElement('canvas');c.width=c.height=500;c.getContext('2d').drawImage(img,0,0,500,500);c.toBlob(b=>save(b,'Endeavor-Fibonacci-500.png'),'image/png')}finally{URL.revokeObjectURL(url)}};
for(const id of ['portrait','network','wave','geometry','radius','angle','opacity','weight','warm','cool'])$(id).addEventListener('input',render);$('applyClip').onclick=()=>{clipping=$('clip').value;render()};$('source').onchange=()=>{const file=$('source').files[0];if(!file)return;const reader=new FileReader();reader.onload=()=>{source=reader.result;render()};reader.readAsDataURL(file)};$('reset').onclick=()=>{for(const [id,v] of Object.entries({radius:240,angle:22,opacity:80,weight:10,warm:'#ff9a25',cool:'#13e8ff'}))$(id).value=v;for(const id of ['portrait','network','wave','geometry'])$(id).checked=true;clipping=originalClip;$('clip').value=clipping;render()};window.avatarGeometry=geometry;window.avatarSvg=serialized;render();
</script></html>"""


def verify_checkout(root, base):
    """Run release checks against one committed checkout."""
    head = git(root, "rev-parse", "HEAD").decode().strip()
    require(not git(root, "status", "--porcelain"), "Release verification needs a clean checkout.")
    env = os.environ.copy()
    if base is not None:
        require(REF.fullmatch(base), "Use a full base commit SHA.")
        scope = git(root, "show", f"{base}:scripts/verify_profile_scope.py")
        subprocess.run([sys.executable, "-B", "-", "--range", base, head],
                       cwd=root, input=scope, check=True)
        env["PROFILE_RELEASE_BASE"] = base
    else:
        env.pop("PROFILE_RELEASE_BASE", None)
    for command in (["scripts/verify_profile_banner.py"], ["scripts/verify_profile_visuals.py"],
                    ["-m", "unittest", "discover", "-s", "scripts", "-v"]):
        subprocess.run([sys.executable, "-B", *command], cwd=root, env=env, check=True)
    require(git(root, "rev-parse", "HEAD").decode().strip() == head and
            not git(root, "status", "--porcelain"), "Checkout changed during release verification.")
    print(f"PASS profile release checks for {head}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("list")
    status = sub.add_parser("status", help="Show profile state and provenance without changing files.")
    status.add_argument("--compare", metavar="VERSION", help="Show scene changes from a possible restore.")
    status.add_argument("--history", action="store_true", help="Show committed profile history.")
    status.add_argument("--json", action="store_true", help="Emit machine-readable status and history.")
    status.add_argument("--live", action="store_true", help="Check GitHub default HEAD and rendered artwork/invitation.")
    check = sub.add_parser("check")
    check.add_argument("--base")
    verify = sub.add_parser("verify", help="Run the full checkout verification used by Actions on main.")
    verify.add_argument("--base", help="Full SHA for the prior scope and release rules.")
    recover = sub.add_parser("restore")
    recover.add_argument("version")
    recover.add_argument("--apply", action="store_true")
    revision = sub.add_parser("revision", help="Validate a private profile revision packet.")
    revision.add_argument("packet", type=Path)
    revision.add_argument("--authority", type=Path, required=True)
    revision.add_argument("--review", action="store_true")
    sub.add_parser("avatar-parameters", help="List deterministic engine parameters and bounds as JSON.")
    engine = sub.add_parser("avatar-generate", help="Generate protected private deterministic avatar exports.")
    engine.add_argument("packet", type=Path)
    engine.add_argument("--authority", type=Path, required=True)
    engine.add_argument("--output", type=Path, required=True)
    studio = sub.add_parser("avatar-studio", help="Build a private offline layered avatar editor.")
    studio.add_argument("source", type=Path)
    studio.add_argument("--clip-path", type=Path, required=True)
    studio.add_argument("--output", type=Path, required=True)
    record = sub.add_parser("capture")
    record.add_argument("version")
    record.add_argument("--title", required=True)
    args = parser.parse_args()
    try:
        if args.operation == "list":
            data = catalog(ROOT)
            for name, entry in data["versions"].items():
                state = " (active)" if name == data["active"]["id"] else ""
                print(f"{name}{state}  {entry['title']}  {REPO}/tree/main/{archive_prefix(name)}")
        elif args.operation == "status":
            result = profile_status(ROOT, compare=args.compare, live=args.live)
            print(encode(result).decode("utf-8").rstrip() if args.json else format_status(result, args.history))
        elif args.operation == "check":
            selected, _, _ = current_version(ROOT, args.base)
            print(f"PASS: verified profile versions and active expression {selected['id']}")
        elif args.operation == "verify":
            verify_checkout(ROOT, args.base)
        elif args.operation == "revision":
            verify_revision(args.packet, authority_path=args.authority, review=args.review)
            print("PASS: revision packet checks; visual approval remains independent.")
        elif args.operation == "avatar-parameters":
            print(json.dumps(avatar_parameter_schema(), indent=2))
        elif args.operation == "avatar-generate":
            print(json.dumps(generate_avatar(args.packet, args.authority, args.output), indent=2))
        elif args.operation == "avatar-studio":
            print(write_avatar_studio(args.source, args.clip_path, args.output))
        elif args.operation == "restore":
            print(restore(ROOT, args.version, args.apply))
        else:
            print(capture(ROOT, args.version, args.title))
    except subprocess.CalledProcessError as error:
        parser.exit(error.returncode if error.returncode > 0 else 1, "FAIL: Profile release checks stopped.\n")
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"FAIL: {error}\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Reusable, deterministic profile-artwork generator for accepted releases.

This tool wraps the approved renderer for one catalog release and checks the
rendered bytes against the pinned catalog digests. Candidate and rebuilt bytes
stay in a private directory outside the public checkout. This tool never edits
the README, catalog, archive, or an accepted renderer.

Usage:
  python scripts/profile_art_generator.py verify --release v16 --input <private-dir>
  python scripts/profile_art_generator.py render --release v16 --output <private-dir>

To support a future release, register its own entry point in RENDERERS. Keep
every earlier renderer, catalog entry, and archived release unchanged.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "assets/profile-releases.json"
STRIPS = ("descent", "resume", "pulse")
MEDIA = tuple(f"assets/stitch-{strip}.{suffix}" for strip in STRIPS
              for suffix in ("gif", "png"))
# Accepted release id -> (module name, renderer function name). The renderer
# writes stitch-{strip}.gif and stitch-{strip}.png for descent, resume, pulse
# into the output directory.
RENDERERS = {
    "v16": ("render_v16_strips", "render_v16_strips"),
    "v17": ("render_v17_strips", "render_v17_strips"),
}


class GeneratorError(ValueError):
    """The generator refused an unsafe or unverifiable request."""


def sha256_bytes(content):
    return hashlib.sha256(content).hexdigest()


def is_within_repo(path, root=ROOT):
    resolved = Path(path).resolve()
    root = Path(root).resolve()
    return resolved == root or root in resolved.parents


def private_output_dir(path, root=ROOT):
    """Reject output directories inside the public checkout."""
    target = Path(path)
    if is_within_repo(target, root):
        raise GeneratorError("Write candidate artwork outside the public checkout: " + str(target))
    return target


def expected_media(release, root=ROOT):
    """Return the six pinned stitch-media digests for an archived release."""
    catalog = json.loads((Path(root) / CATALOG).read_text(encoding="utf-8"))
    entry = catalog.get("versions", {}).get(release)
    if not isinstance(entry, dict) or not isinstance(entry.get("files"), dict):
        raise GeneratorError(f"Unknown release {release!r} in {CATALOG}.")
    missing = [path for path in MEDIA if path not in entry["files"]]
    if missing:
        raise GeneratorError(f"Release {release} catalog is missing: " + ", ".join(missing))
    return {path: entry["files"][path] for path in MEDIA}


def verify_dir(input_dir, expected):
    """Compare files in input_dir with expected {asset path: sha256}."""
    directory = Path(input_dir)
    results = {"ok": True, "checked": {}, "missing": [], "mismatched": {}}
    for asset, digest in expected.items():
        file_path = directory / Path(asset).name
        if not file_path.is_file():
            results["missing"].append(asset)
            results["ok"] = False
            continue
        actual = sha256_bytes(file_path.read_bytes())
        results["checked"][asset] = actual
        if actual != digest:
            results["mismatched"][asset] = {"expected": digest, "actual": actual}
            results["ok"] = False
    return results


def load_renderer(release, renderers=None):
    registry = RENDERERS if renderers is None else renderers
    if release not in registry:
        raise GeneratorError(f"No reusable renderer registered for release {release!r}.")
    module_name, function_name = registry[release]
    module = importlib.import_module(module_name)
    function = getattr(module, function_name, None)
    if not callable(function):
        raise GeneratorError(f"Renderer {module_name}.{function_name} is not callable.")
    return function


def render_release(release, output, *, renderers=None, expected=None, root=ROOT):
    target = private_output_dir(output, root)
    expected = expected_media(release, root) if expected is None else expected
    renderer = load_renderer(release, renderers)
    target.mkdir(parents=True, exist_ok=True)
    renderer(target)
    result = verify_dir(target, expected)
    result["release"] = release
    result["output"] = str(target)
    return result


def verify_release(release, input_dir, *, root=ROOT):
    result = verify_dir(input_dir, expected_media(release, root))
    result["release"] = release
    result["input"] = str(input_dir)
    return result


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    verify = commands.add_parser("verify", help="Check rendered files against the pinned release digests.")
    verify.add_argument("--release", required=True)
    verify.add_argument("--input", type=Path, required=True)
    render = commands.add_parser("render", help="Render a release into a private directory and verify the bytes.")
    render.add_argument("--release", required=True)
    render.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = (verify_release(args.release, args.input) if args.command == "verify"
                  else render_release(args.release, args.output))
    except (GeneratorError, OSError, ValueError, ImportError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["ok"]:
        parser.exit(1, f"FAIL: {args.release} bytes do not match the pinned release digests.\n")
    print(f"PASS {args.release} artwork bytes match the pinned release ({len(result['checked'])} files)")


if __name__ == "__main__":
    main()

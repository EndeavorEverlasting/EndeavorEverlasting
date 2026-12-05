#!/usr/bin/env python3
"""Harness-neutral V14 preview certification; never publishes a README release.

Uses only Python's standard library. The renderer/tests it invokes need the
dependencies listed in V14_MOTION_LIGHT_THEME_REVIEW.md.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # repository root from assets/profile-prototypes/.../orchestrated
EXPECTED = {
    "stitch-descent", "stitch-resume", "stitch-pulse",
}
EXPECTED_THEMES = {"dark", "light"}
BUDGET = 250_000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(command, cwd):
    try:
        result = subprocess.run(command, cwd=cwd, text=True, encoding="utf-8",
                                errors="replace", capture_output=True, check=False)
        return {"command": command, "exit_code": result.returncode,
                "stdout_tail": result.stdout[-3000:],
                "stderr_tail": result.stderr[-3000:]}
    except OSError as exc:
        return {"command": command, "exit_code": 127, "stdout_tail": "",
                "stderr_tail": str(exc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None,
                        help="Existing/new review directory. Defaults to a new temporary folder.")
    args = parser.parse_args()
    output = (args.output.expanduser().resolve() if args.output else
              Path(tempfile.mkdtemp(prefix="profile-v14-review-")))
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat()
    receipt = {
        "schema_version": 1, "timestamp_utc": stamp,
        "purpose": "V14 harness-neutral visual certification",
        "release_authorized": False, "live_publication": "not_tested",
        "output_directory": str(output), "python": sys.version.split()[0],
        "git": {}, "stages": {}, "assets": {},
        "automated_gate": "NOT_RUN", "visual_gate": "PENDING",
        "theme_in_browser": "PENDING", "reduced_motion_in_browser": "PENDING",
        "full_page_composition": "PENDING",
        "operator_visual_approval": "NOT_GIVEN", "merge": "NOT_AUTHORIZED",
        "next": "Inspect actual played GIFs, GitHub light/dark layouts, mobile and reduced-motion; resolve all failures before any release.",
    }
    for label, cmd in {
        "head": ["git", "rev-parse", "HEAD"],
        "branch": ["git", "branch", "--show-current"],
        "changes": ["git", "status", "--porcelain"],
    }.items():
        result = run(cmd, ROOT)
        receipt["git"][label] = (result["stdout_tail"].strip()
                                 if result["exit_code"] == 0 else "UNAVAILABLE")
    try:
        tests = run([sys.executable, "-m", "unittest", "discover",
                     "-s", str(HERE), "-p", "test_production_export_v14.py", "-v"], ROOT)
        receipt["stages"]["synthetic_tests"] = tests
        if tests["exit_code"] != 0:
            receipt["automated_gate"] = "FAIL_TESTS"
            return 2
        export = run([sys.executable, str(HERE / "production_export_v14.py"),
                      "--output", str(output), "--allow-oversize-review"], ROOT)
        receipt["stages"]["approved_source_export"] = export
        if export["exit_code"] != 0:
            receipt["automated_gate"] = "FAIL_EXPORT"
            return 3
        manifest_path = output / "v14-review-manifest.json"
        if not manifest_path.is_file():
            receipt["automated_gate"] = "FAIL_MISSING_MANIFEST"
            return 4
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("release_authorized") is not False:
            receipt["automated_gate"] = "FAIL_RELEASE_SCOPE"
            return 5
        if manifest.get("frames") != 34 or manifest.get("frame_ms") != 40:
            receipt["automated_gate"] = "FAIL_CADENCE"
            return 6
        assets = manifest.get("assets", {})
        expected = {f"{name}/{theme}" for name in EXPECTED
                    for theme in EXPECTED_THEMES}
        if set(assets) != expected:
            receipt["automated_gate"] = "FAIL_ASSET_SET"
            return 7
        failures = []
        for key in sorted(assets):
            name, theme = key.split("/")
            gif = output / f"{name}-{theme}.gif"
            png = output / f"{name}-{theme}.png"
            meta = assets[key]
            checks = {
                "gif_present": gif.is_file(),
                "png_present": png.is_file(),
                "34_decoded_frames": meta.get("frames") == 34,
                "unique_frames_90pct": meta.get("unique_fraction", 0) >= .90,
                "nonzero_adjacent_delta": meta.get("adjacent_delta_min", 0) > 0,
                "within_250kb": gif.is_file() and gif.stat().st_size <= BUDGET,
                "light_luminance": (theme != "light" or
                                   meta.get("mean_luminance", 0) >= 160),
                "gif_hash_matches": (gif.is_file() and
                                     sha(gif) == meta.get("gif_sha256")),
                "png_hash_matches": (png.is_file() and
                                     sha(png) == meta.get("png_sha256")),
            }
            receipt["assets"][key] = {"checks": checks, "metrics": meta}
            failures.extend(f"{key}: {item}" for item, ok in checks.items() if not ok)
        receipt["failures"] = failures
        receipt["automated_gate"] = ("PASS_AUTOMATED_REVIEW_ONLY" if not failures
                                     else "HOLD_AUTOMATED_FAILURES")
        return 0 if not failures else 8
    except Exception as exc:
        receipt["automated_gate"] = "FAIL_EXCEPTION"
        receipt["exception"] = f"{type(exc).__name__}: {exc}"
        return 9
    finally:
        path = output / "v14-certification-receipt.json"
        path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        print(f"V14 automated gate: {receipt['automated_gate']}", flush=True)
        print(f"V14 receipt: {path}", flush=True)
        print("Visual acceptance and publication: NOT CERTIFIED", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())

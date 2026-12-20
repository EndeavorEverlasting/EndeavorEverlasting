#!/usr/bin/env python3
"""Read-only GitHub appearance provenance: detect catalog drift and plan visual proof.

A screenshot or a metadata receipt is NEVER a live/artistic certification.
Account settings are not modified by this tool. Browser capture is an external
host-adapter responsibility, and sensitive screenshots stay outside public Git.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import itertools
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "assets/github-theme-baseline.v1.json"
HEX = re.compile(r"^[0-9a-f]{64}$")
MODES = ("Single theme", "Sync with system")
CONTRAST = ("normal", "increased")
MOTION = ("allowed", "reduced")
SYSTEM_SCHEMES = ("light", "dark")


class ThemeEvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ThemeEvidenceError(message)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def norm(value):
    require(isinstance(value, str) and bool(value.strip()), "Theme label must be nonempty")
    return " ".join(value.split()).casefold()


def variants_from(items):
    require(isinstance(items, list) and bool(items), "Expected a nonempty theme list")
    result = {}
    for item in items:
        require(isinstance(item, dict), "Each theme is an object")
        label, family = item.get("label"), item.get("family")
        key = norm(label)
        require(family in ("light", "dark"), "Theme family must be light/dark: " + str(label))
        require(key not in result, "Duplicate theme label: " + label)
        result[key] = {"label": label.strip(), "family": family}
    return result


def validate_baseline(baseline):
    require(baseline.get("schema_version") == "github-theme-baseline/v1", "Unknown baseline schema")
    require(baseline.get("surface") == "https://github.com/settings/appearance", "Wrong GitHub surface")
    require(baseline.get("modes") == list(MODES), "Historical mode list changed")
    themes = variants_from(baseline.get("variants"))
    require({"light", "dark"} == {v["family"] for v in themes.values()}, "Both theme families required")
    return themes


def parse_time(text):
    require(isinstance(text, str), "Missing captured_at timestamp")
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as error:
        raise ThemeEvidenceError("Invalid captured_at timestamp") from error
    require(parsed.tzinfo is not None, "Timestamp must contain timezone")
    return parsed.astimezone(timezone.utc)


def read_observation(observation):
    require(observation.get("schema_version") == "github-theme-observation/v1", "Unknown observation schema")
    require(observation.get("page_url") == "https://github.com/settings/appearance",
            "Observation must come from GitHub's appearance page")
    require(observation.get("read_only") is True, "Account-mutating observation is not accepted")
    captured_at = parse_time(observation.get("captured_at"))
    modes = observation.get("mode_observations")
    require(isinstance(modes, list) and bool(modes), "At least one mode must be observed")
    merged, seen_modes, capture_digests = {}, set(), set()
    complete = True
    for mode in modes:
        require(isinstance(mode, dict) and isinstance(mode.get("name"), str), "Invalid mode")
        name = mode["name"].strip()
        require(name not in seen_modes, "Duplicate observed mode: " + name)
        seen_modes.add(name)
        complete = complete and mode.get("complete_options") is True
        digest = mode.get("capture_sha256")
        require(isinstance(digest, str) and HEX.fullmatch(digest), "Each mode requires a screenshot/DOM capture digest")
        require(digest not in capture_digests, "Different modes cannot reuse the same capture digest")
        capture_digests.add(digest)
        entries = variants_from(mode.get("themes"))
        for key, value in entries.items():
            if key in merged:
                require(merged[key]["family"] == value["family"], "Conflicting theme classification")
            merged[key] = value
    return captured_at, seen_modes, complete, merged


def make_matrix(themes):
    return [
        {"theme": item["label"], "family": item["family"], "contrast": contrast,
         "motion": motion, "system_color_scheme": system_scheme}
        for item in sorted(themes.values(), key=lambda x: (x["family"], norm(x["label"])))
        for contrast, motion, system_scheme in itertools.product(CONTRAST, MOTION, SYSTEM_SCHEMES)
    ]


def make_sync_pairs(themes):
    lights = sorted((v["label"] for v in themes.values() if v["family"] == "light"), key=norm)
    darks = sorted((v["label"] for v in themes.values() if v["family"] == "dark"), key=norm)
    return [{"light": a, "dark": b} for a, b in itertools.product(lights, darks)]


def evaluate(baseline, observation, *, now=None, max_age_hours=24):
    historical = validate_baseline(baseline)
    captured_at, seen_modes, complete, observed = read_observation(observation)
    now = now or datetime.now(timezone.utc)
    age_hours = (now - captured_at).total_seconds() / 3600
    require(age_hours >= -0.25, "Observation timestamp is in the future")
    fresh = age_hours <= max_age_hours
    baseline_modes = set(baseline["modes"])
    catalog_complete = complete and baseline_modes.issubset(seen_modes)
    new_labels = [v["label"] for k, v in observed.items() if k not in historical]
    # A partial/mode-only browser read cannot prove a variant was removed.
    removed_labels = ([v["label"] for k, v in historical.items() if k not in observed]
                      if catalog_complete else [])
    matrix = make_matrix(observed)
    expected = {(norm(c["theme"]), c["contrast"], c["motion"], c["system_color_scheme"]) for c in matrix}
    evidence_by_key, screenshot_claims = {}, {}
    candidate = observation.get("candidate_asset_sha256")
    if candidate is not None:
        require(isinstance(candidate, str) and HEX.fullmatch(candidate), "Invalid candidate asset digest")
    for item in observation.get("visual_evidence", []):
        require(isinstance(item, dict), "Visual evidence must be an object")
        key = (norm(item.get("theme")), item.get("contrast"), item.get("motion"),
               item.get("system_color_scheme"))
        require(key in expected, "Visual evidence refers to an unobserved theme or invalid axis")
        require(key not in evidence_by_key, "Duplicate visual evidence case")
        for field in ("screenshot_sha256", "asset_sha256"):
            require(isinstance(item.get(field), str) and HEX.fullmatch(item[field]),
                    "Visual evidence is missing a valid " + field)
        require(candidate is not None and item["asset_sha256"] == candidate,
                "Visual receipt candidate digest differs from pinned candidate")
        require(item.get("page_url") == "https://github.com/EndeavorEverlasting",
                "Visual receipt must cite the actual public profile URL")
        screenshot = item["screenshot_sha256"]
        scene = (key[0], key[1])
        if screenshot in screenshot_claims:
            require(screenshot_claims[screenshot] == scene,
                    "Identical screenshot digest was reused for different themes/contrast")
        screenshot_claims[screenshot] = scene
        evidence_by_key[key] = item
    missing = [case for case in matrix
               if (norm(case["theme"]), case["contrast"], case["motion"],
                   case["system_color_scheme"]) not in evidence_by_key]
    if not fresh:
        status = "STALE"
    elif not catalog_complete:
        status = "PARTIAL_CATALOG"
    elif missing:
        status = "VISUAL_EVIDENCE_INCOMPLETE"
    else:
        status = "REVIEW_READY_NOT_ARTISTICALLY_APPROVED"
    return {
        "schema_version": "github-theme-evaluation/v1",
        "status": status,
        "captured_at": captured_at.isoformat(),
        "age_hours": round(age_hours, 3),
        "mode_coverage": {"observed": sorted(seen_modes), "missing_baseline_modes": sorted(baseline_modes - seen_modes)},
        "catalog_complete": catalog_complete,
        "catalog_drift": {"added": sorted(new_labels), "possibly_removed": sorted(removed_labels),
                          "removal_assertion_permitted": catalog_complete},
        "matrix_total": len(matrix),
        "visual_evidence_count": len(evidence_by_key),
        "missing_visual_cases": missing,
        "sync_pairs": make_sync_pairs(observed),
        "proof_ceiling": "Catalog evidence and declared visual receipts only; independent browser/artistic review required.",
        "live_account_settings_changed": False,
    }


def measure_seam(image_path, rect):
    """Measure a banner's four rendered page seams, not perceived artistic quality.

    rect is x,y,width,height in actual page screenshot pixels. Measures normalized
    per-channel RGB differences immediately inside vs outside the image rectangle.
    """
    try:
        from PIL import Image
    except ImportError as error:
        raise ThemeEvidenceError("Install Pillow to measure screenshots") from error
    path = Path(image_path)
    x, y, width, height = rect
    require(all(type(v) is int for v in rect) and width > 1 and height > 1,
            "rect must have positive integer dimensions")
    with Image.open(path) as opened:
        image = opened.convert("RGB")
        require(x >= 1 and y >= 1 and x + width < image.width and y + height < image.height,
                "Banner rectangle must have a one-pixel exterior border in screenshot")
        px = image.load()
        differences = []
        for i in range(width):
            for inside, outside in (((x + i, y), (x + i, y - 1)),
                                    ((x + i, y + height - 1), (x + i, y + height))):
                differences.append(sum(abs(a - b) for a, b in zip(px[inside], px[outside])) / 765)
        for i in range(height):
            for inside, outside in (((x, y + i), (x - 1, y + i)),
                                    ((x + width - 1, y + i), (x + width, y + i))):
                differences.append(sum(abs(a - b) for a, b in zip(px[inside], px[outside])) / 765)
    differences.sort()
    raw = path.read_bytes()
    return {
        "screenshot_sha256": sha256(raw).hexdigest(),
        "rect": list(rect),
        "mean_normalized_seam_jump": round(sum(differences) / len(differences), 6),
        "p95_normalized_seam_jump": round(differences[min(len(differences)-1, int(0.95 * len(differences)))], 6),
        "sample_count": len(differences),
        "meaning": "Quantitative edge discontinuity, not a pass/fail score or visual approval.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("baseline", help="Validate and summarize the dated screenshot anchor")
    plan = commands.add_parser("plan", help="Produce a dynamic verification matrix from observed themes")
    plan.add_argument("--observation", type=Path, required=True)
    plan.add_argument("--max-age-hours", type=float, default=24)
    plan.add_argument("--require-complete", action="store_true")
    measure = commands.add_parser("measure", help="Measure actual cropped image edges in a full-page screenshot")
    measure.add_argument("--screenshot", type=Path, required=True)
    measure.add_argument("--rect", type=int, nargs=4, required=True, metavar=("X", "Y", "W", "H"))
    args = parser.parse_args(argv)
    try:
        baseline = read_json(args.baseline)
        themes = validate_baseline(baseline)
        if args.command == "baseline":
            result = {"baseline_observed_on": baseline["observed_on"], "themes": len(themes),
                      "modes": baseline["modes"], "visual_cases": len(make_matrix(themes)),
                      "sync_pairs": len(make_sync_pairs(themes)), "live_state": "NOT_OBSERVED"}
        elif args.command == "measure":
            result = measure_seam(args.screenshot, args.rect)
        else:
            result = evaluate(baseline, read_json(args.observation), max_age_hours=args.max_age_hours)
        print(json.dumps(result, indent=2, sort_keys=True))
        if args.command == "plan" and args.require_complete and result["status"] != "REVIEW_READY_NOT_ARTISTICALLY_APPROVED":
            return 2
        return 0
    except (ThemeEvidenceError, OSError, ValueError) as error:
        print("theme provenance ERROR: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

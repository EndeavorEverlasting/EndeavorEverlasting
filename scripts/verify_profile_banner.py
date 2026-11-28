#!/usr/bin/env python3
"""Dependency-free GitHub profile banner geometry and copy contract."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from render_profile_motion import BANNER_EXIT_X
from verify_profile_scope import (BRAND_SEMANTICS, LEGACY_BRAND_HEADLINE,
                                  PROPOSED_BRAND_HEADLINE)

root_dir = Path(__file__).resolve().parents[1]
svg_path = root_dir / "assets" / "hero.svg"
readme_path = root_dir / "README.md"
svg = svg_path.read_text(encoding="utf-8")
readme = readme_path.read_text(encoding="utf-8")
root = ET.fromstring(svg)
ns = "{http://www.w3.org/2000/svg}"

def assert_true(condition, message):
    if not condition:
        raise AssertionError(message)

assert_true(root.attrib.get("viewBox") == "0 0 1200 390", "Banner must retain the 1200x390 viewBox")
assert_true(root.attrib.get("preserveAspectRatio") == "xMidYMid meet", "Aspect ratio must scale proportionally")
assert_true(root.attrib.get("width") == "1200" and root.attrib.get("height") == "390", "Intrinsic dimensions changed")
for svg_id in ("hourglass-badge", "flow-diagram", "needle-hub", "upper-thread", "lower-thread"):
    assert_true(root.find(f".//*[@id='{svg_id}']") is not None, f"Missing SVG element: {svg_id}")

texts = ["".join(el.itertext()).strip() for el in root.findall(f".//{ns}text")]
for label in ("THREADING STABILITY", "THROUGH COMPLEXITY", "Turning everyday friction into durable systems."):
    assert_true(texts.count(label) == 1, f"Headline/subhead missing or duplicated: {label}")
# Verify the semantic INPUT → MECHANISM → OUTPUT, not just a string snapshot.
assert_true("complexity" in BRAND_SEMANTICS["input"] and
            "threading" in BRAND_SEMANTICS["mechanism"] and
            "stability" in BRAND_SEMANTICS["output"], "Brand value flow is inverted.")
assert_true("Make complexity repeatable" not in svg and "hold up" not in svg, "Stale brand wording")
assert_true(LEGACY_BRAND_HEADLINE.lower() not in svg.lower() and
            LEGACY_BRAND_HEADLINE.lower() not in readme.lower(),
            "Deprecated inversion returned in active copy.")
assert_true(root.find(f".//{ns}title").text == "EndeavorEverlasting — " + PROPOSED_BRAND_HEADLINE,
            "SVG title must match registered candidate meaning.")
summary = root.find(f".//{ns}desc").text or ""
assert_true(summary.lower().startswith("endeavor everlasting: " + PROPOSED_BRAND_HEADLINE.lower() + ".")
            and "fragmented handoffs" in summary.lower() and "repeatable workflow" in summary.lower(),
            "Accessible banner description must preserve input and stable outcome.")
assert_true(texts.count("FRAGMENTED HANDOFFS") == 1 and texts.count("REPEATABLE WORKFLOW") == 1,
            "Visual flow needs an identifiable input and durable output.")

# The existing banner and new panels share the same true quarter-circle geometry.
spiral = root.find(".//*[@id='fibonacci-spiral']")
arcs = re.findall(r"A\s+(\d+)\s+(\d+)", spiral.get("d", "") if spiral is not None else "")
assert_true(arcs == [(str(r), str(r)) for r in (13, 21, 34, 55, 89)],
            "Banner spiral must retain exact Fibonacci quarter-circle radii")
flow = root.find(".//*[@id='flow-diagram']")
assert_true(flow.get("aria-label") == "Fragmented handoffs stitched into one repeatable workflow",
            "Banner must retain the fragmented-to-repeatable workflow semantics")

# The banner output lands at the entry point of the same world-coordinate field.
handoff = root.find(".//*[@id='cosmic-web-handoff']")
assert_true(handoff is not None and handoff.get("data-exit-x") == str(BANNER_EXIT_X),
            "The banner output must align with the opening cosmic field")
feed = handoff.find(".//*[@id='cosmic-feed']")
endpoint = re.search(r"(\d+)\s+(\d+)\s*$", feed.get("d", "") if feed is not None else "")
assert_true(endpoint is not None and int(endpoint.group(1)) == BANNER_EXIT_X and
            int(endpoint.group(2)) >= 390,
            "The visible glow must reach the opening field from the bottom of the banner")

# Profile copy reflows as text alongside the banner artwork.
assert_true(readme.splitlines().count("# " + PROPOSED_BRAND_HEADLINE) == 1,
            "Profile needs the exact registered candidate headline once.")
assert_true("Turning everyday friction into durable systems." in readme, "Profile subhead is missing")
assert_true("AgentSwitchboard" not in readme, "Retired project is still promoted")

# Opaque teal and coral branch strokes start in the right-hand diagram zone.
# These guards are conservative, not a claim of pixel-exact text bounds.
for name in ("upper-thread", "lower-thread"):
    path = root.find(f".//*[@id='{name}']")
    move = re.search(r"^M\s*([0-9.]+)\s+([0-9.]+)", path.attrib.get("d", "")) if path is not None else None
    assert_true(move is not None and float(move.group(1)) >= 800, f"{name} crosses protected copy zone")

print("PASS: profile banner viewBox, icons, profile wording, and branch-zone guards")

#!/usr/bin/env python3
"""Dependency-free GitHub profile banner geometry and copy contract."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from render_profile_motion import BANNER_EXIT_X
from brand_copy import inspect_candidate_svg, load_contract
from verify_profile_scope import LEGACY_BRAND_HEADLINE, PREFERRED_BRAND_HEADLINE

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

# Existing live v11 is immutable compatibility, not the editorial authority
# for any NEW banner. All new artwork must obey the central copy contract.
reference = (root_dir / "assets/profile-releases/v11/assets/hero.svg").read_text(encoding="utf-8")
legacy_live_art = svg == reference
if legacy_live_art:
    assert_true("# " + LEGACY_BRAND_HEADLINE in readme.splitlines(),
                "Legacy v11 text must match its published historical expression.")
else:
    inspect_candidate_svg(svg, "github")
    assert_true(readme.splitlines().count("# " + PREFERRED_BRAND_HEADLINE) == 1,
                "New banner requires exactly one visible canonical headline.")
    assert_true(readme.count(PREFERRED_BRAND_HEADLINE) == 1,
                "Promoting the old support line as a headline requires rewriting the duplicate subtitle.")
    editorial = load_contract()[0]["editorial"]
    new_support = editorial["existing_supporting_copy"]
    assert_true(readme.splitlines().count(new_support) == 1,
                "The registered supporting copy must accompany the new headline.")
    retired_subtitle = editorial.get("previous_supporting_copy")
    if retired_subtitle and retired_subtitle != PREFERRED_BRAND_HEADLINE:
        assert_true(retired_subtitle.casefold() not in readme.casefold(),
                    "The historic subtitle must not reappear in newly generated README copy.")
    for line in load_contract()[0]["editorial"]["explicitly_rejected"]:
        assert_true(line.casefold() not in readme.casefold(),
                    "New README cannot reintroduce explicitly rejected branding.")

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
# Legacy README text is tolerated only with immutable V11 artwork; the
# candidate branch must use the copy manifest and no duplicate subtitle.
assert_true("AgentSwitchboard" not in readme, "Retired project is still promoted")

# Opaque teal and coral branch strokes start in the right-hand diagram zone.
# These guards are conservative, not a claim of pixel-exact text bounds.
for name in ("upper-thread", "lower-thread"):
    path = root.find(f".//*[@id='{name}']")
    move = re.search(r"^M\s*([0-9.]+)\s+([0-9.]+)", path.attrib.get("d", "")) if path is not None else None
    assert_true(move is not None and float(move.group(1)) >= 800, f"{name} crosses protected copy zone")

# A new LinkedIn illustration must consume the same exact contract. Absence
# means no LinkedIn art has been admitted to this default branch yet.
linkedin_source = root_dir / "assets/social/linkedin-banner.svg"
if linkedin_source.is_file():
    inspect_candidate_svg(linkedin_source.read_bytes(), "linkedin")

print("PASS: profile banner geometry, legacy-release isolation, cross-platform copy preflight and branch-zone guards")

#!/usr/bin/env python3
"""Dependency-free GitHub profile banner geometry and copy contract."""
from pathlib import Path
import re
from struct import unpack
import xml.etree.ElementTree as ET

from render_profile_motion import BANNER_EXIT_X
from brand_copy import inspect_candidate_svg, load_contract
from verify_profile_scope import LEGACY_BRAND_HEADLINE, PREFERRED_BRAND_HEADLINE, PROFILE_BODY_HEADING
from verify_profile_visuals import BANNER_PNG, BANNER_PNG_SIZE, BANNER_SVG, working_banner

root_dir = Path(__file__).resolve().parents[1]
readme_path = root_dir / "README.md"
readme = readme_path.read_text(encoding="utf-8")
banner_path = working_banner(root_dir)
banner_file = root_dir / banner_path


def assert_true(condition, message):
    if not condition:
        raise AssertionError(message)


assert_true(banner_file.is_file(), f"Missing active banner asset: {banner_path}")

# Existing live v11 is immutable compatibility, not the editorial authority
# for any NEW banner. All new artwork must obey the central copy contract.
reference = (root_dir / "assets/profile-releases/v11/assets/hero.svg").read_bytes()
legacy_live_art = banner_path == BANNER_SVG and banner_file.read_bytes() == reference
if legacy_live_art:
    assert_true("# " + LEGACY_BRAND_HEADLINE in readme.splitlines(),
                "Legacy v11 text must match its published historical expression.")
else:
    # The hero PNG already carries the canonical brand promise. Admit the
    # registered companion H1 without weakening the banner copy contract.
    visible_h1 = [line[2:] for line in readme.splitlines() if line.startswith("# ")]
    assert_true(len(visible_h1) == 1 and visible_h1[0] in
                (PREFERRED_BRAND_HEADLINE, PROFILE_BODY_HEADING),
                "README needs one registered heading beneath the approved banner.")
    expected_repetitions = 1 if visible_h1[0] == PREFERRED_BRAND_HEADLINE else 0
    assert_true(readme.count(PREFERRED_BRAND_HEADLINE) == expected_repetitions,
                "README must not repeat the banner slogan when the companion H1 is selected.")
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

if banner_path == BANNER_PNG:
    content = banner_file.read_bytes()
    assert_true(content.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and len(content) >= 24,
                "Approved UNIVERSAL banner must remain a PNG")
    assert_true(unpack(">II", content[16:24]) == BANNER_PNG_SIZE,
                f"Approved UNIVERSAL banner must remain {BANNER_PNG_SIZE[0]}×{BANNER_PNG_SIZE[1]}")
    assert_true(f'src="assets/profile-releases/' in readme or f'src="{BANNER_PNG}"' in readme,
                "README must reference the PNG banner asset")
else:
    svg = banner_file.read_text(encoding="utf-8")
    root = ET.fromstring(svg)
    ns = "{http://www.w3.org/2000/svg}"

    assert_true(root.attrib.get("viewBox") == "0 0 1200 390", "Banner must retain the 1200x390 viewBox")
    assert_true(root.attrib.get("preserveAspectRatio") == "xMidYMid meet", "Aspect ratio must scale proportionally")
    assert_true(root.attrib.get("width") == "1200" and root.attrib.get("height") == "390", "Intrinsic dimensions changed")
    for svg_id in ("hourglass-badge", "flow-diagram", "needle-hub", "upper-thread", "lower-thread"):
        assert_true(root.find(f".//*[@id='{svg_id}']") is not None, f"Missing SVG element: {svg_id}")

    if not legacy_live_art:
        inspect_candidate_svg(svg, "github")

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

    # Opaque teal and coral branch strokes start in the right-hand diagram zone.
    # These guards are conservative, not a claim of pixel-exact text bounds.
    for name in ("upper-thread", "lower-thread"):
        path = root.find(f".//*[@id='{name}']")
        move = re.search(r"^M\s*([0-9.]+)\s+([0-9.]+)", path.attrib.get("d", "")) if path is not None else None
        assert_true(move is not None and float(move.group(1)) >= 800, f"{name} crosses protected copy zone")

# Profile copy reflows as text alongside the banner artwork.
# Legacy README text is tolerated only with immutable V11 artwork; the
# candidate branch must use the copy manifest and no duplicate subtitle.
assert_true("AgentSwitchboard" not in readme, "Retired project is still promoted")

# A new LinkedIn illustration must consume the same exact contract. Absence
# means no LinkedIn art has been admitted to this default branch yet.
linkedin_source = root_dir / "assets/social/linkedin-banner.svg"
if linkedin_source.is_file():
    inspect_candidate_svg(linkedin_source.read_bytes(), "linkedin")

print("PASS: profile banner geometry, legacy-release isolation, cross-platform copy preflight and branch-zone guards")

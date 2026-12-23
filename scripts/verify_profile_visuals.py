#!/usr/bin/env python3
"""Check profile artwork in the checkout and, optionally, on the public profile."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import math
from math import isfinite
import json
import os
from pathlib import Path
import re
from statistics import median
from struct import unpack
import time
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from verify_profile_scope import (FOOTER_INVITATION, NEXUS_ALT, NEXUS_MEDIA, REPOSITORIES_URL,
                                  LEGACY_BRAND_HEADLINE, PREFERRED_BRAND_HEADLINE, PROFILE_BODY_HEADING)

PROFILE = "https://github.com/EndeavorEverlasting"
REPO = "EndeavorEverlasting/EndeavorEverlasting"
BANNER_SVG = "assets/hero.svg"
BANNER_PNG = "assets/hero.png"
BANNER_PNG_SIZE = (2200, 715)
# Legacy default for imports/tests on checkouts that still publish the V11 SVG.
BANNER = BANNER_SVG
OPENING = "assets/stitch-descent.gif"
CONTINUATION = "assets/stitch-resume.gif"
PULSE = "assets/stitch-pulse.gif"
MOTION = {OPENING: 0.39, CONTINUATION: 0.30, PULSE: 0.27}
ASSETS = (BANNER, *(path for gif in MOTION for path in (gif, gif.removesuffix(".gif") + ".png")))


MILESTONES = (
    LEGACY_BRAND_HEADLINE,
    "I'm the builder behind",
    "Every request I take on",
    "Selected work",
    "Building in public where practical.",
)
# Intro copy after the resume strip: current wording, then the archived wording.
INTRO_MILESTONES = ("When I collaborate with someone", "Every request I take on", "I care about what happens")


def milestones_for(source, headline):
    """Milestones for a page, accepting archived intro copy so old releases still verify."""
    intro = next((text for text in INTRO_MILESTONES if text in source), MILESTONES[2])
    return (headline, MILESTONES[1], intro, *MILESTONES[3:])


REDUCED_MOTION = "(prefers-reduced-motion: reduce)"
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input",
             "link", "meta", "param", "source", "track", "wbr"}
MAX_GIF_BYTES = 250_000
FRAME_COUNT = 21
FRAME_MS = 130
NEXUS_CADENCE = (34, 80)
V13_RELEASE = "v13"
V15_FLOOR_RELEASE = "v14"  # catalog id that carries the V15 "Convergence seam" artwork
V16_FLOOR_RELEASE = "v15"  # catalog id reserved for the 2048 px animated-cloud release
V17_FLOOR_RELEASE = "v17"
V13_AGGREGATE_BYTES = 500_000
V13_FRAME_COUNT = 21
V13_FRAME_MS = 130
V16_WIDTH = 2048
V16_DIMENSIONS = {OPENING: (2048, 674), CONTINUATION: (2048, 905), PULSE: (2048, 674)}
V16_GIF_BYTES = 3_000_000
V16_AGGREGATE_BYTES = 9_000_000
# V15 art (catalog v14+): smooth motion, 55 frames x 5 centiseconds (Fibonacci in GIF units; 20 fps, 2.75 s loop).
SMOOTH_FRAME_COUNT = 55
SMOOTH_FRAME_MS = 50


def strip_cadence(version):
    """Frame count and delay required of the descent and resume strips for a release."""
    return (SMOOTH_FRAME_COUNT, SMOOTH_FRAME_MS) if version >= 14 else (V13_FRAME_COUNT, V13_FRAME_MS)
V13_ASPECT = {OPENING: 0.32, CONTINUATION: 0.30, PULSE: 0.27}
LOOP_APPLICATIONS = (b"NETSCAPE2.0", b"ANIMEXTS1.0")
ARTWORK_REVIEW = "assets/profile-artwork-review.json"
RENDERER = "scripts/render_profile_motion.py"
REFERENCE_RELEASE = "v11"
PHONE_WIDTH = 255
ARTWORK_CRITERIA = ("cosmic_density", "dark_voids", "luminous_clusters",
                    "vertical_continuity", "phone_legibility", "fibonacci_structure",
                    "handoff_ontology", "continuous_motion", "palette", "pinned_handoff")


class ProfileCheckError(ValueError):
    """A profile artifact or its placement did not match the checked-out release."""


def require(condition, message):
    if not condition:
        raise ProfileCheckError(message)


def release_version(release):
    """Version-specific gates; legacy callers keep the V11 rules."""
    if isinstance(release, dict):
        release = release.get("id")
    if not isinstance(release, str) or not re.fullmatch(r"v\d{2,}", release):
        return 12
    return int(release[1:])


def working_banner(root=None):
    """Prefer the approved UNIVERSAL PNG when present; otherwise keep the SVG banner."""
    base = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    if (base / BANNER_PNG).is_file():
        return BANNER_PNG
    return BANNER_SVG


def working_assets(root=None):
    return (working_banner(root),
            *(path for gif in MOTION for path in (gif, gif.removesuffix(".gif") + ".png")))


def banner_from_src(src):
    """Map a README or archive banner URL onto the catalog-relative asset path."""
    value = (src or "").split("?", 1)[0]
    if value.endswith("hero.png"):
        return BANNER_PNG
    if value.endswith("hero.svg"):
        return BANNER_SVG
    raise ProfileCheckError("Profile banner must be hero.svg or hero.png.")


def check_banner_asset(path, content):
    """Admit the approved UNIVERSAL PNG while preserving SVG releases unchanged."""
    if path.endswith(".png"):
        require(content.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and len(content) >= 24,
                "Profile PNG banner is truncated or not a PNG.")
        require(unpack(">II", content[16:24]) == BANNER_PNG_SIZE,
                f"Profile PNG banner must remain {BANNER_PNG_SIZE[0]}×{BANNER_PNG_SIZE[1]}.")
        return
    require(path.endswith(".svg") and (content.lstrip().startswith(b"<svg") or b"<svg" in content[:256]),
            "Profile SVG banner is missing.")


def headline_in(source, live):
    """Use a registered headline while preserving immutable historic snapshots.

    The old archived text is only a compatibility path, not an endorsement
    of its inverted cause/effect framing for new branded artwork.
    """
    # Archived releases retain their original H1; new pages may complement
    # the visible PNG banner instead of printing the same slogan twice.
    choices = (LEGACY_BRAND_HEADLINE, PREFERRED_BRAND_HEADLINE, PROFILE_BODY_HEADING)
    if live:
        class HeadingReader(HTMLParser):
            def __init__(self):
                super().__init__()
                self.heading = None
                self.seen = []

            def handle_starttag(self, tag, attrs):
                if tag == "h1" and self.heading is None:
                    self.heading = []

            def handle_data(self, data):
                if self.heading is not None:
                    self.heading.append(data)

            def handle_endtag(self, tag):
                if tag == "h1" and self.heading is not None:
                    self.seen.append(" ".join("".join(self.heading).split()))
                    self.heading = None

        reader = HeadingReader()
        reader.feed(source)
        found = [heading for heading in reader.seen if heading in choices]
    else:
        # Read actual Markdown H1 text, never body paragraphs or image alt text.
        found = [match.group(1) for match in re.finditer(r"(?m)^# (.+)$", source)
                 if match.group(1) in choices]
    require(len(found) == 1, "Profile needs exactly one registered visible heading.")
    return found[0]


class ProfileImages(HTMLParser):
    def __init__(self, source, live, milestones=MILESTONES):
        super().__init__()
        self.live = live
        self.milestones = milestones
        self.articles = []
        self.hidden_elements = []
        self.images = []
        self.image_links = {}
        self.pictures = []
        self.body_text = []
        self.paragraphs = []
        self.links = []
        self.link_text = None
        self.link_url = None
        self.picture = None
        self.positions = {text: [] for text in milestones}
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "article":
            self.articles.append("markdown-body" in (attrs.get("class") or "").split())
        if self.hidden_elements:
            if tag == self.hidden_elements[-1]:
                self.hidden_elements.append(tag)
            return
        style = re.sub(r"\s+", "", (attrs.get("style") or "").lower())
        hidden = ("hidden" in attrs or tag in ("code", "template") or
                  (tag == "details" and "open" not in attrs) or
                  "display:none" in style or "visibility:hidden" in style)
        if hidden:
            if tag not in VOID_TAGS:
                self.hidden_elements.append(tag)
            return
        if self.live and not any(self.articles):
            return
        if tag == "picture":
            self.picture = []
            self.pictures.append(self.picture)
        elif tag == "source" and self.picture is not None:
            self.picture.append((self.getpos(), attrs))
        elif tag == "img":
            self.images.append((self.getpos(), attrs, self.picture))
            if self.link_url:
                self.image_links[self.getpos()] = urljoin(PROFILE, self.link_url)
        elif tag == "p":
            self.paragraphs.append(self.getpos())
        elif tag == "a" and attrs.get("href"):
            self.link_text = []
            self.link_url = attrs["href"]
            self.links.append((self.getpos(), attrs["href"], self.link_text))

    def handle_data(self, data):
        if self.hidden_elements or (self.live and not any(self.articles)):
            return
        visible = data.strip()
        if visible:
            self.body_text.append((self.getpos(), visible))
            if self.link_text is not None:
                self.link_text.append(visible)
        for text in self.milestones:
            if visible.startswith(text):
                self.positions[text].append(self.getpos())

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self.hidden_elements and tag == self.hidden_elements[-1]:
            self.hidden_elements.pop()
        elif tag == "picture" and not self.hidden_elements:
            self.picture = None
        elif tag == "a" and not self.hidden_elements:
            self.link_text = None
            self.link_url = None
        if tag == "article" and self.articles:
            self.articles.pop()


def asset_url(src, path, live):
    url = urlsplit(urljoin(PROFILE, src))
    github_raw = url.netloc == "github.com" and url.path == f"/{REPO}/raw/main/{path}"
    direct_raw = url.netloc == "raw.githubusercontent.com" and url.path in (
        f"/{REPO}/main/{path}", f"/{REPO}/refs/heads/main/{path}")
    require((not live and src == path) or (url.scheme == "https" and (github_raw or direct_raw)),
            f"{path} must point to the profile repository's main-branch asset.")
    return src


def check_footer_text(page, position, invitation):
    """Match the visible text and destination after the last artwork."""
    trailing_text = " ".join(text for offset, text in page.body_text if offset > position)
    trailing_links = [(urljoin(PROFILE, href), " ".join(label).split())
                      for offset, href, label in page.links if offset > position]
    if invitation is None:
        require(not trailing_text and not trailing_links,
                "The pulsing artwork must be the last visible README content.")
        return
    expected = ProfileImages(invitation, False)
    expected_text = " ".join(text for _, text in expected.body_text)
    expected_links = [(REPOSITORIES_URL, " ".join(label).split()) for _, _, label in expected.links]
    require(trailing_text.split() == expected_text.split() and trailing_links == expected_links,
            "The repository invitation must end the README and link to the repository list.")


def check_nexus_link(page, position, alt):
    require(alt == NEXUS_ALT and page.image_links.get(position) == REPOSITORIES_URL,
            "The Nexus invitation must link its accessible image to the public repository list.")


def checked_images(source, *, live=False, invitation=None, nexus=False):
    if not live:
        source = re.sub(r"(?s)<!--.*?-->", "", source)
        source = re.sub(r"(?ms)^ {0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ \t]*$", "", source)
        source = re.sub(r"(?<!\x60)(\x60+)(?!\x60).*?(?<!\x60)\1(?!\x60)", "", source)
    milestones = milestones_for(source, headline_in(source, live))
    page = ProfileImages(source, live, milestones)
    if not live:
        markers = (f"# {milestones[0]}", milestones[1], milestones[2],
                   f"### {milestones[3]}", f"<sub>{milestones[4]}")
        for text, marker in zip(milestones, markers):
            page.positions[text] = [(i, 0) for i, line in enumerate(source.splitlines(), 1)
                                    if line.startswith(marker)]

    require(len(page.images) == len(MOTION) + 1 and len(page.pictures) == len(MOTION),
            "The profile needs one banner and three motion pictures.")
    banner_position, banner, banner_sources = page.images[0]
    raw_src = banner.get("src") or ""
    banner_path = banner_from_src(raw_src)
    banner_src = asset_url(raw_src, banner_path, live)
    banner_alt = (banner.get("alt") or "").strip()
    require(banner_sources is None and banner.get("width") == "100%" and
            "height" not in banner and banner_alt and "hidden" not in banner,
            "The top banner must be visible and fill the README width.")
    images = {banner_path: (banner_src, banner_alt)}
    positions = {}
    for (position, attrs, sources), path in zip(page.images[1:], MOTION):
        src = asset_url(attrs.get("src") or "", path, live)
        require(attrs.get("width") == "100%" and "height" not in attrs,
                f"{path} must fill the README width with its natural aspect ratio.")
        alt = (attrs.get("alt") or "").strip()
        require(alt and "hidden" not in attrs, f"{path} must be visible and have alternative text.")
        require(sources and len(sources) == 1 and sources[0][0] < position,
                f"{path} must have one still source before its animated image.")
        fallback = sources[0][1]
        require(fallback.get("media") == REDUCED_MOTION,
                f"{path} must honor the visitor's reduced-motion preference.")
        still = path.removesuffix(".gif") + ".png"
        images[path] = (src, alt)
        images[still] = (asset_url(fallback.get("srcset") or "", still, live), None)
        positions[path] = position

    require(all(len(page.positions[text]) == 1 for text in milestones),
            "Profile headline, introduction, Selected work and closing copy must remain visible.")
    headline, first, second, work, closing = (page.positions[text][0] for text in milestones)
    require(banner_position < positions[OPENING] < headline < first <
            positions[CONTINUATION] < second < work < closing < positions[PULSE],
            "Place the banner, opener, intro, continuation, body and pulse in reading order.")
    if live:
        if nexus:
            check_nexus_link(page, positions[PULSE], images[PULSE][1])
        check_footer_text(page, positions[PULSE], invitation)
    elif images[PULSE][1] == NEXUS_ALT:
        footer = NEXUS_MEDIA.search(source)
        require(footer and not source[footer.end():].strip(),
                "The linked Nexus invitation must end the README.")
        check_nexus_link(page, positions[PULSE], images[PULSE][1])
    else:
        tail = re.split(r"</picture>", source, flags=re.I)[-1].lstrip()
        require(not tail or FOOTER_INVITATION.fullmatch(tail),
                "Only the repository invitation may follow the pulsing artwork.")
    return images


def gif_timing(content, *, cadence=(FRAME_COUNT, FRAME_MS), max_bytes=MAX_GIF_BYTES):
    """Inspect GIF block framing and timing without image-library dependencies."""
    require(len(content) <= max_bytes, f"Profile GIF exceeds its {max_bytes // 1000} kB budget.")
    stream = BytesIO(content)

    def take(count):
        block = stream.read(count)
        require(len(block) == count, "Profile GIF is truncated.")
        return block

    def skip_sub_blocks():
        while count := take(1)[0]:
            take(count)

    require(take(6) in (b"GIF87a", b"GIF89a"), "Profile GIF is not a GIF.")
    width, height, flags = unpack("<HHB", take(5))
    require(width > 0 and height > 0, "Profile GIF has invalid dimensions.")
    take(2)
    if flags & 128:
        take(3 * (2 << (flags & 7)))

    expected_frames, frame_ms = cadence
    frames = duration = delay = 0
    loop_seen = False
    while (block := take(1)) != b";":
        if block == b",":
            flags = take(9)[-1]
            if flags & 128:
                take(3 * (2 << (flags & 7)))
            require(2 <= take(1)[0] <= 8, "Profile GIF has an invalid LZW code size.")
            skip_sub_blocks()
            require(delay >= 20, "Profile GIF requires explicit browser-safe frame delays.")
            require(delay == frame_ms, "Profile GIF must keep a uniform Fibonacci frame delay.")
            frames += 1
            duration += delay
            delay = 0
        elif block == b"!":
            extension = take(1)
            if extension == b"\xf9":
                require(take(1) == b"\x04", "Invalid GIF frame timing block.")
                delay = int.from_bytes(take(4)[1:3], "little") * 10
                require(take(1) == b"\0", "Invalid GIF frame timing terminator.")
            elif extension == b"\xff":
                application = take(take(1)[0])
                if application in LOOP_APPLICATIONS:
                    require(not loop_seen and frames == 0,
                            "Profile GIF requires exactly one loop declaration before the frames.")
                    require(take(5) == b"\x03\x01\x00\x00\x00",
                            "Profile GIF must repeat indefinitely.")
                    loop_seen = True
                else:
                    skip_sub_blocks()
            else:
                skip_sub_blocks()
        else:
            raise ProfileCheckError("Profile GIF contains an invalid GIF block.")
    require(loop_seen, "Profile GIF must repeat indefinitely.")
    require(frames == expected_frames, f"Profile GIF must contain the complete {expected_frames}-frame cycle.")
    return frames, duration


def read_url(url):
    request = Request(url, headers={"User-Agent": "ProfileVisualVerification/1.0",
                                   "Cache-Control": "no-cache"})
    with urlopen(request, timeout=12) as response:
        return response.read()


def orb_containment_violations(blobs, orbs, halo, text_box=None, frames=55, cloud_min=0.20):
    """Deterministic orb-in-cloud and clear-text-zone containment check.

    blobs: iterable of (cx, cy, rx, ry, dx, dy, phase) in base pixels.
    orbs: iterable of (blob_index, ox, oy, ax, ay, phase, tone).
    An orb's full halo (1.25 x halo radius) must stay inside its cloud's
    eroded core (field value >= cloud_min) on every frame. When text_box is
    given (x0, y0, x1, y1), the orb halo must not touch it.
    """
    violations = []
    min_margin = None
    max_excursion = 0.0
    for frame in range(frames):
        phase = frame / frames
        blob_states = []
        for cx, cy, rx, ry, dx, dy, ph in blobs:
            blob_states.append((cx + dx * math.sin(2 * math.pi * phase + ph),
                                cy + dy * math.cos(2 * math.pi * phase + ph), rx, ry))
        for orb_index, (bi, ox, oy, ax, ay, ph, _tone) in enumerate(orbs):
            cx, cy, rx, ry = blob_states[bi]
            px = cx + ox + ax * math.cos(2 * math.pi * phase + ph)
            py = cy + oy + ay * math.sin(2 * math.pi * phase + ph)
            margin = 1.0
            for k in range(24):
                angle = 2 * math.pi * k / 24
                qx = px + 1.25 * halo * math.cos(angle)
                qy = py + 1.25 * halo * math.sin(angle)
                q = 1.0 - ((qx - cx) / rx) ** 2 - ((qy - cy) / ry) ** 2
                margin = min(margin, q)
                if q < cloud_min:
                    excursion = cloud_min - q
                    max_excursion = max(max_excursion, excursion)
                    violations.append((frame, orb_index, "cloud", excursion))
            if min_margin is None or margin < min_margin:
                min_margin = margin
            if text_box is not None:
                x0, y0, x1, y1 = text_box
                margin_px = 1.25 * halo
                if not (px + margin_px < x0 or px - margin_px > x1
                        or py + margin_px < y0 or py - margin_px > y1):
                    violations.append((frame, orb_index, "text", 0.0))
    return max_excursion, min_margin, violations


def check_v16_containment():
    """Verify the checked-in cloud/orb geometry for every frame of all strips."""
    from render_profile_motion import ORB_HALO_BASE, V16_BLOBS, V16_ORBS, V16_TEXT_CLEAR

    margins = {}
    for name in ("descent", "resume", "pulse"):
        excursion, margin, violations = orb_containment_violations(
            V16_BLOBS[name], V16_ORBS[name], ORB_HALO_BASE,
            text_box=V16_TEXT_CLEAR.get(name), frames=SMOOTH_FRAME_COUNT)
        if violations:
            frame, orb_index, kind, amount = violations[0]
            if kind == "text":
                raise ProfileCheckError(
                    f"{name} orb {orb_index} enters the clear text box at frame {frame}.")
            raise ProfileCheckError(
                f"{name} orb {orb_index} leaves its cloud at frame {frame}; "
                f"maximum excursion {excursion:.4f} field units.")
        require(excursion == 0 and margin is not None and margin >= 0.20,
                f"{name} orb containment margin is too small.")
        margins[name] = margin
    return margins


def check_v16_posters(asset_bytes):
    """The reduced-motion PNG poster must equal frame 1 of its GIF."""
    from PIL import Image, ImageChops

    for path in MOTION:
        with Image.open(BytesIO(asset_bytes[path])) as gif:
            gif.seek(0)
            first = gif.convert("RGB")
        with Image.open(BytesIO(asset_bytes[path.removesuffix(".gif") + ".png"])) as still:
            poster = still.convert("RGB")
        require(first.size == poster.size and
                ImageChops.difference(first, poster).getbbox() is None,
                f"{path} reduced-motion PNG must equal frame 1.")


def _v16_ordered_layers(layers=None):
    from profile_cloud_motion import LAYERS
    selected = LAYERS if layers is None else layers
    return tuple(sorted(selected, key=lambda name: (selected[name].get("draw_order", 0), name)))


def _v16_resolve_visibility(visibility=None, rendered_visibility=None,
                                measured_visibility=None, layer_visibility=None,
                                layers=None):
    """Resolve a rendered/measured layer-visibility mapping, if one is given."""
    selected_visibility = (visibility if visibility is not None else
                           rendered_visibility if rendered_visibility is not None else
                           measured_visibility if measured_visibility is not None else
                           layer_visibility)
    if selected_visibility is None:
        return None
    if callable(selected_visibility):
        result = {}
        for name in (LAYERS if layers is None else layers):
            result[name] = selected_visibility(name, layers)
        return result
    return selected_visibility


def check_v16_cloud_layers(layers=None, offsets=None, visibility=None,
                           rendered_visibility=None, measured_visibility=None,
                           layer_visibility=None):
    """Check the V16 layer fields, order, loop, drift, and visibility."""
    from profile_cloud_motion import (FRAMES, LAYER_ORDER, LAYERS, MIN_LAYER_OPACITY,
                                      ORBS, STRIPS, drift_offset, drift_speed, lobe_center)
    selected = LAYERS if layers is None else layers
    resolved_visibility = _v16_resolve_visibility(
        visibility, rendered_visibility, measured_visibility, layer_visibility, selected)
    require(isinstance(selected, dict) and len(selected) >= len(LAYER_ORDER),
            "V16 cloud layers need at least far, mid, and near layers.")
    for name in LAYER_ORDER:
        require(name in selected and isinstance(selected[name], dict),
                f"V16 cloud layers need a {name} layer.")
    seen = {key: set() for key in ("seed", "scale", "opacity", "color_mix", "draw_order")}
    for name, spec in selected.items():
        require(isinstance(spec, dict), f"V16 cloud layer {name} must be a dictionary.")
        seed = spec.get("seed")
        require(isinstance(seed, int) and not isinstance(seed, bool),
                f"V16 cloud layer {name} needs an integer seed.")
        scale = spec.get("scale")
        require(type(scale) in (int, float) and isfinite(scale) and scale > 0,
                f"V16 cloud layer {name} needs a positive scale.")
        opacity = spec.get("opacity")
        measured_opacity = opacity
        if resolved_visibility is not None and isinstance(resolved_visibility, dict):
            measured_opacity = resolved_visibility.get(name, opacity)
        require(type(opacity) in (int, float) and isfinite(opacity)
                and MIN_LAYER_OPACITY <= opacity <= 1.0,
                f"V16 cloud layer {name} needs visible opacity at least {MIN_LAYER_OPACITY}.")
        require(type(measured_opacity) in (int, float) and isfinite(measured_opacity)
                and MIN_LAYER_OPACITY <= measured_opacity <= 1.0,
                f"V16 cloud layer {name} rendered visibility is below {MIN_LAYER_OPACITY}.")
        mix = spec.get("color_mix")
        require(isinstance(mix, (tuple, list)) and len(mix) == 2 and
                all(type(value) in (int, float) and isfinite(value) and value >= 0 for value in mix)
                and sum(mix) > 0,
                f"V16 cloud layer {name} needs a two-channel color mix.")
        draw_order = spec.get("draw_order")
        require(isinstance(draw_order, int) and not isinstance(draw_order, bool),
                f"V16 cloud layer {name} needs an integer draw order.")
        drift = spec.get("drift_radius")
        require(isinstance(drift, (tuple, list)) and len(drift) == 2 and
                all(type(value) in (int, float) and isfinite(value) for value in drift)
                and math.hypot(*drift) > 0,
                f"V16 cloud layer {name} is static; drift must be nonzero.")
        cycles = spec.get("drift_cycles", 1)
        require(isinstance(cycles, int) and not isinstance(cycles, bool) and cycles > 0,
                f"V16 cloud layer {name} drift must use whole cycles.")
        radii = spec.get("radii")
        require(isinstance(radii, (tuple, list)) and len(radii) == 2 and
                all(type(value) in (int, float) and isfinite(value) and value > 0 for value in radii),
                f"V16 cloud layer {name} needs positive lobe radii.")
        values = (("seed", seed), ("scale", scale), ("opacity", opacity),
                  ("color_mix", tuple(mix)), ("draw_order", draw_order))
        for key, value in values:
            require(value not in seen[key],
                    f"V16 cloud layer {name} needs a separate {key} from other layers.")
            seen[key].add(value)
    require(selected["far"]["draw_order"] < selected["mid"]["draw_order"] <
            selected["near"]["draw_order"],
            "V16 cloud layer draw order must put far behind mid behind near.")
    speeds = {}
    for name in LAYER_ORDER:
        for strip in STRIPS:
            end = drift_offset(name, strip, 1.0, selected)
            require(math.hypot(end[0], end[1]) <= 1e-9,
                    f"V16 cloud layer {name} drift does not return at frame 55 on {strip}.")
        speed = drift_speed(name, selected, FRAMES)
        require(speed > 0, f"V16 cloud layer {name} is static; drift must be nonzero.")
        speeds[name] = speed
    require(speeds["far"] < speeds["mid"] < speeds["near"],
            "V16 cloud layer drift speed order must satisfy far < mid < near.")
    for strip in STRIPS:
        require(ORBS.get(strip), f"V16 strip {strip} has no orbs to bind cloud lobes.")
        for orb_index in range(len(ORBS[strip])):
            for name in LAYER_ORDER:
                lobe_center(strip, name, orb_index, 0.0, selected, offsets)
                visible_opacity = selected[name]["opacity"]
                if resolved_visibility is not None and isinstance(resolved_visibility, dict):
                    visible_opacity = resolved_visibility.get(name, visible_opacity)
                require(visible_opacity >= MIN_LAYER_OPACITY,
                        f"V16 cloud layer {name} is not visible on strip {strip}.")
    return {"layers": tuple(LAYER_ORDER), "drift_speeds": speeds}


def _v16_resolve_measured_centers(measured_centers=None, rendered_fields=None,
                                 rendered_centers=None, field_centers=None,
                                 measured_lobe_centers=None):
    """Resolve a callback or rendered-field mapping into a center callback."""
    selected = (measured_centers if measured_centers is not None else
                rendered_fields if rendered_fields is not None else
                rendered_centers if rendered_centers is not None else
                field_centers if field_centers is not None else
                measured_lobe_centers)
    if selected is None:
        from profile_cloud_motion import measured_lobe_center
        return measured_lobe_center
    if callable(selected):
        return selected
    if isinstance(selected, dict):
        def lookup(strip, layer, orb_index, phase):
            frame = int(round(phase * 55))
            keys = (
                (strip, layer, orb_index, phase),
                (strip, layer, orb_index, frame),
                f"{strip}:{layer}:{orb_index}:{phase}",
                f"{strip}:{layer}:{orb_index}:{frame}",
            )
            for key in keys:
                if key in selected:
                    return selected[key]
            # Support mappings keyed by strip and layer with per-orb lists.
            nested = selected.get(strip) if isinstance(selected, dict) else None
            if isinstance(nested, dict):
                layer_values = nested.get(layer)
                if isinstance(layer_values, (list, tuple)) and orb_index < len(layer_values):
                    value = layer_values[orb_index]
                    if isinstance(value, (list, tuple)) and frame < len(value):
                        return value[frame]
                    return value
            raise KeyError(
                f"no rendered lobe center for {strip} {layer} orb {orb_index} frame {frame}")
        return lookup
    raise TypeError("measured V16 lobe centers must be a callback or mapping")


def check_v16_orb_tracking(layers=None, offsets=None, measured_centers=None,
                           rendered_fields=None, rendered_centers=None,
                           field_centers=None, measured_lobe_centers=None):
    """Compare measured lobe centers to the full expected path with drift."""
    from profile_cloud_motion import (FRAMES, LAYERS, MAX_LOBE_LAG_BASE, ORBS, STRIPS,
                                      lobe_center, measured_lobe_center)
    selected = LAYERS if layers is None else layers
    measured = _v16_resolve_measured_centers(
        measured_centers, rendered_fields, rendered_centers, field_centers,
        measured_lobe_centers)
    max_lag = 0.0
    for strip in STRIPS:
        for frame in range(FRAMES):
            phase = frame / FRAMES
            for layer in _v16_ordered_layers(selected):
                for orb_index in range(len(ORBS[strip])):
                    expected = lobe_center(strip, layer, orb_index, phase, selected, offsets)
                    actual = measured(strip, layer, orb_index, phase)
                    lag = math.hypot(actual[0] - expected[0], actual[1] - expected[1])
                    max_lag = max(max_lag, lag)
                    require(lag <= MAX_LOBE_LAG_BASE,
                            f"V16 orb tracking failed for strip {strip} frame {frame} "
                            f"layer {layer} orb {orb_index}: measured lobe center "
                            f"({actual[0]:.3f}, {actual[1]:.3f}) lags expected "
                            f"({expected[0]:.3f}, {expected[1]:.3f}) by {lag:.3f} base px; "
                            f"limit {MAX_LOBE_LAG_BASE:.1f}.")
    return {"max_lobe_lag_base": max_lag}


def check_v16_loop_seam(layers=None, offsets=None, measured_centers=None,
                        rendered_fields=None, rendered_centers=None,
                        field_centers=None, measured_lobe_centers=None):
    """Check that each cloud lobe path repeats at frame 55 and has no seam jump."""
    from profile_cloud_motion import FRAMES, LAYERS, ORBS, STRIPS, measured_lobe_center
    selected = LAYERS if layers is None else layers
    measured = _v16_resolve_measured_centers(
        measured_centers, rendered_fields, rendered_centers, field_centers,
        measured_lobe_centers)
    for strip in STRIPS:
        for layer in _v16_ordered_layers(selected):
            for orb_index in range(len(ORBS[strip])):
                path = [measured(strip, layer, orb_index, frame / FRAMES)
                        for frame in range(FRAMES)]
                seam = measured(strip, layer, orb_index, 1.0)
                gap = math.hypot(seam[0] - path[0][0], seam[1] - path[0][1])
                require(gap <= 1e-6,
                        f"V16 loop seam failed for strip {strip} layer {layer} orb {orb_index}: "
                        f"frame 55 differs from frame 0 by {gap:.4f} base px.")
                steps = [math.hypot(b[0] - a[0], b[1] - a[1])
                         for a, b in zip(path, path[1:])]
                typical = median(steps)
                wrap = math.hypot(path[0][0] - path[-1][0], path[0][1] - path[-1][1])
                require(wrap <= max(2 * typical, 1e-6),
                        f"V16 loop seam failed for strip {strip} layer {layer} orb {orb_index}: "
                        f"frame 54 to frame 0 jumps {wrap:.4f} base px; typical step {typical:.4f}.")
    return {"strips": len(STRIPS), "frames": FRAMES}


def v16_cloud_containment_violations(strip, *, layers=None, offsets=None, orbs=None,
                                     center_fn=None, measured_centers=None,
                                     rendered_fields=None, rendered_centers=None,
                                     field_centers=None, measured_lobe_centers=None,
                                     frames=SMOOTH_FRAME_COUNT, cloud_min=None):
    """Return cloud-core and text-clear-zone violations for one V16 strip."""
    from profile_cloud_motion import (CLOUD_CORE_MIN, LAYERS, ORBS, TEXT_CLEAR, blob_state,
                                      halo_radius, lobe_center)
    selected = LAYERS if layers is None else layers
    orb_specs = ORBS[strip] if orbs is None else orbs
    threshold = CLOUD_CORE_MIN if cloud_min is None else cloud_min
    if center_fn is None and any(value is not None for value in
                                 (measured_centers, rendered_fields, rendered_centers,
                                  field_centers, measured_lobe_centers)):
        center_fn = _v16_resolve_measured_centers(
            measured_centers, rendered_fields, rendered_centers, field_centers,
            measured_lobe_centers)
    layer_names = _v16_ordered_layers(selected)
    radius = halo_radius()
    box = TEXT_CLEAR.get(strip)
    violations = []
    min_margin = None
    max_excursion = 0.0

    def orb_xy(index, phase):
        bi, ox, oy, ax, ay, ph, _tone = orb_specs[index]
        cx, cy, _rx, _ry = blob_state(strip, bi, phase)
        return (cx + ox + ax * math.cos(2 * math.pi * phase + ph),
                cy + oy + ay * math.sin(2 * math.pi * phase + ph))

    for frame in range(frames):
        phase = frame / frames
        for orb_index in range(len(orb_specs)):
            ox, oy = orb_xy(orb_index, phase)
            if box is not None:
                x0, y0, x1, y1 = box
                if not (ox + radius < x0 or ox - radius > x1
                        or oy + radius < y0 or oy - radius > y1):
                    violations.append((frame, orb_index, "text", "text", 0.0))
            margin = 1.0
            for k in range(24):
                angle = 2 * math.pi * k / 24
                px = ox + radius * math.cos(angle)
                py = oy + radius * math.sin(angle)
                best_q = -1e9
                best_layer = layer_names[0]
                for layer in layer_names:
                    if center_fn is None:
                        cx, cy = lobe_center(strip, layer, orb_index, phase, selected, offsets)
                    else:
                        cx, cy = center_fn(strip, layer, orb_index, phase)
                    rx, ry = selected[layer]["radii"]
                    q = 1.0 - ((px - cx) / rx) ** 2 - ((py - cy) / ry) ** 2
                    if q > best_q:
                        best_q, best_layer = q, layer
                margin = min(margin, best_q)
                if best_q < threshold:
                    excursion = threshold - best_q
                    max_excursion = max(max_excursion, excursion)
                    violations.append((frame, orb_index, best_layer, "cloud", excursion))
            if min_margin is None or margin < min_margin:
                min_margin = margin
    return max_excursion, min_margin, violations


def check_v16_cloud_containment(layers=None, offsets=None, orbs=None, center_fn=None,
                                 measured_centers=None, rendered_fields=None,
                                 rendered_centers=None, field_centers=None,
                                 measured_lobe_centers=None):
    """Verify the V16 cloud core and clear text zone on every strip frame."""
    from profile_cloud_motion import CLOUD_CORE_MIN, STRIPS
    margins = {}
    for strip in STRIPS:
        strip_orbs = orbs.get(strip) if isinstance(orbs, dict) else orbs
        excursion, margin, violations = v16_cloud_containment_violations(
            strip, layers=layers, offsets=offsets, orbs=strip_orbs, center_fn=center_fn,
            measured_centers=measured_centers, rendered_fields=rendered_fields,
            rendered_centers=rendered_centers, field_centers=field_centers,
            measured_lobe_centers=measured_lobe_centers)
        if violations:
            frame, orb_index, layer, kind, _amount = violations[0]
            if kind == "text":
                raise ProfileCheckError(
                    f"V16 containment failed for strip {strip} frame {frame} layer text "
                    f"orb {orb_index}: orb halo enters the clear text box "
                    f"(measured margin {margin:.4f}).")
            raise ProfileCheckError(
                f"V16 containment failed for strip {strip} frame {frame} layer {layer} "
                f"orb {orb_index}: orb halo leaves cloud core, maximum excursion "
                f"{excursion:.4f} field units (measured margin {margin:.4f}).")
        require(excursion == 0 and margin is not None and margin >= CLOUD_CORE_MIN,
                f"V16 {strip} orb containment margin is too small: measured {margin:.4f}.")
        margins[strip] = margin
    return margins


def check_v16_cloud_motion(*, layers=None, offsets=None, orbs=None,
                           measured_centers=None, rendered_fields=None,
                           rendered_centers=None, field_centers=None,
                           measured_lobe_centers=None, center_fn=None,
                           visibility=None, rendered_visibility=None,
                           measured_visibility=None, layer_visibility=None,
                           report=True):
    """Run all V16 cloud-layer, orb-tracking, loop, and containment checks."""
    from profile_cloud_motion import LAYERS
    selected = LAYERS if layers is None else layers
    layer_info = check_v16_cloud_layers(
        selected, offsets, visibility=visibility,
        rendered_visibility=rendered_visibility,
        measured_visibility=measured_visibility,
        layer_visibility=layer_visibility)
    tracking = check_v16_orb_tracking(
        selected, offsets, measured_centers=measured_centers,
        rendered_fields=rendered_fields, rendered_centers=rendered_centers,
        field_centers=field_centers, measured_lobe_centers=measured_lobe_centers)
    seam = check_v16_loop_seam(
        selected, offsets, measured_centers=measured_centers,
        rendered_fields=rendered_fields, rendered_centers=rendered_centers,
        field_centers=field_centers, measured_lobe_centers=measured_lobe_centers)
    margins = check_v16_cloud_containment(
        selected, offsets, orbs, center_fn=center_fn,
        measured_centers=measured_centers, rendered_fields=rendered_fields,
        rendered_centers=rendered_centers, field_centers=field_centers,
        measured_lobe_centers=measured_lobe_centers)
    if report:
        speeds = layer_info["drift_speeds"]
        print(f"PASS V16 cloud layers: {len(layer_info['layers'])} layers; drift speeds "
              + ", ".join(f"{name} {speeds[name]:.2f}" for name in layer_info["layers"])
              + " base px per loop", flush=True)
        print(f"PASS V16 orb tracking: max lobe lag {tracking['max_lobe_lag_base']:.4f} base px "
              f"on {seam['strips']} strips x {seam['frames']} frames", flush=True)
        print("PASS V16 cloud containment: "
              + ", ".join(f"{name} min margin {margin:.4f}" for name, margin in margins.items()),
              flush=True)
    return {"layers": layer_info, "orb_tracking": tracking, "loop": seam,
            "containment": margins}


def check_artwork(asset_bytes, *, nexus=False, report=True, release=None):
    from PIL import Image
    banner_paths = [path for path in asset_bytes if path.endswith(("hero.svg", "hero.png"))]
    require(len(banner_paths) == 1, "Profile artwork needs exactly one hero banner asset.")
    check_banner_asset(banner_paths[0], asset_bytes[banner_paths[0]])
    version = release_version(release)
    aggregate = V16_AGGREGATE_BYTES if version >= 15 else V13_AGGREGATE_BYTES if version >= 13 else MAX_GIF_BYTES
    max_bytes = V16_GIF_BYTES if version >= 15 else MAX_GIF_BYTES
    require(sum(len(asset_bytes[path]) for path in MOTION) <= aggregate,
            f"The three GIFs together exceed the {aggregate} byte budget.")
    for path, minimum_aspect in MOTION.items():
        animation = asset_bytes[path]
        minimum_aspect = V13_ASPECT[path] if version >= 13 else minimum_aspect
        if version >= 13:
            with Image.open(BytesIO(animation)) as probe:
                observed = (probe.n_frames, probe.info.get("duration"))
            expected = strip_cadence(version)
            cadence = observed if path == PULSE and observed in (expected, NEXUS_CADENCE) else (
                expected if path != PULSE else expected)
            frames, duration = gif_timing(animation, cadence=cadence, max_bytes=max_bytes)
        else:
            cadence = NEXUS_CADENCE if nexus and path == PULSE else (FRAME_COUNT, FRAME_MS)
            frames, duration = gif_timing(animation, cadence=cadence, max_bytes=max_bytes)
        width, height = unpack("<HH", animation[6:10])
        if version >= 15:
            expected_size = V16_DIMENSIONS[path]
            require((width, height) == expected_size,
                    f"{path} must be {expected_size[0]}×{expected_size[1]} for the 2048 px release.")
        else:
            require(height / width >= minimum_aspect,
                    f"{path} returns to a thin strip at phone widths.")
        still = asset_bytes[path.removesuffix(".gif") + ".png"]
        require(still[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" and
                len(still) >= 24 and unpack(">II", still[16:24]) == (width, height),
                f"{path} needs a PNG still with the same dimensions.")
        if report:
            print(f"PASS {path}: {width}×{height}, {frames} frames, {duration} ms, "
                  f"{len(animation)} bytes, infinite loop", flush=True)
    if version >= 15:
        check_v16_posters(asset_bytes)
        margins = check_v16_containment()
        if report:
            for name, margin in margins.items():
                print(f"PASS {name} orb containment: max excursion 0, min cloud margin {margin:.4f}", flush=True)
    if version >= 16:
        check_v16_cloud_motion(report=report)
    if version >= 17:
        from verify_v17_visuals import check_candidate_strips, run_v17_owner_checks
        run_v17_owner_checks(report=False)
        check_candidate_strips({
            path.rsplit("/", 1)[-1]: content for path, content in asset_bytes.items()
            if path.endswith((".gif", ".png")) and "hero" not in path})


def check_cosmic_density(image, path):
    """Catch sparse line-art silhouettes and flatter fields at reading size."""
    levels = image.histogram()
    pixels = image.width * image.height
    darkness = sum(levels[:31]) / pixels
    filaments = sum(levels[31:105]) / pixels
    cores = sum(levels[170:]) / pixels
    require(0.19 <= darkness <= 0.62 and filaments >= 0.32 and 0.006 <= cores <= 0.12,
            f"{path} must retain dark voids, diffuse filament density and compact luminous cores.")
    return {"dark_void_fraction": darkness, "filament_fraction": filaments, "core_fraction": cores}


def check_bicolor_density(image, path):
    """Keep visible orange dust and brighter knots alongside the blue network."""
    pixels = image.width * image.height
    orange = blue = knots = 0
    for count, (red, green, blue_channel) in image.getcolors(maxcolors=pixels):
        if red >= 44 and red-green >= 12 and green-blue_channel >= 5:
            orange += count
            if red >= 118:
                knots += count
        if blue_channel >= 48 and blue_channel-red >= 16 and green-red >= 8:
            blue += count
    require(orange >= 0.04*pixels and knots >= 0.012*pixels and blue >= 0.20*pixels,
            f"{path} must show blue filaments, orange dust and orange knots at phone width.")
    return {"ember_fraction": orange / pixels, "ember_knot_fraction": knots / pixels,
            "blue_fraction": blue / pixels}


def check_footer_handoff(changes):
    """Both outgoing pulses must reach the bottom in downward order."""
    width, height = changes[0].size
    bands = [round(height*fraction) for fraction in (1/2, 2/3, 5/6, 1)]
    for left, right in ((width//6, width//2), (width//2, 5*width//6)):
        peaks = []
        for top, bottom in zip(bands, bands[1:]):
            energy = [sum(max(0, value-12) for value in frame.crop(
                (left, top, right, bottom)).tobytes()) for frame in changes]
            peaks.append(max(range(len(energy)), key=energy.__getitem__))
            require(max(energy) >= 50, "Both footer branches must visibly pulse near the lower edge.")
        steps = [(end-start) % len(changes) for start, end in zip(peaks, peaks[1:])]
        require(all(0 < step <= len(changes)//3 for step in steps),
                "Both footer branches must pulse downward toward the pinned projects.")


def check_nexus_pixels(frames, still):
    from PIL import ImageChops

    width, height = still.size
    require(len(frames) == NEXUS_CADENCE[0], "The Nexus footer has an incomplete cycle.")
    center = (round(width * .24), 0, round(width * .76), height)
    type_bed = frames[0].crop(center)
    require(all(ImageChops.difference(type_bed, frame.crop(center)).getbbox() is None
                for frame in frames), "Keep the Nexus typography stationary during the loop.")
    poster_delta = ImageChops.difference(type_bed, still.crop(center))
    require(sum(poster_delta.tobytes()) / (poster_delta.width * poster_delta.height) <= 3,
            "The reduced-motion poster must show the same Nexus text as the GIF.")
    text_coverage = []
    for art in (frames[0], still):
        for start, end in ((.25, .50), (.52, .77)):
            band = art.crop((round(width * .23), round(height * start),
                             round(width * .77), round(height * end)))
            legible = sum(band.histogram()[175:]) / (band.width * band.height)
            text_coverage.append(legible)
            require(.065 <= legible <= .23, "The Nexus poster needs two crisp lines at phone width.")

    floor = frames[0]
    for frame in frames[1:]:
        floor = ImageChops.darker(floor, frame)
    changes = [ImageChops.subtract(frame, floor) for frame in frames]
    edge = round(width * .216)
    bands = [round(height * fraction) for fraction in (.11, .36, .59, .88)]
    halos, cores, delays = [], [], []
    for left, right in ((0, edge), (width - edge, width)):
        peaks = []
        for top, bottom in zip(bands, bands[1:]):
            levels = [frame.crop((left, top, right, bottom)).tobytes() for frame in changes]
            peak = max(range(len(levels)), key=lambda index: sum(levels[index]))
            halos.append(sum(value >= 20 for value in levels[peak]))
            cores.append(sum(value >= 40 for value in levels[peak]))
            require(halos[-1] >= 36 and cores[-1] >= 14,
                    "Visible glow needs a bright core and surrounding halo on both sides of the Nexus.")
            peaks.append(peak)
        delays.extend((b-a) % len(frames) for a, b in zip(peaks, peaks[1:]))
        require(all(0 < delay <= 8 for delay in delays),
                "Nexus glints must travel downward on both sides.")
    deltas = [sum(ImageChops.difference(a, b).tobytes())
              for a, b in zip(frames, frames[1:] + frames[:1])]
    typical = median(deltas[:-1])
    require(typical >= 1500 and 0 < deltas[-1] <= typical * 2,
            "The Nexus glints must stay visible through a seamless repeat.")
    return {"text_bright_fraction_min": min(text_coverage),
            "halo_pixels_min": min(halos), "core_pixels_min": min(cores),
            "band_delay_frames_max": max(delays), "frame_delta_median": typical,
            "loop_seam_ratio": deltas[-1] / typical}


def check_motion_pixels_v13(asset_bytes, version=13):
    """Measure V13 artwork against version-specific gates, not V11 aesthetics."""
    from PIL import Image, ImageChops, ImageSequence
    from statistics import median

    def phone(frame):
        return frame.convert("RGB").resize(
            (PHONE_WIDTH, round(frame.height / frame.width * PHONE_WIDTH)), Image.Resampling.LANCZOS)

    result = {}
    stills = {}
    for scene, path in zip(("opening", "continuation", "nexus"), MOTION):
        with Image.open(BytesIO(asset_bytes[path])) as gif:
            frames = [phone(frame.convert("RGB")) for frame in ImageSequence.Iterator(gif)]
            n_frames, delay = gif.n_frames, gif.info["duration"]
        expected = strip_cadence(version)
        require(path != PULSE or (n_frames, delay) in (expected, NEXUS_CADENCE),
                f"{path} must use a version-specific Fibonacci cadence.")
        require(path == PULSE or (n_frames, delay) == expected,
                f"{path} must use the {expected[0]}-frame/{expected[1]}ms cadence.")
        gray = [frame.convert("L") for frame in frames]
        deltas = [sum(level*count for level, count in enumerate(
            ImageChops.difference(first, second).histogram()))
            for first, second in zip(gray, gray[1:] + gray[:1])]
        typical = median(deltas[:-1])
        require(typical > 0 and 0 <= deltas[-1] <= typical * 2,
                f"{path} must keep visible motion through a seamless repeat.")
        prefix = "nexus" if scene == "nexus" else scene
        result[f"{prefix}.frames"] = n_frames
        result[f"{prefix}.frame_delay_ms"] = delay
        result[f"{prefix}.height_at_phone_px"] = gray[0].height
        result[f"{prefix}.frame_delta_median"] = typical
        result[f"{prefix}.loop_seam_ratio"] = deltas[-1] / typical
        with Image.open(BytesIO(asset_bytes[path.removesuffix(".gif") + ".png"])) as still:
            stills[scene] = phone(still)
        if scene == "nexus":
            band = frames[0].crop((0, round(frames[0].height * .60), PHONE_WIDTH, frames[0].height))
            result["nexus.text_bright_fraction_min"] = sum(band.histogram()[175:]) / (band.width * band.height)
            continue
        for sample, image in (("first_frame", frames[0]), ("still", stills[scene])):
            pixels = image.width * image.height
            levels = image.convert("L").histogram()
            result[f"{prefix}.{sample}.dark_void_fraction"] = sum(levels[:31]) / pixels
            result[f"{prefix}.{sample}.filament_fraction"] = sum(levels[31:105]) / pixels
            orange = blue = 0
            for count, (red, green, blue_channel) in image.getcolors(maxcolors=pixels):
                if red >= 44 and red-green >= 12 and green-blue_channel >= 5:
                    orange += count
                if blue_channel >= 48 and blue_channel-red >= 16 and green-red >= 8:
                    blue += count
            result[f"{prefix}.{sample}.blue_fraction"] = blue / pixels
            result[f"{prefix}.{sample}.ember_fraction"] = orange / pixels

    def edge_light(image, start, stop):
        bands = zip(range(0, PHONE_WIDTH, 15), range(15, PHONE_WIDTH + 1, 15))
        light = [sum(max(0, level - 30) for level in image.crop(
            (left, round(image.height * start), right, round(image.height * stop))).tobytes())
            for left, right in bands]
        total = sum(light)
        require(total > 0, "Both sides of the artwork handoff need visible light.")
        return [value / total for value in light]

    exit_light = edge_light(stills["opening"], .75, .90)
    entry_light = edge_light(stills["continuation"], .10, .25)
    result["handoff.edge_light_profile_distance"] = sum(
        abs(a - b) for a, b in zip(exit_light, entry_light))
    return result


def check_motion_pixels(asset_bytes, *, nexus=False, release=None):
    """Measure the actual GIF frames after browser-like phone-scale resampling."""
    if release_version(release) >= 13:
        return check_motion_pixels_v13(asset_bytes, release_version(release))
    from PIL import Image, ImageChops, ImageSequence

    def phone_image(frame):
        return frame.convert("RGB").resize(
            (PHONE_WIDTH, round(frame.height / frame.width * PHONE_WIDTH)), Image.Resampling.LANCZOS
        )

    measurements, stills = {}, {}
    for scene, path in zip(("opening", "continuation", "nexus"), MOTION):
        with Image.open(BytesIO(asset_bytes[path])) as gif:
            stats = {"frames": gif.n_frames, "frame_delay_ms": gif.info["duration"]}
            colored_frames = [phone_image(frame) for frame in ImageSequence.Iterator(gif)]
        frames = [frame.convert("L") for frame in colored_frames]
        stats["height_at_phone_px"] = frames[0].height
        measurements[scene] = stats
        still = path.removesuffix(".gif") + ".png"
        with Image.open(BytesIO(asset_bytes[still])) as image:
            still_rgb = phone_image(image)
        stills[scene] = still_rgb.convert("L")
        if nexus and path == PULSE:
            stats.update(check_nexus_pixels(frames, still_rgb.convert("L")))
            continue
        require(len(frames) == FRAME_COUNT, f"{path} has an incomplete decoded cycle.")
        for sample, image, name in (("first_frame", frames[0], path),
                                    ("still", still_rgb.convert("L"), still)):
            stats.update({f"{sample}.{key}": value
                          for key, value in check_cosmic_density(image, name).items()})
        deltas = []
        for first, second in zip(frames, frames[1:] + frames[:1]):
            changes = ImageChops.difference(first, second).histogram()
            deltas.append(sum(level*count for level, count in enumerate(changes)))
        typical = median(deltas[:-1])
        minimum = 900 if path == PULSE else 1600
        require(typical >= minimum, f"{path} has no legible motion at phone width.")
        require(0 < deltas[-1] <= typical * 2,
                f"{path} visibly jumps or holds at the repeat seam.")
        stats.update(frame_delta_median=typical, loop_seam_ratio=deltas[-1] / typical)
        # Subtract the stationary dust using the darkest observed local value.
        floor = frames[0]
        for frame in frames[1:]:
            floor = ImageChops.darker(floor, frame)
        changes = [ImageChops.subtract(frame, floor) for frame in frames]
        if path == PULSE:
            check_footer_handoff(changes)
        else:
            motion_levels = [frame.histogram() for frame in changes]
            stats["motion_halo_pixels_median"] = median(sum(levels[20:]) for levels in motion_levels)
            stats["motion_core_pixels_median"] = median(sum(levels[40:]) for levels in motion_levels)
            middle = (0, round(frames[0].height*0.28), PHONE_WIDTH, round(frames[0].height*0.68))
            centers = []
            for change in changes:
                band = change.crop(middle)
                pixels = band.tobytes()
                rows = [sum(max(0, value-16) for value in pixels[i:i+PHONE_WIDTH])
                        for i in range(0, len(pixels), PHONE_WIDTH)]
                centers.append(sum(i*weight for i, weight in enumerate(rows))/sum(rows)
                               if sum(rows) > 240 else None)
            advances = [b-a for a, b in zip(centers, centers[1:] + centers[:1])
                        if a is not None and b is not None and abs(b-a) <= 12]
            require(sum(advance > 1 for advance in advances) >= 3 and
                    sum(advance > 1 for advance in advances) > sum(advance < -1 for advance in advances),
                    f"{path} must show light traveling down the branches.")
            stats["downward_steps"] = sum(advance > 1 for advance in advances)
        for sample, image, name in (("first_frame", colored_frames[0], path), ("still", still_rgb, still)):
            stats.update({f"{sample}.{key}": value
                          for key, value in check_bicolor_density(image, name).items()})

    def edge_light_profile(image, start, stop):
        """Normalize horizontal light distribution across the handoff edge."""
        bands = zip(range(0, PHONE_WIDTH, 15), range(15, PHONE_WIDTH + 1, 15))
        light = [sum(max(0, level - 30) for level in image.crop(
            (left, round(image.height * start), right, round(image.height * stop))).tobytes())
            for left, right in bands]
        total = sum(light)
        require(total > 0, "Both sides of the artwork handoff need visible light.")
        return [value / total for value in light]

    exit_light = edge_light_profile(stills["opening"], .75, .90)
    entry_light = edge_light_profile(stills["continuation"], .10, .25)
    measurements["handoff"] = {"edge_light_profile_distance":
                               sum(abs(a - b) for a, b in zip(exit_light, entry_light))}
    return {f"{scene}.{metric}": value for scene, stats in measurements.items()
            for metric, value in stats.items()}


def check_quality_measurements(criteria, actual):
    """Evaluate each measured parameter independently against its approved floor."""
    require(isinstance(criteria, dict) and set(criteria) == set(ARTWORK_CRITERIA), "The V11 floor must cover every visual criterion.")
    assessed = set()
    for criterion, spec in criteria.items():
        require(isinstance(spec, dict) and isinstance(spec.get("measurements"), dict),
                f"Invalid V11 criterion structure: {criterion}.")
        for field in ("matches", "improves"):
            require(isinstance(spec.get(field), str) and spec[field].strip(),
                    f"Describe {field} for {criterion} in the V11 visual rubric.")
        for metric, rule in spec["measurements"].items():
            require(isinstance(rule, dict), f"Invalid quality rule for {metric}.")
            require(metric in actual and metric not in assessed, f"Unknown or duplicate quality metric: {metric}.")
            assessed.add(metric)
            value = actual[metric]
            baseline, tolerance, direction = rule.get("v11"), rule.get("tolerance"), rule.get("direction")
            require(all(type(x) in (int, float) and isfinite(x) for x in (value, baseline, tolerance))
                    and tolerance >= 0, f"Invalid quality values for {metric}.")
            lower, upper = baseline - tolerance, baseline + tolerance
            passes = {"minimum": value >= lower, "maximum": value <= upper,
                      "within": lower <= value <= upper}
            require(isinstance(direction, str) and direction in passes, f"Invalid quality direction for {metric}.")
            require(passes[direction], f"{criterion}: {metric} measured {value:.6g}. "
                    f"V11 {baseline:.6g}, {direction} tolerance {tolerance:.6g}.")
    require(assessed == set(actual), "V11 floor must evaluate every exported measurement.")


def quality_floor_for(release):
    """Return (floor key, release label) for a catalog release.

    Never regress: the V16 floor is the minimum for catalog v15 and every
    later release until a newer floor is deliberately registered here with
    its own contract and tests. V11, V13 and V15 floors stay unchanged.
    """
    version = release_version(release)
    if version >= 17:
        return "quality_floor_v17", V17_FLOOR_RELEASE
    if version >= 15:
        return "quality_floor_v16", V16_FLOOR_RELEASE
    if version >= 14:
        return "quality_floor_v15", V15_FLOOR_RELEASE
    if version >= 13:
        return "quality_floor_v13", V13_RELEASE
    return "quality_floor", REFERENCE_RELEASE


def check_quality_floor(root, asset_bytes, actual, release=None, *, capturing=False):
    from profile_release import catalog

    review = json.loads((root / ARTWORK_REVIEW).read_text(encoding="utf-8"))
    key, expected_release = quality_floor_for(release)
    floor = review.get(key)
    require(isinstance(floor, dict) and floor.get("release") == expected_release
            and floor.get("phone_width_px") == PHONE_WIDTH
            and floor.get("review_scale") == {"0": "regression", "1": "matches_v11", "2": "improves_v11"},
            f"Use the pinned {expected_release} quality floor.")
    if key == "quality_floor_v17":
        import verify_v17_visuals as v17
        require(floor.get("shape_gates") == {
            "ambient": v17.AMBIENT_GATE, "bank": v17.BANK_GATE,
            "orb": v17.ORB_GATE, "mask": v17.MASK_GATE},
            "Use the pinned V17 shape gates.")
        require(floor.get("non_rigid_gates") == {
            "min_derotated_residual": v17.MIN_DEROTATED_RESIDUAL,
            "max_net_spin_rad": v17.MAX_NET_SPIN_RAD,
            "max_phase_range_rad": v17.MAX_PHASE_RANGE_RAD,
            "min_independent_phase_rates": v17.MIN_INDEPENDENT_PHASE_RATES},
            "Use the pinned V17 non-rigid rotation gates.")
    check_quality_measurements(floor.get("criteria"), actual)
    digests = {path: sha256(content).hexdigest() for path, content in asset_bytes.items()}
    reference_files = catalog(root)["versions"][REFERENCE_RELEASE]["files"]
    matches_reference = all(reference_files.get(path) == digest for path, digest in digests.items())
    if not capturing and release in (None, REFERENCE_RELEASE) and matches_reference:
        return None
    require(not matches_reference, "Use the V11 restore command to select the unchanged V11 artwork.")
    evidence = (review.get("candidate_evaluation") if release is None or capturing else
                catalog(root)["versions"][release].get("quality_evaluation"))
    require(isinstance(evidence, dict) and evidence.get("baseline") == REFERENCE_RELEASE
            and evidence.get("sha256") == digests,
            "Bind the candidate evaluation to V11 and the exact delivered artwork hashes.")
    assessments = evidence.get("criteria", {})
    require(isinstance(assessments, dict) and set(assessments) == set(ARTWORK_CRITERIA),
            "Record a reviewed verdict for every V11 criterion.")
    for name, assessment in assessments.items():
        require(isinstance(assessment, dict)
                and type(assessment.get("score")) is int and assessment["score"] in (1, 2)
                and isinstance(assessment.get("evidence"), str) and assessment["evidence"].strip(),
                f"{name} needs evidence that the candidate matches or improves on V11.")
    require(any(item["score"] == 2 for item in assessments.values()),
            "Identify at least one visible improvement over V11 for new artwork.")
    return evidence


def check_review(review, release_bytes):
    """Keep visual inspection tied to the exact renderer and delivered pixels."""
    require(isinstance(review, dict) and review.get("version") == 1,
            "Use the visual review record described in assets/profile-artwork.md.")
    notes = review.get("observations")
    require(isinstance(notes, dict) and set(notes) == set(ARTWORK_CRITERIA) and
            all(isinstance(note, str) and note.strip() for note in notes.values()),
            "Record every visual observation in " + ARTWORK_REVIEW + ".")
    digests = review.get("sha256")
    require(isinstance(digests, dict) and set(digests) == set(release_bytes),
            "The visual review must cover the banner, all six animated or still files and the renderer.")
    for path, content in release_bytes.items():
        require(digests[path] == sha256(content).hexdigest(),
                f"{path} differs from the reviewed version. See assets/profile-artwork.md.")


def verify_public(expected_images, asset_bytes, invitation=None):
    live_source = read_url(PROFILE).decode("utf-8")
    expected_headline = headline_in((Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8"), False)
    require(headline_in(live_source, True) == expected_headline,
            "Public profile brand headline differs from the reviewed README.")
    actual = checked_images(live_source, live=True, invitation=invitation,
                            nexus=expected_images[PULSE][1] == NEXUS_ALT)
    for path, (src, alt) in actual.items():
        require(alt == expected_images[path][1], f"Public {path} alternative text is stale.")
        require(read_url(urljoin(PROFILE, src)) == asset_bytes[path],
                f"Public {path} bytes differ from this checkout.")


def verify_archived_public(blocks, name, archive_files, invitation=None):
    from profile_release import archive_prefix

    live_source = read_url(PROFILE).decode("utf-8")
    expected_headline = headline_in((Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8"), False)
    require(headline_in(live_source, True) == expected_headline,
            "Public archived profile brand headline differs from the reviewed README.")
    actual = ProfileImages(live_source, True, milestones_for(live_source, expected_headline))
    expected = [(slot, ProfileImages(block, False).images[0])
                for slot, group in blocks.items() for block in group]
    require(len(actual.images) == len(expected), "Public profile has the wrong archived layout.")
    for (slot, (_, artwork, stills)), (position, image, sources) in zip(expected, actual.images):
        require(image.get("alt") == artwork.get("alt") and image.get("width") == "100%"
                and "height" not in image and "hidden" not in image, "Archived artwork presentation changed.")
        require(len(sources or []) == len(stills or []), "Archived reduced-motion sources changed.")
        files = [(image.get("src"), artwork["src"])]
        for (_, actual_source), (_, source) in zip(sources or [], stills or []):
            require(actual_source.get("media") == source.get("media"), "Archived media query changed.")
            files.append((actual_source.get("srcset"), source["srcset"]))
        if slot in ("after_intro", "before_work"):
            marker = actual.milestones[2] if slot == "after_intro" else MILESTONES[3]
            next_section = actual.positions[marker]
            require(len(next_section) == 1 and position < next_section[0] and
                    not any(position < p < next_section[0] for p, _ in actual.body_text),
                    "Public archived artwork moved away from its text break.")
        elif slot == "top":
            require(all(position < p for p, _ in actual.body_text),
                    "Public archived artwork moved away from the top of the README.")
        else:
            if artwork.get("alt") == NEXUS_ALT:
                check_nexus_link(actual, position, image.get("alt"))
            check_footer_text(actual, position, invitation)
        prefix = archive_prefix(name)
        for src, expected_path in files:
            url = asset_url(src or "", expected_path, True)
            content_path = expected_path.removeprefix(prefix + "/")
            require(read_url(urljoin(PROFILE, url)) == archive_files[content_path],
                    f"Public {expected_path} differs from the archived release.")
    if not blocks["bottom"] and invitation is not None:
        # Early expressions have no closing GIF. Their invitation still ends the README.
        require(actual.paragraphs, "The public repository invitation is missing.")
        check_footer_text(actual, actual.paragraphs[-1], invitation)


def main():
    from profile_release import current_version

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Also verify the public GitHub profile.")
    mode.add_argument("--measure", choices=("active", "working"),
                      help="Print the selected artwork measurements as JSON.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    try:
        if args.measure == "working":
            from profile_release import catalog as load_catalog
            active = load_catalog(root)["active"]["id"]
            artwork = {path: (root / path).read_bytes() for path in working_assets(root)}
            check_artwork(artwork, nexus=True, report=False, release=active)
            print(json.dumps(check_motion_pixels(artwork, nexus=True, release=active),
                             indent=2, sort_keys=True))
            return
        selected, blocks, files = current_version(root, os.getenv("PROFILE_RELEASE_BASE") or None)
        readme = (root / "README.md").read_text(encoding="utf-8")
        match = FOOTER_INVITATION.search(readme)
        invitation = match.group() if match else None
        nexus = bool(NEXUS_MEDIA.search(readme))
        measurements = None
        if not selected["archive"]:
            expected = checked_images(readme)
            asset_bytes = {path: (root / path).read_bytes() for path in working_assets(root)}
            check_artwork(asset_bytes, nexus=nexus, report=not args.measure, release=selected["id"])
            measurements = check_motion_pixels(asset_bytes, nexus=nexus, release=selected["id"])
            review = json.loads((root / ARTWORK_REVIEW).read_text(encoding="utf-8"))
            check_review(review, {**asset_bytes, RENDERER: (root / RENDERER).read_bytes()})
        else:
            asset_bytes = {path: data for path, data in files.items() if path != "README.md"}
            if nexus:
                check_artwork(asset_bytes, nexus=True, report=not args.measure, release=selected["id"])
                measurements = check_motion_pixels(asset_bytes, nexus=True, release=selected["id"])
        if int(selected["id"][1:]) >= int(REFERENCE_RELEASE[1:]):
            require(measurements is not None and nexus, "The quality floor requires all three scenes.")
            check_quality_floor(root, asset_bytes, measurements, selected["id"])
        if args.measure:
            require(measurements is not None, "The active legacy release has no comparable measurements.")
            print(json.dumps(measurements, indent=2, sort_keys=True))
            return
        print(f"PASS active profile version: {selected['id']}")
        if args.live:
            for attempt in range(3):
                try:
                    if selected["archive"]:
                        verify_archived_public(blocks, selected["id"], files, invitation)
                    else:
                        verify_public(expected, asset_bytes, invitation)
                    break
                except (ValueError, OSError) as error:
                    if attempt == 2:
                        raise
                    print(f"Public profile check attempt {attempt + 1}: {error}", flush=True)
                    time.sleep(4)
            print(f"PASS public profile: {PROFILE}")
            for path, content in asset_bytes.items():
                print(f"{path} SHA-256 {sha256(content).hexdigest()}")
    except (ValueError, OSError) as error:
        parser.exit(1, f"FAIL: {error}\n")


if __name__ == "__main__":
    main()

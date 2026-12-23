#!/usr/bin/env python3
"""Deterministic V17 natural-geometry cloud, orb, and mask owner.

V17 starts from the accepted V16 geometry in profile_cloud_motion.py. It keeps
the accepted orb centers, cloud blob paths, text clear box, and 55-frame loop,
and adds the natural-geometry transforms required by
docs/profile-v17-natural-geometry-spec.md:

- irregular ambient mist patches (no perfect circles);
- multi-harmonic cloud bank shapes with an extra diffusion veil layer;
- non-rigid orb light knots with several independent harmonic phase rates;
- irregular cloud-light, containment-mask, and near-protection fields.

The renderer and verifier both call this module. This file does not render,
publish, or authorize any release change. Accepted V16 bytes and floor records
stay untouched.
"""
import math
import random

import profile_cloud_motion as base

STRIPS = base.STRIPS
FRAMES = base.FRAMES
FRAME_MS = base.FRAME_MS
TARGET_WIDTH = base.TARGET_WIDTH
BASE_WIDTH = base.BASE_WIDTH
SCALE = base.SCALE
ORB_HALO_BASE = base.ORB_HALO_BASE
ORB_CORE_BASE = 1.8  # matches render_profile_motion.ORB_CORE_BASE
HALO_MULTIPLIER = base.HALO_MULTIPLIER
CLOUD_CORE_MIN = base.CLOUD_CORE_MIN
MAX_LOBE_LAG_BASE = base.MAX_LOBE_LAG_BASE
MIN_LAYER_OPACITY = base.MIN_LAYER_OPACITY
BLOBS = base.BLOBS
ORBS = base.ORBS
TEXT_CLEAR = base.TEXT_CLEAR
blob_state = base.blob_state
orb_center = base.orb_center
orb_state = base.orb_state
halo_radius = base.halo_radius

STRIP_CODE = {"descent": 0, "resume": 1, "pulse": 2}
BASE_LAYER_ORDER = ("far", "mid", "near")
# Draw order: far behind mid behind veil behind near. The veil sits in front
# of the orb halos and behind the near wisps, matching the V17 specification.
LAYER_ORDER = ("far", "mid", "veil", "near")

# V17 layer specs. The far, mid, and near values carry the accepted V16
# character; the extra veil layer has its own seed, scale, opacity, mix,
# drift, and radii so it is never a copy of another layer.
LAYERS = {
    "far": {
        "draw_order": 0,
        "seed": 101,
        "scale": 38.0,
        "opacity": 0.20,
        "color_mix": (0.35, 0.65),
        "drift_radius": (0.35, 0.28),
        "drift_cycles": 1,
        "phase": 0.0,
        "radii": (18.0, 15.0),
    },
    "mid": {
        "draw_order": 1,
        "seed": 211,
        "scale": 24.0,
        "opacity": 0.34,
        "color_mix": (0.55, 0.45),
        "drift_radius": (0.85, 0.68),
        "drift_cycles": 1,
        "phase": 1.1,
        "radii": (14.0, 12.0),
    },
    "veil": {
        "draw_order": 2,
        "seed": 419,
        "scale": 11.0,
        "opacity": 0.26,
        "color_mix": (0.62, 0.38),
        "drift_radius": (1.25, 1.0),
        "drift_cycles": 1,
        "phase": 1.7,
        "radii": (12.5, 11.0),
    },
    "near": {
        "draw_order": 3,
        "seed": 307,
        "scale": 14.0,
        "opacity": 0.46,
        "color_mix": (0.70, 0.30),
        "drift_radius": (1.65, 1.32),
        "drift_cycles": 1,
        "phase": 2.3,
        "radii": (11.0, 10.0),
    },
}

# Constant base-pixel offsets from the orb center for each bound lobe. The
# four V16 entries stay exact; veil adds a distinct small offset set.
LOBE_OFFSETS = {
    "far": base.LOBE_OFFSETS["far"],
    "mid": base.LOBE_OFFSETS["mid"],
    "veil": ((1.0, 1.2), (-1.4, 1.0), (1.1, -1.3), (-1.2, -1.0)),
    "near": base.LOBE_OFFSETS["near"],
}

# Ambient mist patches keep V16 placement bounds, count, and opacity, but use
# irregular multi-harmonic contours instead of _stamp_dome circles.
FAR_MIST = {
    "descent": (6, 16.0, 28.0),
    "resume": (7, 18.0, 32.0),
    "pulse": (5, 16.0, 26.0),
}
FAR_MIST_ALPHA = {
    "descent": 0.30,
    "resume": 0.34,
    "pulse": 0.26,
}
AMBIENT_HARMONICS = (2, 3, 5, 7, 11)
AMBIENT_HARMONIC_WEIGHTS = {2: 0.08, 3: 0.22, 5: 0.16, 7: 0.12, 11: 0.07}

# Cloud-bank shape: richer than V16's two low-order harmonics and visibly
# non-circular on mid, veil, and near banks.
BANK_HARMONIC = {"far": 0.16, "mid": 0.14, "veil": 0.155, "near": 0.125}
BANK_HARMONIC_ORDERS = (2, 3, 5, 7, 11)
BANK_HARMONIC_WEIGHTS = {2: 0.28, 3: 0.52, 5: 0.48, 7: 0.34, 11: 0.20}
BANK_SATELLITE_COUNT = {"far": 5, "mid": 4, "veil": 3, "near": 3}
BANK_SATELLITE_DIST = {
    "far": (0.26, 0.96),
    "mid": (0.22, 0.82),
    "veil": (0.25, 0.88),
    "near": (0.22, 0.78),
}
BANK_SATELLITE_RADIUS = {
    "far": (0.30, 0.66),
    "mid": (0.28, 0.62),
    "veil": (0.30, 0.64),
    "near": (0.28, 0.58),
}
BANK_SATELLITE_ASPECT = (0.62, 1.36)

# Orb shape: five unequal angular harmonics driven by separate bounded phase
# motions. No single full-turn rotation is applied to the whole knot.
ORB_HARMONIC_ORDERS = (2, 3, 4, 5, 7, 11)
ORB_HARMONIC_WEIGHTS = {2: 0.18, 3: 0.16, 4: 0.14, 5: 0.12, 7: 0.09, 11: 0.055}
ORB_CORE_WARP_STRENGTH = 0.55
ORB_HALO_WARP_STRENGTH = 0.74
NEAR_PROTECT_RADIUS = ORB_CORE_BASE * 1.15


def layers_for(layers=None):
    return LAYERS if layers is None else layers


def offsets_for(offsets=None):
    return LOBE_OFFSETS if offsets is None else offsets


def ordered_layers(layers=None):
    selected = layers_for(layers)
    return tuple(sorted(selected, key=lambda name: (selected[name].get("draw_order", 0), name)))


def drift_raw(layer, strip, phase, layers=None):
    """Return the raw periodic drift vector for one V17 layer."""
    spec = layers_for(layers)[layer]
    ax, ay = spec["drift_radius"]
    cycles = spec["drift_cycles"]
    theta = 2 * math.pi * cycles * phase + spec.get("phase", 0.0)
    return (ax * math.cos(theta), ay * math.sin(theta))


def drift_offset(layer, strip, phase, layers=None):
    """Return layer drift relative to frame 0, so frame 0 has zero offset."""
    raw = drift_raw(layer, strip, phase, layers)
    start = drift_raw(layer, strip, 0.0, layers)
    return (raw[0] - start[0], raw[1] - start[1])


def drift_speed(layer, layers=None, frames=FRAMES):
    """Return the drift path length in base pixels per 55-frame loop."""
    points = [drift_offset(layer, "descent", frame / frames, layers)
              for frame in range(frames + 1)]
    return sum(math.hypot(b[0] - a[0], b[1] - a[1])
               for a, b in zip(points, points[1:]))


def lobe_offset(layer, orb_index, offsets=None):
    table = offsets_for(offsets)[layer]
    return table[orb_index % len(table)]


def lobe_center(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Return the full expected bound lobe center, including layer drift."""
    x, y = orb_center(strip, orb_index, phase)
    ox, oy = lobe_offset(layer, orb_index, offsets)
    dx, dy = drift_offset(layer, strip, phase, layers)
    return (x + ox + dx, y + oy + dy)


def measured_lobe_center(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Return the deterministic lobe center the V17 verifier measures."""
    return lobe_center(strip, layer, orb_index, phase, layers, offsets)


def _normalized_harmonic_sum(theta, terms):
    total = sum(abs(weight) for _order, weight, _phase in terms) or 1.0
    return sum(weight * math.sin(order * theta + value)
               for order, weight, value in terms) / total


def ambient_patches(strip, seed=7):
    """Return deterministic irregular ambient mist descriptors for one strip.

    Positions stay inside the V16 layout bounds and avoid the pulse text box.
    Each patch stores a loop-safe phase seed and an elliptical aspect/angle.
    """
    count, ra0, ra1 = FAR_MIST[strip]
    bh = {"descent": 158.0, "resume": 212.0, "pulse": 158.0}[strip]
    box = TEXT_CLEAR.get(strip)
    rng = random.Random(seed * 313 + STRIP_CODE[strip] * 71 + 29)
    patches = []
    attempts = 0
    while len(patches) < count and attempts < 100:
        attempts += 1
        ax = rng.uniform(14.0, 466.0)
        ay = rng.uniform(14.0, bh - 10.0)
        rr = rng.uniform(ra0, ra1)
        if box is not None:
            if (ax + rr > box[0] - 4 and ax - rr < box[2] + 4
                    and ay + rr > box[1] - 4 and ay - rr < box[3] + 4):
                continue
        patches.append({
            "x": ax,
            "y": ay,
            "r": rr,
            "phase_seed": rng.uniform(0.0, 2.0 * math.pi),
            "aspect": rng.uniform(0.82, 1.22),
            "angle": rng.uniform(0.0, math.pi),
        })
    return tuple(patches)


def ambient_radius_factor(theta, patch):
    """Return the irregular radius multiplier for one ambient mist patch."""
    phase_seed = patch["phase_seed"]
    terms = (
        (2, AMBIENT_HARMONIC_WEIGHTS[2], 0.7 * phase_seed + 0.4),
        (3, AMBIENT_HARMONIC_WEIGHTS[3], phase_seed),
        (5, AMBIENT_HARMONIC_WEIGHTS[5], 1.3 * phase_seed + 0.8),
        (7, AMBIENT_HARMONIC_WEIGHTS[7], -0.7 * phase_seed + 1.4),
        (11, AMBIENT_HARMONIC_WEIGHTS[11], 2.1 * phase_seed + 0.3),
    )
    value = 1.0 + _normalized_harmonic_sum(theta, terms)
    return max(0.42, value)


def bank_radius_factor(theta, layer, phase, seed=0.0, scale=1.0):
    """Return the irregular radius multiplier for one V17 cloud bank."""
    tw = 2.0 * math.pi * phase
    harm = BANK_HARMONIC.get(layer, 0.14) * scale
    terms = (
        (2, BANK_HARMONIC_WEIGHTS[2], 0.45 * math.sin(tw + 0.7 * seed)),
        (3, BANK_HARMONIC_WEIGHTS[3], -0.40 * math.sin(tw + 1.1 * seed + 0.4)),
        (5, BANK_HARMONIC_WEIGHTS[5], 0.55 * math.sin(2.0 * tw + 1.7 * seed + 0.9)),
        (7, BANK_HARMONIC_WEIGHTS[7], -0.45 * math.sin(tw + 2.3 * seed + 1.4)),
        (11, BANK_HARMONIC_WEIGHTS[11], 0.50 * math.sin(2.0 * tw + 0.9 * seed + 2.1)),
    )
    value = 1.0 + harm * _normalized_harmonic_sum(theta, terms)
    return max(0.30, value)


def lobe_radius_factor(theta, layer, strip, orb_index, phase, layers=None):
    """Return the irregular contour multiplier for a bound cloud lobe."""
    seed = orb_index * 0.9 + STRIP_CODE[strip] * 0.37 + 0.11
    return bank_radius_factor(theta, layer, phase, seed, scale=1.0)


def _orb_phase_terms(strip, orb_index, phase, channel):
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 1.37 + orb_index * 2.11
    pulse_gain = 0.62 if strip == "pulse" else 1.0
    shift = 0.7 if channel == "halo" else 0.0
    # Every phase term is a bounded periodic sum. Different terms use
    # different time frequencies, so the shape churns without a single rigid
    # rotation angle.
    terms = (
        (2, ORB_HARMONIC_WEIGHTS[2], pulse_gain * (
            0.60 * math.sin(tw + 0.8 * seed + shift)
            + 0.22 * math.sin(2.0 * tw + 1.1 * seed))),
        (3, ORB_HARMONIC_WEIGHTS[3], -pulse_gain * (
            0.50 * math.sin(tw + 1.3 * seed + 0.5 + shift)
            - 0.28 * math.sin(3.0 * tw + 0.6 * seed))),
        (4, ORB_HARMONIC_WEIGHTS[4], pulse_gain * (
            0.65 * math.sin(2.0 * tw + 1.7 * seed + 0.9 + shift)
            + 0.18 * math.sin(tw + 0.4 * seed))),
        (5, ORB_HARMONIC_WEIGHTS[5], -pulse_gain * (
            0.55 * math.sin(tw + 2.1 * seed + 1.3 + shift)
            + 0.22 * math.sin(4.0 * tw + 0.9 * seed))),
        (7, ORB_HARMONIC_WEIGHTS[7], pulse_gain * (
            0.70 * math.sin(2.0 * tw + 1.2 * seed + 2.0 + shift)
            + 0.20 * math.sin(3.0 * tw + 0.5 * seed))),
        (11, ORB_HARMONIC_WEIGHTS[11], pulse_gain * (
            0.58 * math.sin(-tw + 1.9 * seed + 0.6 + shift)
            + 0.24 * math.sin(-2.0 * tw + 0.5 * seed))),
    )
    return terms


def orb_harmonic_terms(strip, orb_index, phase, channel="core"):
    """Return (order, weight, phase) terms for one orb shape channel."""
    return _orb_phase_terms(strip, orb_index, phase, channel)


def orb_radius_factor(theta, strip, orb_index, phase, channel="core"):
    """Return the irregular radius multiplier for an orb core or halo."""
    terms = _orb_phase_terms(strip, orb_index, phase, channel)
    strength = ORB_CORE_WARP_STRENGTH if channel == "core" else ORB_HALO_WARP_STRENGTH
    value = 1.0 + strength * _normalized_harmonic_sum(theta, terms)
    return max(0.22, value)


def orb_ellipse(strip, orb_index, phase):
    """Return the slowly evolving aspect and orientation of an orb knot."""
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 1.37 + orb_index * 2.11
    pulse_gain = 0.62 if strip == "pulse" else 1.0
    aspect = 1.0 + pulse_gain * (
        0.32 * math.sin(tw + 0.9 * seed)
        + 0.14 * math.sin(2.0 * tw + 1.7 * seed))
    angle = pulse_gain * (
        0.85 * math.sin(tw + 1.2 * seed)
        + 0.40 * math.sin(2.0 * tw + 0.6 * seed + 0.8))
    return max(0.55, aspect), angle


def spark_state(strip, orb_index, phase):
    """Return the wandering elongated spark state in base pixels."""
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 1.37 + orb_index * 2.11
    tone = ORBS[strip][orb_index][6]
    pulse_gain = 0.62 if strip == "pulse" else 1.0
    phi = pulse_gain * (
        0.78 * math.sin(tw + 0.8 * seed)
        + 0.34 * math.sin(2.0 * tw + 1.4 * seed + 0.5))
    sx = 0.46 * math.cos(phi) + 0.10 * math.sin(2.0 * tw + 0.5 * seed)
    sy = 0.33 * math.sin(phi) + 0.09 * math.cos(tw + 1.1 * seed)
    orientation = pulse_gain * (
        1.05 * math.sin(tw + 0.7 * seed)
        + 0.55 * math.cos(2.0 * tw + 1.3 * seed)
        + (0.55 if tone else 0.0))
    length = 0.58 + 0.16 * math.sin(2.0 * tw + 0.4 * seed)
    width = 0.22 + 0.05 * math.cos(tw + 0.9 * seed)
    return sx, sy, orientation, length, width


def orb_light_breath(strip, orb_index, phase):
    """Return a non-shape brightness modulation for an orb."""
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 1.37 + orb_index * 2.11
    pulse_gain = 0.62 if strip == "pulse" else 1.0
    return 0.72 + pulse_gain * 0.24 * math.sin(2.0 * tw + 0.7 * seed)


def near_protect_factor(theta, strip, orb_index, phase):
    """Return the irregular near-layer protection multiplier."""
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 1.13 + orb_index * 1.7 + 0.3
    value = (1.0
             + 0.28 * math.sin(3.0 * theta + tw + seed)
             + 0.18 * math.sin(5.0 * theta - 2.0 * tw + 1.3 * seed + 0.6)
             + 0.11 * math.sin(7.0 * theta + 2.0 * tw + 2.0 * seed + 1.2))
    return max(0.45, value)


def cloud_light_factor(theta, strip, orb_index, phase):
    """Return the irregular mid-layer cloud-light contour multiplier."""
    tw = 2.0 * math.pi * phase
    seed = STRIP_CODE[strip] * 0.93 + orb_index * 1.9 + 0.8
    value = (1.0
             + 0.26 * math.sin(3.0 * theta + tw + seed)
             + 0.17 * math.sin(5.0 * theta - 2.0 * tw + 1.4 * seed + 0.6)
             + 0.10 * math.sin(7.0 * theta + tw + 2.0 * seed + 1.0))
    return max(0.40, value)

#!/usr/bin/env python3
"""Deterministic V16 cloud-layer and orb-path owner.

The geometry uses the 480 px base coordinates of the accepted V15 strips.
A future V16 renderer and the verifier must call this module so the cloud
layers, orb paths, drift, and containment checks use one source. This module
does not render images, change V15 bytes, or authorize a release.
"""
import math

STRIPS = ("descent", "resume", "pulse")
FRAMES = 55
FRAME_MS = 50
TARGET_WIDTH = 2048
BASE_WIDTH = 480
SCALE = TARGET_WIDTH / BASE_WIDTH
ORB_HALO_BASE = 4.6
HALO_MULTIPLIER = 1.25
CLOUD_CORE_MIN = 0.20
MAX_LOBE_LAG_BASE = 2.0
MIN_LAYER_OPACITY = 0.10
LAYER_ORDER = ("far", "mid", "near")

# Accepted V15 orb and cloud-blob geometry, in 480 px base coordinates.
BLOBS = {
    "descent": [
        (150, 55, 70, 42, 5, 3, 0.10), (300, 95, 66, 38, 4, 3, 1.20),
        (105, 115, 54, 36, 4, 2, 2.40), (240, 138, 58, 30, 5, 2, 3.10),
    ],
    "resume": [
        (165, 65, 66, 52, 5, 4, 0.20), (340, 150, 62, 48, 5, 3, 1.40),
        (255, 45, 58, 36, 4, 3, 2.60), (408, 100, 50, 44, 4, 3, 3.50),
        (82, 160, 48, 44, 4, 3, 4.10),
    ],
    "pulse": [
        (45, 56, 40, 40, 3, 3, 0.30), (435, 58, 40, 40, 3, 3, 1.60),
        (52, 112, 36, 34, 3, 2, 2.90), (428, 112, 36, 34, 3, 2, 4.00),
    ],
}
ORBS = {
    "descent": [
        (0, 12, 3, 2.0, 1.2, 0.0, 0), (1, -10, 4, 1.8, 1.4, 1.7, 1),
        (2, 8, -5, 1.5, 1.1, 3.1, 0), (3, -6, 2, 1.6, 1.0, 4.4, 1),
    ],
    "resume": [
        (0, 10, 4, 2.0, 1.5, 0.2, 0), (1, -8, -4, 2.0, 1.3, 1.4, 1),
        (2, 6, 3, 1.7, 1.2, 2.7, 0), (3, -5, 4, 1.8, 1.2, 3.8, 1),
    ],
    "pulse": [
        (0, 3, 4, 1.4, 1.2, 0.0, 0), (1, -3, 4, 1.4, 1.2, 1.6, 1),
        (2, 3, -3, 1.2, 1.0, 3.0, 0), (3, -3, -3, 1.2, 1.0, 4.2, 1),
    ],
}
TEXT_CLEAR = {"pulse": (0.18 * 480, 0.22 * 158, 0.82 * 480, 0.78 * 158)}

# Each layer has its own seed, scale, opacity, color mix, drift, radii, and
# draw order. Drift is periodic over the 55-frame loop and increases with depth.
LAYERS = {
    "far": {
        "draw_order": 0,
        "seed": 101,
        "scale": 38.0,
        "opacity": 0.20,
        "color_mix": (0.35, 0.65),
        "drift_radius": (1.0, 0.8),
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
        "drift_radius": (2.5, 2.0),
        "drift_cycles": 1,
        "phase": 1.1,
        "radii": (14.0, 12.0),
    },
    "near": {
        "draw_order": 2,
        "seed": 307,
        "scale": 14.0,
        "opacity": 0.46,
        "color_mix": (0.70, 0.30),
        "drift_radius": (4.0, 3.0),
        "drift_cycles": 1,
        "phase": 2.3,
        "radii": (11.0, 10.0),
    },
}

# Constant base-pixel offsets from the orb center for each orb's bound lobe.
LOBE_OFFSETS = {
    "far": ((4.0, 0.0), (-4.0, 0.0), (3.0, 1.5), (-3.0, -1.5)),
    "mid": ((0.0, 0.0), (-1.0, 1.0), (1.0, -1.0), (-1.0, -1.0)),
    "near": ((-2.0, 1.0), (2.0, -1.0), (-1.0, -1.0), (1.5, 1.0)),
}


def layers_for(layers=None):
    return LAYERS if layers is None else layers


def offsets_for(offsets=None):
    return LOBE_OFFSETS if offsets is None else offsets


def blob_state(strip, blob_index, phase):
    """Return the moving blob center and radii in base pixels."""
    cx, cy, rx, ry, dx, dy, ph = BLOBS[strip][blob_index]
    return (cx + dx * math.sin(2 * math.pi * phase + ph),
            cy + dy * math.cos(2 * math.pi * phase + ph), rx, ry)


def orb_center(strip, orb_index, phase):
    """Return the periodic orb center in base pixels."""
    bi, ox, oy, ax, ay, ph, _tone = ORBS[strip][orb_index]
    cx, cy, _rx, _ry = blob_state(strip, bi, phase)
    return (cx + ox + ax * math.cos(2 * math.pi * phase + ph),
            cy + oy + ay * math.sin(2 * math.pi * phase + ph))


def orb_state(strip, orb_index, phase):
    """Return the orb center and tone."""
    x, y = orb_center(strip, orb_index, phase)
    return (x, y, ORBS[strip][orb_index][6])


def drift_raw(layer, strip, phase, layers=None):
    """Return the raw periodic drift vector for one layer."""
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
    """Return the constant lobe offset for one layer and orb."""
    table = offsets_for(offsets)[layer]
    return table[orb_index % len(table)]


def lobe_center(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Return the full expected lobe center, including the layer drift term."""
    x, y = orb_center(strip, orb_index, phase)
    ox, oy = lobe_offset(layer, orb_index, offsets)
    dx, dy = drift_offset(layer, strip, phase, layers)
    return (x + ox + dx, y + oy + dy)


def measured_lobe_center(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Return the deterministic lobe center a renderer must measure.

    Tests can replace this function with a callback that returns a wrong or
    drifted center. The verifier compares that value with lobe_center().
    """
    return lobe_center(strip, layer, orb_index, phase, layers, offsets)


def halo_radius():
    return HALO_MULTIPLIER * ORB_HALO_BASE


def halo_points(strip, orb_index, phase, samples=24):
    """Return sample points on the full orb halo circle."""
    x, y = orb_center(strip, orb_index, phase)
    radius = halo_radius()
    return [(x + radius * math.cos(2 * math.pi * k / samples),
             y + radius * math.sin(2 * math.pi * k / samples))
            for k in range(samples)]




def lobe_field_samples(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Return weighted samples for one rendered cloud lobe field.

    The samples are centered on lobe_center(), so measuring their centroid
    uses the rendered field rather than the owner geometry directly.
    """
    from math import ceil
    selected = layers_for(layers)
    cx, cy = lobe_center(strip, layer, orb_index, phase, selected, offsets)
    rx, ry = selected[layer]["radii"]
    samples = []
    for iy in range(-ceil(ry), ceil(ry) + 1):
        for ix in range(-ceil(rx), ceil(rx) + 1):
            x = cx + ix
            y = cy + iy
            q = 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
            if q > 0:
                samples.append((x, y, q))
    return samples


def measure_lobe_center_from_field(samples):
    """Measure a lobe center as the centroid of rendered field samples."""
    if not samples:
        raise ValueError("a rendered cloud field must contain samples")
    weight = math.fsum(sample[2] for sample in samples)
    if weight <= 0:
        raise ValueError("a rendered cloud field must have positive weight")
    x = math.fsum(sample[0] * sample[2] for sample in samples) / weight
    y = math.fsum(sample[1] * sample[2] for sample in samples) / weight
    return (x, y)


def layer_visibility_from_field(samples):
    """Return the measured visibility of a rendered cloud field."""
    return sum(sample[2] for sample in samples)


def measured_lobe_center(strip, layer, orb_index, phase, layers=None, offsets=None):
    """Measure the lobe center from the rendered field for this owner lobe."""
    return measure_lobe_center_from_field(
        lobe_field_samples(strip, layer, orb_index, phase, layers, offsets))

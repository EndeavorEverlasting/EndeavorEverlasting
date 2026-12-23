#!/usr/bin/env python3
"""Render private V17 natural-geometry candidate strips.

V17 keeps the accepted V16 identity and cadence. It adds irregular ambient
mist, richer cloud-bank contours, an extra diffusion veil layer, non-rigid
orb light knots, and irregular glow, protection, and containment masks. All
geometry comes from profile_cloud_motion_v17.py. Accepted V16 renderers,
owners, bytes, and floor records are never changed.

Candidate GIF and PNG bytes must stay outside the public checkout. Nothing in
this module publishes art, edits the catalog, or changes a release.
"""
import argparse
import copy
import math
from pathlib import Path

import numpy as np

import profile_cloud_motion_v17 as cloud
import render_v16_strips as v16
from render_profile_motion import (
    ORB_CORE_BASE,
    V16_COLORS,
    V16_FRAMES,
    V16_K,
    V16_LEG,
    V16_TARGET_WIDTH,
    v16_bez,
    v16_draw_text,
    v16_fbm,
    v16_grade,
    v16_hero_blend,
)

CYAN_R = v16.CYAN_R
EMBER_R = v16.EMBER_R
CYAN = v16.CYAN
EMBER = v16.EMBER
WHITE = v16.WHITE
FIELD = v16.FIELD
FIELD_HI = v16.FIELD_HI

# Larger visual envelopes around the owner containment radii keep the V16
# cloud-bank depth while the deterministic boundaries use the V17 fields.
VISUAL_SCALE = {"far": 1.55, "mid": 1.22, "veil": 1.32, "near": 0.95}
SNAP_PX = 3.0
BANK_SNAP_PX = 2.0
STRIP_CLOUD_SCALE = {"descent": 0.94, "resume": 0.74, "pulse": 0.79}
STRIP_DARK = {"descent": 0.94, "resume": 0.65, "pulse": 0.38}
STRIP_COVER = {"descent": 1.0, "resume": 1.18, "pulse": 1.12}
STRIP_FAR_SCALE = {"descent": 1.0, "resume": 1.02, "pulse": 0.88}
FAR_MOTION_GAIN = {"descent": 1.0, "resume": 1.0, "pulse": 1.0}
BRIDGE_MOTION = 0.46
BANK_BRIDGE_DIST = 165.0
BANK_BRIDGE_WIDTH = {"far": 0.86, "mid": 0.76, "veil": 0.70, "near": 0.64}
BANK_SOFT = {"far": 0.040, "mid": 0.035, "veil": 0.045, "near": 0.035}
FAR_SOFT = {"descent": 0.045, "resume": 0.028, "pulse": 0.030}
BANK_SHELL = {"far": 0.13, "mid": 0.24, "veil": 0.34, "near": 0.24}
BANK_RIM_GAIN = {"far": 0.34, "mid": 0.88, "veil": 0.55, "near": 0.0}
LAYER_MOTION = {name: 1.0 for name in cloud.LAYER_ORDER}
SNAP_OFFSETS = copy.deepcopy(v16.SNAP_OFFSETS)
SNAP_OFFSETS["descent"]["veil"] = ((0.0, 0.0), (0.9, 0.6), (1.4, 1.1), (0.0, 0.0))
SNAP_OFFSETS["resume"]["veil"] = ((0.6, 0.0), (0.0, 0.9), (1.2, 0.4), (0.0, 0.0))
SNAP_OFFSETS["pulse"]["veil"] = ((0.4, 0.0), (0.0, 0.7), (1.0, 0.5), (0.0, 0.0))

SQUARE_LEG = V16_LEG


def _check_owner_alignment():
    assert cloud.FRAMES == V16_FRAMES == 55
    assert cloud.TARGET_WIDTH == V16_TARGET_WIDTH == 2048
    assert cloud.LAYER_ORDER == ("far", "mid", "veil", "near")


def _threshold_profile(terms, theta, total, floor):
    """Evaluate a normalized harmonic sum with numpy for field stamping."""
    value = np.zeros_like(theta, dtype=np.float32)
    for order, weight, phase in terms:
        value += weight * np.sin(order * theta + phase)
    return np.maximum(floor, 1.0 + value / total)


def _bank_factor_np(theta, layer, phase, seed, scale=1.0):
    """Numpy version of the V17 owner cloud-bank boundary field."""
    tw = 2.0 * math.pi * phase
    w = cloud.BANK_HARMONIC_WEIGHTS
    terms = (
        (2, w[2], 0.45 * math.sin(tw + 0.7 * seed)),
        (3, w[3], -0.40 * math.sin(tw + 1.1 * seed + 0.4)),
        (5, w[5], 0.55 * math.sin(2.0 * tw + 1.7 * seed + 0.9)),
        (7, w[7], -0.45 * math.sin(tw + 2.3 * seed + 1.4)),
        (11, w[11], 0.50 * math.sin(2.0 * tw + 0.9 * seed + 2.1)),
    )
    total = sum(abs(weight) for _order, weight, _phase in terms)
    harm = cloud.BANK_HARMONIC.get(layer, 0.14) * scale
    return _threshold_profile(terms, theta, total, 0.30) * harm + (1.0 - harm)


def _ambient_factor_np(theta, phase_seed):
    """Numpy version of the V17 owner ambient-mist boundary field."""
    w = cloud.AMBIENT_HARMONIC_WEIGHTS
    terms = (
        (2, w[2], 0.7 * phase_seed + 0.4),
        (3, w[3], phase_seed),
        (5, w[5], 1.3 * phase_seed + 0.8),
        (7, w[7], -0.7 * phase_seed + 1.4),
        (11, w[11], 2.1 * phase_seed + 0.3),
    )
    total = sum(abs(weight) for _order, weight, _phase in terms)
    return _threshold_profile(terms, theta, total, 0.42)


def _stamp_v17_blob(hgt, cx, cy, rx, ry, ang, amp, phase, strip, layer,
                    seed, scale=1.0):
    """Union one irregular V17 cloud lobe into a bank height field."""
    h, w = hgt.shape
    ext = max(rx, ry) * 1.75
    x0 = max(0, int(math.floor(cx - ext)))
    x1 = min(w, int(math.ceil(cx + ext)) + 1)
    y0 = max(0, int(math.floor(cy - ext)))
    y1 = min(h, int(math.ceil(cy + ext)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - cx
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] - cy
    ca, sa = math.cos(ang), math.sin(ang)
    u = (xs * ca + ys * sa) / rx
    v = (-xs * sa + ys * ca) / ry
    theta = np.arctan2(v, u)
    factor = _bank_factor_np(theta, layer, phase, seed, scale=scale)
    u = u / factor
    v = v / factor
    q = 1.0 - u * u - v * v
    if not np.any(q > 0):
        return
    d = (np.sqrt(np.clip(q, 0.0, None)) * amp).astype(np.float32)
    region = hgt[y0:y1, x0:x1]
    np.maximum(region, d, out=region)


def _stamp_v17_ambient(hgt, cx, cy, radius, patch):
    """Union one irregular, anisotropic ambient-mist sub-lobe."""
    h, w = hgt.shape
    aspect = max(0.55, float(patch["aspect"]))
    angle = float(patch["angle"])
    ext = radius * max(aspect, 1.0 / aspect) * 1.65
    x0 = max(0, int(math.floor(cx - ext)))
    x1 = min(w, int(math.ceil(cx + ext)) + 1)
    y0 = max(0, int(math.floor(cy - ext)))
    y1 = min(h, int(math.ceil(cy + ext)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = np.arange(x0, x1, dtype=np.float32)[None, :] - cx
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] - cy
    ca, sa = math.cos(angle), math.sin(angle)
    u = (xs * ca + ys * sa) / (radius * aspect)
    v = (-xs * sa + ys * ca) / radius
    theta = np.arctan2(v, u)
    factor = _ambient_factor_np(theta, patch["phase_seed"])
    u = u / factor
    v = v / factor
    q = 1.0 - u * u - v * v
    if not np.any(q > 0):
        return
    amp = min(1.05, max(0.55, (radius / (24.0 * V16_K)) ** 0.5))
    d = (np.sqrt(np.clip(q, 0.0, None)) * amp).astype(np.float32)
    region = hgt[y0:y1, x0:x1]
    np.maximum(region, d, out=region)


def _build_bank_layouts(strip, seed):
    """Build V17 per-layer bank clusters, bridges, and ambient mist."""
    strip_code = cloud.STRIP_CODE[strip]
    layouts = {}
    for layer in cloud.LAYER_ORDER:
        spec = cloud.LAYERS[layer]
        scale = VISUAL_SCALE[layer] * STRIP_CLOUD_SCALE[strip]
        if layer == "far":
            scale *= STRIP_FAR_SCALE[strip]
        rx_b = spec["radii"][0] * scale
        ry_b = spec["radii"][1] * scale
        orb_by_blob = {row[0]: oi for oi, row in enumerate(cloud.ORBS[strip])}
        banks = []
        mean_r = 0.5 * (rx_b + ry_b)
        n_sat = cloud.BANK_SATELLITE_COUNT[layer]
        for bi in range(len(cloud.BLOBS[strip])):
            rng = np.random.default_rng(
                seed * 1009 + spec["seed"] * 9176 + strip_code * 131 + bi * 37 + 11)
            ang0 = rng.uniform(0.0, 2.0 * math.pi)
            sats = []
            if layer == "far":
                def grow(dx, dy, rad, depth):
                    aspect = float(rng.uniform(*cloud.BANK_SATELLITE_ASPECT))
                    sats.append((dx / rx_b, dy / ry_b, rad / mean_r, aspect,
                                 rng.uniform(0.0, 2.0 * math.pi)))
                    if depth < 2:
                        for _ in range(int(rng.integers(2, 4))):
                            th = rng.uniform(-math.pi, math.pi)
                            rr = rad / v16.PHI ** rng.uniform(1.0, 1.6)
                            grow(dx + math.cos(th) * rad * 0.75,
                                 dy + math.sin(th) * rad * 0.75, rr, depth + 1)
                grow(0.0, 0.0, 0.80 * mean_r, 0)
            else:
                d0, d1 = cloud.BANK_SATELLITE_DIST[layer]
                r0, r1 = cloud.BANK_SATELLITE_RADIUS[layer]
                a0, a1 = cloud.BANK_SATELLITE_ASPECT
                for k in range(n_sat):
                    theta = 2.0 * math.pi * k / n_sat + ang0 + rng.normal(0.0, 0.34)
                    dist = rng.uniform(d0, d1)
                    rf = rng.uniform(r0, r1)
                    aspect = float(rng.uniform(a0, a1))
                    sats.append((math.cos(theta) * dist, math.sin(theta) * dist,
                                 rf, aspect, rng.uniform(0.0, 2.0 * math.pi)))
            banks.append({"bi": bi, "orb": orb_by_blob.get(bi),
                          "angle": ang0, "satellites": sats})

        anchors = []
        for bank in banks:
            if bank["orb"] is not None:
                anchors.append(cloud.lobe_center(strip, layer, bank["orb"], 0.0))
            else:
                bx0, by0, _brx, _bry = cloud.blob_state(strip, bank["bi"], 0.0)
                anchors.append((bx0, by0))

        tree = [0]
        edges = []
        while len(tree) < len(anchors):
            best = None
            for a in tree:
                for b in range(len(anchors)):
                    if b in tree:
                        continue
                    d = math.hypot(anchors[a][0] - anchors[b][0],
                                   anchors[a][1] - anchors[b][1])
                    if best is None or d < best[0]:
                        best = (d, a, b)
            edges.append((best[0], best[1], best[2]))
            tree.append(best[2])

        box = cloud.TEXT_CLEAR.get(strip)
        bridges = []
        if layer == "far":
            for dist, a, b in edges:
                if dist > BANK_BRIDGE_DIST or dist < 24.0:
                    continue
                ax, ay = anchors[a]
                bx, by = anchors[b]
                rng = np.random.default_rng(
                    seed * 2017 + spec["seed"] * 8111 + strip_code * 197 + a * 53 + b * 29)
                bend = rng.uniform(-0.07, 0.07) * dist
                rf_base = BANK_BRIDGE_WIDTH[layer]
                count = max(2, min(4, int(round(dist / max(1.0, 1.7 * mean_r)))))
                for k in range(1, count + 1):
                    t = (k + rng.uniform(-0.16, 0.16)) / (count + 1)
                    perp = (bend * math.sin(math.pi * t)
                            + rng.uniform(-0.34, 0.34) * mean_r)
                    rf = rng.uniform(0.76, 1.18) * rf_base
                    bridges.append((a, b, t, perp, rf,
                                    rng.uniform(0.0, 2.0 * math.pi)))
            if strip == "pulse":
                count, rf_scale = 8, 1.0
                rng = np.random.default_rng(
                    seed * 4111 + spec["seed"] * 733 + strip_code * 17 + 7)
                for k in range(1, count + 1):
                    t = (k + rng.uniform(-0.38, 0.38)) / (count + 1)
                    perp = -50.0 * math.sin(math.pi * t) + rng.uniform(-12.0, 14.0)
                    rf = rf_scale * rng.uniform(0.74, 1.34)
                    bridges.append((0, 1, t, perp, rf, rng.uniform(0.0, 2.0 * math.pi)))

        ambient = []
        if layer == "far":
            for patch in cloud.ambient_patches(strip):
                cx0 = patch["x"] * V16_K
                cy0 = patch["y"] * V16_K
                ambient.append((patch, (-cx0) % SNAP_PX, (-cy0) % SNAP_PX))

        K = V16_K
        anchor_px = []
        for bank in banks:
            if bank["orb"] is not None:
                oi = bank["orb"]
                bx_, by_ = cloud.lobe_center(strip, layer, oi, 0.0)
                ox, oy = SNAP_OFFSETS[strip][layer][oi]
                anchor_px.append((
                    round((bx_ * K + ox) / SNAP_PX) * SNAP_PX - ox,
                    round((by_ * K + oy) / SNAP_PX) * SNAP_PX - oy))
            else:
                bx_, by_, _b1, _b2 = cloud.blob_state(strip, bank["bi"], 0.0)
                ox = (-bx_ * K) % SNAP_PX
                oy = (-by_ * K) % SNAP_PX
                anchor_px.append((
                    round((bx_ * K + ox) / SNAP_PX) * SNAP_PX - ox,
                    round((by_ * K + oy) / SNAP_PX) * SNAP_PX - oy))
        moving_bridges = []
        for a, b, t, perp, rf, phase_seed in bridges:
            ax_, ay_ = anchor_px[a]
            bx_, by_ = anchor_px[b]
            vx_, vy_ = bx_ - ax_, by_ - ay_
            length = math.hypot(vx_, vy_) + 1e-6
            cx0 = ax_ + vx_ * t - (vy_ / length) * perp * K
            cy0 = ay_ + vy_ * t + (vx_ / length) * perp * K
            moving_bridges.append((a, b, t, perp, rf, phase_seed, cx0, cy0))
        snap = BANK_SNAP_PX
        grid_off = []
        for bank in banks:
            if bank["orb"] is not None:
                gx0, gy0 = cloud.lobe_center(strip, layer, bank["orb"], 0.0)
            else:
                gx0, gy0, _b1, _b2 = cloud.blob_state(strip, bank["bi"], 0.0)
            half = snap * 0.5 + 0.001
            grid_off.append(((gx0 * K) % snap + half, (gy0 * K) % snap + half))
        layout = {"rx": rx_b, "ry": ry_b, "banks": banks, "bridges": [],
                  "ambient": ambient, "grid_off": grid_off}
        if layer == "far":
            grid_bridges = []
            half = snap * 0.5 + 0.001
            for a, b, t, perp, rf, phase_seed, cx0, cy0 in moving_bridges:
                grid_bridges.append((a, b, t, perp, rf, phase_seed,
                                     cx0 % snap + half, cy0 % snap + half))
            layout["bridges"] = grid_bridges
        layout["anchors0"] = _bank_centers(strip, layer, 0.0, layout)
        layouts[layer] = layout
    return layouts


def _bank_centers(strip, layer, phase, layout):
    K = V16_K
    out = []
    p = phase if LAYER_MOTION[layer] else 0.0
    for bank in layout["banks"]:
        bi = bank["bi"]
        if bank["orb"] is not None:
            bx, by = cloud.lobe_center(strip, layer, bank["orb"], p)
        else:
            bx, by, _brx, _bry = cloud.blob_state(strip, bi, p)
            dx, dy = cloud.drift_offset(layer, strip, p)
            bx, by = bx + dx, by + dy
        gain = FAR_MOTION_GAIN[strip] if layer == "far" else 1.0
        if gain != 1.0 and p != 0.0:
            if bank["orb"] is not None:
                x0_, y0_ = cloud.lobe_center(strip, layer, bank["orb"], 0.0)
            else:
                x0_, y0_, _b1, _b2 = cloud.blob_state(strip, bi, 0.0)
            bx = x0_ + gain * (bx - x0_)
            by = y0_ + gain * (by - y0_)
        snap = BANK_SNAP_PX
        ox, oy = layout["grid_off"][len(out)]
        out.append((round((bx * K - ox) / snap) * snap + ox,
                    round((by * K - oy) / snap) * snap + oy))
    return out


def _near_protect_np(theta, strip, orb_index, phase):
    """Numpy version of the V17 owner irregular near-protection field."""
    tw = 2.0 * math.pi * phase
    seed = cloud.STRIP_CODE[strip] * 1.13 + orb_index * 1.7 + 0.3
    value = (1.0 + 0.28 * np.sin(3.0 * theta + tw + seed)
             + 0.18 * np.sin(5.0 * theta - 2.0 * tw + 1.3 * seed + 0.6)
             + 0.11 * np.sin(7.0 * theta + 2.0 * tw + 2.0 * seed + 1.2))
    return np.maximum(0.45, value)


def _orb_factor_np(theta, strip, orb_index, phase, channel="core"):
    """Numpy version of the V17 owner orb-contour field."""
    terms = cloud.orb_harmonic_terms(strip, orb_index, phase, channel)
    total = sum(abs(weight) for _order, weight, _phase in terms)
    num = np.zeros_like(theta, dtype=np.float32)
    for order, weight, value in terms:
        num += weight * np.sin(order * theta + value)
    strength = (cloud.ORB_CORE_WARP_STRENGTH if channel == "core"
                else cloud.ORB_HALO_WARP_STRENGTH)
    return np.maximum(0.22, 1.0 + strength * num / total)


def _orb_keep_mask(h, w, strip, phase, layer, ctx):
    """Irregular protection mask for near wisps and the diffusion veil."""
    K = V16_K
    keep = np.ones((h, w), dtype=np.float32)
    for other in range(len(cloud.ORBS[strip])):
        ox, oy = cloud.orb_center(strip, other, phase)
        if layer == "near":
            rmax = cloud.NEAR_PROTECT_RADIUS * 1.75 * K
        else:
            rmax = ORB_CORE_BASE * 1.18 * 1.45 * K
        x0 = max(0, int(math.floor(ox * K - rmax)))
        x1 = min(w, int(math.ceil(ox * K + rmax)) + 1)
        y0 = max(0, int(math.floor(oy * K - rmax)))
        y1 = min(h, int(math.ceil(oy * K + rmax)) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        dx = xx_ / K - ox
        dy = yy_ / K - oy
        r = np.hypot(dx, dy)
        theta = np.arctan2(dy, dx)
        if layer == "near":
            rad = cloud.NEAR_PROTECT_RADIUS * _near_protect_np(
                theta, strip, other, phase)
            protect = np.exp(-0.5 * (r / rad) ** 2)
            keep[y0:y1, x0:x1] *= (1.0 - np.clip(protect * 1.6, 0.0, 1.0))
        else:
            rad = ORB_CORE_BASE * 1.18 * _orb_factor_np(
                theta, strip, other, phase, "core")
            protect = np.exp(-0.5 * (r / rad) ** 2)
            keep[y0:y1, x0:x1] *= (1.0 - np.clip(protect * 1.9, 0.0, 1.0))
    keep *= ctx["text_keep"]
    return keep


def _cloud_layer(frame, strip, layer, phase, ctx):
    """Composite one V17 irregular cloud bank or diffusion veil."""
    from scipy.ndimage import gaussian_filter

    K = V16_K
    h, w = ctx["h"], ctx["w"]
    spec = cloud.LAYERS[layer]
    tex = ctx["textures"][layer]
    layout = ctx["banks"][layer]
    centers = _bank_centers(strip, layer, phase, layout)
    rx_b, ry_b = layout["rx"], layout["ry"]
    mean_r = 0.5 * (rx_b + ry_b)
    hgt = np.zeros((h, w), dtype=np.float32)
    strip_code = cloud.STRIP_CODE[strip]

    for ci, (cx, cy) in enumerate(centers):
        bank = layout["banks"][ci]
        bi = bank["bi"]
        seed = (bank["orb"] * 0.9 + strip_code * 0.37 + 0.11
                if bank["orb"] is not None else bi * 0.73 + strip_code * 0.37)
        _stamp_v17_blob(hgt, cx, cy, rx_b * K, ry_b * K, bank["angle"],
                        v16._dome_amp(mean_r), phase, strip, layer, seed)
        for ux, uy, rf, aspect, sub_seed in bank["satellites"]:
            scx = cx + ux * rx_b * K
            scy = cy + uy * ry_b * K
            sr = rf * mean_r * K
            _stamp_v17_blob(hgt, scx, scy, sr, sr * aspect,
                            bank["angle"] + 1.3 + rf * 5.0,
                            v16._dome_amp(rf * mean_r), phase, strip, layer,
                            seed + 1.7 + sub_seed, scale=0.65)
    hgt_core = hgt.copy()
    anchors0 = layout["anchors0"]
    snap = BANK_SNAP_PX
    for a, b, t, perp, rf, phase_seed, off_x, off_y in layout["bridges"]:
        ax_ = anchors0[a][0] + BRIDGE_MOTION * (centers[a][0] - anchors0[a][0])
        ay_ = anchors0[a][1] + BRIDGE_MOTION * (centers[a][1] - anchors0[a][1])
        bx_ = anchors0[b][0] + BRIDGE_MOTION * (centers[b][0] - anchors0[b][0])
        by_ = anchors0[b][1] + BRIDGE_MOTION * (centers[b][1] - anchors0[b][1])
        vx_, vy_ = bx_ - ax_, by_ - ay_
        length = math.hypot(vx_, vy_) + 1e-6
        cx = round((ax_ + vx_ * t - (vy_ / length) * perp * K - off_x) / snap) * snap + off_x
        cy = round((ay_ + vx_ * t + (vx_ / length) * perp * K - off_y) / snap) * snap + off_y
        sr = rf * mean_r * K
        _stamp_v17_blob(hgt, cx, cy, sr, sr * 0.88, phase_seed,
                        v16._dome_amp(rf * mean_r), phase, strip, layer,
                        phase_seed, scale=0.70)
    if not np.any(hgt > 0):
        return

    soft = FAR_SOFT[strip] if layer == "far" else BANK_SOFT[layer]
    ero = ctx["ero"][layer]
    hgt = np.clip(hgt + v16.BANK_ERODE * ero * (hgt > 0.0), 0.0, None)
    alpha = np.clip((hgt - 0.03) / soft, 0, 1).astype(np.float32)
    sm = gaussian_filter(hgt, 1.0 * SQUARE_LEG)
    gy_, gx_ = np.gradient(sm)
    lit_all = ctx["lit"]
    warm_all = ctx["warmth"]
    light_x = ctx["light_x"]
    light_y = ctx["light_y"]
    facing = np.clip(-(gx_ * light_x + gy_ * light_y) * 30 * K, 0, 1)
    tops = np.clip(-gy_ * 25 * K, 0, 1)
    shell = np.clip(1.0 - hgt / BANK_SHELL[layer], 0, 1) * alpha
    rim = np.clip(shell * np.maximum(facing, tops) * (0.35 + 2.0 * lit_all), 0, 1)
    rim = rim.astype(np.float32)

    keep = np.ones_like(alpha)
    if layer in ("near", "veil"):
        keep *= _orb_keep_mask(h, w, strip, phase, layer, ctx)
        keep *= ctx["edge"][0][None, :]
        alpha *= keep
        rim *= keep

    mix = spec["color_mix"]
    mix_total = float(mix[0] + mix[1])
    mix_warm = float(mix[1] / mix_total if mix_total > 0 else 0.5)
    opacity = spec["opacity"]
    warmth = np.clip(0.22 * mix_warm + 0.78 * warm_all, 0, 1)[..., None]
    coverage = min(1.0, (0.68 + 0.42 * opacity) * STRIP_COVER[strip])
    if layer == "far":
        coverage = 1.0
    dark = STRIP_DARK[strip]
    grain = ctx["grain"][layer]
    mottle = ctx["mottle"][layer]
    sculpt_shade = ctx["sculpt_shade"][layer]
    sculpt_rim = ctx["sculpt_rim"][layer]
    lit_col = CYAN_R[1] * (1 - warmth) + EMBER_R[1] * warmth
    rim_col = CYAN_R[2] * (1 - warmth) + EMBER_R[2] * warmth
    ridge_col = lit_col * 0.46 + rim_col * 0.22

    if layer == "far":
        mist = layout.get("ambient", [])
        if mist:
            amb = np.zeros((h, w), dtype=np.float32)
            for patch, off_x, off_y in mist:
                mx = patch["x"] * K
                my = patch["y"] * K
                mx = round((mx + off_x) / SNAP_PX) * SNAP_PX - off_x
                my = round((my + off_y) / SNAP_PX) * SNAP_PX - off_y
                base_r = patch["r"] * K * 0.82
                _stamp_v17_ambient(amb, mx, my, base_r, patch)
                for side, delta in ((0, 1.9), (1, 3.4)):
                    ang = patch["angle"] + delta
                    sub = dict(patch)
                    sub["phase_seed"] = patch["phase_seed"] + 1.3 + side * 1.7
                    sub["aspect"] = 0.78 + 0.18 * side + 0.25 * (patch["aspect"] - 0.82)
                    sub["angle"] = patch["angle"] + 0.5 + 0.4 * side
                    _stamp_v17_ambient(
                        amb, mx + math.cos(ang) * base_r * 0.58,
                        my + math.sin(ang) * base_r * 0.58,
                        base_r * (0.58 if side == 0 else 0.46), sub)
            amb = np.clip(amb + 0.008 * ero * (amb > 0.0), 0.0, None)
            aa = np.clip((amb - 0.03) / 0.10, 0, 1) * cloud.FAR_MIST_ALPHA[strip]
            aa *= ctx["text_keep"]
            if np.any(aa > 0):
                agy, agx = np.gradient(gaussian_filter(amb, 1.0 * SQUARE_LEG))
                arc = np.clip(0.15 + 1.35 * ero, 0.0, 1.0)
                amist_rim = np.clip(np.clip(1.0 - amb / 0.30, 0, 1) * aa
                                    * np.clip(-agy * 25 * K, 0, 1) * arc
                                    * (0.35 + 2.0 * lit_all), 0, 1)
                mist_col = FIELD_HI * 1.20 + lit_col * 0.32 * lit_all[..., None]
                ma = aa[..., None]
                frame *= (1.0 - ma)
                frame += mist_col * ma
                mr = (amist_rim * 0.35)[..., None]
                frame *= (1.0 - mr)
                frame += rim_col * mr
        _composite_cloud_stack(
            frame, hgt, ctx, dark=dark, warmth=warmth, lit_col=lit_col,
            rim_col=rim_col, grain=grain, mottle=mottle,
            sculpt_shade=sculpt_shade, sculpt_rim=sculpt_rim,
            body_rgb=(21, 41, 56), body_warm=(45, 37, 47),
            core_rgb=(9, 19, 31), core_warm=(23, 17, 27),
            rim_gain=0.38, haze_gain=0.50, body_gain=0.42, core_gain=0.36,
            core_src=hgt_core)
        return

    if layer == "veil":
        # Soft diffusion veil: it crosses outer orb halo edges while the
        # irregular keep mask leaves bright cores and the text box clear.
        hgt_keep = hgt * keep
        opacity_gain = min(1.0, opacity / 0.34)
        _composite_cloud_stack(
            frame, hgt_keep, ctx, dark=dark, warmth=warmth, lit_col=lit_col,
            rim_col=rim_col, grain=grain, mottle=mottle,
            sculpt_shade=sculpt_shade, sculpt_rim=sculpt_rim,
            body_rgb=(34, 61, 79), body_warm=(58, 47, 58),
            core_rgb=(16, 30, 43), core_warm=(30, 23, 34),
            rim_gain=0.58, haze_gain=0.82 * opacity_gain,
            body_gain=0.58 * opacity_gain, core_gain=0.0)
        return

    if layer == "mid":
        body_base = (v16.C(8, 16, 26) * (1 - warmth) + v16.C(16, 12, 18) * warmth) * dark
    else:
        body_base = (v16.C(3, 10, 18) * (1 - warmth) + v16.C(10, 8, 12) * warmth) * dark
    body = body_base * ((0.80 + 0.20 * mottle) * (0.82 + 0.20 * grain))[..., None]
    shade = np.clip(sculpt_shade + 0.04 * mottle, 0, 1)
    cloud_col = body * (1 - shade[..., None]) + ridge_col * shade[..., None]
    sglow = (sculpt_rim * 0.38)[..., None]
    scol = rim_col * 0.72 + lit_col * 0.18
    cloud_col = cloud_col * (1 - sglow) + scol * sglow
    speck = np.clip((grain - 0.72) * 2.2, 0, 1)[..., None]
    cloud_col += speck * (lit_col * 0.24 + body_base * 0.40)

    fibers = ctx["fibers"]
    core_boost = np.clip(lit_all * 1.6, 0, 1)
    pass_through = np.clip(0.80 * fibers + core_boost * (0.22 + 0.52 * warm_all), 0, 0.93)
    local_cover = (coverage * (1.0 - pass_through))[..., None]
    a = alpha[..., None] * local_cover
    frame *= (1.0 - a)
    frame += cloud_col * a

    rim_gain = BANK_RIM_GAIN[layer]
    ra = (rim * rim_gain)[..., None]
    frame *= (1.0 - ra)
    frame += rim_col * ra + (rim ** 3)[..., None] * WHITE * (0.35 * rim_gain)

    if layer == "mid":
        pulse_boost = strip == "pulse"
        lx_b = spec["radii"][0] * (0.62 if not pulse_boost else 0.72)
        ly_b = spec["radii"][1] * (0.62 if not pulse_boost else 0.72)
        box = cloud.TEXT_CLEAR.get(strip)
        for orb_index in range(len(cloud.ORBS[strip])):
            ox, oy = cloud.orb_center(strip, orb_index, phase)
            rmax = max(lx_b, ly_b) * 1.65 * K
            x0 = max(0, int(math.floor(ox * K - rmax)))
            x1 = min(w, int(math.ceil(ox * K + rmax)) + 1)
            y0 = max(0, int(math.floor(oy * K - rmax)))
            y1 = min(h, int(math.ceil(oy * K + rmax)) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            yy_, xx_ = np.mgrid[y0:y1, x0:x1]
            gxb = xx_ / K - ox
            gyb = yy_ / K - oy
            theta = np.arctan2(gyb, gxb)
            # Vectorize the owner contour with numpy trig.
            tw = 2.0 * math.pi * phase
            seed = cloud.STRIP_CODE[strip] * 0.93 + orb_index * 1.9 + 0.8
            value = (1.0 + 0.26 * np.sin(3.0 * theta + tw + seed)
                     + 0.17 * np.sin(5.0 * theta - 2.0 * tw + 1.4 * seed + 0.6)
                     + 0.10 * np.sin(7.0 * theta + tw + 2.0 * seed + 1.0))
            factor = np.maximum(0.40, value)
            g_light = np.exp(-2.2 * ((gxb / (lx_b * factor)) ** 2
                                     + (gyb / (ly_b * factor)) ** 2))
            if box is not None:
                g_light *= ctx["text_keep"][y0:y1, x0:x1]
            n = np.clip(v16._sample_texture(tex, xx_, yy_, 0, 0), 0.0, 1.5)
            cl = np.clip(g_light * (0.50 + 0.20 * n), 0, 1)
            tint = CYAN_R[1] if cloud.ORBS[strip][orb_index][6] == 0 else EMBER_R[1]
            frame[y0:y1, x0:x1] += (
                (0.06 * (1.18 if pulse_boost else 1.0) * cl * (opacity / 0.34))[..., None]
                * (tint * 0.85 + FIELD_HI * 0.15))


def _composite_cloud_stack(frame, hgt, ctx, **kwargs):
    return v16._composite_cloud_stack(frame, hgt, ctx, **kwargs)


def _composite_orbs(frame, strip, phase, ctx):
    """Composite non-rigid V17 orb light knots with irregular cloud masks."""
    K = V16_K
    h, w = ctx["h"], ctx["w"]
    for orb_index in range(len(cloud.ORBS[strip])):
        px, py, tone = cloud.orb_state(strip, orb_index, phase)
        hrad = cloud.halo_radius() * K
        x0 = max(0, int(px * K - 2.6 * hrad))
        x1 = min(w, int(px * K + 2.6 * hrad) + 1)
        y0 = max(0, int(py * K - 2.6 * hrad))
        y1 = min(h, int(py * K + 2.6 * hrad) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        gx = xx_ / K - px
        gy = yy_ / K - py
        r = np.sqrt(gx * gx + gy * gy) + 1e-6
        th = np.arctan2(gy, gx)

        # Union of irregular bound-lobe contours; nothing is subtracted.
        q_best = np.full(gx.shape, -1e9, dtype=np.float32)
        for layer in cloud.LAYER_ORDER:
            lx, ly = cloud.lobe_center(strip, layer, orb_index, phase)
            rx, ry = cloud.LAYERS[layer]["radii"]
            dx = xx_ / K - lx
            dy = yy_ / K - ly
            theta = np.arctan2(dy, dx)
            tw = 2.0 * math.pi * phase
            seed = orb_index * 0.9 + cloud.STRIP_CODE[strip] * 0.37 + 0.11
            wts = cloud.BANK_HARMONIC_WEIGHTS
            terms = (
                (2, wts[2], 0.45 * math.sin(tw + 0.7 * seed)),
                (3, wts[3], -0.40 * math.sin(tw + 1.1 * seed + 0.4)),
                (5, wts[5], 0.55 * math.sin(2.0 * tw + 1.7 * seed + 0.9)),
                (7, wts[7], -0.45 * math.sin(tw + 2.3 * seed + 1.4)),
                (11, wts[11], 0.50 * math.sin(2.0 * tw + 0.9 * seed + 2.1)),
            )
            total = sum(abs(weight) for _o, weight, _p in terms)
            norm = sum(weight * np.sin(order * theta + value)
                       for order, weight, value in terms) / total
            factor = np.maximum(0.30, 1.0 + cloud.BANK_HARMONIC[layer] * norm)
            q = 1.0 - (dx / (rx * factor)) ** 2 - (dy / (ry * factor)) ** 2
            q_best = np.maximum(q_best, q)
        cmask = np.clip((q_best - 0.12) / 0.20, 0, 1)

        col = CYAN if tone == 0 else EMBER
        tw = 2.0 * math.pi * phase
        oi = float(orb_index)
        aspect, angle = cloud.orb_ellipse(strip, orb_index, phase)
        ca, sa = math.cos(angle), math.sin(angle)
        u = (gx * ca + gy * sa) / aspect
        v = -gx * sa + gy * ca
        re = np.sqrt(u * u + v * v) + 1e-6
        core_factor_np = _orb_factor_np(th, strip, orb_index, phase, "core")
        halo_factor_np = _orb_factor_np(th, strip, orb_index, phase, "halo")
        rc_core = re / core_factor_np
        rc_halo = re / halo_factor_np
        core = np.exp(-rc_core * rc_core / (2.0 * (ORB_CORE_BASE * 0.75) ** 2))

        # Elongated wandering spark.
        sx, sy, orient, length, width = cloud.spark_state(strip, orb_index, phase)
        gsx = gx - sx
        gsy = gy - sy
        so, ss = math.cos(orient), math.sin(orient)
        dpar = gsx * so + gsy * ss
        dper = -gsx * ss + gsy * so
        sig_long = ORB_CORE_BASE * 0.95 * length
        sig_short = ORB_CORE_BASE * 0.52 * width + 0.22
        spark = np.exp(-(dpar * dpar / (2.0 * sig_long * sig_long)
                         + dper * dper / (2.0 * sig_short * sig_short)))

        # Broken halo with an asymmetric plume lobe.
        halo = np.exp(-rc_halo * rc_halo / (2.0 * (ORB_CORE_BASE * 2.40) ** 2))
        p_ang = orient + 0.6 * math.sin(tw + 0.4 * oi)
        ux, uy = math.cos(p_ang), math.sin(p_ang)
        al = gx * ux + gy * uy
        al_p = np.maximum(al, 0.0)
        pe = -gx * uy + gy * ux + 0.38 * np.sin(al_p * 0.9 + tw + oi)
        sig_p = 1.05 + 0.42 * al_p
        plume = np.where(al > 0.0,
                         np.exp(-pe * pe / (2.0 * sig_p * sig_p))
                         * np.exp(-al_p / 3.0), 0.0)
        halo = halo * (0.80 + 0.20 * np.exp(-pe * pe / (2.0 * (sig_p * 1.4) ** 2)))

        col = CYAN if tone == 0 else EMBER
        hot = 0.86 * col + 0.14 * WHITE
        breath = cloud.orb_light_breath(strip, orb_index, phase)
        breath_field = breath * (0.84 + 0.16 * halo_factor_np)
        w_o = min(phase, 1.0 - phase)
        env = 1.0 - 0.62 * math.exp(-(w_o / 0.08) ** 2)
        b = (env * breath_field)[..., None]
        lit = b * (
            core[..., None] * 2.30 * hot
            + spark[..., None] * 1.60 * WHITE
            + plume[..., None] * 1.15 * col
            + halo[..., None] * 0.88 * col)
        region = frame[y0:y1, x0:x1]
        region += lit * cmask[..., None]
        np.clip(region, 0, 4, out=region)


def _composite_static_clouds(frame, strip, ctx):
    return v16._composite_static_clouds(frame, strip, ctx)


def _composite_filaments(frame, ctx):
    return v16._composite_filaments(frame, ctx)


def _add_junction_and_glints(frame, strip, phase, ctx):
    return v16._add_junction_and_glints(frame, strip, phase, ctx)


def _build_context(strip, BW, BH, curves, junction_t, seed):
    """Reuse the V16 field context, then add V17 textures and bank layouts."""
    from scipy.ndimage import gaussian_filter

    ctx = v16._build_context(strip, BW, BH, curves, junction_t, seed)
    h, w = ctx["h"], ctx["w"]
    lit = ctx["lit"]
    light_x = ctx["light_x"]
    light_y = ctx["light_y"]
    for layer in cloud.LAYER_ORDER:
        spec = cloud.LAYERS[layer]
        lseed = spec["seed"]
        tex = v16_fbm(h, w, seed * 97 + lseed, spec["scale"] * V16_LEG * 1.5, octaves=1)
        ctx["textures"][layer] = np.clip(0.55 + 0.45 * tex, 0, 1.5).astype(np.float32)
        ctx["ero"][layer] = v16_fbm(h, w, seed * 97 + lseed * 13 + 5,
                                    2.6 * V16_LEG, octaves=3).astype(np.float32)
        ctx["grain"][layer] = np.clip(
            0.5 + 0.24 * v16_fbm(h, w, seed * 97 + lseed * 13 + 9,
                                 1.1 * V16_LEG, octaves=2), 0, 1.6).astype(np.float32)
        mott = v16_fbm(h, w, seed * 97 + lseed * 13 + 15, 2.4 * V16_LEG, octaves=3)
        ctx["mottle"][layer] = np.clip(0.5 + 0.30 * mott, 0, 1).astype(np.float32)
        ridge_s = {"far": 3.4, "mid": 3.0, "veil": 2.8, "near": 2.4}[layer]
        ridge_field = v16_fbm(h, w, seed * 733 + lseed * 31 + 41,
                              ridge_s * V16_LEG, octaves=4)
        sculpt = np.clip(1.0 - np.abs(ridge_field), 0, 1) ** 2.0
        sculpt = gaussian_filter(sculpt, 1.0 * V16_LEG)
        sgy, sgx = np.gradient(sculpt)
        sfacing = np.clip(-(sgx * light_x + sgy * light_y) * 8.0 * V16_K, 0, 1)
        stops = np.clip(-sgy * 6.0 * V16_K, 0, 1)
        normals = np.maximum(sfacing, stops)
        ambient = 0.12 if layer == "far" else 0.14 if layer == "mid" else 0.08
        ctx["sculpt_shade"][layer] = np.clip(
            normals * (0.05 + 0.88 * lit) + ambient * normals * (1 - lit),
            0, 1).astype(np.float32)
        ctx["sculpt_rim"][layer] = np.clip(
            np.clip((sculpt - 0.42) / 0.58, 0, 1) * normals
            * (0.14 + 1.9 * lit), 0, 1).astype(np.float32)
    ctx["gxb"], ctx["gyb"] = np.meshgrid(
        np.arange(w, dtype=np.float32) / V16_K,
        np.arange(h, dtype=np.float32) / V16_K)
    box = cloud.TEXT_CLEAR.get(strip)
    if box is None:
        ctx["text_keep"] = np.ones((h, w), dtype=np.float32)
    else:
        x0b, y0b, x1b, y1b = box
        pad, fade = 0.5, 4.0
        dist = np.minimum.reduce([ctx["gxb"] - (x0b - pad),
                                  (x1b + pad) - ctx["gxb"],
                                  ctx["gyb"] - (y0b - pad),
                                  (y1b + pad) - ctx["gyb"]])
        ctx["text_keep"] = np.clip((-dist) / fade, 0.0, 1.0).astype(np.float32)
    ctx["banks"] = _build_bank_layouts(strip, seed)
    return ctx


def _render_strip(name, BW, BH, curves, junctions, out_dir, text=None, seed=7):
    from PIL import Image, ImageFilter

    ctx = _build_context(name, BW, BH, curves, junctions, seed)
    frames = []
    n = V16_FRAMES
    for i in range(n):
        phase = i / n
        frame = ctx["background"].copy()
        _composite_static_clouds(frame, name, ctx)
        _cloud_layer(frame, name, "far", phase, ctx)
        _composite_filaments(frame, ctx)
        _add_junction_and_glints(frame, name, phase, ctx)
        _cloud_layer(frame, name, "mid", phase, ctx)
        frame = ctx["base"] + (frame - ctx["base"]) * ctx["edge"][..., None]
        _composite_orbs(frame, name, phase, ctx)
        _cloud_layer(frame, name, "veil", phase, ctx)
        _cloud_layer(frame, name, "near", phase, ctx)
        if text:
            frame = v16_draw_text(np.clip(frame, 0, 1), text, ctx["w"], ctx["h"])
        image = Image.fromarray((v16_grade(frame) * 255).astype("uint8")).filter(
            ImageFilter.UnsharpMask(0.7 * V16_K, 95, 8))
        frames.append(v16_hero_blend(image, out_dir) if name == "descent" else image)
        if i == 0 or i == n - 1:
            print(name, "frame", i, flush=True)
    return frames


def render_v17_strips(output, strips=None):
    """Render selected V17 candidate strips into a private output directory."""
    import profile_art_generator

    _check_owner_alignment()
    root = Path(__file__).resolve().parents[1]
    output = Path(output).resolve()
    if profile_art_generator.is_within_repo(output, root):
        raise ValueError("V17 candidate output must stay outside the public checkout.")
    output.mkdir(parents=True, exist_ok=True)
    curves = {
        "descent": (480, 158, [v16_bez([(183, -14), (196, 50), (20, 110), (160, 168)]),
                               v16_bez([(130, -14), (74, 26), (340, 110), (190, 168)])],
                    [0.34, 0.62, 0.9]),
        "resume": (480, 212, [v16_bez([(160, -10), (40, 90), (460, 120), (300, 222)]),
                              v16_bez([(190, -10), (430, 70), (60, 150), (320, 222)])],
                   [0.25, 0.5, 0.78]),
        "pulse": (480, 158, [v16_bez([(300, -10), (520, 40), (520, 150), (420, 170)]),
                             v16_bez([(320, -10), (-40, 40), (-40, 150), (60, 170)])],
                  [0.12, 0.88]),
    }
    selected = tuple(strips) if strips else cloud.STRIPS
    for name in selected:
        if name not in cloud.STRIPS:
            raise ValueError(f"Unknown strip: {name}")
    total = 0
    for name in selected:
        BW, BH, specs, junctions = curves[name]
        seed = {"descent": 11, "resume": 23, "pulse": 37}[name]
        text = ("Explore the projects.", "Build with me.") if name == "pulse" else None
        frames = _render_strip(name, BW, BH, specs, junctions, output,
                               text=text, seed=seed)
        gif_path = output / f"stitch-{name}.gif"
        png_path = output / f"stitch-{name}.png"
        size = v16._save_gif64(frames, png_path, gif_path,
                               colors=V16_COLORS, dither=0.45)
        total += size
        print(f"{name}: {frames[0].size[0]}x{frames[0].size[1]}, "
              f"{len(frames)} frames, {size} bytes", flush=True)
    print(f"total GIF bytes: {total}", flush=True)
    return total


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path,
        default=Path.home() / ".endeavor-everlasting" / "v17-candidate",
        help="Private candidate directory outside the public checkout.")
    parser.add_argument(
        "--strip", action="append", choices=cloud.STRIPS,
        help="Render only this strip (repeatable). Default is all three.")
    args = parser.parse_args(argv)
    render_v17_strips(args.output, strips=args.strip)


if __name__ == "__main__":
    main()

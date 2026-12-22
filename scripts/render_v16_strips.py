#!/usr/bin/env python3
"""Render the V16 Convergence seam strips with a drifting cloud bank chain.

This script is artwork tooling only. It does not change the accepted V15
release, catalog, or README. Candidate GIF and PNG bytes are written to the
private review workspace passed with --output; they are not published.

The far cloud banks follow the owner lobe paths and drift from
scripts/profile_cloud_motion.py as merged, irregular dark cloud masses joined
by fused necks; the mid and near puffs and the broad V15-style slate cloud
field sit at fixed frame-0 positions (some clouds stay stationary). Orb paths
and containment geometry come from the same owner. The reviewed V15 renderer
stays unchanged.
"""

import argparse
import math
from pathlib import Path

import numpy as np

import profile_cloud_motion as cloud
from render_profile_motion import (
    ORB_CORE_BASE,
    ORB_HALO_BASE,
    V16_BASE_WIDTH,
    V16_COLORS,
    V16_DITHER,
    V16_FRAME_MS,
    V16_FRAMES,
    V16_K,
    V16_LEG,
    V16_TARGET_WIDTH,
    V16_TEXT_CLEAR,
    V16_BLOBS,
    V16_ORBS,
    PHI,
    v16_bez,
    v16_draw_text,
    v16_fbm,
    v16_grade,
    v16_hero_blend,
    v16_ribbon,
    v16_save_gif,
    v16_tone,
)

C = lambda *v: np.array(v, dtype=np.float32) / 255.0
CYAN_R = (C(37, 77, 100), C(48, 130, 163), C(51, 216, 236))
EMBER_R = (C(119, 68, 56), C(172, 100, 76), C(240, 157, 98))
CYAN = CYAN_R[2]
EMBER = EMBER_R[2]
WHITE = C(247, 247, 246)
FIELD_TOP = C(80, 128, 154)
FIELD = C(25, 53, 69)
FIELD_HI = C(36, 66, 86)

# Visual bank size relative to the owner's containment radii. The owner radii
# stay the containment core; these larger envelopes give the accepted V15
# cloud-bank depth while every lobe still tracks the owner center path.
VISUAL_SCALE = {"far": 1.72, "mid": 1.35, "near": 1.00}
# Lobe centers snap to a small pixel grid. The step stays below the owner's
# 2 base-pixel tracking tolerance and is sub-pixel at phone width; it keeps
# silhouette edges stable between grid crossings, which cuts GIF delta cost.
SNAP_PX = 3.0
STRIP_CLOUD_SCALE = {"descent": 0.94, "resume": 0.74, "pulse": 0.79}
STRIP_DARK = {"descent": 0.94, "resume": 0.65, "pulse": 0.38}
STRIP_COVER = {"descent": 1.0, "resume": 1.18, "pulse": 1.12}
STRIP_FAR_SCALE = {"descent": 1.0, "resume": 1.02, "pulse": 0.88}
# Grid phases keep the last frame to frame 0 transition free of silhouette
# jumps for the static ambient mist and the bridge outline phase seeds; every
# offset stays inside the 3 px grid cell.
SNAP_OFFSETS = {
    "descent": {
        "far": ((2.25, 0.25), (0.0, 0.65), (0.0, 0.0), (1.25, 0.0)),
        "mid": ((0.6, 0.7), (0.0, 0.0), (2.0, 2.3), (1.6, 0.25)),
        "near": ((0.0, 0.0), (0.75, 1.85), (1.5, 1.6), (0.0, 0.0)),
    },
    "resume": {
        "far": ((1.5, 0.1), (0.0, 0.0), (0.9, 0.1), (0.0, 0.0), (0.0, 0.0)),
        "mid": ((0.0, 0.0), (0.8, 0.4), (0.0, 0.0), (2.7, 0.0), (0.0, 0.0)),
        "near": ((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.7, 1.05), (0.0, 0.0)),
    },
    "pulse": {
        "far": ((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0)),
        "mid": ((0.35, 0.0), (1.0, 0.0), (1.6, 0.1), (0.0, 1.05)),
        "near": ((0.0, 0.0), (0.25, 0.5), (0.0, 0.0), (0.0, 1.6)),
    },
}

# V15-style banks: each bound lobe is a cluster of overlapping domes, and
# neighbouring banks are joined by bridge domes so the mass reads as one
# connected, eroded cloud bank instead of an isolated ellipse. The far dome
# centres follow the owner lobe paths and drift over the loop; the mid and
# near puffs sit at their frame-0 centres. The static detail fields below only
# change surface lighting, so moving silhouettes and rims carry the motion.
# Dense dome clusters: V15 packs many small domes into each bank so the
# outline is scalloped and the lit dome tops read as relief texture. Each
# entry is (dome count, min radius factor, max radius factor) against the
# layer lobe's mean base radius.
BANK_SATELLITES = {"far": 4, "mid": 6, "near": 4}
BANK_SAT_DIST = {"far": (0.32, 0.92), "mid": (0.28, 0.72), "near": (0.28, 0.66)}
BANK_SAT_RADIUS = {"far": (0.34, 0.66), "mid": (0.32, 0.56), "near": (0.34, 0.56)}
BANK_HARMONIC = {"far": 0.160, "mid": 0.095, "near": 0.075}
# Bridge domes follow their two anchor banks by this fraction of the anchor
# motion, so the joined far bank chain visibly drifts with its lobes.
BRIDGE_MOTION = 0.46
# Centre grid in target pixels: a 2 px step is a quarter phone pixel and keeps
# the GIF delta under the byte cap while the chain still glides smoothly.
BANK_SNAP_PX = 2.0
# Cloud motion per layer. The far bank chain drifts on the owner paths; the
# small mid and near puffs stay fixed (some clouds stay still, by design).
LAYER_MOTION = {"far": 1.0, "mid": 0.0, "near": 0.0}
# Per-strip amplitude for the drifting far chain. Resume travels slightly less
# per loop to keep clear of the 3 MB GIF cap.
FAR_MOTION_GAIN = {"descent": 1.0, "resume": 0.90, "pulse": 1.0}
BANK_BRIDGE_DIST = 165.0
BANK_BRIDGE_WIDTH = {"far": 0.86, "mid": 0.76, "near": 0.64}
# Bridge domes sit close enough to overlap into one continuous cloud neck
# instead of a string of separate beads; the neck stays thinner than the
# bank clusters so the masses read as lobes joined by cloud wisps.
BANK_BRIDGE_STEP = 2.2
# V15-style ragged, soft cloud edge: fractal erosion with a wide alpha ramp.
BANK_ERODE = 0.050
BANK_SOFT = {"far": 0.050, "mid": 0.050, "near": 0.050}
# Narrower soft edge on the moving far chain trims GIF delta bytes on the two
# strips that sit close to the 2 MB cap; descent keeps the wider soft edge.
FAR_SOFT = {"descent": 0.048, "resume": 0.032, "pulse": 0.032}
BANK_SHELL = {"far": 0.13, "mid": 0.24, "near": 0.24}
BANK_RIM_GAIN = {"far": 0.34, "mid": 0.88, "near": 0.0}
# Soft V15-style far mist domes: (count, min radius, max radius) in base px.
FAR_MIST = {"descent": (6, 16.0, 28.0), "resume": (7, 18.0, 32.0), "pulse": (5, 16.0, 26.0)}
FAR_MIST_ALPHA = {"descent": 0.30, "resume": 0.34, "pulse": 0.26}


def _check_owner_alignment():
    """Fail before rendering if the shared owner and renderer geometry drift."""
    assert cloud.FRAMES == V16_FRAMES == 55
    assert cloud.FRAME_MS == V16_FRAME_MS == 50
    assert cloud.TARGET_WIDTH == V16_TARGET_WIDTH == 2048
    assert cloud.BASE_WIDTH == V16_BASE_WIDTH == 480
    assert cloud.BLOBS == V16_BLOBS
    assert cloud.ORBS == V16_ORBS
    assert cloud.TEXT_CLEAR == V16_TEXT_CLEAR
    assert cloud.ORB_HALO_BASE == ORB_HALO_BASE
    assert cloud.LAYER_ORDER == ("far", "mid", "near")


def _sample_texture(tex, xx, yy, shift_x, shift_y):
    """Sample a periodic layer texture at a smooth sub-pixel drift offset."""
    from scipy.ndimage import map_coordinates

    tx = xx.astype(np.float32) + shift_x
    ty = yy.astype(np.float32) + shift_y
    return map_coordinates(tex, (ty, tx), order=1, mode="wrap", prefilter=False)


def _stamp_dome(hgt, cx, cy, rx, ry, amp):
    """Union one elliptical dome into a bank height field."""
    h, w = hgt.shape
    x0 = max(0, int(math.floor(cx - rx)))
    x1 = min(w, int(math.ceil(cx + rx)) + 1)
    y0 = max(0, int(math.floor(cy - ry)))
    y1 = min(h, int(math.ceil(cy + ry)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = np.arange(x0, x1, dtype=np.float32)[None, :]
    ys = np.arange(y0, y1, dtype=np.float32)[:, None]
    r2 = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
    q = 1.0 - r2
    if not np.any(q > 0):
        return
    d = (np.sqrt(np.clip(q, 0.0, None)) * amp).astype(np.float32)
    region = hgt[y0:y1, x0:x1]
    np.maximum(region, d, out=region)


def _stamp_blob(hgt, cx, cy, rx, ry, amp, phase, harm):
    """Union one organic, harmonic-ridged ellipse into a bank height field."""
    h, w = hgt.shape
    x0 = max(0, int(math.floor(cx - rx * 1.30)))
    x1 = min(w, int(math.ceil(cx + rx * 1.30)) + 1)
    y0 = max(0, int(math.floor(cy - ry * 1.30)))
    y1 = min(h, int(math.ceil(cy + ry * 1.30)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = (np.arange(x0, x1, dtype=np.float32)[None, :] - cx) / rx
    ys = (np.arange(y0, y1, dtype=np.float32)[:, None] - cy) / ry
    theta = np.arctan2(ys, xs)
    mod = 1.0 + harm * (np.cos(3 * theta + phase)
                        + 0.55 * np.cos(5 * theta + 2 * phase + 0.7))
    xs = xs / mod
    ys = ys / mod
    q = 1.0 - xs * xs - ys * ys
    if not np.any(q > 0):
        return
    d = (np.sqrt(np.clip(q, 0.0, None)) * amp).astype(np.float32)
    region = hgt[y0:y1, x0:x1]
    np.maximum(region, d, out=region)


def _stamp_rot_blob(hgt, cx, cy, rx, ry, ang, amp, phase, harm):
    """Union one rotated, harmonic-ridged ellipse into a bank field."""
    h, w = hgt.shape
    ext = max(rx, ry) * 1.20
    x0 = max(0, int(math.floor(cx - ext)))
    x1 = min(w, int(math.ceil(cx + ext)) + 1)
    y0 = max(0, int(math.floor(cy - ext)))
    y1 = min(h, int(math.ceil(cy + ext)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    xs = (np.arange(x0, x1, dtype=np.float32)[None, :] - cx)
    ys = (np.arange(y0, y1, dtype=np.float32)[:, None] - cy)
    ca, sa = math.cos(ang), math.sin(ang)
    u = (xs * ca + ys * sa) / rx
    v = (-xs * sa + ys * ca) / ry
    theta = np.arctan2(v, u)
    mod = 1.0 + harm * (np.cos(3 * theta + phase)
                        + 0.55 * np.cos(5 * theta + 2 * phase + 0.7))
    u = u / mod
    v = v / mod
    q = 1.0 - u * u - v * v
    if not np.any(q > 0):
        return
    d = (np.sqrt(np.clip(q, 0.0, None)) * amp).astype(np.float32)
    region = hgt[y0:y1, x0:x1]
    np.maximum(region, d, out=region)


def _dome_amp(radius_base):
    """Scale a dome peak like V15 so small lobes stay lower and softer."""
    return min(1.1, max(0.55, (radius_base / 24.0) ** 0.5))


def _build_bank_layouts(strip, seed):
    """Build per-layer bank clusters and bridges from the owner blob table."""
    strip_code = {"descent": 0, "resume": 1, "pulse": 2}[strip]
    layouts = {}
    for layer in cloud.LAYER_ORDER:
        spec = cloud.LAYERS[layer]
        scale = VISUAL_SCALE[layer] * STRIP_CLOUD_SCALE[strip]
        if layer == "far":
            scale *= STRIP_FAR_SCALE[strip]
        rx_b = spec["radii"][0] * scale
        ry_b = spec["radii"][1] * scale
        orb_by_blob = {}
        for oi, row in enumerate(cloud.ORBS[strip]):
            orb_by_blob[row[0]] = oi
        banks = []
        mean_r = 0.5 * (rx_b + ry_b)
        n_sat = BANK_SATELLITES[layer]
        for bi in range(len(cloud.BLOBS[strip])):
            rng = np.random.default_rng(
                seed * 1009 + spec["seed"] * 9176 + strip_code * 131 + bi * 37 + 11)
            ang0 = rng.uniform(0.0, 2.0 * math.pi)
            sats = []
            if layer == "far":
                # V15-style fractal dome tree: a main puff with recursive
                # child domes at radius / PHI. The union reads as one lumpy
                # cloud cluster instead of a ring of equal beads.
                def grow(dx, dy, rad, depth):
                    sats.append((dx / rx_b, dy / ry_b, rad / mean_r))
                    if depth < 2:
                        for _ in range(int(rng.integers(3, 5))):
                            th = rng.uniform(-math.pi, math.pi)
                            rr = rad / PHI ** rng.uniform(1.0, 1.6)
                            grow(dx + math.cos(th) * rad * 0.75,
                                 dy + math.sin(th) * rad * 0.75, rr, depth + 1)
                grow(0.0, 0.0, 0.80 * mean_r, 0)
            else:
                d0, d1 = BANK_SAT_DIST[layer]
                r0, r1 = BANK_SAT_RADIUS[layer]
                for k in range(n_sat):
                    theta = 2.0 * math.pi * k / n_sat + ang0 + rng.normal(0.0, 0.30)
                    dist = rng.uniform(d0, d1)
                    rf = rng.uniform(r0, r1)
                    sats.append((math.cos(theta) * dist, math.sin(theta) * dist, rf))
            banks.append({"bi": bi, "orb": orb_by_blob.get(bi),
                          "angle": ang0, "satellites": sats})

        anchors = []
        for bank in banks:
            if bank["orb"] is not None:
                anchors.append(cloud.lobe_center(strip, layer, bank["orb"], 0.0))
            else:
                bx0, by0, _brx, _bry = cloud.blob_state(strip, bank["bi"], 0.0)
                anchors.append((bx0, by0))

        # Minimal spanning tree over phase-0 anchors connects the bank chain
        # without spanning across empty space or the pulse text box.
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
        arcs = []
        for dist, a, b in edges:
            if layer != "far":
                continue
            if dist > BANK_BRIDGE_DIST or dist < 24.0:
                continue
            ax, ay = anchors[a]
            bx, by = anchors[b]
            if box is not None and layer == "near":
                blocked = False
                for t in (0.2, 0.35, 0.5, 0.65, 0.8):
                    px = ax + (bx - ax) * t
                    py = ay + (by - ay) * t
                    if box[0] - 2 <= px <= box[2] + 2 and box[1] - 2 <= py <= box[3] + 2:
                        blocked = True
                        break
                if blocked:
                    continue
            rng = np.random.default_rng(
                seed * 2017 + spec["seed"] * 8111 + strip_code * 197 + a * 53 + b * 29)
            bend = rng.uniform(-0.07, 0.07) * dist
            rf_base = BANK_BRIDGE_WIDTH[layer]
            count = max(2, min(4, int(round(
                dist / max(1.0, 1.7 * mean_r)))))
            for k in range(1, count + 1):
                t = (k + rng.uniform(-0.16, 0.16)) / (count + 1)
                perp = (bend * math.sin(math.pi * t)
                        + rng.uniform(-0.34, 0.34) * mean_r)
                rf = rng.uniform(0.76, 1.18) * rf_base
                bridges.append((a, b, t, perp, rf, rng.uniform(0.0, 2.0 * math.pi)))

        # Pulse keeps V15's sweeping top bank arc. Far and mid arcs sit
        # behind the text scrim; near stays clear of the text box.
        if strip == "pulse" and layer == "far":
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
            count, ra0, ra1 = FAR_MIST[strip]
            bh = {"descent": 158.0, "resume": 212.0, "pulse": 158.0}[strip]
            rng = np.random.default_rng(seed * 313 + strip_code * 71 + 29)
            attempts = 0
            while len(ambient) < count and attempts < 100:
                attempts += 1
                ax_ = rng.uniform(14.0, 466.0)
                ay_ = rng.uniform(14.0, bh - 10.0)
                rr = rng.uniform(ra0, ra1)
                if box is not None:
                    if (ax_ + rr > box[0] - 4 and ax_ - rr < box[2] + 4
                            and ay_ + rr > box[1] - 4 and ay_ - rr < box[3] + 4):
                        continue
                ambient.append((ax_, ay_, rr))
        # Snap bridge and mist domes to the same grid at phase 0 so the loop
        # returns exactly and small sub-grid moves do not rewrite pixels.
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
        # Bridges follow their two anchor banks on every frame, so the
        # joined bank chain drifts and breathes with the moving lobes. The
        # phase seed keeps each bridge's outline stable across the loop.
        moving_bridges = []
        for a, b, t, perp, rf, phase_seed in bridges:
            ax_, ay_ = anchor_px[a]
            bx_, by_ = anchor_px[b]
            vx_, vy_ = bx_ - ax_, by_ - ay_
            length = math.hypot(vx_, vy_) + 1e-6
            cx0 = ax_ + vx_ * t - (vy_ / length) * perp * K
            cy0 = ay_ + vy_ * t + (vx_ / length) * perp * K
            off_x = (-cx0) % SNAP_PX
            off_y = (-cy0) % SNAP_PX
            moving_bridges.append((a, b, t, perp, rf, phase_seed,
                                   cx0, cy0))
        snapped_ambient = []
        for bx_, by_, rr in ambient:
            cx0 = bx_ * K
            cy0 = by_ * K
            off_x = (-cx0) % SNAP_PX
            off_y = (-cy0) % SNAP_PX
            snapped_ambient.append((bx_, by_, rr, off_x, off_y))
        snap = BANK_SNAP_PX
        grid_off = []
        for bank in banks:
            if bank["orb"] is not None:
                gx0, gy0 = cloud.lobe_center(strip, layer, bank["orb"], 0.0)
            else:
                gx0, gy0, _b1, _b2 = cloud.blob_state(strip, bank["bi"], 0.0)
            if snap <= 1.0:
                grid_off.append((0.0, 0.0))
            else:
                # Put frame 0 at a cell centre so the loop seam (frame 54 to
                # frame 0) takes the smallest grid step.
                half = snap * 0.5 + 0.001
                grid_off.append(((gx0 * K) % snap + half,
                                 (gy0 * K) % snap + half))
        layout = {"rx": rx_b, "ry": ry_b, "banks": banks,
                  "bridges": moving_bridges, "ambient": snapped_ambient,
                  "grid_off": grid_off}
        anchors0 = _bank_centers(strip, layer, 0.0, layout)
        if snap > 1.0:
            # Put each bridge on its own snap grid through its frame-0 centre,
            # so the loop seam takes the smallest grid step.
            grid_bridges = []
            half = snap * 0.5 + 0.001
            for a, b, t, perp, rf, phase_seed, cx0, cy0 in moving_bridges:
                grid_bridges.append((a, b, t, perp, rf, phase_seed,
                                     cx0 % snap + half, cy0 % snap + half))
            layout["bridges"] = grid_bridges
        else:
            layout["bridges"] = [(*row[:6], 0.0, 0.0) for row in moving_bridges]
        layout["anchors0"] = anchors0
        layouts[layer] = layout
    return layouts


def _bank_centers(strip, layer, phase, layout):
    """Return snapped target-pixel centres for every bank in one layer."""
    K = V16_K
    out = []
    p = phase if LAYER_MOTION[layer] else 0.0
    for bank in layout["banks"]:
        bi = bank["bi"]
        if bank["orb"] is not None:
            oi = bank["orb"]
            bx, by = cloud.lobe_center(strip, layer, oi, p)
        else:
            bx, by, _brx, _bry = cloud.blob_state(strip, bi, p)
            dx, dy = cloud.drift_offset(layer, strip, p)
            bx, by = bx + dx, by + dy
        gain = FAR_MOTION_GAIN[strip] if layer == "far" else 1.0
        if gain != 1.0 and p != 0.0:
            # Scale the travel around the frame-0 centre so the loop and the
            # frame-0 poster geometry stay exact.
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


def _cloud_layer(frame, strip, layer, phase, ctx):
    """Composite one moving V15-style cloud bank layer onto frame.

    Each bound lobe becomes a cluster of overlapping domes. Neighbouring
    clusters are joined by bridge domes, so overlapping lobes merge into a
    continuous bank instead of reading as isolated circles. The bank height
    field erodes against a static fractal noise and gains V15-style rim light.
    Body texture, filament relief, and pass-through light are screen-static,
    so frame-to-frame GIF deltas come mainly from moving silhouettes and rims.
    """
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

    harm = BANK_HARMONIC[layer]
    for ci, (cx, cy) in enumerate(centers):
        bank = layout["banks"][ci]
        _stamp_blob(hgt, cx, cy, rx_b * K, ry_b * K,
                    _dome_amp(mean_r), bank["angle"], harm)
        for ux, uy, rf in bank["satellites"]:
            scx = cx + ux * rx_b * K
            scy = cy + uy * ry_b * K
            sr = rf * mean_r * K
            _stamp_blob(hgt, scx, scy, sr, sr * 0.9,
                        _dome_amp(rf * mean_r),
                        bank["angle"] + 1.3 + rf * 5.0, harm * 0.6)
    # Dense cores belong to the bank clusters only; bridge domes only feed
    # the soft haze and body layers, so the outer cloud joins while the
    # dense cores stay as separate cloud masses instead of a bead chain.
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
        cy = round((ay_ + vy_ * t + (vx_ / length) * perp * K - off_y) / snap) * snap + off_y
        sr = rf * mean_r * K
        _stamp_blob(hgt, cx, cy, sr, sr * 0.88, _dome_amp(rf * mean_r),
                    phase_seed, harm * 0.6)

    if not np.any(hgt > 0):
        return

    soft = FAR_SOFT[strip] if layer == "far" else BANK_SOFT[layer]
    ero = ctx["ero"][layer]
    hgt = np.clip(hgt + BANK_ERODE * ero * (hgt > 0.0), 0.0, None)
    alpha = np.clip((hgt - 0.03) / soft, 0, 1).astype(np.float32)

    sm = gaussian_filter(hgt, 1.0 * V16_LEG)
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

    if layer == "near":
        keep = np.ones_like(alpha)
        gxb, gyb = np.meshgrid(np.arange(w, dtype=np.float32) / K,
                               np.arange(h, dtype=np.float32) / K)
        for other in range(len(cloud.ORBS[strip])):
            ox, oy = cloud.orb_center(strip, other, phase)
            r2c = (gxb - ox) ** 2 + (gyb - oy) ** 2
            protect = np.exp(-r2c / (2 * (ORB_CORE_BASE * 1.15) ** 2))
            keep *= (1 - np.clip(protect * 1.6, 0, 1))
        box = cloud.TEXT_CLEAR.get(strip)
        if box is not None:
            x0b, y0b, x1b, y1b = box
            pad, fade = 2.0, 5.0
            dist = np.minimum.reduce([
                gxb - (x0b - pad), (x1b + pad) - gxb,
                gyb - (y0b - pad), (y1b + pad) - gyb,
            ])
            keep *= np.clip((-dist) / fade, 0, 1)
        edge = ctx["edge"][0]
        keep *= edge[None, :]
        alpha *= keep
        rim *= keep

    mix = spec["color_mix"]
    mix_total = float(mix[0] + mix[1])
    mix_warm = float(mix[1] / mix_total if mix_total > 0 else 0.5)
    opacity = spec["opacity"]
    warmth = np.clip(0.22 * mix_warm + 0.78 * warm_all, 0, 1)[..., None]
    coverage = min(1.0, (0.68 + 0.42 * opacity) * STRIP_COVER[strip])
    if layer == "far":
        # Opaque moving cores: the interior stays constant as the chain
        # drifts over the fixed clouds, so only its silhouette changes.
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
        # V15's recessed pale mist domes sit behind the dark bank mass.
        mist = layout.get("ambient", [])
        if mist:
            amb = np.zeros((h, w), dtype=np.float32)
            # These soft pale mist domes stay fixed; only the dark chain moves.
            dx, dy = 0.0, 0.0
            for bx_, by_, rr, off_x, off_y in mist:
                mx = bx_ * K
                my = by_ * K
                mx = round((mx + off_x) / SNAP_PX) * SNAP_PX - off_x
                my = round((my + off_y) / SNAP_PX) * SNAP_PX - off_y
                _stamp_dome(amb, mx, my, rr * K, rr * K, _dome_amp(rr))
            amb = np.clip(amb + 0.008 * ero * (amb > 0.0), 0.0, None)
            aa = np.clip((amb - 0.03) / 0.10, 0, 1) * FAR_MIST_ALPHA[strip]
            if np.any(aa > 0):
                agy, agx = np.gradient(gaussian_filter(amb, 1.0 * V16_LEG))
                amist_rim = np.clip(np.clip(1.0 - amb / 0.30, 0, 1) * aa
                                    * np.clip(-agy * 25 * K, 0, 1)
                                    * (0.35 + 2.0 * lit_all), 0, 1)
                mist_col = FIELD_HI * 1.20 + lit_col * 0.32 * lit_all[..., None]
                ma = aa[..., None]
                frame *= (1.0 - ma)
                frame += mist_col * ma
                mr = (amist_rim * 0.35)[..., None]
                frame *= (1.0 - mr)
                frame += rim_col * mr
        # Layered diffusion cloud mass: wide soft haze, medium cloud body
        # with lit rim, and a tighter dense core with sculpted relief.
        _composite_cloud_stack(
            frame, hgt, ctx, dark=dark, warmth=warmth, lit_col=lit_col,
            rim_col=rim_col, grain=grain, mottle=mottle,
            sculpt_shade=sculpt_shade, sculpt_rim=sculpt_rim,
            body_rgb=(21, 41, 56), body_warm=(45, 37, 47),
            core_rgb=(9, 19, 31), core_warm=(23, 17, 27),
            rim_gain=0.60, haze_gain=0.60, body_gain=0.72, core_gain=0.82,
            core_src=hgt_core)
        return

    # V15 bank palette: dark navy/slate body that takes filament colour on
    # its sculpted relief. Fine grain adds V15's mottled surface in the dark.
    if layer == "mid":
        body_base = (C(8, 16, 26) * (1 - warmth) + C(16, 12, 18) * warmth) * dark
    else:
        body_base = (C(3, 10, 18) * (1 - warmth) + C(10, 8, 12) * warmth) * dark
    body = body_base * ((0.80 + 0.20 * mottle) * (0.82 + 0.20 * grain))[..., None]
    # Static V15-style sculpted shading and rim arcs keep the bank interior
    # rich without adding frame-to-frame delta cost. Only the silhouette rim
    # below moves with the lobes.
    shade = np.clip(sculpt_shade + 0.04 * mottle, 0, 1)
    cloud_col = body * (1 - shade[..., None]) + ridge_col * shade[..., None]
    sglow = (sculpt_rim * 0.38)[..., None]
    scol = rim_col * 0.72 + lit_col * 0.18
    cloud_col = cloud_col * (1 - sglow) + scol * sglow
    speck = np.clip((grain - 0.72) * 2.2, 0, 1)[..., None]
    cloud_col += speck * (lit_col * 0.24 + body_base * 0.40)

    # Let filaments shine through the banks as V15's fine strands do. Ember
    # filaments get a stronger pass-through so the orange role stays vivid.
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
        lx_b = spec["radii"][0] * (0.55 if not pulse_boost else 0.80)
        ly_b = spec["radii"][1] * (0.55 if not pulse_boost else 0.80)
        for orb_index in range(len(cloud.ORBS[strip])):
            ox, oy = cloud.orb_center(strip, orb_index, phase)
            rx_px = lx_b * K * 1.8
            ry_px = ly_b * K * 1.8
            x0 = max(0, int(math.floor(ox * K - rx_px)))
            x1 = min(w, int(math.ceil(ox * K + rx_px)) + 1)
            y0 = max(0, int(math.floor(oy * K - ry_px)))
            y1 = min(h, int(math.ceil(oy * K + ry_px)) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            yy_, xx_ = np.mgrid[y0:y1, x0:x1]
            gxb = xx_ / K - ox
            gyb = yy_ / K - oy
            g_light = np.exp(-2.2 * ((gxb / lx_b) ** 2 + (gyb / ly_b) ** 2))
            n = np.clip(_sample_texture(tex, xx_, yy_, 0, 0), 0.0, 1.5)
            cl = np.clip(g_light * (0.50 + 0.20 * n), 0, 1)
            tint = CYAN_R[1] if cloud.ORBS[strip][orb_index][6] == 0 else EMBER_R[1]
            frame[y0:y1, x0:x1] += (
                (0.06 * (1.35 if pulse_boost else 1.0) * cl * (opacity / 0.34))[..., None]
                * (tint * 0.85 + FIELD_HI * 0.15)
            )


def _composite_cloud_stack(frame, hgt, ctx, *, dark, warmth, lit_col, rim_col,
                           grain, mottle, sculpt_shade, sculpt_rim,
                           body_rgb, body_warm, core_rgb, core_warm,
                           rim_gain, haze_gain, body_gain, core_gain,
                           core_src=None):
    """Composite one cloud mass as nested diffusion layers.

    Layer 1 is a wide soft slate haze, layer 2 a medium blurred cloud body with
    lit shading and a V15-style rim band, layer 3 a tighter dense core with
    sculpted relief. The mass therefore has soft diffusion on several depth
    levels instead of one flat hard-edged silhouette.
    """
    from scipy.ndimage import gaussian_filter

    K = V16_K
    lit_all = ctx["lit"]
    light_x = ctx["light_x"]
    light_y = ctx["light_y"]

    def grad(field, blur):
        sm = gaussian_filter(field, blur * V16_LEG)
        gy, gx = np.gradient(sm)
        facing = np.clip(-(gx * light_x + gy * light_y) * 30 * K, 0, 1)
        tops = np.clip(-gy * 25 * K, 0, 1)
        return facing, tops

    # 1) outer diffusion haze: wide, soft, low contrast.
    if haze_gain > 0.0:
        hs = gaussian_filter(hgt, 9.0 * V16_LEG)
        a_h = (np.clip((hs - 0.010) / 0.52, 0, 1) * haze_gain).astype(np.float32)[..., None]
        haze_col = ((C(21, 45, 60) * (1 - warmth) + C(45, 37, 48) * warmth)
                    * (0.72 + 0.28 * dark)) * (0.94 + 0.08 * mottle[..., None])
        haze_col = (haze_col * (0.90 + 0.10 * np.clip(0.35 + 2.0 * lit_all, 0, 1)[..., None])
                    + lit_col * (0.10 * lit_all[..., None]))
        frame *= (1.0 - a_h)
        frame += haze_col * a_h

    # 2) cloud body: medium blur with lit shading and rim light.
    if body_gain > 0.0:
        hb = gaussian_filter(hgt, 4.0 * V16_LEG)
        alpha_b = np.clip((hb - 0.03) / 0.40, 0, 1).astype(np.float32)
        facing_b, tops_b = grad(hb, 0.8)
        shell_b = np.clip(1.0 - hb / 0.34, 0, 1) * alpha_b
        rim_b = np.clip(shell_b * np.maximum(facing_b, tops_b)
                        * (0.35 + 2.0 * lit_all), 0, 1).astype(np.float32)
        body = ((C(*body_rgb) * (1 - warmth) + C(*body_warm) * warmth)
                * (0.70 + 0.30 * dark))
        body = body * (0.92 + 0.10 * mottle + 0.06 * grain)[..., None]
        shade_l = np.clip(lit_all * (0.30 + 0.70 * np.maximum(facing_b, tops_b)), 0, 1)[..., None]
        shade_s = np.clip(sculpt_shade * 0.65 + 0.04 * mottle, 0, 1)[..., None]
        shade = np.clip(0.60 * shade_l + 0.32 * shade_s, 0, 1)
        cloud_b = body * (1 - shade) + lit_col * shade
        a_b = (alpha_b * body_gain)[..., None]
        frame *= (1.0 - a_b)
        frame += cloud_b * a_b
        ra = (rim_b * rim_gain)[..., None]
        frame *= (1.0 - ra)
        frame += rim_col * ra + (rim_b ** 3)[..., None] * WHITE * (0.35 * rim_gain)

    # 3) dense core: inner soft mass with sculpted relief.
    if core_gain > 0.0:
        hc = gaussian_filter(hgt if core_src is None else core_src, 2.2 * V16_LEG)
        alpha_c = np.clip((hc - 0.26) / 0.50, 0, 1).astype(np.float32)
        facing_c, tops_c = grad(hc, 0.8)
        core = ((C(*core_rgb) * (1 - warmth) + C(*core_warm) * warmth)
                * (0.72 + 0.28 * dark))
        core = core * (0.92 + 0.08 * mottle + 0.08 * grain)[..., None]
        shade_l = np.clip(lit_all * (0.25 + 0.65 * np.maximum(facing_c, tops_c)), 0, 1)[..., None]
        shade_s = np.clip(sculpt_shade * 0.90 + 0.04 * mottle, 0, 1)[..., None]
        shade = np.clip(0.30 * shade_l + 0.55 * shade_s, 0, 1)
        cloud_c = core * (1 - shade) + (rim_col * 0.45 + lit_col * 0.35) * shade
        sglow = (sculpt_rim * 0.26)[..., None]
        cloud_c = cloud_c * (1 - sglow) + (rim_col * 0.72 + lit_col * 0.16) * sglow
        speck = np.clip((grain - 0.72) * 2.0, 0, 1)[..., None]
        cloud_c += speck * (lit_col * 0.18 + core * 0.30)
        a_c = (alpha_c * core_gain)[..., None]
        frame *= (1.0 - a_c)
        frame += cloud_c * a_c


def _composite_static_clouds(frame, strip, ctx):
    """Composite the fixed V15-style cloud masses as layered diffusion.

    The fixed dome clusters stay still (some clouds stay stationary). Each
    mass gets the same three diffusion levels as the moving clouds, using
    V15's slate palette, so the field has real depth.
    """
    hgt = ctx["static_mid"]
    if not np.any(hgt > 0):
        return
    ero = ctx["ero"]["mid"]
    hgt = np.clip(hgt + BANK_ERODE * ero * (hgt > 0.0), 0.0, None)
    warmth = ctx["warmth"][..., None]
    lit_col = CYAN_R[1] * (1 - warmth) + EMBER_R[1] * warmth
    rim_col = CYAN_R[2] * (1 - warmth) + EMBER_R[2] * warmth
    _composite_cloud_stack(
        frame, hgt, ctx, dark=0.82, warmth=warmth, lit_col=lit_col,
        rim_col=rim_col, grain=ctx["grain"]["mid"], mottle=ctx["mottle"]["mid"],
        sculpt_shade=ctx["sculpt_shade"]["mid"], sculpt_rim=ctx["sculpt_rim"]["mid"],
        body_rgb=(24, 44, 59), body_warm=(48, 38, 48),
        core_rgb=(12, 25, 38), core_warm=(28, 21, 31),
        rim_gain=0.85, haze_gain=0.55, body_gain=0.78, core_gain=0.84)


def _composite_filaments(frame, ctx):
    for alpha, color, additive in ctx["filament_ops"]:
        if additive:
            frame += alpha[..., None] * color
        else:
            a = alpha[..., None]
            frame *= (1.0 - a)
            frame += a * color


def _add_junction_and_glints(frame, strip, phase, ctx):
    K = V16_K
    h, w = ctx["h"], ctx["w"]
    jpts = ctx["junctions"]
    for j, (jx, jy) in enumerate(jpts):
        # Peak the flash between seams, not on phase 0, so the loop wrap falls
        # on the quiet tail of the sequence.
        d = (phase - j / len(jpts) + 0.5 / len(jpts)) % 1.0
        inten = math.exp(-d * 5.5) + math.exp(-(1 - d) * 20)
        pulse_glow = strip == "pulse"
        radius = int(math.ceil(4 * (4.6 if pulse_glow else 3.8) * K))
        x0, x1 = max(0, int(jx - radius)), min(w, int(jx + radius) + 1)
        y0, y1 = max(0, int(jy - radius)), min(h, int(jy + radius) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        gx = xx_ - jx
        gy = yy_ - jy
        r = np.sqrt(gx * gx + gy * gy) + 1e-6
        th = np.arctan2(gy, gx)
        tw = 2.0 * math.pi * phase
        col = CYAN if j % 2 == 0 else EMBER
        # Irregular flare: a bright knot whose reach varies with direction,
        # so it reads as a living spark, not a round disc with a round halo.
        wob = (1.0 + 0.34 * np.sin(2.0 * th + tw + 1.9 * j)
               + 0.22 * np.sin(3.0 * th - tw + 2.7 * j))
        rc = r / wob
        core = np.exp(-rc * rc / (2.0 * (2.2 * K) ** 2))
        halo = np.exp(-rc * rc / (2.0 * ((5.4 if pulse_glow else 3.5) * K) ** 2))
        frame[y0:y1, x0:x1] += inten * (
            core[..., None] * (2.4 if pulse_glow else 2.2) * (0.86 * col + 0.14 * WHITE)
            + halo[..., None] * (0.60 if pulse_glow else 0.58) * col)

    for curve, col, offset in ((ctx["curves"][0], CYAN, 0.0),
                               (ctx["curves"][1], EMBER, 0.5)):
        tt2 = (phase + offset) % 1.0
        sx, sy = curve(np.array([tt2]))
        sx, sy = float(sx[0]), float(sy[0])
        pulse_glow = strip == "pulse"
        radius = int(math.ceil(4 * (3.8 if pulse_glow else 2.3) * K))
        x0, x1 = max(0, int(sx - radius)), min(w, int(sx + radius) + 1)
        y0, y1 = max(0, int(sy - radius)), min(h, int(sy + radius) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        gx = xx_ - sx
        gy = yy_ - sy
        r = np.sqrt(gx * gx + gy * gy) + 1e-6
        th = np.arctan2(gy, gx)
        _t0, _t1 = curve(np.array([tt2 - 0.004, tt2 + 0.004]))
        ta = math.atan2(float(_t1[1] - _t0[1]), float(_t1[0] - _t0[0]))
        # Tapered comet glint: a lens stretched along the ribbon with a soft
        # trailing tail and an elliptical halo, instead of a round dot.
        dpar = gx * math.cos(ta) + gy * math.sin(ta)
        dper = -gx * math.sin(ta) + gy * math.cos(ta)
        wpar = 2.4 if pulse_glow else 1.7
        wper = 1.00 if pulse_glow else 0.75
        core = np.exp(-(dpar * dpar / (2.0 * (wpar * K) ** 2)
                        + dper * dper / (2.0 * (wper * K) ** 2)))
        tail = np.exp(-((dpar + 2.4 * K) ** 2 / (2.0 * (2.2 * K) ** 2)
                        + dper * dper / (2.0 * (1.0 * K) ** 2)))
        hpar = 4.6 if pulse_glow else 3.0
        hper = 3.0 if pulse_glow else 2.1
        halo = np.exp(-(dpar * dpar / (2.0 * (hpar * K) ** 2)
                        + dper * dper / (2.0 * (hper * K) ** 2)))
        # Fade the glint in and out at the curve ends so its wrap at the loop
        # seam does not show, and ease its light down near phase 0.
        fade = float(np.clip(min(tt2, 1.0 - tt2) / 0.05, 0.0, 1.0))
        w_g = min(phase, 1.0 - phase)
        env = 1.0 - 0.62 * math.exp(-(w_g / 0.08) ** 2)
        frame[y0:y1, x0:x1] += fade * env * (
            core[..., None] * (2.8 if pulse_glow else 2.3) * (0.86 * col + 0.14 * WHITE)
            + tail[..., None] * (0.70 if pulse_glow else 0.55) * (0.7 * col + 0.3 * WHITE)
            + halo[..., None] * (0.62 if pulse_glow else 0.60) * col
        )


# Orbs are drawn as condensed light knots: a wobbled bright core that drifts
# with the loop, an eccentric hot spark, and a soft plume, clipped by the
# cloud lobe mask.
def _composite_orbs(frame, strip, phase, ctx):
    K = V16_K
    h, w = ctx["h"], ctx["w"]
    tex = ctx["textures"]["mid"]
    drift = cloud.drift_offset("mid", strip, phase)
    shift_x = drift[0] * K * 0.65
    shift_y = drift[1] * K * 0.65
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
        r2 = gx * gx + gy * gy
        # The union of the cloud lobes is the containment mask. No layer is
        # subtracted from it.
        q_best = np.full(r2.shape, -1e9)
        for layer in cloud.LAYER_ORDER:
            lx, ly = cloud.lobe_center(strip, layer, orb_index, phase)
            rx, ry = cloud.LAYERS[layer]["radii"]
            q = 1.0 - ((xx_ / K - lx) / rx) ** 2 - ((yy_ / K - ly) / ry) ** 2
            q_best = np.maximum(q_best, q)
        cmask = np.clip((q_best - 0.12) / 0.20, 0, 1)
        col = CYAN if tone == 0 else EMBER
        r = np.sqrt(r2) + 1e-6
        th = np.arctan2(gy, gx)
        tw = 2.0 * math.pi * phase
        oi = float(orb_index)
        # Organic outline: the knot's reach varies with direction and drifts
        # with the loop, so the orb reads as an elongated light pocket, not a
        # disc with a halo.
        # Shape motion eases off around phase 0 so the loop wrap is the
        # quietest transition of the cycle.
        rot = tw - 0.6 * math.sin(tw)
        wob = (1.0 + 0.30 * np.sin(2.0 * th + rot + 1.7 * oi)
               + 0.18 * np.sin(3.0 * th - rot + 2.3 * oi))
        rc = r / wob
        core = np.exp(-rc * rc / (2.0 * (ORB_CORE_BASE * 0.75) ** 2))
        # Eccentric hot spark inside the knot.
        sxp = 0.40 * math.cos(2.0 * rot + 1.3 * oi)
        syp = 0.40 * math.sin(2.0 * rot + 1.3 * oi)
        spark = np.exp(-((gx - sxp) ** 2 + (gy - syp) ** 2)
                       / (2.0 * (ORB_CORE_BASE * 0.45) ** 2))
        # Soft light plume: one wide tail that drifts around the knot.
        ang = 1.1 * oi + rot + (0.9 if tone else 0.0)
        ux, uy = math.cos(ang), math.sin(ang)
        al = gx * ux + gy * uy
        al_p = np.maximum(al, 0.0)
        pe = -gx * uy + gy * ux + 0.40 * np.sin(al_p * 1.0 + rot + oi)
        sig_p = 1.10 + 0.38 * al_p
        plume = np.where(al > 0.0,
                         np.exp(-pe * pe / (2.0 * sig_p * sig_p))
                         * np.exp(-al_p / 3.2), 0.0)
        halo = np.exp(-rc * rc / (2.0 * (ORB_CORE_BASE * 2.40) ** 2))
        cm = cmask[..., None]
        hot = 0.86 * col + 0.14 * WHITE
        breath = 0.62 + 0.40 * math.sin(2.0 * rot + 0.7 * oi)
        # Ease the orb light down in a narrow dip at phase 0 so the loop wrap
        # is the quietest transition of the cycle.
        w_o = min(phase, 1.0 - phase)
        env = 1.0 - 0.62 * math.exp(-(w_o / 0.08) ** 2)
        lit = env * breath * (core[..., None] * 2.30 * hot
               + spark[..., None] * 1.70 * WHITE
               + plume[..., None] * 1.25 * col
               + halo[..., None] * 0.92 * col)
        region = frame[y0:y1, x0:x1]
        region += lit * cm
        np.clip(region, 0, 4, out=region)


def _save_gif64(frames, png_path, path, colors=V16_COLORS, dither=1.0):
    """Save with an exact shared palette and Pillow delta transparency."""
    import os

    from PIL import Image
    from scipy.cluster.vq import kmeans2

    rng = np.random.default_rng(1)
    idxs = [i for i in (0, 1, 5, 12, 22, 33, 44, 54) if i < len(frames)]
    parts = [np.asarray(frames[i])[::4, ::4].reshape(-1, 3) for i in idxs]
    px = np.vstack(parts).astype(np.float32)
    lum = px.max(1)
    warm = (px[:, 0] > px[:, 2] + 10) & (px[:, 0] >= 60)
    bright = lum > 110
    samples = [px[rng.integers(0, len(px), min(120000, len(px)))]]
    if warm.any():
        w = px[warm]
        samples.append(w[rng.integers(0, len(w), min(60000, len(w) * 10))])
    if bright.any():
        b = px[bright]
        samples.append(b[rng.integers(0, len(b), min(80000, len(b) * 10))])
    cent, _ = kmeans2(np.vstack(samples), colors, seed=1, minit="++", iter=25)
    cent = np.clip(cent, 0, 255).astype(np.uint8)
    flat = cent.flatten().tolist()
    pal = Image.new("P", (1, 1))
    pal.putpalette(flat)
    bayer = np.array(
        [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
        dtype=np.float32)
    bayer = bayer / 15.0 - 0.5
    out = []
    for frame in frames:
        a = np.asarray(frame, dtype=np.float32)
        h, w = a.shape[:2]
        offset = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * dither
        a = np.clip(a + offset, 0, 255).astype(np.uint8)
        ti = Image.fromarray(a).quantize(palette=pal, dither=Image.Dither.NONE)
        ti.putpalette(flat)
        out.append(ti)
    out[0].save(path, save_all=True, append_images=out[1:], duration=V16_FRAME_MS,
                loop=0, optimize=True, disposal=1)
    with Image.open(path) as gif:
        gif.seek(0)
        gif.convert("RGB").save(png_path, optimize=True)
    return os.path.getsize(path)


def _build_context(strip, BW, BH, curves, junction_t, seed):
    from scipy.ndimage import gaussian_filter

    w, h = V16_TARGET_WIDTH, round(BH * V16_K)
    yy = np.linspace(0, 1, h)[:, None, None]
    base = FIELD + (FIELD_TOP - FIELD) * np.exp(-yy * 7) * (0.75 if strip == "descent" else 0.0)
    neb = v16_fbm(h, w, seed, 40 * V16_LEG)
    background = base + np.clip(neb * 0.5 + 0.3, 0, 1)[..., None] * (FIELD_HI - FIELD)
    star_thresh = 1 - 0.0007 * (682000 / (h * w))
    stars = (np.random.default_rng(seed + 40).random((h, w)) > star_thresh) * 0.8
    background = background + gaussian_filter(stars, 0.7 * V16_LEG)[..., None] * 16

    cyan_f = v16_ribbon(w, h, curves[0], seed + 10)
    ember_f = v16_ribbon(w, h, curves[1], seed + 20)
    rng = np.random.default_rng(seed + 50)
    for k in range(7):
        x0 = rng.uniform(0, BW)
        x3 = rng.uniform(0, BW)
        y0s = -10
        if strip == "descent":
            if k == 0:
                x0 = 292
            else:
                y0s = BH * 0.3
        side = v16_bez([
            (x0, y0s),
            (rng.uniform(0, BW), max(y0s, 0) + BH * 0.3),
            (rng.uniform(0, BW), BH * 0.7),
            (x3, BH + 10),
        ])
        branch = (v16_ribbon(w, h, side, seed + 60 + k, strands=300,
                             spread=rng.uniform(10, 22)) * rng.uniform(0.35, 0.6))
        if k % 2:
            ember_f = ember_f + branch
        else:
            cyan_f = cyan_f + branch

    filament_ops = []
    ridge = (1 - np.abs(v16_fbm(h, w, seed + 90, 2 * V16_K, 4))) ** 5
    for f, R in ((cyan_f, CYAN_R), (ember_f, EMBER_R)):
        gas = v16_tone(gaussian_filter(f, 9 * V16_K), 0.03) * np.clip(ridge * 1.6, 0, 1)
        filament_ops.append((
            np.clip(0.7 * gas, 0, 1).astype(np.float32),
            np.array((R[1] * 0.6 + R[2] * 0.4) * 0.7, dtype=np.float32),
            False,
        ))
    for f, R, k, wc in ((cyan_f, CYAN_R, 0.018, 0.5), (ember_f, EMBER_R, 0.014, 0.18)):
        fine = v16_tone(f, k)
        mid = v16_tone(gaussian_filter(f, 1.5 * V16_K), k * 1.2)
        wide = v16_tone(gaussian_filter(f, 14 * V16_K), k * 1.6)
        filament_ops.append((np.clip(0.18 * wide, 0, 1).astype(np.float32),
                             np.array(R[1] * 0.8, dtype=np.float32), False))
        filament_ops.append((np.clip(0.35 * mid, 0, 1).astype(np.float32),
                             np.array(R[1], dtype=np.float32), False))
        filament_ops.append((np.clip(1.25 * fine, 0, 1).astype(np.float32),
                             np.array(R[2], dtype=np.float32), False))
        filament_ops.append((np.clip(wc * fine ** 3, 0, 1).astype(np.float32),
                             np.array(WHITE, dtype=np.float32), False))
        filament_ops.append((np.clip(0.10 * v16_tone(gaussian_filter(f, 2.5 * V16_K), k * 2.2), 0, None).astype(np.float32),
                             np.array(R[2], dtype=np.float32), True))

    lightc = gaussian_filter(cyan_f, 16 * V16_K)
    lighte = gaussian_filter(ember_f, 16 * V16_K)
    lc = v16_tone(lightc, 0.05)
    le = v16_tone(lighte, 0.05)
    lit = np.clip(lc + le, 0, 1).astype(np.float32)
    warmth = (le / (lc + le + 1e-6)).astype(np.float32)
    ly, lx = np.gradient(gaussian_filter(lightc + lighte, 4 * V16_K))
    nrm = np.hypot(lx, ly) + 1e-9
    light_x = (lx / nrm).astype(np.float32)
    light_y = (ly / nrm).astype(np.float32)

    # Sharp static filament cores let the banks stay translucent along the
    # braid, as V15's fine strands do over its cloud banks.
    fibers = np.clip(v16_tone(cyan_f, 0.018) + v16_tone(ember_f, 0.014), 0, 1).astype(np.float32)

    textures = {}
    ero = {}
    grain = {}
    mottle = {}
    sculpt_shade = {}
    sculpt_rim = {}
    for layer in cloud.LAYER_ORDER:
        spec = cloud.LAYERS[layer]
        lseed = spec["seed"]
        tex = v16_fbm(h, w, seed * 97 + lseed, spec["scale"] * V16_LEG * 1.5, octaves=1)
        textures[layer] = np.clip(0.55 + 0.45 * tex, 0, 1.5).astype(np.float32)
        ero[layer] = v16_fbm(h, w, seed * 97 + lseed * 13 + 5,
                             2.6 * V16_LEG, octaves=3).astype(np.float32)
        grain[layer] = np.clip(
            0.5 + 0.24 * v16_fbm(h, w, seed * 97 + lseed * 13 + 9,
                                 1.1 * V16_LEG, octaves=2), 0, 1.6).astype(np.float32)
        mott = v16_fbm(h, w, seed * 97 + lseed * 13 + 15, 2.4 * V16_LEG, octaves=3)
        mottle[layer] = np.clip(0.5 + 0.30 * mott, 0, 1).astype(np.float32)

        # Screen-static V15 ridge relief: fine swirling ridged noise gives the
        # banks their swept, topographical surface at zero motion cost.
        ridge_s = {"far": 3.4, "mid": 3.0, "near": 2.4}[layer]
        ridge_field = v16_fbm(h, w, seed * 733 + lseed * 31 + 41,
                              ridge_s * V16_LEG, octaves=4)
        sculpt = np.clip(1.0 - np.abs(ridge_field), 0, 1) ** 2.0
        sculpt = gaussian_filter(sculpt, 1.0 * V16_LEG)
        sgy, sgx = np.gradient(sculpt)
        sfacing = np.clip(-(sgx * light_x + sgy * light_y) * 8.0 * V16_K, 0, 1)
        stops = np.clip(-sgy * 6.0 * V16_K, 0, 1)
        normals = np.maximum(sfacing, stops)
        ambient = 0.12 if layer == "far" else 0.14 if layer == "mid" else 0.06
        sculpt_shade[layer] = np.clip(
            normals * (0.05 + 0.88 * lit) + ambient * normals * (1 - lit),
            0, 1).astype(np.float32)
        sculpt_rim[layer] = np.clip(
            np.clip((sculpt - 0.42) / 0.58, 0, 1) * normals
            * (0.14 + 1.9 * lit), 0, 1).astype(np.float32)

    # V15-style static nebula dome clusters hug both filaments. V15 grew
    # recursive dome trees from 2 seeds beside each curve sample; the union
    # of those trees gives the ragged, layered cloud banks its look.
    static_mid = np.zeros((h, w), dtype=np.float32)
    frng = np.random.default_rng(seed * 617 + 131)
    frange = {"descent": 7, "resume": 7, "pulse": 7}[strip]
    froots = {"descent": 1, "resume": 1, "pulse": 1}[strip]
    fscale = {"descent": 0.92, "resume": 0.86, "pulse": 0.98}[strip]
    Kf = V16_K

    def field_dome(ox, oy, rad, depth):
        rt = rad * Kf
        _stamp_blob(static_mid, ox, oy + rt * 0.45, rt, rt * 0.92,
                    min(1.15, (rad / 34.0) ** 0.6),
                    frng.uniform(0.0, 2.0 * math.pi), 0.10)
        if depth < 2:
            for _ in range(int(frng.integers(3, 6))):
                th = frng.uniform(-math.pi, math.pi)
                r = rad / PHI ** frng.uniform(1.0, 1.6)
                field_dome(ox + math.cos(th) * rt * 0.8,
                           oy + math.sin(th) * rt * 0.8, r, depth + 1)

    # The curve helpers return target-pixel coordinates.
    for ci, c in enumerate(curves):
        for t0 in np.linspace(0.04, 0.96, frange):
            px_, py_ = c(np.array([t0]))
            px_, py_ = float(px_[0]), float(py_[0])
            for _ in range(froots):
                side = float(frng.choice([-1.0, 1.0]))
                R = float(frng.choice([13.0, 21.0, 21.0, 34.0])) * fscale * frng.uniform(0.85, 1.15)
                field_dome(px_ + side * (R * 0.6 + frng.uniform(10.0, 30.0)) * Kf,
                           py_ + R * 0.5 * Kf, R, 0)

    edge = (np.minimum(np.linspace(0, 1, w) * 9, 1)[None, :]
            * np.minimum(np.linspace(1, 0, w) * 9, 1)[None, :])

    tt = np.linspace(0, 1, 800)
    ax, ay = curves[0](tt)
    bx, by = curves[1](tt)
    D = np.hypot(ax[:, None] - bx[None, :], ay[:, None] - by[None, :])
    dmin = D.min(1)
    jb = D.argmin(1)
    jpts = []
    for i in range(1, len(tt) - 1):
        if (dmin[i] <= dmin[i - 1] and dmin[i] <= dmin[i + 1]
                and dmin[i] < 8 * V16_K and 0 < ay[i] < h):
            jpts.append(((ax[i] + bx[jb[i]]) / 2, (ay[i] + by[jb[i]]) / 2))
    if not jpts:
        jpts = [(curves[0](np.array([t]))[0][0], curves[0](np.array([t]))[1][0])
                for t in junction_t]
    jpts.sort(key=lambda p: p[1])
    print(strip, "junctions", len(jpts), flush=True)

    return {
        "h": h, "w": w, "base": base, "background": background, "edge": edge,
        "curves": curves, "junctions": jpts, "filament_ops": filament_ops,
        "lit": lit, "warmth": warmth, "light_x": light_x, "light_y": light_y,
        "textures": textures, "fibers": fibers, "banks": _build_bank_layouts(strip, seed),
        "static_mid": static_mid,
        "ero": ero, "grain": grain, "mottle": mottle,
        "sculpt_shade": sculpt_shade, "sculpt_rim": sculpt_rim,
    }


def _render_strip(name, BW, BH, curves, junctions, out_dir, text=None, seed=7):
    from PIL import Image, ImageFilter

    ctx = _build_context(name, BW, BH, curves, junctions, seed)
    frames = []
    n = V16_FRAMES
    for i in range(n):
        phase = i / n
        frame = ctx["background"].copy()
        # Fixed V15-style cloud masses sit behind the drifting far chain, so
        # the dark moving cores stay visible against the slate cloud banks.
        _composite_static_clouds(frame, name, ctx)
        _cloud_layer(frame, name, "far", phase, ctx)
        _composite_filaments(frame, ctx)
        _add_junction_and_glints(frame, name, phase, ctx)
        _cloud_layer(frame, name, "mid", phase, ctx)
        # Fade the background, filaments, and cloud banks into the horizontal
        # edges, then keep the contained orb cores and foreground wisps.
        frame = ctx["base"] + (frame - ctx["base"]) * ctx["edge"][..., None]
        _composite_orbs(frame, name, phase, ctx)
        _cloud_layer(frame, name, "near", phase, ctx)
        if text:
            frame = v16_draw_text(np.clip(frame, 0, 1), text, ctx["w"], ctx["h"])
        image = Image.fromarray((v16_grade(frame) * 255).astype("uint8")).filter(
            ImageFilter.UnsharpMask(0.7 * V16_K, 140, 2))
        frames.append(v16_hero_blend(image, out_dir) if name == "descent" else image)
        if i == 0 or i == n - 1:
            print(name, "frame", i, flush=True)
    return frames


def render_v16_strips(output):
    """Render descent, resume, and pulse strips into output."""
    _check_owner_alignment()
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    curves = {
        "descent": (480, 158, [v16_bez([(183, -14), (196, 50), (20, 110), (160, 168)]),
                               v16_bez([(130, -14), (74, 26), (340, 110), (190, 168)])], [0.34, 0.62, 0.9]),
        "resume": (480, 212, [v16_bez([(160, -10), (40, 90), (460, 120), (300, 222)]),
                              v16_bez([(190, -10), (430, 70), (60, 150), (320, 222)])], [0.25, 0.5, 0.78]),
        "pulse": (480, 158, [v16_bez([(300, -10), (520, 40), (520, 150), (420, 170)]),
                             v16_bez([(320, -10), (-40, 40), (-40, 150), (60, 170)])], [0.12, 0.88]),
    }
    total = 0
    for name in cloud.STRIPS:
        BW, BH, specs, junctions = curves[name]
        seed = {"descent": 11, "resume": 23, "pulse": 37}[name]
        text = ("Explore the projects.", "Build with me.") if name == "pulse" else None
        frames = _render_strip(name, BW, BH, specs, junctions, output, text=text, seed=seed)
        gif_path = output / f"stitch-{name}.gif"
        png_path = output / f"stitch-{name}.png"
        size = _save_gif64(frames, png_path, gif_path, colors=V16_COLORS, dither=0.6)
        total += size
        print(f"{name}: {frames[0].size[0]}x{frames[0].size[1]}, {len(frames)} frames, {size} bytes", flush=True)
    print(f"total GIF bytes: {total}", flush=True)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("private-review") / "v16-cloud",
        help="Directory for candidate GIF and PNG bytes.",
    )
    args = parser.parse_args()
    render_v16_strips(args.output)


if __name__ == "__main__":
    main()

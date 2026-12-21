#!/usr/bin/env python3
"""Render the V16 Convergence seam strips with animated cloud layers.

This script is artwork tooling only. It does not change the accepted V15
release, catalog, or README. Candidate GIF and PNG bytes are written to the
private review workspace passed with --output; they are not published.

The cloud layer fields, drift, lobe paths, orb paths, and containment geometry
come from scripts/profile_cloud_motion.py. The renderer and verifier therefore
share one deterministic owner. The reviewed V15 renderer stays unchanged.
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
VISUAL_SCALE = {"far": 1.55, "mid": 1.35, "near": 1.0}
# Lobe centers snap to a small pixel grid. The step stays below the owner's
# 2 base-pixel tracking tolerance and is sub-pixel at phone width; it keeps
# silhouette edges stable between grid crossings, which cuts GIF delta cost.
SNAP_PX = 3.0
STRIP_CLOUD_SCALE = {"descent": 1.0, "resume": 0.86, "pulse": 0.92}
STRIP_DARK = {"descent": 1.0, "resume": 0.65, "pulse": 0.38}
STRIP_COVER = {"descent": 1.0, "resume": 1.18, "pulse": 1.12}
STRIP_FAR_SCALE = {"descent": 1.0, "resume": 1.22, "pulse": 1.0}
# Grid phases keep the last frame to frame 0 transition free of silhouette
# jumps; every offset stays inside the 3 px grid cell.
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


def _cloud_layer(frame, strip, layer, phase, ctx):
    """Composite one moving cloud layer onto frame for the current phase.

    The layer builds one union mask from every bound lobe. Overlapping lobes
    merge into the same cloud bank instead of double-blending. The body colour
    depends only on static filament light and the layer's colour mix, so the
    moving bank interior is stable between frames while silhouettes and rims
    track the orb paths and layer drift.
    """
    K = V16_K
    h, w = ctx["h"], ctx["w"]
    spec = cloud.LAYERS[layer]
    tex = ctx["textures"][layer]
    drift = cloud.drift_offset(layer, strip, phase)
    shift_x = drift[0] * K * 0.65
    shift_y = drift[1] * K * 0.65
    scale = VISUAL_SCALE[layer] * STRIP_CLOUD_SCALE[strip]
    if layer == "far":
        scale *= STRIP_FAR_SCALE[strip]
    opacity = spec["opacity"]
    mix = spec["color_mix"]
    mix_total = float(mix[0] + mix[1])
    mix_warm = float(mix[1] / mix_total if mix_total > 0 else 0.5)
    edge = ctx["edge"][0]
    lit_all = ctx["lit"]
    warm_all = ctx["warmth"]
    lx_all = ctx["light_x"]
    ly_all = ctx["light_y"]

    layer_alpha = np.zeros((h, w), dtype=np.float32)
    layer_rim = np.zeros((h, w), dtype=np.float32)

    for orb_index in range(len(cloud.ORBS[strip])):
        bx, by = cloud.lobe_center(strip, layer, orb_index, phase)
        off_x, off_y = SNAP_OFFSETS[strip][layer][orb_index]
        cx = round((bx * K + off_x) / SNAP_PX) * SNAP_PX - off_x
        cy = round((by * K + off_y) / SNAP_PX) * SNAP_PX - off_y
        rx = spec["radii"][0] * scale * K
        ry = spec["radii"][1] * scale * K
        x0 = max(0, int(math.floor(cx - rx * 1.05)))
        x1 = min(w, int(math.ceil(cx + rx * 1.05)) + 1)
        y0 = max(0, int(math.floor(cy - ry * 1.05)))
        y1 = min(h, int(math.ceil(cy + ry * 1.05)) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        dx = (xx_ - cx) / rx
        dy = (yy_ - cy) / ry
        # Low-frequency angular harmonics give each bank an organic, lumpy
        # silhouette instead of a perfect ellipse. Interior alpha saturates,
        # so only the outer contour changes between frames.
        lphase = 0.7 + orb_index * 1.9 + cloud.LAYERS[layer]["seed"] * 0.013
        theta = np.arctan2(dy, dx)
        mod = 1.0 + 0.06 * np.cos(3 * theta + lphase) + 0.03 * np.cos(5 * theta + 2 * lphase + 0.7)
        dx = dx / mod
        dy = dy / mod
        q = 1.0 - dx * dx - dy * dy
        n = np.clip(_sample_texture(tex, xx_, yy_, shift_x, shift_y), 0.0, 1.5)

        if layer == "far":
            shape = q * 0.94
            alpha = np.clip((shape - 0.02) / 0.03, 0, 1)
            height = np.sqrt(np.clip(shape, 0, None))
        elif layer == "mid":
            shape = q * 0.94
            alpha = np.clip((shape - 0.03) / 0.03, 0, 1)
            height = np.sqrt(np.clip(shape, 0, None))
        else:
            shape = q * 0.93
            alpha = np.clip((shape - 0.03) / 0.035, 0, 1)
            height = np.sqrt(np.clip(shape, 0, None))
        if not np.any(alpha > 0):
            continue

        gyp, gxp = np.gradient(height)
        lit_p = lit_all[y0:y1, x0:x1]
        lxp = lx_all[y0:y1, x0:x1]
        lyp = ly_all[y0:y1, x0:x1]
        facing = np.clip(-(gxp * lxp + gyp * lyp) * 30 * K, 0, 1)
        tops = np.clip(-gyp * 25 * K, 0, 1)
        if layer == "mid":
            edge_shell = np.clip(1 - height / 0.08, 0, 1) * alpha
            rim = np.clip(edge_shell * np.maximum(facing, tops) * (0.5 + 2.4 * lit_p), 0, 1)
        else:
            rim = np.zeros_like(alpha)

        if layer == "near":
            keep = np.ones_like(alpha)
            gxb, gyb = xx_ / K, yy_ / K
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
            keep *= edge[x0:x1][None, :]
            alpha = alpha * keep
            rim = rim * keep

        layer_alpha[y0:y1, x0:x1] = np.maximum(
            layer_alpha[y0:y1, x0:x1], alpha.astype(np.float32))
        layer_rim[y0:y1, x0:x1] = np.maximum(
            layer_rim[y0:y1, x0:x1], rim.astype(np.float32))

    if not np.any(layer_alpha > 0):
        return

    warmth = np.clip(0.55 * mix_warm + 0.45 * warm_all, 0, 1)[..., None]
    # Owner opacity stays the layer's contribution weight. Coverage lifts
    # each layer toward the opaque, crisp bank body of the accepted V15 art so
    # the banks mask filament haze instead of reading as flat translucent haze.
    coverage = min(1.0, (0.68 + 0.42 * opacity) * STRIP_COVER[strip])
    dark = STRIP_DARK[strip]
    if layer == "far":
        far_col = (C(10, 23, 34) * (1 - warmth) + C(28, 20, 28) * warmth) * dark
        a = (layer_alpha * coverage)[..., None]
        frame *= (1.0 - a)
        frame += (far_col * 0.9 + FIELD_HI * 0.1) * a
        return

    body_col = (C(2, 7, 13) * (1 - warmth) + C(12, 7, 11) * warmth) if layer == "mid" else (
        C(1, 5, 10) * (1 - warmth) + C(8, 5, 8) * warmth)
    body_col = body_col * dark
    lit_col = CYAN_R[1] * (1 - warmth) + EMBER_R[1] * warmth
    rim_col = CYAN_R[2] * (1 - warmth) + EMBER_R[2] * warmth
    shade = np.clip(lit_all * 0.55, 0, 1)[..., None]
    cloud_col = body_col * (1 - shade) + lit_col * shade
    # Let luminous filament cores shine through the mid and near banks. Ember
    # filaments get a stronger pass-through so the orange role stays vivid.
    core_boost = np.clip(lit_all * 1.6, 0, 1)
    local_cover = (coverage * (1.0 - core_boost * (0.24 + 0.55 * warm_all)))[..., None]
    a = layer_alpha[..., None] * local_cover
    frame *= (1.0 - a)
    frame += cloud_col * a

    rim_gain = 0.65 + 0.15 * opacity
    ra = (layer_rim * rim_gain)[..., None]
    frame *= (1.0 - ra)
    frame += rim_col * ra + (layer_rim ** 3)[..., None] * WHITE * (0.12 * rim_gain)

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
        d = (phase - j / len(jpts)) % 1.0
        inten = math.exp(-d * 5.5) + math.exp(-(1 - d) * 20)
        pulse_glow = strip == "pulse"
        radius = int(math.ceil(4 * (6.0 if pulse_glow else 5) * K))
        x0, x1 = max(0, int(jx - radius)), min(w, int(jx + radius) + 1)
        y0, y1 = max(0, int(jy - radius)), min(h, int(jy + radius) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        r2 = (xx_ - jx) ** 2 + (yy_ - jy) ** 2
        core = np.exp(-r2 / (2 * (2.2 * K) ** 2))
        halo = np.exp(-r2 / (2 * ((6.0 if pulse_glow else 3.5) * K) ** 2))
        col = CYAN if j % 2 == 0 else EMBER
        frame[y0:y1, x0:x1] += inten * (
            core[..., None] * (1.6 if pulse_glow else 1.1)
            + halo[..., None] * (0.32 if pulse_glow else 0.24) * col)

    for curve, col, offset in ((ctx["curves"][0], CYAN, 0.0),
                               (ctx["curves"][1], EMBER, 0.5)):
        tt2 = (phase + offset) % 1.0
        sx, sy = curve(np.array([tt2]))
        sx, sy = float(sx[0]), float(sy[0])
        pulse_glow = strip == "pulse"
        radius = int(math.ceil(4 * (4.4 if pulse_glow else 2.8) * K))
        x0, x1 = max(0, int(sx - radius)), min(w, int(sx + radius) + 1)
        y0, y1 = max(0, int(sy - radius)), min(h, int(sy + radius) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        r2 = (xx_ - sx) ** 2 + (yy_ - sy) ** 2
        frame[y0:y1, x0:x1] += (
            (np.exp(-r2 / (2 * (1.8 * K) ** 2)) * (1.6 if pulse_glow else 0.9))[..., None]
            + (np.exp(-r2 / (2 * ((4.4 if pulse_glow else 2.6) * K) ** 2))
               * (0.30 if pulse_glow else 0.22))[..., None] * col
        )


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
        core = np.exp(-r2 / (2 * (ORB_CORE_BASE * 0.65) ** 2))
        halo = np.exp(-r2 / (2 * (ORB_CORE_BASE * 1.9) ** 2))
        wisp = np.exp(-r2 / (2 * (cloud.ORB_HALO_BASE * 1.15) ** 2))
        col = CYAN if tone == 0 else EMBER
        cm = cmask[..., None]
        glow = (core[..., None] * 0.85 + halo[..., None] * 0.18 * col) * cm
        region = frame[y0:y1, x0:x1]
        tex_p = np.clip(_sample_texture(tex, xx_, yy_, 0, 0), 0, 1.4)
        wisp_tint = CYAN_R[1] if tone == 0 else EMBER_R[1]
        wisp_col = (0.11 * wisp[..., None] * (0.45 + 0.35 * tex_p)[..., None] * cm * wisp_tint)
        region += glow * (0.85 * col + 0.15 * WHITE) + wisp_col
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

    textures = {}
    for layer in cloud.LAYER_ORDER:
        spec = cloud.LAYERS[layer]
        tex = v16_fbm(h, w, seed * 97 + spec["seed"], spec["scale"] * V16_LEG * 1.5, octaves=1)
        textures[layer] = np.clip(0.55 + 0.45 * tex, 0, 1.5).astype(np.float32)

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
        "textures": textures,
    }


def _render_strip(name, BW, BH, curves, junctions, out_dir, text=None, seed=7):
    from PIL import Image, ImageFilter

    ctx = _build_context(name, BW, BH, curves, junctions, seed)
    frames = []
    n = V16_FRAMES
    for i in range(n):
        phase = i / n
        frame = ctx["background"].copy()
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

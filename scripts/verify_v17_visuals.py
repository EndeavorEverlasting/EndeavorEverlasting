#!/usr/bin/env python3
"""Verifier for the V17 natural-geometry owner and private candidate strips.

This verifier checks the deterministic V17 owner fields, the V16 non-regression
floor, and (with --input) a private candidate directory. It never publishes
artwork, edits the catalog, or changes accepted V16 bytes or floor records.
"""
import argparse
import cmath
import hashlib
import json
import math
from pathlib import Path
from struct import unpack
import sys

import profile_cloud_motion_v17 as cloud
import verify_profile_visuals as visuals

ProfileCheckError = visuals.ProfileCheckError
require = visuals.require

# Starting V17 shape gates. They are intentionally stricter than the V16
# baseline and are measured against decoded/owner geometry. Freeze the final
# thresholds in quality_floor_v17 only at release acceptance.
AMBIENT_GATE = {
    "min_span": 0.25,
    "min_high_order_fraction": 0.30,
    "min_orders_ge4": 3,
    "min_max_order": 7,
    "min_ellipse_residual": 0.10,
}
BANK_GATE = {
    "min_span": 0.08,
    "min_high_order_fraction": 0.35,
    "min_orders_ge4": 2,
    "min_max_order": 7,
    "min_ellipse_residual": 0.03,
}
ORB_GATE = {
    "min_span": 0.15,
    "min_high_order_fraction": 0.25,
    "min_orders_ge4": 2,
    "min_max_order": 7,
    "min_ellipse_residual": 0.03,
}
MASK_GATE = {
    "min_span": 0.12,
    "min_high_order_fraction": 0.30,
    "min_orders_ge4": 2,
    "min_max_order": 7,
    "min_ellipse_residual": 0.02,
}
MIN_DEROTATED_RESIDUAL = 0.03
MAX_NET_SPIN_RAD = math.pi  # less than half a turn over the 55-frame loop
MAX_PHASE_RANGE_RAD = math.pi  # no harmonic may complete a hidden full turn
MIN_INDEPENDENT_PHASE_RATES = 2
V17_DIMENSIONS = {
    "stitch-descent.gif": (2048, 674),
    "stitch-resume.gif": (2048, 905),
    "stitch-pulse.gif": (2048, 674),
}
STRIP_NAMES = ("descent", "resume", "pulse")


def _profile(radius_fn, samples=128):
    return [float(radius_fn(2.0 * math.pi * k / samples)) for k in range(samples)]


def _harmonic_amplitudes(values):
    n = len(values)
    mean = sum(values) / n
    amps = {}
    for k in range(1, n // 2 + 1):
        c = sum(values[i] * math.cos(2.0 * math.pi * k * i / n) for i in range(n))
        s = sum(values[i] * math.sin(2.0 * math.pi * k * i / n) for i in range(n))
        amps[k] = 2.0 * math.hypot(c, s) / n
    return mean, amps


def shape_metrics(radius_fn, samples=128):
    """Measure a deterministic radial shape field for irregularity gates."""
    values = _profile(radius_fn, samples)
    n = len(values)
    require(all(math.isfinite(v) and v > 0 for v in values),
            "V17 shape field must stay finite and positive.")
    mean, amps = _harmonic_amplitudes(values)
    require(mean > 0, "V17 shape field needs a positive mean radius.")
    span = (max(values) - min(values)) / mean
    circle_residual = math.sqrt(sum((v - mean) ** 2 for v in values) / n) / mean
    total_amp = sum(amps.values())
    if total_amp <= 1e-9:
        return {
            "span_ratio": span,
            "circle_residual": circle_residual,
            "ellipse_residual": circle_residual,
            "high_order_fraction": 0.0,
            "orders_ge4": 0,
            "max_order": 0,
            "mean_radius": mean,
        }
    high_order_fraction = sum(amp for k, amp in amps.items() if k >= 4) / total_amp
    orders_ge4 = sum(1 for k, amp in amps.items()
                     if k >= 4 and amp >= 0.02 * mean)
    max_order = max((k for k, amp in amps.items() if amp >= 0.02 * mean), default=0)
    # Best-fit ellipse removes only the second harmonic; other regular terms
    # (3rd, 5th, 7th, 11th) remain in the residual. This catches a clean
    # ellipse or a low-order regular blob.
    cos2 = sum(values[i] * math.cos(2.0 * math.pi * 2 * i / n) for i in range(n)) * 2 / n
    sin2 = sum(values[i] * math.sin(2.0 * math.pi * 2 * i / n) for i in range(n)) * 2 / n
    ellipse_residual = math.sqrt(sum(
        (values[i] - (mean + cos2 * math.cos(2.0 * math.pi * 2 * i / n)
                      + sin2 * math.sin(2.0 * math.pi * 2 * i / n))) ** 2
        for i in range(n)) / n) / mean
    return {
        "span_ratio": span,
        "circle_residual": circle_residual,
        "ellipse_residual": ellipse_residual,
        "high_order_fraction": high_order_fraction,
        "orders_ge4": orders_ge4,
        "max_order": max_order,
        "mean_radius": mean,
    }


def require_shape_irregularity(label, radius_fn, gate):
    metrics = shape_metrics(radius_fn)
    require(metrics["span_ratio"] >= gate["min_span"],
            f"{label} shape is too circular: span ratio {metrics['span_ratio']:.4f} "
            f"is below {gate['min_span']:.2f}.")
    require(metrics["high_order_fraction"] >= gate["min_high_order_fraction"],
            f"{label} lacks high-order angular irregularity: fraction "
            f"{metrics['high_order_fraction']:.4f} is below "
            f"{gate['min_high_order_fraction']:.2f}.")
    require(metrics["orders_ge4"] >= gate["min_orders_ge4"],
            f"{label} needs at least {gate['min_orders_ge4']} unequal angular "
            f"harmonics of order 4 or higher; measured {metrics['orders_ge4']}.")
    require(metrics["max_order"] >= gate["min_max_order"],
            f"{label} needs a harmonic of order {gate['min_max_order']} or higher; "
            f"measured {metrics['max_order']}.")
    require(metrics["ellipse_residual"] >= gate["min_ellipse_residual"],
            f"{label} still fits a clean ellipse: residual "
            f"{metrics['ellipse_residual']:.4f} is below "
            f"{gate['min_ellipse_residual']:.2f}.")
    return metrics


def _wrap_angle(angle):
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def _dft_coeff(profile, order):
    n = len(profile)
    return sum(profile[i] * cmath.exp(-2j * math.pi * order * i / n)
               for i in range(n)) / n


def rotation_metrics(profiles):
    """Measure rigid rotation and non-rigid shape residual over the loop.

    Each angular harmonic has a complex phase. A rigid full-turn orb turns its
    dominant harmonic phase by about 2*pi over the loop, and a rigid template
    leaves near-zero residual after de-rotating. V17 phases stay bounded
    periodic sums with several independent rates, so the net turn is small
    and the de-rotated residual stays significant.
    """
    require(len(profiles) >= 2, "V17 rotation check needs at least two frames.")
    n = len(profiles[0])
    require(n >= 32, "V17 rotation check needs at least 32 angular samples.")
    for profile in profiles:
        require(len(profile) == n, "V17 rotation profiles must have equal length.")
        mean = sum(profile) / n
        require(mean > 0 and all(math.isfinite(v) for v in profile),
                "V17 orb profile must stay positive and finite.")
    orders = tuple(range(1, min(16, n // 2)))
    coeffs = [[_dft_coeff(profile, order) for order in orders]
              for profile in profiles]
    ref_mean = sum(profiles[0]) / n
    active = [index for index, order in enumerate(orders)
              if max(abs(frame[index]) for frame in coeffs) >= 1e-4 * ref_mean]
    require(active, "V17 orb shape has no angular variation.")
    net_phases, phase_ranges, amplitudes = [], {}, {}
    for index in active:
        values = [cmath.phase(frame[index]) for frame in coeffs]
        unwrapped = [values[0]]
        for value in values[1:]:
            delta = _wrap_angle(value - unwrapped[-1])
            unwrapped.append(unwrapped[-1] + delta)
        net_phases.append(abs(unwrapped[-1] - unwrapped[0]))
        phase_ranges[orders[index]] = max(unwrapped) - min(unwrapped)
        amplitudes[orders[index]] = sum(abs(frame[index]) for frame in coeffs) / len(coeffs)
    dominant = max(amplitudes, key=amplitudes.get)
    dominant_index = orders.index(dominant)
    dominant_phases = [cmath.phase(frame[dominant_index]) for frame in coeffs]
    unwrapped_dominant = [dominant_phases[0]]
    for value in dominant_phases[1:]:
        unwrapped_dominant.append(unwrapped_dominant[-1]
                                  + _wrap_angle(value - unwrapped_dominant[-1]))
    ref_energy = sum(abs(coeffs[0][index]) ** 2 for index in active)
    residuals = []
    for frame_index, frame in enumerate(coeffs[1:], start=1):
        phase_offset = unwrapped_dominant[frame_index] - unwrapped_dominant[0]
        alpha = -phase_offset / dominant
        diff_energy = sum(abs(frame[index] * cmath.exp(1j * orders[index] * alpha)
                              - coeffs[0][index]) ** 2 for index in active)
        residuals.append(math.sqrt(diff_energy / ref_energy) if ref_energy else 0.0)
    return {
        "net_spin_rad": max(net_phases),
        "max_phase_range_rad": max(phase_ranges.values()),
        "mean_derotated_residual": sum(residuals) / len(residuals),
        "min_derotated_residual": min(residuals),
        "dominant_order": dominant,
    }


def phase_rate_deltas(strip, orb_index, channel="core"):
    """Return signed harmonic phase changes for one orb shape."""
    a = cloud.orb_harmonic_terms(strip, orb_index, 0.0, channel)
    b = cloud.orb_harmonic_terms(strip, orb_index, 0.25, channel)
    deltas = [_wrap_angle(pb - pa)
              for (_ka, _wa, pa), (_kb, _wb, pb) in zip(a, b)]
    distinct = {round(abs(delta), 5) for delta in deltas if abs(delta) > 1e-6}
    return deltas, len(distinct)


def check_v17_shape_gates():
    """Check irregular contours for mist, banks, orbs, glow, and masks."""
    summary = {
        "ambient_patches": 0,
        "bank_profiles": 0,
        "orb_profiles": 0,
        "mask_profiles": 0,
        "min_span_ratio": None,
        "min_high_order_fraction": None,
    }
    minima = []

    def record(metrics):
        minima.append(metrics)
        value = metrics["span_ratio"]
        if summary["min_span_ratio"] is None or value < summary["min_span_ratio"]:
            summary["min_span_ratio"] = value
        value = metrics["high_order_fraction"]
        if summary["min_high_order_fraction"] is None or value < summary["min_high_order_fraction"]:
            summary["min_high_order_fraction"] = value

    for strip in cloud.STRIPS:
        patches = cloud.ambient_patches(strip)
        require(len(patches) == cloud.FAR_MIST[strip][0],
                f"V17 ambient mist count on {strip} does not match the V16 layout count.")
        for index, patch in enumerate(patches):
            metrics = require_shape_irregularity(
                f"V17 ambient mist {strip} patch {index}",
                lambda theta, patch=patch: cloud.ambient_radius_factor(theta, patch),
                AMBIENT_GATE)
            record(metrics)
            summary["ambient_patches"] += 1

        for layer in cloud.LAYER_ORDER:
            for seed in (0.0, 0.7, 1.9):
                for phase in (0.0, 14 / cloud.FRAMES, 27 / cloud.FRAMES, 41 / cloud.FRAMES):
                    metrics = require_shape_irregularity(
                        f"V17 cloud bank {strip} layer {layer} seed {seed} phase {phase:.3f}",
                        lambda theta, layer=layer, seed=seed, phase=phase:
                            cloud.bank_radius_factor(theta, layer, phase, seed),
                        BANK_GATE)
                    record(metrics)
                    summary["bank_profiles"] += 1

        for orb_index in range(len(cloud.ORBS[strip])):
            for phase in (0.0, 14 / cloud.FRAMES, 27 / cloud.FRAMES, 41 / cloud.FRAMES):
                for channel in ("core", "halo"):
                    metrics = require_shape_irregularity(
                        f"V17 orb {strip} orb {orb_index} {channel} phase {phase:.3f}",
                        lambda theta, strip=strip, orb_index=orb_index, phase=phase, channel=channel:
                            cloud.orb_radius_factor(theta, strip, orb_index, phase, channel),
                        ORB_GATE)
                    record(metrics)
                    summary["orb_profiles"] += 1
            for name, factor in (("near_protect", cloud.near_protect_factor),
                                 ("cloud_light", cloud.cloud_light_factor)):
                for phase in (0.0, 14 / cloud.FRAMES, 27 / cloud.FRAMES, 41 / cloud.FRAMES):
                    metrics = require_shape_irregularity(
                        f"V17 {name} {strip} orb {orb_index} phase {phase:.3f}",
                        lambda theta, factor=factor, strip=strip, orb_index=orb_index, phase=phase:
                            factor(theta, strip, orb_index, phase),
                        MASK_GATE)
                    record(metrics)
                    summary["mask_profiles"] += 1
    return summary


def check_v17_non_rigid_rotation(samples=96):
    """Check that no orb is a rigid spinning template."""
    summary = {
        "orb_channels": 0,
        "max_net_spin_rad": 0.0,
        "min_derotated_residual": None,
        "min_independent_phase_rates": None,
    }
    for strip in cloud.STRIPS:
        for orb_index in range(len(cloud.ORBS[strip])):
            for channel in ("core", "halo"):
                deltas, distinct = phase_rate_deltas(strip, orb_index, channel)
                require(distinct >= MIN_INDEPENDENT_PHASE_RATES,
                        f"V17 orb {strip} orb {orb_index} {channel} needs at least "
                        f"{MIN_INDEPENDENT_PHASE_RATES} independent harmonic phase rates; "
                        f"measured {distinct}.")
                require(any(delta > 1e-3 for delta in deltas)
                        and any(delta < -1e-3 for delta in deltas),
                        f"V17 orb {strip} orb {orb_index} {channel} needs a harmonic "
                        f"that does not share the main phase direction.")
                profiles = [
                    _profile(lambda theta, strip=strip, orb_index=orb_index,
                                    frame=frame, channel=channel:
                             cloud.orb_radius_factor(theta, strip, orb_index,
                                                     frame / cloud.FRAMES, channel),
                             samples)
                    for frame in range(cloud.FRAMES)
                ]
                metrics = rotation_metrics(profiles)
                require(metrics["net_spin_rad"] <= MAX_NET_SPIN_RAD,
                        f"V17 orb {strip} orb {orb_index} {channel} still spins rigidly: "
                        f"net harmonic turn {metrics['net_spin_rad']:.4f} rad exceeds "
                        f"{MAX_NET_SPIN_RAD:.4f} rad.")
                require(metrics["max_phase_range_rad"] <= MAX_PHASE_RANGE_RAD,
                        f"V17 orb {strip} orb {orb_index} {channel} has a hidden full-turn "
                        f"harmonic: phase range {metrics['max_phase_range_rad']:.4f} rad "
                        f"exceeds {MAX_PHASE_RANGE_RAD:.4f} rad.")
                require(metrics["mean_derotated_residual"] >= MIN_DEROTATED_RESIDUAL,
                        f"V17 orb {strip} orb {orb_index} {channel} is a rotating template: "
                        f"de-rotated residual {metrics['mean_derotated_residual']:.4f} "
                        f"is below {MIN_DEROTATED_RESIDUAL:.4f}.")
                summary["orb_channels"] += 1
                summary["max_net_spin_rad"] = max(summary["max_net_spin_rad"],
                                                  metrics["net_spin_rad"])
                if (summary["min_derotated_residual"] is None
                        or metrics["mean_derotated_residual"] < summary["min_derotated_residual"]):
                    summary["min_derotated_residual"] = metrics["mean_derotated_residual"]
                if (summary["min_independent_phase_rates"] is None
                        or distinct < summary["min_independent_phase_rates"]):
                    summary["min_independent_phase_rates"] = distinct
    return summary


def check_v17_cloud_layers(layers=None, offsets=None, visibility=None):
    """Check V17 layer specs, extra veil, order, drift, loop, and visibility."""
    selected = cloud.layers_for(layers)
    require(isinstance(selected, dict) and len(selected) >= len(cloud.LAYER_ORDER),
            "V17 cloud layers need far, mid, veil, and near layers.")
    for name in cloud.LAYER_ORDER:
        require(name in selected and isinstance(selected[name], dict),
                f"V17 cloud layers need a {name} layer.")
    require("veil" in selected, "V17 needs at least one extra diffusion veil layer.")
    seen = {key: set() for key in ("seed", "scale", "opacity", "color_mix", "draw_order")}
    for name, spec in selected.items():
        require(isinstance(spec, dict), f"V17 cloud layer {name} must be a dictionary.")
        seed = spec.get("seed")
        require(isinstance(seed, int) and not isinstance(seed, bool),
                f"V17 cloud layer {name} needs an integer seed.")
        scale = spec.get("scale")
        require(type(scale) in (int, float) and math.isfinite(scale) and scale > 0,
                f"V17 cloud layer {name} needs a positive scale.")
        opacity = spec.get("opacity")
        measured_opacity = opacity
        if isinstance(visibility, dict):
            measured_opacity = visibility.get(name, opacity)
        require(type(opacity) in (int, float) and math.isfinite(opacity)
                and cloud.MIN_LAYER_OPACITY <= opacity <= 1.0,
                f"V17 cloud layer {name} needs visible opacity at least "
                f"{cloud.MIN_LAYER_OPACITY}.")
        require(type(measured_opacity) in (int, float) and math.isfinite(measured_opacity)
                and cloud.MIN_LAYER_OPACITY <= measured_opacity <= 1.0,
                f"V17 cloud layer {name} rendered visibility is below "
                f"{cloud.MIN_LAYER_OPACITY}.")
        mix = spec.get("color_mix")
        require(isinstance(mix, (tuple, list)) and len(mix) == 2
                and all(type(value) in (int, float) and math.isfinite(value)
                        and value >= 0 for value in mix) and sum(mix) > 0,
                f"V17 cloud layer {name} needs a two-channel color mix.")
        draw_order = spec.get("draw_order")
        require(isinstance(draw_order, int) and not isinstance(draw_order, bool),
                f"V17 cloud layer {name} needs an integer draw order.")
        drift = spec.get("drift_radius")
        require(isinstance(drift, (tuple, list)) and len(drift) == 2
                and all(type(value) in (int, float) and math.isfinite(value)
                        and value >= 0 for value in drift)
                and math.hypot(*drift) > 0,
                f"V17 cloud layer {name} is static; drift must be nonzero.")
        cycles = spec.get("drift_cycles", 1)
        require(isinstance(cycles, int) and not isinstance(cycles, bool) and cycles > 0,
                f"V17 cloud layer {name} drift must use whole cycles.")
        radii = spec.get("radii")
        require(isinstance(radii, (tuple, list)) and len(radii) == 2
                and all(type(value) in (int, float) and math.isfinite(value)
                        and value > 0 for value in radii),
                f"V17 cloud layer {name} needs positive lobe radii.")
        values = (("seed", seed), ("scale", scale), ("opacity", opacity),
                  ("color_mix", tuple(mix)), ("draw_order", draw_order))
        for key, value in values:
            require(value not in seen[key],
                    f"V17 cloud layer {name} needs a separate {key} from other layers.")
            seen[key].add(value)
    ordered = cloud.ordered_layers(selected)
    require(ordered == cloud.LAYER_ORDER,
            f"V17 draw order must be {cloud.LAYER_ORDER}; got {ordered}.")
    speeds = {}
    for name in cloud.LAYER_ORDER:
        for strip in cloud.STRIPS:
            end = cloud.drift_offset(name, strip, 1.0, selected)
            require(math.hypot(end[0], end[1]) <= 1e-9,
                    f"V17 cloud layer {name} drift does not return at frame 55 on {strip}.")
        speed = cloud.drift_speed(name, selected, cloud.FRAMES)
        require(speed > 0, f"V17 cloud layer {name} is static; drift must be nonzero.")
        speeds[name] = speed
    for previous, current in zip(cloud.LAYER_ORDER, cloud.LAYER_ORDER[1:]):
        require(speeds[previous] < speeds[current],
                f"V17 cloud layer drift speed order must strictly increase: "
                f"{previous} {speeds[previous]:.3f} < {current} {speeds[current]:.3f}.")
    for strip in cloud.STRIPS:
        require(cloud.ORBS.get(strip), f"V17 strip {strip} has no orbs to bind cloud lobes.")
        for orb_index in range(len(cloud.ORBS[strip])):
            for name in cloud.LAYER_ORDER:
                cloud.lobe_center(strip, name, orb_index, 0.0, selected, offsets)
                visible_opacity = selected[name]["opacity"]
                if isinstance(visibility, dict):
                    visible_opacity = visibility.get(name, visible_opacity)
                require(visible_opacity >= cloud.MIN_LAYER_OPACITY,
                        f"V17 cloud layer {name} is not visible on strip {strip}.")
    return {"layers": cloud.LAYER_ORDER, "drift_speeds": speeds}


def check_v17_orb_tracking(layers=None, offsets=None, measured_centers=None):
    """Compare measured lobe centers to the full V17 expected path with drift."""
    selected = cloud.layers_for(layers)
    measured = measured_centers or cloud.measured_lobe_center
    max_lag = 0.0
    for strip in cloud.STRIPS:
        for frame in range(cloud.FRAMES):
            phase = frame / cloud.FRAMES
            for layer in cloud.ordered_layers(selected):
                for orb_index in range(len(cloud.ORBS[strip])):
                    expected = cloud.lobe_center(strip, layer, orb_index, phase,
                                                 selected, offsets)
                    actual = measured(strip, layer, orb_index, phase)
                    lag = math.hypot(actual[0] - expected[0], actual[1] - expected[1])
                    max_lag = max(max_lag, lag)
                    require(lag <= cloud.MAX_LOBE_LAG_BASE,
                            f"V17 orb tracking failed for strip {strip} frame {frame} "
                            f"layer {layer} orb {orb_index}: measured lobe center "
                            f"({actual[0]:.3f}, {actual[1]:.3f}) lags expected "
                            f"({expected[0]:.3f}, {expected[1]:.3f}) by {lag:.3f} base px; "
                            f"limit {cloud.MAX_LOBE_LAG_BASE:.1f}.")
    return {"max_lobe_lag_base": max_lag}


def check_v17_loop_seam(layers=None, offsets=None, measured_centers=None):
    """Check that every V17 layer lobe path closes at frame 55 without a jump."""
    selected = cloud.layers_for(layers)
    measured = measured_centers or cloud.measured_lobe_center
    for strip in cloud.STRIPS:
        for layer in cloud.ordered_layers(selected):
            for orb_index in range(len(cloud.ORBS[strip])):
                path = [measured(strip, layer, orb_index, frame / cloud.FRAMES)
                        for frame in range(cloud.FRAMES)]
                seam = measured(strip, layer, orb_index, 1.0)
                gap = math.hypot(seam[0] - path[0][0], seam[1] - path[0][1])
                require(gap <= 1e-6,
                        f"V17 loop seam failed for strip {strip} layer {layer} orb "
                        f"{orb_index}: frame 55 differs from frame 0 by {gap:.4f} base px.")
                steps = [math.hypot(b[0] - a[0], b[1] - a[1])
                         for a, b in zip(path, path[1:])]
                typical = sorted(steps)[len(steps) // 2]
                wrap = math.hypot(path[0][0] - path[-1][0], path[0][1] - path[-1][1])
                require(wrap <= max(2.0 * typical, 1e-6),
                        f"V17 loop seam failed for strip {strip} layer {layer} orb "
                        f"{orb_index}: frame 54 to frame 0 jumps {wrap:.4f} base px; "
                        f"typical step {typical:.4f}.")
    return {"strips": len(cloud.STRIPS), "frames": cloud.FRAMES}


def v17_cloud_containment_violations(strip, *, layers=None, offsets=None, orbs=None,
                                     center_fn=None, frames=cloud.FRAMES):
    """Return irregular-boundary cloud and text-clear violations for one strip."""
    selected = cloud.layers_for(layers)
    orb_specs = cloud.ORBS[strip] if orbs is None else orbs
    layer_names = cloud.ordered_layers(selected)
    radius = cloud.halo_radius()
    box = cloud.TEXT_CLEAR.get(strip)
    violations = []
    min_margin = None
    max_excursion = 0.0

    def orb_xy(index, phase):
        bi, ox, oy, ax, ay, ph, _tone = orb_specs[index]
        cx, cy, _rx, _ry = cloud.blob_state(strip, bi, phase)
        return (cx + ox + ax * math.cos(2.0 * math.pi * phase + ph),
                cy + oy + ay * math.sin(2.0 * math.pi * phase + ph))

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
                angle = 2.0 * math.pi * k / 24
                px = ox + radius * math.cos(angle)
                py = oy + radius * math.sin(angle)
                best_q = -1e9
                best_layer = layer_names[0]
                for layer in layer_names:
                    if center_fn is None:
                        cx, cy = cloud.lobe_center(strip, layer, orb_index, phase,
                                                   selected, offsets)
                    else:
                        cx, cy = center_fn(strip, layer, orb_index, phase)
                    dx, dy = px - cx, py - cy
                    theta = math.atan2(dy, dx)
                    factor = cloud.lobe_radius_factor(theta, layer, strip, orb_index,
                                                     phase, selected)
                    rx, ry = selected[layer]["radii"]
                    q = 1.0 - (dx / (rx * factor)) ** 2 - (dy / (ry * factor)) ** 2
                    if q > best_q:
                        best_q, best_layer = q, layer
                margin = min(margin, best_q)
                if best_q < cloud.CLOUD_CORE_MIN:
                    excursion = cloud.CLOUD_CORE_MIN - best_q
                    max_excursion = max(max_excursion, excursion)
                    violations.append((frame, orb_index, best_layer, "cloud", excursion))
            if min_margin is None or margin < min_margin:
                min_margin = margin
    return max_excursion, min_margin, violations


def check_v17_cloud_containment(layers=None, offsets=None, orbs=None, center_fn=None):
    """Verify the V17 irregular cloud core and text clear zone on all strips."""
    margins = {}
    for strip in cloud.STRIPS:
        strip_orbs = orbs.get(strip) if isinstance(orbs, dict) else orbs
        excursion, margin, violations = v17_cloud_containment_violations(
            strip, layers=layers, offsets=offsets, orbs=strip_orbs, center_fn=center_fn)
        if violations:
            frame, orb_index, layer, kind, _amount = violations[0]
            if kind == "text":
                raise ProfileCheckError(
                    f"V17 containment failed for strip {strip} frame {frame} layer text "
                    f"orb {orb_index}: orb halo enters the clear text box "
                    f"(measured margin {margin:.4f}).")
            raise ProfileCheckError(
                f"V17 containment failed for strip {strip} frame {frame} layer {layer} "
                f"orb {orb_index}: orb halo leaves cloud core, maximum excursion "
                f"{excursion:.4f} field units (measured margin {margin:.4f}).")
        require(excursion == 0 and margin is not None and margin >= cloud.CLOUD_CORE_MIN,
                f"V17 {strip} orb containment margin is too small: measured {margin:.4f}.")
        margins[strip] = margin
    return margins


def run_v17_owner_checks(report=False):
    """Run all V17 owner checks against the deterministic owner geometry."""
    shapes = check_v17_shape_gates()
    rotation = check_v17_non_rigid_rotation()
    layers = check_v17_cloud_layers()
    tracking = check_v17_orb_tracking()
    seam = check_v17_loop_seam()
    margins = check_v17_cloud_containment()
    if report:
        speeds = layers["drift_speeds"]
        print("PASS V17 shape gates: ambient {}, bank {}, orb {}, mask {} profiles; "
              "min span {:.4f}, min high-order {:.4f}".format(
                  shapes["ambient_patches"], shapes["bank_profiles"],
                  shapes["orb_profiles"], shapes["mask_profiles"],
                  shapes["min_span_ratio"], shapes["min_high_order_fraction"]),
              flush=True)
        print(f"PASS V17 non-rigid orbs: {rotation['orb_channels']} channels; max net spin "
              f"{rotation['max_net_spin_rad']:.4f} rad, min de-rotated residual "
              f"{rotation['min_derotated_residual']:.4f}", flush=True)
        print("PASS V17 cloud layers: " + ", ".join(
            f"{name} {speeds[name]:.2f}" for name in layers["layers"])
              + " base px per loop", flush=True)
        print(f"PASS V17 orb tracking: max lobe lag {tracking['max_lobe_lag_base']:.4f} "
              f"base px on {seam['strips']} strips x {seam['frames']} frames", flush=True)
        print("PASS V17 cloud containment: " + ", ".join(
            f"{name} min margin {margin:.4f}" for name, margin in margins.items()),
              flush=True)
    return {"shapes": shapes, "rotation": rotation, "layers": layers,
            "orb_tracking": tracking, "loop": seam, "containment": margins}


def check_v16_floor_unchanged(root=None):
    """Recheck the accepted V16 bytes and frozen floor record."""
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    import test_profile_v16_floor as v16floor
    for asset, digest in v16floor.V16_HASHES.items():
        require(_sha256(root / "assets/profile-releases/v16" / asset) == digest,
                f"V16 archive asset changed: {asset}")
    for name, size in v16floor.V16_BYTES.items():
        require((root / "assets/profile-releases/v16/assets" / name).stat().st_size == size,
                f"V16 archive GIF size changed: {name}")
    review = json.loads((root / "assets/profile-artwork-review.json").read_text(encoding="utf-8"))
    floor = review["quality_floor_v16"]
    canonical = json.dumps(floor, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    require(hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            == v16floor.V16_FLOOR_SHA256,
            "quality_floor_v16 record changed.")
    catalog = json.loads((root / "assets/profile-releases.json").read_text(encoding="utf-8"))
    active = catalog.get("active", {})
    require(active.get("archive") is True and active.get("id") in ("v16", "v17"),
            "Active release must be archived V16 or accepted V17 while V17 is inspected.")
    for asset, digest in v16floor.V16_HASHES.items():
        require(catalog["versions"]["v16"]["files"].get(asset) == digest,
                f"V16 catalog entry changed: {asset}")
        require(_sha256(root / asset) == catalog["versions"][active["id"]]["files"][asset],
                f"Working copy differs from the active release archive: {asset}")
    return {"v16_assets_checked": len(v16floor.V16_HASHES),
            "quality_floor_v16_sha256": v16floor.V16_FLOOR_SHA256,
            "active_release": active["id"]}


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_candidate_strips(asset_bytes):
    """Check structural and byte gates on six V17 candidate strip files."""
    from PIL import Image, ImageChops
    from io import BytesIO

    expected = tuple(f"stitch-{name}.{suffix}" for name in STRIP_NAMES
                     for suffix in ("gif", "png"))
    for name in expected:
        require(name in asset_bytes, f"V17 candidate missing {name}.")
    total = 0
    sizes = {}
    for strip in STRIP_NAMES:
        gif_name = f"stitch-{strip}.gif"
        png_name = f"stitch-{strip}.png"
        gif_bytes = asset_bytes[gif_name]
        png_bytes = asset_bytes[png_name]
        sizes[gif_name] = len(gif_bytes)
        total += len(gif_bytes)
        require(len(gif_bytes) <= visuals.V16_GIF_BYTES,
                f"V17 {gif_name} exceeds {visuals.V16_GIF_BYTES} bytes.")
        require(png_bytes[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                and len(png_bytes) >= 24,
                f"V17 {png_name} is not a valid PNG.")
        width, height = unpack(">II", png_bytes[16:24])
        expected_size = V17_DIMENSIONS[gif_name]
        require((width, height) == expected_size,
                f"V17 {png_name} must be {expected_size[0]}x{expected_size[1]}.")
        gif_width, gif_height = unpack("<HH", gif_bytes[6:10])
        require((gif_width, gif_height) == expected_size,
                f"V17 {gif_name} must be {expected_size[0]}x{expected_size[1]}.")
        frames, duration = visuals.gif_timing(
            gif_bytes, cadence=(visuals.SMOOTH_FRAME_COUNT, visuals.SMOOTH_FRAME_MS),
            max_bytes=visuals.V16_GIF_BYTES)
        require(frames == visuals.SMOOTH_FRAME_COUNT and
                duration == visuals.SMOOTH_FRAME_COUNT * visuals.SMOOTH_FRAME_MS,
                f"V17 {gif_name} cadence changed.")
        with Image.open(BytesIO(gif_bytes)) as gif:
            require(gif.size == expected_size,
                    f"V17 {gif_name} must be {expected_size[0]}x{expected_size[1]}.")
            gif.seek(0)
            first = gif.convert("RGB")
            colors = first.getcolors(1 << 24)
            require(colors is not None and len(colors) <= 64,
                    f"V17 {gif_name} exceeds 64 colors.")
        with Image.open(BytesIO(png_bytes)) as still:
            poster = still.convert("RGB")
            require(first.size == poster.size and
                    ImageChops.difference(first, poster).getbbox() is None,
                    f"V17 {png_name} must equal frame 1 of its GIF.")
    require(total <= visuals.V16_AGGREGATE_BYTES,
            f"V17 GIF aggregate {total} exceeds {visuals.V16_AGGREGATE_BYTES} bytes.")
    return {"gif_bytes": sizes, "total_gif_bytes": total}


def check_v17_candidate(input_dir, root=None):
    """Verify a private candidate directory and the V16 floor."""
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    candidate = Path(input_dir)
    import profile_art_generator
    require(not profile_art_generator.is_within_repo(candidate, root),
            "V17 candidate output must stay outside the public checkout.")
    require(candidate.is_dir(), f"V17 candidate directory is missing: {candidate}")
    names = tuple(f"stitch-{name}.{suffix}" for name in STRIP_NAMES
                  for suffix in ("gif", "png"))
    assets = {}
    for name in names:
        path = candidate / name
        require(path.is_file(), f"V17 candidate missing {name}.")
        assets[name] = path.read_bytes()
    owner = run_v17_owner_checks(report=True)
    v16 = check_v16_floor_unchanged(root)
    strips = check_candidate_strips(assets)
    return {"candidate": str(candidate), "owner": owner, "v16_floor": v16,
            "strips": strips, "file_sha256": {name: _sha256(candidate / name)
                                              for name in names}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path,
                        help="Private candidate directory with the six V17 strip files.")
    parser.add_argument("--owner-only", action="store_true",
                        help="Run only deterministic V17 owner checks.")
    args = parser.parse_args(argv)
    try:
        if args.input:
            result = check_v17_candidate(args.input)
        else:
            result = {"owner": run_v17_owner_checks(report=True),
                      "v16_floor": check_v16_floor_unchanged()}
            if args.owner_only:
                result.pop("v16_floor", None)
        print(json.dumps(result, indent=2, sort_keys=True, default=str))
    except (ProfileCheckError, OSError, ValueError) as error:
        parser.exit(1, f"FAIL: {error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

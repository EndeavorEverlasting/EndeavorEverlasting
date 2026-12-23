#!/usr/bin/env python3
"""Tests for the V17 natural-geometry owner and its verifier gates."""
import copy
import math
import unittest

import profile_cloud_motion_v17 as cloud
import test_profile_v16_floor as v16floor
import verify_v17_visuals as v17


class V17OwnerTests(unittest.TestCase):
    def test_owner_checks_pass(self):
        result = v17.run_v17_owner_checks()
        self.assertEqual(result["layers"]["layers"], cloud.LAYER_ORDER)
        self.assertEqual(result["shapes"]["ambient_patches"], 18)
        self.assertGreater(result["rotation"]["min_independent_phase_rates"], 1)
        self.assertEqual(result["orb_tracking"]["max_lobe_lag_base"], 0.0)

    def test_extra_veil_layer_has_separate_spec(self):
        layers = copy.deepcopy(cloud.LAYERS)
        self.assertIn("veil", layers)
        self.assertNotIn("veil", cloud.BASE_LAYER_ORDER)
        result = v17.check_v17_cloud_layers(layers=copy.deepcopy(cloud.LAYERS))
        self.assertEqual(result["layers"], ("far", "mid", "veil", "near"))
        self.assertLess(result["drift_speeds"]["far"], result["drift_speeds"]["mid"])
        self.assertLess(result["drift_speeds"]["mid"], result["drift_speeds"]["veil"])
        self.assertLess(result["drift_speeds"]["veil"], result["drift_speeds"]["near"])

    def test_missing_veil_layer_fails(self):
        layers = copy.deepcopy(cloud.LAYERS)
        del layers["veil"]
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_layers(layers=layers)

    def test_duplicate_layer_spec_fails(self):
        for key in ("seed", "scale", "opacity", "color_mix", "draw_order"):
            with self.subTest(key=key):
                layers = copy.deepcopy(cloud.LAYERS)
                layers["veil"][key] = copy.deepcopy(layers["far"][key])
                with self.assertRaises(v17.ProfileCheckError):
                    v17.check_v17_cloud_layers(layers=layers)

    def test_static_or_invisible_layer_fails(self):
        layers = copy.deepcopy(cloud.LAYERS)
        layers["veil"]["drift_radius"] = (0.0, 0.0)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_layers(layers=layers)
        layers = copy.deepcopy(cloud.LAYERS)
        layers["veil"]["opacity"] = 0.0
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_layers(layers=layers)

    def test_wrong_drift_order_fails(self):
        layers = copy.deepcopy(cloud.LAYERS)
        layers["far"]["drift_radius"] = (4.5, 3.5)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_layers(layers=layers)

    def test_nonclosing_drift_fails(self):
        layers = copy.deepcopy(cloud.LAYERS)
        layers["veil"]["drift_cycles"] = 0
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_layers(layers=layers)

    def test_loop_seam_failure_is_detected(self):
        def bad_center(strip, layer, orb_index, phase):
            x, y = cloud.measured_lobe_center(strip, layer, orb_index, phase)
            if phase == 1.0:
                return (x + 4.0, y)
            return (x, y)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_loop_seam(measured_centers=bad_center)

    def test_frozen_lobe_fails_tracking(self):
        def frozen_center(strip, layer, orb_index, phase):
            x, y = cloud.lobe_center(strip, layer, orb_index, 0.0)
            return (x, y)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_orb_tracking(measured_centers=frozen_center)

    def test_orb_lobe_tracking_passes(self):
        result = v17.check_v17_orb_tracking()
        self.assertEqual(result["max_lobe_lag_base"], 0.0)

    def test_cloud_halo_escape_is_detected(self):
        def escaped_center(strip, layer, orb_index, phase):
            x, y = cloud.lobe_center(strip, layer, orb_index, phase)
            return (x + 60.0, y)
        with self.assertRaises(v17.ProfileCheckError):
            v17.check_v17_cloud_containment(center_fn=escaped_center)

    def test_text_entry_is_detected(self):
        saved = copy.deepcopy(cloud.TEXT_CLEAR)
        try:
            cloud.TEXT_CLEAR["pulse"] = (-1000, -1000, 5000, 5000)
            with self.assertRaises(v17.ProfileCheckError):
                v17.check_v17_cloud_containment()
        finally:
            cloud.TEXT_CLEAR.clear()
            cloud.TEXT_CLEAR.update(saved)

    def test_circle_ellipse_and_low_order_fail_shape_gate(self):
        cases = {
            "circle": lambda theta: 1.0,
            "ellipse": lambda theta: 1.0 + 0.35 * math.cos(2.0 * theta),
            "low_order": lambda theta: (1.0 + 0.25 * math.sin(2.0 * theta)
                                        + 0.12 * math.sin(3.0 * theta)),
        }
        for name, fn in cases.items():
            with self.subTest(name=name):
                with self.assertRaises(v17.ProfileCheckError):
                    v17.require_shape_irregularity(name, fn, v17.AMBIENT_GATE)

    def test_v16_rigid_full_turn_orb_fails_non_rigid_gate(self):
        n = 96
        profiles = []
        for frame in range(cloud.FRAMES):
            phase = frame / cloud.FRAMES
            tw = 2.0 * math.pi * phase
            rot = tw - 0.6 * math.sin(tw)
            profiles.append([
                1.0 + 0.30 * math.sin(2.0 * 2.0 * math.pi * k / n + rot)
                + 0.18 * math.sin(3.0 * 2.0 * math.pi * k / n - rot)
                for k in range(n)
            ])
        metrics = v17.rotation_metrics(profiles)
        self.assertGreater(metrics["net_spin_rad"], v17.MAX_NET_SPIN_RAD)
        self.assertGreater(metrics["max_phase_range_rad"], v17.MAX_PHASE_RANGE_RAD)

    def test_rotating_template_fails_non_rigid_residual_gate(self):
        n = 96
        profiles = []
        for frame in range(cloud.FRAMES):
            alpha = 2.0 * math.pi * frame / cloud.FRAMES
            profiles.append([
                1.0 + 0.30 * math.sin(2.0 * (2.0 * math.pi * k / n + alpha))
                + 0.18 * math.sin(3.0 * (2.0 * math.pi * k / n + alpha))
                for k in range(n)
            ])
        metrics = v17.rotation_metrics(profiles)
        self.assertGreater(metrics["net_spin_rad"], v17.MAX_NET_SPIN_RAD)
        self.assertLess(metrics["mean_derotated_residual"],
                        v17.MIN_DEROTATED_RESIDUAL)

    def test_v17_orbs_are_non_rigid_and_multirate(self):
        result = v17.check_v17_non_rigid_rotation(samples=96)
        self.assertEqual(result["orb_channels"], 24)
        self.assertLessEqual(result["max_net_spin_rad"], v17.MAX_NET_SPIN_RAD)
        self.assertGreaterEqual(result["min_derotated_residual"],
                                v17.MIN_DEROTATED_RESIDUAL)
        self.assertGreaterEqual(result["min_independent_phase_rates"], 2)

    def test_ambient_mist_is_irregular(self):
        for strip in cloud.STRIPS:
            for patch in cloud.ambient_patches(strip):
                metrics = v17.shape_metrics(
                    lambda theta, patch=patch: cloud.ambient_radius_factor(theta, patch))
                self.assertGreaterEqual(metrics["orders_ge4"], 3)
                self.assertGreaterEqual(metrics["high_order_fraction"], 0.30)
                self.assertGreaterEqual(metrics["ellipse_residual"], 0.10)

    def test_v16_floor_unchanged(self):
        result = v17.check_v16_floor_unchanged()
        self.assertEqual(result["v16_assets_checked"],
                         len(v16floor.V16_HASHES))


if __name__ == "__main__":
    unittest.main()

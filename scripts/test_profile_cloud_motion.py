"""Unit tests for the deterministic V16 cloud-layer and orb-path owner."""
import copy
from pathlib import Path
import unittest

import profile_cloud_motion as cloud
from verify_profile_visuals import (
    OPENING,
    ProfileCheckError,
    check_artwork,
    check_v16_cloud_containment,
    check_v16_cloud_layers,
    check_v16_cloud_motion,
    check_v16_loop_seam,
    check_v16_orb_tracking,
    v16_cloud_containment_violations,
    working_assets,
)

ROOT = Path(__file__).resolve().parents[1]


class ProfileCloudMotionTests(unittest.TestCase):
    def setUp(self):
        self.layers = copy.deepcopy(cloud.LAYERS)
        self.offsets = copy.deepcopy(cloud.LOBE_OFFSETS)

    def test_owner_matches_accepted_v15_orb_geometry(self):
        from render_profile_motion import (
            ORB_HALO_BASE,
            V16_BLOBS,
            V16_ORBS,
            V16_TEXT_CLEAR,
            blob_state as v15_blob_state,
            orb_state as v15_orb_state,
        )
        self.assertEqual(cloud.BLOBS, V16_BLOBS)
        self.assertEqual(cloud.ORBS, V16_ORBS)
        self.assertEqual(cloud.TEXT_CLEAR, V16_TEXT_CLEAR)
        self.assertEqual(cloud.ORB_HALO_BASE, ORB_HALO_BASE)
        for strip in cloud.STRIPS:
            for orb_index in range(len(cloud.ORBS[strip])):
                for phase in (0.0, 0.17, 0.5, 0.93):
                    self.assertEqual(cloud.orb_state(strip, orb_index, phase),
                                     v15_orb_state(strip, orb_index, phase))
            for blob_index in range(len(cloud.BLOBS[strip])):
                self.assertEqual(cloud.blob_state(strip, blob_index, 0.37),
                                 v15_blob_state(V16_BLOBS[strip][blob_index], 0.37))

    def test_owner_cloud_motion_passes(self):
        result = check_v16_cloud_motion(report=False)
        self.assertLessEqual(result["orb_tracking"]["max_lobe_lag_base"], 1e-9)
        self.assertEqual(set(result["containment"]), set(cloud.STRIPS))
        self.assertTrue(all(margin >= cloud.CLOUD_CORE_MIN
                            for margin in result["containment"].values()))
        speeds = result["layers"]["drift_speeds"]
        self.assertLess(speeds["far"], speeds["mid"])
        self.assertLess(speeds["mid"], speeds["near"])

    def test_missing_required_layer_fails(self):
        layers = {name: spec for name, spec in self.layers.items() if name != "near"}
        with self.assertRaisesRegex(ProfileCheckError, "near layer"):
            check_v16_cloud_layers(layers)

    def test_static_layer_and_zero_opacity_fail(self):
        layers = copy.deepcopy(self.layers)
        layers["far"]["drift_radius"] = (0, 0)
        with self.assertRaisesRegex(ProfileCheckError, "static"):
            check_v16_cloud_layers(layers)
        layers = copy.deepcopy(self.layers)
        layers["near"]["opacity"] = 0.0
        with self.assertRaisesRegex(ProfileCheckError, "opacity"):
            check_v16_cloud_layers(layers)

    def test_wrong_drift_order_fails(self):
        layers = copy.deepcopy(self.layers)
        layers["near"]["drift_radius"] = layers["far"]["drift_radius"]
        with self.assertRaisesRegex(ProfileCheckError, "drift speed order"):
            check_v16_cloud_layers(layers)

    def test_frozen_lobe_fails_orb_tracking_with_frame_layer_orb(self):
        def frozen_center(strip, layer, orb_index, phase):
            return cloud.lobe_center(strip, layer, orb_index, 0.0, self.layers, self.offsets)

        with self.assertRaisesRegex(
                ProfileCheckError,
                r"strip (descent|resume|pulse) frame \d+ layer (far|mid|near) "
                r"orb \d+: measured lobe center .* lags expected .* base px"):
            check_v16_orb_tracking(self.layers, self.offsets, frozen_center)

    def test_orb_tracking_requires_layer_drift_term(self):
        def center_without_drift(strip, layer, orb_index, phase):
            x, y = cloud.orb_center(strip, orb_index, phase)
            ox, oy = cloud.lobe_offset(layer, orb_index, self.offsets)
            return (x + ox, y + oy)

        with self.assertRaisesRegex(
                ProfileCheckError,
                r"frame \d+ layer (mid|near) orb \d+: measured lobe center .* "
                r"lags expected .* base px"):
            check_v16_orb_tracking(self.layers, self.offsets, center_without_drift)

    def test_loop_seam_mismatch_fails(self):
        def bad_seam(strip, layer, orb_index, phase):
            x, y = cloud.lobe_center(strip, layer, orb_index, phase % 1.0,
                                     self.layers, self.offsets)
            if phase >= 1.0:
                return (x + 3.0, y)
            return (x, y)

        with self.assertRaisesRegex(
                ProfileCheckError,
                r"loop seam failed.*frame 55 differs from frame 0"):
            check_v16_loop_seam(self.layers, self.offsets, bad_seam)

    def test_one_frame_orb_escape_reports_frame(self):
        def escape_center(strip, layer, orb_index, phase):
            frame = round(phase * cloud.FRAMES)
            if strip == "descent" and frame == 7 and orb_index == 0:
                return (1000.0, 1000.0)
            return cloud.lobe_center(strip, layer, orb_index, phase,
                                     self.layers, self.offsets)

        excursion, margin, violations = v16_cloud_containment_violations(
            "descent", layers=self.layers, offsets=self.offsets,
            center_fn=escape_center)
        self.assertEqual(violations[0][0], 7)
        self.assertEqual(violations[0][1], 0)
        self.assertEqual(violations[0][3], "cloud")
        self.assertGreater(excursion, 0)
        self.assertLess(margin, cloud.CLOUD_CORE_MIN)
        with self.assertRaisesRegex(
                ProfileCheckError,
                r"strip descent frame 7 layer (far|mid|near) orb 0: "
                r"orb halo leaves cloud core"):
            check_v16_cloud_containment(self.layers, self.offsets,
                                        center_fn=escape_center)

    def test_text_clear_zone_entry_fails(self):
        orbs = copy.deepcopy(cloud.ORBS["pulse"])
        orbs[0] = (0, 195.0, 24.0, 0.0, 0.0, 0.0, 0)
        _excursion, _margin, violations = v16_cloud_containment_violations(
            "pulse", layers=self.layers, offsets=self.offsets, orbs=orbs)
        self.assertTrue(any(item[3] == "text" for item in violations))
        with self.assertRaisesRegex(
                ProfileCheckError,
                r"strip pulse frame 0 layer text orb 0: orb halo enters the clear text box"):
            check_v16_cloud_containment(self.layers, self.offsets,
                                        orbs={"pulse": orbs})

    def test_artwork_v16_release_runs_cloud_motion_checks(self):
        assets = {path: (ROOT / path).read_bytes() for path in working_assets(ROOT)}
        check_artwork(assets, nexus=True, report=False, release="v16")

    def test_wrong_v16_width_fails(self):
        assets = {path: (ROOT / path).read_bytes() for path in working_assets(ROOT)}
        gif = assets[OPENING]
        bad = gif[:6] + (1920).to_bytes(2, "little") + gif[8:]
        with self.assertRaisesRegex(ProfileCheckError, "2048×674"):
            check_artwork({**assets, OPENING: bad}, nexus=True, report=False, release="v15")


if __name__ == "__main__":
    unittest.main()

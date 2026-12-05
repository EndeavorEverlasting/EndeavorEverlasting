#!/usr/bin/env python3
"""Synthetic regression tests. Actual approved-source export needs host assets."""
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
import production_export_v14 as motion


def scene(offset, width=160, height=96):
    y, x = np.mgrid[:height, :width]
    cyan = np.exp(-((x-27-offset)**2/(2*7**2) + (y-43)**2/(2*11**2)))
    ember = np.exp(-((x-70-offset/3)**2/(2*12**2) + (y-60)**2/(2*8**2)))
    image = np.empty((height, width, 3), np.float32)
    image[:] = [5, 12, 21]
    image += cyan[..., None]*[30, 175, 225]
    image += ember[..., None]*[205, 90, 30]
    return np.uint8(np.clip(image, 0, 255))


class MotionQuality(unittest.TestCase):
    def test_actual_fibonacci_cadence_not_fake_frame_count(self):
        self.assertEqual((motion.COUNT, motion.FRAME_MS), (34, 40))
        self.assertEqual(motion.COUNT*motion.FRAME_MS, 1360)

    def test_flow_changes_intermediate_pixels(self):
        a, b = scene(0).astype("float32"), scene(14).astype("float32")
        half = motion.tween(a, b, .5)
        self.assertGreater(float(np.mean(np.abs(half-a))), .05)
        self.assertGreater(float(np.mean(np.abs(half-b))), .05)
        self.assertTrue(np.array_equal(motion.tween(a, b, 0), a))

    def test_duplicate_keyframe_padding_is_rejected_by_metric(self):
        repeated = [scene(0)]*17+[scene(14)]*17
        values = motion.frame_metrics(repeated)
        self.assertEqual(values["frames"], 34)
        self.assertLess(values["unique_fraction"], .9)
        self.assertEqual(values["adjacent_delta_min"], 0)

    def test_interpolated_motion_has_true_subframes(self):
        anchors = [scene(14*i).astype("float32") for i in range(6)]
        result = []
        for index in range(motion.COUNT):
            phase = index*6/motion.COUNT
            a = int(phase)
            result.append(np.uint8(np.rint(motion.tween(
                anchors[a], anchors[(a+1)%6], phase-a))))
        self.assertEqual(motion.frame_metrics(result)["unique_fraction"], 1)

    def test_light_mode_preserves_color_identity_and_paper_background(self):
        picture = motion.light_theme(scene(0))
        self.assertGreater(float(np.mean(picture)), 180)
        self.assertGreater(float(np.mean(picture[0, 0])), 230)
        blue, orange = picture[43, 27], picture[60, 70]
        self.assertGreater(int(blue[2]), int(blue[0]))
        self.assertGreater(int(orange[0]), int(orange[2]))

    def test_loop_endpoints_do_not_collapse_to_same_still(self):
        anchors = [scene(14*i).astype("float32") for i in range(6)]
        first = motion.tween(anchors[0], anchors[1], 0)
        penultimate = motion.tween(anchors[5], anchors[0], .8)
        self.assertGreater(np.mean(np.abs(first-penultimate)), .05)


if __name__ == "__main__":
    unittest.main()

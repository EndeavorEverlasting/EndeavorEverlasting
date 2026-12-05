"""Camera-lock regression: unique frames can still be a broken sliding slideshow."""
import unittest
import cv2
import numpy as np
from profile_camera_stability import inspect, stabilize, intermediate


class GlobalDriftRegression(unittest.TestCase):
    @staticmethod
    def scene():
        rng=np.random.default_rng(610)
        y,x=np.mgrid[:240,:276]
        image=rng.normal(0,3,(240,276,3)).astype(np.float32)+np.array([40,105,150])
        image+=np.exp(-((x-190)**2/1400+(y-58)**2/850))[...,None]*[165,95,45]
        for px,py in ((35,10),(141,78),(205,50),(86,192),(168,146),(232,207)):
            cv2.circle(image,(px,py),3,(245,230,195),-1)
        return np.uint8(np.clip(image,0,255))

    def slide(self, source, distance):
        h,w=source.shape[:2]
        return cv2.warpAffine(source,np.float32([[1,0,distance],[0,1,0]]),
                             (w,h),borderMode=cv2.BORDER_REFLECT_101)

    def test_reject_global_sawtooth_despite_all_distinct_frames(self):
        baseline=self.scene()
        scenes=[]
        for i in range(16):
            frame=self.slide(baseline,14*(i%4))
            cv2.circle(frame,(100+i,80),3,(255,220,120),-1)
            scenes.append(frame)
        result=inspect(scenes)
        self.assertEqual(len({f.tobytes() for f in scenes}),16)
        self.assertEqual(result["gate"],"FAIL_CAMERA_DRIFT")
        self.assertGreater(result["max_abs_horizontal_drift_px"],38)
        self.assertGreater(result["full_field_resets"],0)

    def test_stabilize_global_sawtooth_without_redrawing_scene(self):
        baseline=self.scene()
        shifted=[self.slide(baseline,14*(i%4)) for i in range(16)]
        aligned=stabilize(shifted)
        result=inspect(aligned)
        self.assertEqual(result["gate"],"PASS_CAMERA_LOCK")
        self.assertLess(result["max_abs_horizontal_drift_px"],2)

    def test_local_lights_can_move_without_camera_movement(self):
        baseline=self.scene()
        frames=[]
        for i in range(16):
            frame=baseline.copy()
            cv2.circle(frame,(100+i,80),4,(255,220,120),-1)
            frames.append(frame)
        self.assertEqual(inspect(frames)["gate"],"PASS_CAMERA_LOCK")
        doubled=[]
        for i,frame in enumerate(frames):
            doubled.extend((frame,intermediate(frame,frames[(i+1)%16])))
        self.assertEqual(len(doubled),32)
        self.assertEqual(len({f.tobytes() for f in doubled}),32)
        self.assertEqual(inspect(doubled)["gate"],"PASS_CAMERA_LOCK")


if __name__=="__main__":
    unittest.main()

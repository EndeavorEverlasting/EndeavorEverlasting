# V14C regression: stationary celestial field, moving energy — NOT a flash diagnosis

**Correction authority:** The operator explicitly identified the **light** 16-frame image-generated GIF as broken: the entire view slides horizontally, then snaps back, whereas the **dark** version stays compositionally anchored. The prior diagnosis of "aggressive pulses" was incorrect for this observed defect. Do not make a photosensitivity warning, global brightness reduction, or more FPS the primary repair. If other light-related concerns arise, evaluate them separately.

## Actual evidence

The supplied original light GIF `celestial_ribbons_and_rotating_galaxy.png` is GIF-encoded despite its .png filename: 16 frames at 60 ms. Global registration with OpenCV ECC (translation, fixed first frame) measured x offsets approximately `0, +14.8, +28.1, +41.4, -1.3` and repeated that four-frame slide/reset pattern three more times. The apparently moving galaxy was largely **camera translation** rather than localized animation.

The analogous dark GIF `cosmic_ribbons_and_galaxy_nexus.png`, 16 x 60 ms, measured **1.29 px maximum absolute x drift** from the initial scene. It is the operator's preferred motion reference. **Do not change the dark version.**

A deterministic correction aligned the original light GIF's subsequent frames to the first-frame geometry, feathered newly exposed crop edges from that first frame, then inserted a real locally warped optical-flow in-between for every adjacent pair. The corrected output has **32 independently decoded frames at 30 ms each** and a fixed celestial composition. Re-read decoded GIFs, not just the uncompressed NumPy arrays.

| Measured output | Before | After |
|---|---:|---:|
| Light maximum absolute global x displacement | 41.43 px | 0.59 px |
| Light repeating horizontal snap/reset | Yes, 3 detected | None |
| Distinct decoded frames | 16/16 | 32/32 |
| GIF frame duration | 60 ms | 30 ms |
| Dark baseline x displacement | 1.29 px | Unchanged |
| Aesthetic approval / live release | Not given | Not given |

These measurements demonstrate **the specific translation defect is repaired**, not that the user accepted its full visual character, performance or published GitHub rendering. The corrected review GIF is now persisted inside the private Drive V14C review bundle, discoverable by `assets/profile-artifact-sources.v1.json` and `python scripts/profile_artifacts.py fetch`. It remains **not a GitHub-committed production release asset**. A receiving AGY, Cursor or OpenCode harness must verify downloaded bytes and decoded motion independently, not ask the operator to deliver a chat ZIP.

## Harness-neutral executable gate

`profile_camera_stability.py` inspects global motion on actual decoded animation images and returns a nonzero exit status when drift exceeds **3.0 pixels** relative to the stable starting frame, the scene snaps backward by >10% of image width, or registration quality is too poor to certify. It explicitly **does not** equate unique keyframes, FPS, local glints, or looping with a stable camera. Use only on a scene intended to be stationary: do not apply to an intentionally panning/camera-tracking work without a different approved storyboard.

Run in a local Python environment with `Pillow`, `numpy`, and `opencv-python-headless`:

```powershell
python -m unittest discover -s assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated -p "test_profile_camera_stability.py" -v
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/profile_camera_stability.py --input "ACTUAL_SOURCE_LIGHT_GIF"
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/profile_camera_stability.py --input "ACTUAL_SOURCE_LIGHT_GIF" --output "LOCAL_REVIEW_ONLY_FIXED.gif" --receipt "LOCAL_CAMERA_RECEIPT.json"
python assets/profile-prototypes/approved-gif-orchestration-20261203/orchestrated/profile_camera_stability.py --input "LOCAL_REVIEW_ONLY_FIXED.gif"
```

Expected: the original light input **fails** with the measured repeated sliding; the repaired light input **passes** and the GIF is re-decoded. The dark source must independently pass without mutation. A negative test is a success for the regression checker, not a passing source GIF.

The generator refuses to overwrite source media and refuses to "fix" a source that already passes the camera gate. Treat the edge-fill method as a repair strategy for this source, **not as proof that it makes any other animation flawless**.

## Acceptance requirement for every future profile GIF

1. The **galaxy, large cloud structures, constellation network and filament track are compositionally registered** between frames. Only particles, light pulses, subtle galaxy rotation and local textures progress along the approved geometry.
2. The light and dark animations match each other spatially and chronologically. Theme treatment changes exposure and palette, not camera path.
3. Check actual video/GIF playback **and** independently estimate global transform from decoded frames; no sawtooth x shifts, jumps, hard border fills or patterned loop reset. Numeric gates do not replace human playback.
4. Preserve all existing seams, reduced-motion PNGs, content hierarchy, viewport layouts, source integrity and 250k-per-GIF budget/format decision as **separate** acceptance dimensions. Do not loosen other contracts to make this pass.
5. If late-frame structure changes make ECC confidence weak, record `HOLD_CAMERA_REGISTRATION` and inspect the registration algorithm/reference. Never turn off the detector or silently change the drift threshold.

**PR boundary:** add source, tests and this regression to PR #50; leave public `README.md` and V13 artwork untouched pending operator acceptance. Any low-cost local harness (AGY, Cursor, OpenCode) can run and repair this with the same repository instructions.

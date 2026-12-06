#!/usr/bin/env python3
"""Camera-lock gate/repair for profile GIFs. Distinct from FPS and flash checks.

Stable celestial scenery must not slide horizontally; moving glints stay local.
Do not change live README, colors, avatar, or dark theme. Review-only exports.
Dependencies: Pillow, numpy, opencv-python-headless.
"""
import argparse
import hashlib
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageSequence


def decode(path):
    with Image.open(path) as image:
        frames = [np.asarray(f.convert("RGB")).copy() for f in ImageSequence.Iterator(image)]
        durations = []
        for i in range(image.n_frames):
            image.seek(i)
            durations.append(int(image.info.get("duration", 100)))
    return frames, durations


def align(reference, moving):
    a = cv2.cvtColor(reference, cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    b = cv2.cvtColor(moving, cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    score, warp = cv2.findTransformECC(a, b, np.eye(2, 3, dtype=np.float32),
                 cv2.MOTION_TRANSLATION,
                 (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 80, 1e-5), None, 3)
    return float(warp[0, 2]), float(warp[1, 2]), float(score), warp


def inspect(frames, limit=3.0):
    shifts = [(0., 0., 1.)]
    for image in frames[1:]:
        shifts.append(align(frames[0], image)[:3])
    max_dx = max(abs(x) for x, _, _ in shifts)
    # A 0,14,28,41,0 pattern is full-field translation, not useful particle motion.
    resets = sum(x > .1*frames[0].shape[1] and (y-x) < -.1*frames[0].shape[1]
                 for (x,_,_), (y,_,_) in zip(shifts, shifts[1:]))
    uncertain = [i for i, (_,_,c) in enumerate(shifts) if c < .60]
    return {"max_abs_horizontal_drift_px": round(max_dx,3),
            "allowed_drift_px": limit, "full_field_resets": resets,
            "uncertain_frames": uncertain, "frame_count": len(frames),
            "unique_frames": len({hashlib.sha256(f.tobytes()).hexdigest() for f in frames}),
            "x_offsets_px": [round(x,2) for x,_,_ in shifts],
            "gate": "PASS_CAMERA_LOCK" if max_dx <= limit and not resets and not uncertain
                    else "FAIL_CAMERA_DRIFT"}


def stabilize(frames):
    reference = frames[0]
    height, width = reference.shape[:2]
    ones = np.ones((height,width), dtype=np.float32)
    result = [reference.copy()]
    for frame in frames[1:]:
        warp = align(reference,frame)[-1]
        moving = cv2.warpAffine(frame, warp, (width,height),
             flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
             borderMode=cv2.BORDER_REFLECT_101).astype(np.float32)
        mask = cv2.warpAffine(ones, warp, (width,height),
             flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
             borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        alpha = cv2.GaussianBlur(mask,(0,0),12)[...,None]
        result.append(np.uint8(np.rint(np.clip(
            moving*alpha + reference.astype(np.float32)*(1-alpha),0,255))))
    return result


def intermediate(a, b):
    aa, bb = cv2.cvtColor(a,cv2.COLOR_RGB2GRAY),cv2.cvtColor(b,cv2.COLOR_RGB2GRAY)
    forward = cv2.calcOpticalFlowFarneback(aa,bb,None,.5,3,17,3,5,1.2,0)
    reverse = cv2.calcOpticalFlowFarneback(bb,aa,None,.5,3,17,3,5,1.2,0)
    for flow in (forward,reverse):
        magnitude=np.linalg.norm(flow,axis=2)
        flow *= np.minimum(1,2.5/np.maximum(magnitude,1e-4))[...,None]
    h,w=aa.shape
    x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    left=cv2.remap(a.astype(np.float32),x-.5*forward[...,0],y-.5*forward[...,1],
                   cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    right=cv2.remap(b.astype(np.float32),x-.5*reverse[...,0],y-.5*reverse[...,1],
                    cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    return np.uint8(np.rint(np.clip(.5*(left+right),0,255)))


def export(frames, output, ms):
    height,width=frames[0].shape[:2]
    sample=Image.new("RGB",(width,4*height))
    for row, index in enumerate((0,len(frames)//4,len(frames)//2,3*len(frames)//4)):
        sample.paste(Image.fromarray(frames[index]),(0,row*height))
    palette=sample.quantize(colors=255,method=Image.Quantize.MEDIANCUT)
    images=[Image.fromarray(f).quantize(palette=palette,dither=Image.Dither.NONE)
            for f in frames]
    output.parent.mkdir(parents=True,exist_ok=True)
    images[0].save(output,format="GIF",save_all=True,append_images=images[1:],
                   loop=0,duration=ms,disposal=2,optimize=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,help="Optional repaired review GIF; never overwrites source")
    parser.add_argument("--receipt",type=Path)
    args=parser.parse_args()
    frames, durations=decode(args.input)
    before=inspect(frames)
    after=before
    if args.output:
        if args.input.resolve()==args.output.resolve():
            parser.error("Refusing to overwrite source")
        if before["gate"]=="PASS_CAMERA_LOCK":
            parser.error("Source already camera-locked: no correction needed")
        if len(set(durations))!=1 or durations[0]%2 or durations[0]//2 <20:
            parser.error("Duration does not permit 2x valid GIF interpolation")
        anchored=stabilize(frames)
        updated=[]
        for i,fr in enumerate(anchored):
            updated.extend((fr,intermediate(fr,anchored[(i+1)%len(anchored)])))
        export(updated,args.output,durations[0]//2)
        saved, saved_durations=decode(args.output)
        after=inspect(saved)
        after.update({"durations_ms":sorted(set(saved_durations)),
                      "source_sha256":hashlib.sha256(args.input.read_bytes()).hexdigest(),
                      "output_sha256":hashlib.sha256(args.output.read_bytes()).hexdigest()})
    receipt={"before":before,"after":after,"visual_approval":"NOT_GIVEN",
             "publication":"NOT_AUTHORIZED"}
    if args.receipt:
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))
    return 0 if after["gate"]=="PASS_CAMERA_LOCK" else 2


if __name__=="__main__":
    raise SystemExit(main())

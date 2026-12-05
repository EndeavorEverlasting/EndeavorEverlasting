#!/usr/bin/env python3
"""V14 REVIEW CANDIDATE ONLY: smooth, theme-aware interpolation of approved art.

Never replaces V13, README, or immutable published releases. Requires
Pillow, numpy, scipy and opencv-python-headless. Visual approval is separate.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT.parent / "approved_source"
SOURCES_SHA256 = {
    "convergence-spine": "df7c30d48cc2beb9884285326bf5f4ba4070dbfb73ae01c317c258df3d1649bb",
    "nebula-relay": "6901bc6b66882f26cdcf8f5c4e43860c33be64902b29badcedfd212edd407f0d",
    "orbit-nexus": "fa44ce2f58127a93c0d9260666aa5725fe8f9c383d6b449404e7d235c8c6f761",
}
ORDER = ("convergence-spine", "nebula-relay", "orbit-nexus")
WIDTH = 480
BAND = 39
COUNT = 34  # Fibonacci, not 21 padded duplicates
FRAME_MS = 40  # 25 fps, 1.36 s loop
COLORS = 64
MAX_GIF_BYTES = 250_000
BACKGROUND = np.array([5.0, 12.0, 21.0], dtype=np.float32)
CTA = ("Explore the projects.", "Build with me.")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def frame(im, index):
    im.seek(index)
    return np.asarray(im.convert("RGB"), dtype=np.float32)


def load_sources():
    loaded = {}
    for name, digest in SOURCES_SHA256.items():
        path = SOURCES / f"{name}.gif"
        if sha(path) != digest:
            raise ValueError(f"Approved source mismatch: {path}")
        with Image.open(path) as image:
            if image.size[0] != WIDTH or image.n_frames != 6:
                raise ValueError(f"Approved source shape changed: {path}")
            loaded[name] = [frame(image, i) for i in range(image.n_frames)]
    return loaded


def light_row(image, from_end):
    block = image[-BAND:] if from_end else image[:BAND]
    average = block.mean(axis=0)
    from scipy.ndimage import gaussian_filter1d
    luminance = gaussian_filter1d(average @ np.array([.213, .715, .072]), 7)
    return average, int(np.argmax(luminance))


def bridge(lower, upper):
    from scipy.ndimage import gaussian_filter1d
    tail = lower[-BAND:-max(1, BAND // 3)].mean(axis=0)
    head = upper[BAND // 3:BAND].mean(axis=0)
    return np.maximum(BACKGROUND, gaussian_filter1d(tail * .52 + head * .48, 1.75, axis=0))


def overlay(image, common, bottom):
    height = len(image)
    out = image.copy()
    for j in range(BAND):
        y = height - BAND + j if bottom else j
        position = j / (BAND - 1) if bottom else 1 - j / (BAND - 1)
        alpha = position * position * (3 - 2 * position)
        out[y] = (1 - alpha) * out[y] + alpha * common
    return out


def adapted(name, image, source, bridges, index):
    result = image.copy()
    if index:
        result = overlay(result, bridges[index - 1], bottom=False)
    if index < len(bridges):
        result = overlay(result, bridges[index], bottom=True)
    return np.rint(np.clip(result, 0, 255)).astype(np.uint8)


def optical_flow(a, b):
    ga = cv2.cvtColor(np.uint8(a), cv2.COLOR_RGB2GRAY)
    gb = cv2.cvtColor(np.uint8(b), cv2.COLOR_RGB2GRAY)
    flow = cv2.calcOpticalFlowFarneback(ga, gb, None, .5, 3, 21, 4, 7, 1.5, 0)
    magnitude = np.linalg.norm(flow, axis=2)
    return flow * np.minimum(1.0, 9.0 / np.maximum(magnitude, 1e-5))[..., None]


def tween(a, b, t, forward=None, backward=None):
    """Bidirectional optical-flow in-betweens; no repeated held stills."""
    if t == 0:
        return a.copy()
    if not 0 < t < 1:
        raise ValueError("phase outside [0,1)")
    if forward is None:
        forward = optical_flow(a, b)
    if backward is None:
        backward = optical_flow(b, a)
    height, width = a.shape[:2]
    x, y = np.meshgrid(np.arange(width, dtype=np.float32),
                       np.arange(height, dtype=np.float32))
    warped_a = cv2.remap(np.float32(a), x-t*forward[..., 0], y-t*forward[..., 1],
                         cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    warped_b = cv2.remap(np.float32(b), x-(1-t)*backward[..., 0],
                         y-(1-t)*backward[..., 1], cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT_101)
    return np.clip((1-t)*warped_a + t*warped_b, 0, 255)


def sequence(name, source, bridges):
    """34 actual frames synthesized from six SHA-locked source phases."""
    original = source[name]
    if len(original) != 6:
        raise ValueError("Expected exactly six original source frames")
    paths = [(np.float32(original[i]), np.float32(original[(i+1) % 6]))
             for i in range(6)]
    flows = [(optical_flow(a, b), optical_flow(b, a)) for a, b in paths]
    frames = []
    for index in range(COUNT):
        phase = index * 6 / COUNT
        key = int(phase)
        fraction = phase-key
        a, b = paths[key]
        forward, backward = flows[key]
        image = np.uint8(np.rint(tween(a, b, fraction, forward, backward)))
        frames.append(adapted(name, image, source, bridges, ORDER.index(name)))
    return frames


def light_theme(image):
    """Use an ice-white void and blue/copper ink, retaining original geometry."""
    pixels = np.float32(image)
    luminance = pixels @ np.array([.2126, .7152, .0722], dtype=np.float32)
    strength = np.clip((np.maximum(pixels.max(axis=2), luminance)-28)/165, 0, 1)**.8
    paper = np.array([247., 250., 255.], dtype=np.float32)
    ink = 24. + .57*pixels
    return np.uint8(np.rint(np.clip(paper*(1-strength[..., None]) +
                                 ink*strength[..., None], 0, 255)))


def frame_metrics(frames):
    delta = [float(np.mean(np.abs(np.float32(frames[i]) -
                                  np.float32(frames[(i+1) % len(frames)]))))
             for i in range(len(frames))]
    unique = len({hashlib.sha256(frame.tobytes()).hexdigest() for frame in frames})
    return {"frames": len(frames), "unique_frames": unique,
            "unique_fraction": round(unique/len(frames), 3),
            "adjacent_delta_min": round(min(delta), 3),
            "adjacent_delta_median": round(float(np.median(delta)), 3),
            "adjacent_delta_max": round(max(delta), 3),
            "mean_luminance": round(float(np.mean(np.float32(frames[0]) @
                np.array([.2126,.7152,.0722]))), 2)}


def bake_light(image):
    """Approved CTA wording, high-contrast dark ink for light mode."""
    rendered = Image.fromarray(image).convert("RGB")
    draw = ImageDraw.Draw(rendered)
    face = font(26)
    for line, y in zip(CTA, (112, 139)):
        draw.text((240, y), line, font=face, anchor="mm",
                  fill=(16, 47, 79), stroke_width=2,
                  stroke_fill=(247, 250, 255))
    return np.asarray(rendered)


def font(size):
    for candidate in ("DejaVuSans-Bold.ttf", "C:/Windows/Fonts/DejaVuSans-Bold.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    raise OSError("DejaVu Sans Bold is required for the baked closing CTA")


def bake(image):
    result = Image.fromarray(image).convert("RGB")
    draw = ImageDraw.Draw(result)
    face = font(26)
    for line, y in zip(CTA, (112, 139)):
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            draw.text((240 + dx, y + dy), line, font=face, fill=(2, 6, 12), anchor="mm")
        draw.text((240, y), line, font=face, fill=(246, 251, 255), anchor="mm")
    return np.asarray(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--allow-oversize-review", action="store_true",
                        help="Keep prototypes for artistic review even if GIF budget fails")
    args = parser.parse_args()
    source = load_sources()
    first = {name: source[name][0] for name in ORDER}
    bridges = [bridge(first[left], first[right])
               for left, right in zip(ORDER, ORDER[1:])]
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {"candidate_only": True, "release_authorized": False,
                "mapping": "original_role_order", "frames": COUNT,
                "frame_ms": FRAME_MS, "fps": 1000/FRAME_MS,
                "approved_sources": SOURCES_SHA256, "assets": {}}
    for theme in ("dark", "light"):
        sets = {}
        for name in ORDER:
            frames = sequence(name, source, bridges)
            if theme == "light":
                frames = [light_theme(frame) for frame in frames]
                if name == "orbit-nexus":
                    frames = [bake_light(frame) for frame in frames]
            elif name == "orbit-nexus":
                frames = [bake(frame) for frame in frames]
            sets[name] = frames
        sample = np.concatenate([frames[i] for frames in sets.values()
                                 for i in (0, COUNT//4, COUNT//2, 3*COUNT//4)], axis=0)
        quant = Image.fromarray(sample).quantize(colors=COLORS,
                    method=Image.Quantize.MAXCOVERAGE)
        palette = Image.new("P", (1, 1))
        palette.putpalette(quant.getpalette())
        for index, name in enumerate(ORDER):
            stem = ("stitch-descent", "stitch-resume", "stitch-pulse")[index]
            gif = args.output / f"{stem}-{theme}.gif"
            still = args.output / f"{stem}-{theme}.png"
            encoded = [Image.fromarray(frame).quantize(
                       palette=palette, dither=Image.Dither.NONE)
                       for frame in sets[name]]
            encoded[0].save(gif, save_all=True, append_images=encoded[1:],
                            loop=0, duration=FRAME_MS, disposal=1, optimize=True)
            with Image.open(gif) as animation:
                frames = []
                durations = []
                for i in range(animation.n_frames):
                    animation.seek(i)
                    frames.append(np.asarray(animation.convert("RGB")).copy())
                    durations.append(animation.info.get("duration"))
                looping = animation.info.get("loop") == 0
            if not looping or len(frames) != COUNT or durations != [FRAME_MS]*COUNT:
                raise ValueError(f"GIF frames/timing invalid after encoding: {gif}")
            Image.fromarray(frames[0]).save(still, optimize=True)
            metrics = frame_metrics(frames)
            if metrics["unique_fraction"] < .90 or metrics["adjacent_delta_min"] <= 0:
                raise ValueError(f"Fake smoothness: held/duplicate frames: {gif} {metrics}")
            if theme == "light" and metrics["mean_luminance"] < 160:
                raise ValueError(f"Light scene remains dark: {gif} {metrics}")
            metrics["gif_bytes"] = gif.stat().st_size
            metrics["over_budget"] = gif.stat().st_size > MAX_GIF_BYTES
            metrics["gif_sha256"] = sha(gif)
            metrics["png_sha256"] = sha(still)
            manifest["assets"][f"{stem}/{theme}"] = metrics
    (args.output / "v14-review-manifest.json").write_text(
        json.dumps(manifest, indent=2)+"\\n", encoding="utf-8")
    over = [name for name, data in manifest["assets"].items() if data["over_budget"]]
    if over and not args.allow_oversize_review:
        raise ValueError(f"Candidate written; blocked by 250 kB per-GIF budget: {over}")
    print(json.dumps({name: data["gif_bytes"]
                      for name, data in manifest["assets"].items()}, indent=2))


if __name__ == "__main__":
    main()

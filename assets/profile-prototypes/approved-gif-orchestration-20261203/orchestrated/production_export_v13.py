#!/usr/bin/env python3
"""Deterministic Mapping A production export from the approved source GIFs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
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
COUNT = 21
FRAME_MS = 130
COLORS = 48
TAIL = 2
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


def sequence(name, source, bridges):
    pattern = [((COUNT - TAIL) // 6) + (1 if i < (COUNT - TAIL) % 6 else 0) for i in range(6)]
    out = []
    for phase, repeat in enumerate(pattern):
        out.extend([adapted(name, source[name][phase], source, bridges, ORDER.index(name))] * repeat)
    for step in range(TAIL):
        t = (step + 1) / TAIL
        weight = t * t * (3 - 2 * t)
        blended = source[name][5] * (1 - weight) + source[name][0] * weight
        out.append(adapted(name, blended, source, bridges, ORDER.index(name)))
    if len(out) != COUNT:
        raise ValueError("Frame count mismatch")
    return out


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
    args = parser.parse_args()
    source = load_sources()
    first = {name: source[name][0] for name in ORDER}
    bridges = []
    for left, right in zip(ORDER, ORDER[1:]):
        _, exit_x = light_row(first[left], True)
        _, entry_x = light_row(first[right], False)
        bridges.append(bridge(first[left], first[right]))
    sets = {name: sequence(name, source, bridges) for name in ORDER[:2]}
    sets[ORDER[2]] = [bake(image) for image in sequence(ORDER[2], source, bridges)]
    sample = np.concatenate([frames[0] for frames in sets.values()], axis=0)
    quant = Image.fromarray(sample).quantize(colors=COLORS, method=Image.Quantize.MAXCOVERAGE)
    palette = Image.new("P", (1, 1))
    palette.putpalette(quant.getpalette())
    rgb = np.asarray(palette.getpalette()[:COLORS * 3], dtype=np.uint8).reshape(-1, 3)
    dark = sorted(range(1, COLORS), key=lambda i: rgb[i].sum())[:4]
    args.output.mkdir(parents=True, exist_ok=True)
    manifest = {"mapping": "original_role_order", "frames": COUNT, "frame_ms": FRAME_MS,
                "palette_colors": COLORS, "assets": {}, "source_sha256": SOURCES_SHA256}
    for name in ORDER:
        marked = []
        for index, image in enumerate(sets[name]):
            copy = image.copy()
            color = rgb[dark[index % 4]]
            copy[8, 10] = color
            copy[-9, 10] = color
            marked.append(copy)
        items = [Image.fromarray(image).quantize(palette=palette, dither=Image.Dither.NONE) for image in marked]
        gif = args.output / f"{name}.gif"
        still = args.output / f"{name}.png"
        items[0].save(gif, save_all=True, append_images=items[1:], loop=0,
                      duration=FRAME_MS, disposal=1, optimize=False)
        items[0].convert("RGB").save(still, optimize=True)
        with Image.open(gif) as image:
            if image.n_frames != COUNT or image.info.get("duration") != FRAME_MS:
                raise ValueError(f"Cadence mismatch: {gif}")
        manifest["assets"][name] = {"gif": gif.name, "gif_sha256": sha(gif), "gif_bytes": gif.stat().st_size,
                                     "png": still.name, "png_sha256": sha(still)}
        print(name, manifest["assets"][name]["gif_bytes"], flush=True)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

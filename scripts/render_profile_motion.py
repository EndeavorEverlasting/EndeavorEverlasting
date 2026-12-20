#!/usr/bin/env python3
"""Render one cosmic-web density field in three slices for the profile README."""
import argparse
from dataclasses import dataclass
import math
from math import pi, tau
import os
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
WIDTH = 768
DELIVERY_WIDTH = 704
FIBONACCI = (1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233)
FRAMES = FIBONACCI[6]
FRAME_MS = FIBONACCI[5] * 10
NEXUS_FRAMES = FIBONACCI[7]
NEXUS_FRAME_MS = FIBONACCI[4] * 10
NEXUS_SIZE = (704, 207)
BACKGROUND = (13, 17, 23)
BANNER_EXIT_X = 958
BANNER_WIDTH = 1200
ENTRY_X = round(WIDTH * BANNER_EXIT_X / BANNER_WIDTH)
PANELS = (("stitch-descent", 336), ("stitch-resume", 280), ("stitch-pulse", 216))
HEIGHT = sum(height for _, height in PANELS)
FOOTER_FORK = (WIDTH // 2, 716)
FOOTER_BRANCHES = (
    (FOOTER_FORK, (325, 748), (248, 784), (204, 822), (196, 856)),
    (FOOTER_FORK, (449, 741), (514, 778), (561, 817), (579, 854)),
)
# The flow route is a chain of clouds from the banner output through both
# picture boundaries and into the two footer branches. No route is painted as a stroke.
FLOW = (
    (ENTRY_X, -25), (593, 34), (511, 96), (466, 143), (376, 186), (322, 253),
    (279, 311), (265, 351), (302, 394), (395, 439), (488, 493), (521, 548),
    (502, 592), (482, 640), (441, 675), FOOTER_FORK,
)
# Knots and adjacent lanes leave asymmetric voids of different sizes.
NEBULAE = (
    (344, -28), (204, 40), (80, 90), (124, 183), (55, 263), (161, 303),
    (125, 393), (31, 468), (171, 503), (93, 582), (215, 640), (125, 724),
    (62, 788), (239, 832), (301, 697), (219, 437), (230, 173),
    (683, 82), (739, 153), (602, 199), (698, 259), (594, 324), (704, 375),
    (626, 458), (734, 504), (647, 555), (734, 632), (616, 671), (704, 728),
    (573, 753), (697, 804), (555, 850), (374, 92), (518, 269), (455, 350),
    (350, 524), (374, 602), (273, 756), (531, 799),
)

# The orange field runs beside the teal signal and joins it at shared knots.
WARM_ROUTES = (
    ((675, -29), (668, 43), (618, 103), (602, 178), (523, 232), (431, 269),
     (377, 309), (350, 355), (383, 399), (445, 429), (548, 465), (606, 521),
     (585, 568), (544, 610), (523, 647), (552, 696), (611, 728), (640, 775),
     (609, 818), (599, 854)),
    ((80, 90), (154, 145), (124, 183), (171, 233), (229, 257), (289, 273), (377, 309)),
    ((126, 393), (168, 456), (171, 503), (249, 548), (322, 567), (374, 602)),
    ((374, 602), (307, 621), (215, 640), (153, 682), (125, 724), (166, 776), (204, 822)),
)


@dataclass(frozen=True)
class Filament:
    start: tuple[int, int]
    end: tuple[int, int]
    flow: bool = False


def topology():
    """Connect each neighboring cloud into an interlaced volumetric field."""
    routes = (FLOW, *FOOTER_BRANCHES)
    strands = [Filament(a, b, True) for route in routes for a, b in zip(route, route[1:])]
    nodes = tuple(dict.fromkeys(node for route in routes for node in route)) + NEBULAE
    seen = {frozenset((edge.start, edge.end)) for edge in strands}
    for start in NEBULAE:
        adjacent = sorted((point for point in nodes if point != start),
                          key=lambda point: (point[0]-start[0])**2 + (point[1]-start[1])**2)
        for end in adjacent[:3]:
            pair = frozenset((start, end))
            if pair not in seen:
                strands.append(Filament(start, end))
                seen.add(pair)
    return strands


def filament_path(np, strand, t, shift):
    x0, y0 = strand.start
    x1, y1 = strand.end
    # One broad bend with small turbulent variation. Both vanish into each cloud.
    turn = np.sin(pi*t) * shift + np.sin(tau*t) * shift * 0.17
    distance = max(1, ((x1-x0)**2 + (y1-y0)**2)**0.5)
    return x0+(x1-x0)*t-turn*(y1-y0)/distance, y0+(y1-y0)*t+turn*(x1-x0)/distance


def deposit(np, channel, x, y, weights):
    """Scatter energy bilinearly without clumping onto single raster cells."""
    # Include overscan knots so the profile crops lie inside the same cloud.
    y = y + FIBONACCI[-4]
    valid = (x >= 0) & (x < WIDTH-1) & (y >= 0) & (y < channel.shape[0]-1)
    x, y, weights = x[valid], y[valid], weights[valid]
    ix, iy = x.astype(int), y.astype(int)
    dx, dy = x-ix, y-iy
    for offset_x, wx in ((0, 1-dx), (1, dx)):
        for offset_y, wy in ((0, 1-dy), (1, dy)):
            np.add.at(channel, (iy+offset_y, ix+offset_x), weights*wx*wy)


def render_warm_field(shape):
    """Build orange dust, filaments and knots at three depths."""
    import numpy as np
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(4297)
    dust = np.zeros(shape, dtype=np.float32)
    wisps = np.zeros_like(dust)
    knots = np.zeros_like(dust)
    for path in WARM_ROUTES:
        for start, end in zip(path, path[1:]):
            t = rng.beta(0.95, 0.95, 290)
            bend = rng.uniform(-28, 28)
            x, y = filament_path(np, Filament(start, end), t, bend)
            grain = rng.lognormal(-0.37, 0.75, t.size)
            scatter = 9 + 13*np.sin(pi*t)
            deposit(np, dust, x + rng.normal(0, scatter), y + rng.normal(0, scatter), grain)
            deposit(np, wisps, x + rng.normal(0, 5, t.size), y + rng.normal(0, 4, t.size), grain*rng.uniform(0.48, 1.3, t.size))
        for index, (x, y) in enumerate(path[1:-1]):
            count = 82 if index % 3 == 0 else 36
            dx, dy = rng.normal(0, 5.4, (2, count))
            deposit(np, knots, x+dx, y+dy, rng.lognormal(-0.15, 0.78, count))

    veil = gaussian_filter(dust, (13, 21)) * 4.4
    filaments = gaussian_filter(wisps + dust*0.32, (3.1, 4.7)) * 2.3
    cluster = gaussian_filter(knots, (2.8, 4)) * 2
    sparks = gaussian_filter(wisps + knots*0.31, 1.1) * 0.61
    return (veil[..., None]*[0.84, 0.37, 0.14] +
            filaments[..., None]*[1.21, 0.53, 0.19] +
            cluster[..., None]*[1.23, 0.71, 0.35] +
            sparks[..., None]*[1.39, 0.88, 0.47])


def render_field():
    import numpy as np
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(8113)
    margin = FIBONACCI[-4]
    shape = (HEIGHT + 2*margin, WIDTH)
    dust = np.zeros(shape, dtype=np.float32)
    gas = np.zeros_like(dust)
    route = np.zeros_like(dust)
    cores = np.zeros_like(dust)
    background_dust = np.zeros_like(dust)
    for edge in topology():
        shift = rng.uniform(-34, 34)
        t = rng.beta(0.83, 0.83, 450 if edge.flow else 270)
        x, y = filament_path(np, edge, t, shift)
        dispersion = 5 + 13*np.sin(pi*t)**1.4
        density = (1.3 if edge.flow else 0.67) * rng.lognormal(-0.17, 0.85, t.size)
        deposit(np, gas, x+rng.normal(0, dispersion), y+rng.normal(0, dispersion), density)
        detail = rng.normal(0, 3.7 + 5*np.sin(pi*t), (2, t.size))
        deposit(np, dust, x+detail[0], y+detail[1], density*rng.uniform(0.35, 1.4, t.size))
        # Recessed wisps cross the deepest parts of the inter-cloud voids.
        fine_t = rng.beta(1.5, 1.5, 119)
        fx, fy = filament_path(np, edge, fine_t, -shift*1.25)
        deposit(np, background_dust, fx + rng.normal(0, 9.5, fine_t.size),
                fy + rng.normal(0, 9.5, fine_t.size), rng.uniform(0.08, 0.49, fine_t.size))
        if edge.flow:
            # Directed signal lights up a narrow selection of the same dust.
            steps = np.linspace(0, 1, 144)
            px, py = filament_path(np, edge, steps, shift)
            deposit(np, route, px, py, np.full(steps.size, 2.0))
    main_knots = FLOW[1:-1]
    branch_knots = tuple(node for route in FOOTER_BRANCHES for node in route[1:-1])
    for index, (x, y) in enumerate(main_knots + (FOOTER_FORK,) + branch_knots + NEBULAE):
        primary = index < len(main_knots)
        prominent = primary and index % 3 == 0
        count = 127 if prominent else 79 if primary else 41
        spread = 5.6 if prominent else 3.6 if primary else 3.75
        rx, ry = rng.normal(0, spread, (2, count))
        jitter = rng.lognormal(-0.23, 0.75, count)
        deposit(np, cores, x+rx, y+ry, (1.4 if prominent else 0.83)*jitter)
        deposit(np, dust, x+rx*2.1, y+ry*1.47, jitter*1.23)

    # Fibonacci blur scales separate broad blue density, luminous strands and
    # compact stellar knots. High-frequency variation stays spatial, not temporal.
    veil = gaussian_filter(gas + background_dust * 2, (13, 21)) * 6.2
    plasma = gaussian_filter(gas + dust * 0.39, (5, 8)) * 3.9
    filaments = gaussian_filter(dust, (1.5, 2.2)) * 1.58
    clusters = gaussian_filter(cores, (2.7, 4.3)) * 2.20
    motes = gaussian_filter(dust + cores*0.48, 0.58) * 0.30
    far = gaussian_filter(background_dust, (2.1, 3.4)) * 3.2
    columns = np.linspace(0, 1, WIDTH)
    rows = np.linspace(0, 1, shape[0])[:, None]
    hue = (0.48 + 0.39*np.sin(tau*(columns-rows*0.37+0.1)))[..., None]
    clouds = np.array([0.16, 0.67, 0.69])*hue + np.array([0.30, 0.42, 0.81])*(1-hue)
    light = (far[..., None]*[0.25, 0.41, 0.63] +
             veil[..., None]*[0.19, 0.28, 0.43] +
             plasma[..., None]*clouds +
             filaments[..., None]*[0.34, 0.74, 0.81] +
             clusters[..., None]*[0.59, 0.90, 0.87] +
             motes[..., None]*[0.68, 0.85, 0.91])
    light += render_warm_field(shape)
    core_light = gaussian_filter(route, (2.6, 4.6)) * 5.3
    return light[margin:margin+HEIGHT], core_light[margin:margin+HEIGHT]


def panel_image(light, route, name, offset, phase=None):
    import numpy as np
    from PIL import Image

    height = len(light)
    y, x = np.ogrid[:height, :WIDTH]
    # Ease each slice back into the README's negative space at the text seam.
    edge = np.minimum(1, np.minimum(y, height-1-y)/21)
    route_x, route_y = zip(*FLOW)
    handoff = np.interp(y+offset, route_y, route_x)
    edge_glow = np.exp(-((x-handoff)/34)**2)
    if name == "stitch-pulse":
        # Let the two tips trail toward the card columns while the rest fades.
        tips = [np.exp(-((x-branch[-2][0])/34)**2) for branch in FOOTER_BRANCHES]
        edge_glow = np.where(y >= height//2, np.maximum(*tips), edge_glow)
    fade = edge**0.72
    border = fade + (1-fade)*(0.13 + 0.49*edge_glow)
    border *= 0.68 + 0.32*np.minimum(1, np.minimum(x, WIDTH-1-x)/34)
    base = 1-np.exp(-light)
    boost = 0
    if phase is not None:
        period = FIBONACCI[-1]
        travel = (phase*period - offset-y + period/2) % period-period/2
        if name == "stitch-pulse":
            # An uneven split makes the two outgoing ripples feel like growth.
            travel = travel + np.clip((x-FOOTER_FORK[0])/170, -1, 1) * (y/height)*8
            pulse = np.exp(-(travel/11)**2)
            boost = (np.minimum(1, route)*pulse*(0.60 + 0.35*(y/height)**2))[..., None]
        else:
            pulse = np.exp(-(travel/6.5)**2)
            boost = (np.minimum(1, route)*pulse*0.92)[..., None]
    illumination = np.clip(base + boost*np.array([0.47, 0.78, 0.84]), 0, 1)
    # Use a single fixed image exposure and a screen-like highlight rolloff.
    rgb = np.asarray(BACKGROUND) + 224*illumination*border[..., None]
    image = Image.fromarray(np.rint(rgb).clip(0, 255).astype(np.uint8))
    return image.resize((DELIVERY_WIDTH, round(height*DELIVERY_WIDTH/WIDTH)),
                        Image.Resampling.LANCZOS)


def render(output):
    from PIL import Image

    field, route = render_field()
    offset = 0
    for name, height in PANELS:
        panel = field[offset:offset+height]
        signal = route[offset:offset+height]
        still = panel_image(panel, signal, name, offset)
        still.save(output / f"{name}.png", optimize=True)
        frames = [panel_image(panel, signal, name, offset, frame/FRAMES)
                  for frame in range(FRAMES)]
        # One palette keeps the stationary particles identical between frames.
        sample = Image.new("RGB", (still.width, still.height*5))
        for index, frame in enumerate((still, frames[0], frames[5], frames[10], frames[15])):
            sample.paste(frame, (0, index*still.height))
        palette = sample.quantize(colors=73, method=Image.Quantize.MEDIANCUT)
        encoded = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in frames]
        encoded[0].save(output / f"{name}.gif", save_all=True, append_images=encoded[1:],
                        duration=FRAME_MS, loop=0, disposal=1, optimize=True)
        offset += height


# Coordinates are in the delivered image, with one vertical axis across both GIFs.
NEXUS_UPPER_HEIGHTS = (308, 257)
NEXUS_UPPER_EXPORT_WIDTH = 640
NEXUS_UPPER_LANES = (
    (0, 1.85, 0, .86, False, ((563, 0),(530, 58),(453, 113),(351, 168),(289, 233),
                              (244, 308),(297, 383),(368, 437),(333, 489),(138, 565))),
    (1, 1.65, 1.2, .88, False, ((631, 0),(583,72),(562,128),(491,176),(400,239),
                                (341,297),(417,374),(509,425),(541,485),(584, 565))),
    (0, 1.37, 2.2, 1.12, True, ((102, 0),(149,66),(125,141),(97,207),(130,276),
                                 (167,333),(103,417),(139,477),(174, 565))),
    (0, 1.12, 4.2, 1.4, False, ((674, 0),(610,50),(626,139),(645,208),(591,279),
                                 (629,351),(585,428),(651,482),(664, 565))),
    (1, .97, 3.7, 1.1, True, ((186, 0),(146,73),(219,127),(181,211),(191,282),
                              (155,374),(221,443),(209,502),(160, 565))),
)


def remap_filaments(material, x, y, trace, strength, phase, scale, reverse):
    """Lay overlapping short sections of footer material along a continuous curve."""
    import numpy as np
    from scipy.ndimage import map_coordinates

    height, width = material.shape[:2]
    layer = np.zeros((*x.shape, 3), dtype=np.float32)
    radial = x - trace
    stride = -.82 if reverse else .78
    for index, section in enumerate((35, 168, 307, 452, 579)):
        origin = 104 + 7 * np.sin(index*1.77 + phase)
        src_y = origin + (y - section) * stride
        src_y += 9 * np.sin(y / 29 + phase) + radial * (.27 if index % 2 else -.19)
        center = 48 + .42*(src_y - 60)
        direction = -1 if (index + reverse) % 3 == 2 else 1
        src_x = center + direction * radial * scale + 8 * np.sin(y / 44 + phase + index)
        src_x += 3 * np.sin(y / 16 + phase + radial / 26)
        fringe = np.clip((width - 1 - src_x) / 15, 0, 1)*np.clip(src_x / 18, 0, 1)
        end = np.clip((src_y - 20) / 39, 0, 1)*np.clip((height - 12 - src_y) / 41, 0, 1)
        mapped = np.stack([map_coordinates(channel, (src_y,src_x), order=1)
                           for channel in np.moveaxis(material, -1, 0)], axis=-1)
        layer += mapped*(fringe*end*strength)[...,None]
    return layer


def nexus_upper_plate(poster):
    """Recover the two text-free margins and weave both upper slices from them."""
    import numpy as np
    from PIL import Image
    from scipy.interpolate import PchipInterpolator

    height = sum(NEXUS_UPPER_HEIGHTS)
    y, x = np.mgrid[0:height, 0:DELIVERY_WIDTH].astype(np.float32)
    background = np.asarray(BACKGROUND, dtype=np.float32)
    source = np.maximum(0, np.asarray(poster, dtype=np.float32) - background)
    # Leave a safety margin before the first and after the last typeset pixel.
    material = (source[:, :155], source[:, -155:][:, ::-1])
    traces = []
    filaments = np.zeros((*x.shape, 3), dtype=np.float32)
    for side, strength, phase, scale, reverse, points in NEXUS_UPPER_LANES:
        route_x, route_y = np.asarray(points).T
        trace = PchipInterpolator(route_y, route_x)(y[:, :1])
        traces.append(trace)
        filaments += remap_filaments(material[side], x, y, trace, strength, phase, scale, reverse)

    # Keep a soft recessed layer from the current scene, below the sharp strands.
    prior, _ = render_field()
    fog = np.rint(224*(1-np.exp(-prior[:PANELS[0][1] + PANELS[1][1]]))).astype(np.uint8)
    fog = np.asarray(Image.fromarray(fog).resize((DELIVERY_WIDTH, height), Image.Resampling.LANCZOS))
    light = 238*(1-np.exp(-(filaments + .34*fog)/200))
    luminance = light @ np.array((.2126, .7152, .0722), dtype=np.float32)
    # Lift the existing brightest crossings; leave the dark fabric untouched.
    highlights = (np.clip((luminance-83)/65, 0, 1)**1.45) * 102
    warm = (filaments[..., 0] > filaments[..., 2] + 12)[...,None]
    color = np.where(warm, (1, .71, .42), (.73, .89, 1))
    return background + light + highlights[...,None]*color, traces[:2]


def nexus_junction(x, y, center_x, center_y):
    """A tight core and soft halo shared with the v10 invitation."""
    import numpy as np

    distance = ((x-center_x) / 1.16) ** 2 + (y-center_y) ** 2
    core = 130 * np.exp(-distance / (2 * 4.2 ** 2))
    halo = 72 * np.exp(-distance / (2 * 9.75 ** 2))
    return core + halo


def animate_upper_slice(pixels, traces, name, output, phase_offset):
    """Let cyan and ember glints light existing junctions in descending order."""
    import numpy as np
    from PIL import Image
    from scipy.ndimage import gaussian_filter

    height, width = pixels.shape[:2]
    y, x = np.ogrid[:height, :width]
    border = np.clip(np.minimum(y, height-1-y)/28,0,1)**.65
    anchor = np.maximum(np.exp(-((x-traces[0])/42)**2), np.exp(-((x-traces[1])/35)**2))
    shade = (.12 + .70*border + (1-border)*.18*anchor)
    shade *= np.clip(np.minimum(x,width-1-x)/36,0,1)**.64
    pixels = np.asarray(BACKGROUND) + (pixels-np.asarray(BACKGROUND))*shade[...,None]
    size = (NEXUS_UPPER_EXPORT_WIDTH, round(height * NEXUS_UPPER_EXPORT_WIDTH / width))

    def export(image):
        return Image.fromarray(np.rint(image).clip(0, 255).astype(np.uint8)).resize(
            size, Image.Resampling.LANCZOS)

    still = export(pixels)
    still.save(output / f"{name}.png", optimize=True)
    lightness = gaussian_filter(pixels @ np.array((.2126, .7152, .0722)), 4)
    emitters = []
    for lane, (trace, color) in enumerate(zip(traces, ((.28,.73,1), (1,.52,.19)))):
        for position, band in enumerate((.10,.23,.36,.49,.62,.75,.89)):
            row = round((height - 1) * band)
            column = round(float(trace[row, 0]))
            half_width = 35
            left, right = max(0, column - half_width), min(width, column + half_width)
            # Place the pulse next to a brighter strand with headroom to glow.
            row_light = lightness[row, left:right]
            center = left + int(np.argmin(np.abs(row_light-120)))
            glow = np.maximum(0, nexus_junction(x, y, center, row) - 19) * shade
            delay = phase_offset + position * .105 + lane * .031
            emitters.append((delay, glow[...,None]*np.asarray(color) * .98))

    frames = []
    for frame_index in range(FRAMES):
        phase = frame_index / FRAMES
        lit = pixels.copy()
        for delay, glow in emitters:
            pulse = max(0, np.cos(tau * (phase - delay))) ** 14
            echo = max(0, np.cos(tau * (phase - delay - .085))) ** 24
            lit += glow * (pulse + .18 * echo)
        frames.append(export(lit))
    samples = Image.new("RGB", (still.width, still.height * 4))
    for index, frame in enumerate((still, frames[3], frames[9], frames[15])):
        samples.paste(frame, (0, index * still.height))
    rows = np.asarray(samples).reshape(-1, 3).astype(np.int16)
    warmth = (rows[:, 0] >= 43) & (rows[:, 0]-rows[:, 1] >= 8) & (rows[:, 1]-rows[:, 2] >= 3)
    entries = []
    for sample, colors in ((rows[~warmth], 30), (rows[warmth], 15)):
        # Pillow's quantizer needs a modest row width on every supported host.
        swatches = Image.fromarray(sample[:(len(sample) // 256)*256].reshape(-1, 256, 3).astype(np.uint8))
        entries.extend(swatches.quantize(colors=colors).getpalette()[:3*colors])
    palette = Image.new("P", (1, 1))
    palette.putpalette(entries)
    encoded = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    encoded[0].save(output / f"{name}.gif", save_all=True, append_images=encoded[1:],
                    duration=FRAME_MS, loop=0, disposal=1, optimize=True, palette=bytes(entries))


def render_nexus_upper(output, poster_path):
    from PIL import Image

    with Image.open(poster_path) as source:
        poster = source.convert("RGB")
    if poster.size != NEXUS_SIZE:
        raise ValueError(f"The Nexus poster must be {NEXUS_SIZE[0]}×{NEXUS_SIZE[1]}.")
    plate, traces = nexus_upper_plate(poster)
    offset = 0
    for (name, _), height, phase in zip(PANELS, NEXUS_UPPER_HEIGHTS, (.02, .22)):
        end = offset + height
        animate_upper_slice(plate[offset:end], [trace[offset:end] for trace in traces], name, output, phase)
        offset = end


def render_nexus_footer(output):
    """Light the knots in both filaments from the typeset reduced-motion poster."""
    import numpy as np
    from PIL import Image

    still = Image.open(output / "stitch-pulse.png").convert("RGB")
    if still.size != NEXUS_SIZE:
        raise ValueError(f"The Nexus poster must be {NEXUS_SIZE[0]}×{NEXUS_SIZE[1]}.")
    pixels = np.asarray(still, dtype=np.float32)
    y, x = np.mgrid[0:still.height, 0:still.width]
    side = np.minimum(x, still.width - 1 - x) / still.width
    edge = np.clip((.225 - side) / .022, 0, 1)
    # Centers are aligned with luminous junctions in the fixed poster.
    lanes = (
        (((50, 70), (64, 99), (83, 122), (132, 150)), (.28, .73, 1)),
        (((650, 58), (621, 104), (623, 129), (568, 157)), (1, .52, .19)),
    )
    emitters = []
    for lane_index, (knots, color) in enumerate(lanes):
        ink = np.array(color, dtype=np.float32)
        for knot_index, (center_x, center_y) in enumerate(knots):
            glow = np.maximum(0, (nexus_junction(x, y, center_x, center_y) - 7) * edge)
            delay = .06 + knot_index * .111 + lane_index * .50
            emitters.append((delay, glow[..., None] * ink))

    frames = []
    for frame in range(NEXUS_FRAMES):
        phase = frame / NEXUS_FRAMES
        lit = pixels.copy()
        for delay, glow in emitters:
            pulse = max(0, np.cos(2 * np.pi * (phase-delay))) ** 28
            echo = max(0, np.cos(2 * np.pi * (phase-delay-.085))) ** 30
            lit += glow * (pulse + .18 * echo)
        frames.append(Image.fromarray(np.rint(np.clip(lit, 0, 255)).astype("uint8")))

    samples = Image.new("RGB", (still.width, still.height * 3))
    for index, image in enumerate((still, frames[7], frames[18])):
        samples.paste(image, (0, index * still.height))
    palette = samples.quantize(colors=44, method=Image.Quantize.MEDIANCUT)
    encoded = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    encoded[0].save(output / "stitch-pulse.gif", save_all=True, append_images=encoded[1:],
                    duration=NEXUS_FRAME_MS, loop=0, disposal=1, optimize=True)


# --- V16: 2048 px Convergence seam strips, animated clouds and contained orbs ---
# Base drawing coordinates keep the approved 480 px composition; V16_TARGET_WIDTH
# re-renders the procedural scene at 2048 px and scales legacy blur constants by
# V16_LEG. The static PNG poster is saved from frame 1 of the encoded GIF.
PHI = (1 + math.sqrt(5)) / 2
V16_TARGET_WIDTH = 2048
V16_BASE_WIDTH = 480
V16_K = V16_TARGET_WIDTH / V16_BASE_WIDTH
V16_LEG = V16_K / 3.0
V16_C = lambda *v: __import__("numpy").array(v) / 255
V16_FRAMES = 55
V16_FRAME_MS = 50
V16_COLORS = 64
V16_DITHER = 6.0
V16_FONTS = (
    os.environ.get("MOONWAKE_V16_FONTS"),
    "C:/Users/CheeksMcClappeth/dev/design-references/anthropic-skills/skills/canvas-design/canvas-fonts/",
    "/usr/share/fonts/truetype/liberation/",
    "/usr/share/fonts/truetype/dejavu/",
)
ORB_HALO_BASE = 4.6
ORB_CORE_BASE = 1.8
V16_BLOBS = {
    "descent": [
        (150, 55, 70, 42, 5, 3, 0.10), (300, 95, 66, 38, 4, 3, 1.20),
        (105, 115, 54, 36, 4, 2, 2.40), (240, 138, 58, 30, 5, 2, 3.10),
    ],
    "resume": [
        (165, 65, 66, 52, 5, 4, 0.20), (340, 150, 62, 48, 5, 3, 1.40),
        (255, 45, 58, 36, 4, 3, 2.60), (408, 100, 50, 44, 4, 3, 3.50),
        (82, 160, 48, 44, 4, 3, 4.10),
    ],
    "pulse": [
        (45, 56, 40, 40, 3, 3, 0.30), (435, 58, 40, 40, 3, 3, 1.60),
        (52, 112, 36, 34, 3, 2, 2.90), (428, 112, 36, 34, 3, 2, 4.00),
    ],
}
V16_ORBS = {
    "descent": [
        (0, 12, 3, 2.0, 1.2, 0.0, 0), (1, -10, 4, 1.8, 1.4, 1.7, 1),
        (2, 8, -5, 1.5, 1.1, 3.1, 0), (3, -6, 2, 1.6, 1.0, 4.4, 1),
    ],
    "resume": [
        (0, 10, 4, 2.0, 1.5, 0.2, 0), (1, -8, -4, 2.0, 1.3, 1.4, 1),
        (2, 6, 3, 1.7, 1.2, 2.7, 0), (3, -5, 4, 1.8, 1.2, 3.8, 1),
    ],
    "pulse": [
        (0, 3, 4, 1.4, 1.2, 0.0, 0), (1, -3, 4, 1.4, 1.2, 1.6, 1),
        (2, 3, -3, 1.2, 1.0, 3.0, 0), (3, -3, -3, 1.2, 1.0, 4.2, 1),
    ],
}
V16_TEXT_CLEAR = {"pulse": (0.18 * 480, 0.22 * 158, 0.82 * 480, 0.78 * 158)}
_V16_HB = None
_V16_HB_SOURCE = None


def v16_font_path(filename, bold=False):
    names = [filename]
    names += (["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"] if bold
              else ["LiberationSans-Regular.ttf", "DejaVuSans.ttf", "arial.ttf"])
    for directory in V16_FONTS:
        if not directory:
            continue
        for name in names:
            candidate = Path(directory) / name
            if candidate.is_file():
                return str(candidate)
    fallback = Path("C:/Windows/Fonts") / ("arialbd.ttf" if bold else "arial.ttf")
    if fallback.is_file():
        return str(fallback)
    raise FileNotFoundError(
        "No V16 text font found. Set MOONWAKE_V16_FONTS to the canvas-fonts directory.")


def blob_state(blob, phase):
    cx, cy, rx, ry, dx, dy, ph = blob
    return (cx + dx * math.sin(2 * math.pi * phase + ph),
            cy + dy * math.cos(2 * math.pi * phase + ph), rx, ry)


def orb_state(name, index, phase):
    bi, ox, oy, ax, ay, ph, tone = V16_ORBS[name][index]
    cx, cy, rx, ry = blob_state(V16_BLOBS[name][bi], phase)
    return (cx + ox + ax * math.cos(2 * math.pi * phase + ph),
            cy + oy + ay * math.sin(2 * math.pi * phase + ph), tone)


def containment_violations(name, halo=ORB_HALO_BASE, text_box=None, frames=55,
                           blob_override=None, orb_override=None):
    """Measure cloud/orb containment with the shared verifier geometry."""
    from verify_profile_visuals import orb_containment_violations

    blobs = V16_BLOBS[name] if blob_override is None else blob_override
    orbs = V16_ORBS[name] if orb_override is None else orb_override
    box = V16_TEXT_CLEAR.get(name) if text_box is None else text_box
    return orb_containment_violations(blobs, orbs, halo, text_box=box, frames=frames)


def v16_fbm(h, w, seed, scale, octaves=5):
    import numpy as np
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        s = scale / (PHI ** o)
        n = gaussian_filter(rng.standard_normal((h, w)), max(s, 0.6), mode="wrap")
        out += amp * n / (n.std() + 1e-9)
        amp /= PHI
    return out / out.std()


def v16_splat(buf, xs, ys, wts):
    import numpy as np
    h, w = buf.shape
    m = (xs >= 0) & (xs < w - 1) & (ys >= 0) & (ys < h - 1)
    xi = xs[m].astype(int)
    yi = ys[m].astype(int)
    np.add.at(buf, (yi, xi), wts[m])


def v16_ribbon(w, h, curve, seed, strands=1300, spread=10.0):
    import numpy as np
    rng = np.random.default_rng(seed)
    warp = v16_fbm(h, w, seed + 1, 18 * V16_LEG)
    t = np.linspace(0, 1, int(1400 * V16_LEG))
    cx, cy = curve(t)
    dx = np.gradient(cx)
    dy = np.gradient(cy)
    L = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / L, dx / L
    acc = np.zeros((h, w))
    for _ in range(int(strands * V16_LEG)):
        off = rng.normal(0, spread) * V16_K
        wob = rng.uniform(1.5, 5) * V16_K
        ph = rng.uniform(0, 6.28)
        fr = rng.uniform(2, 9)
        o = (off * (0.35 + 0.65 * np.abs(np.sin(t * math.pi * PHI * 2 + ph)))
             + wob * np.sin(t * fr * 6.28 + ph))
        x = cx + nx * o
        y = cy + ny * o
        xi = np.clip(x.astype(int), 0, w - 1)
        yi = np.clip(y.astype(int), 0, h - 1)
        x = x + 6 * V16_K * warp[yi, xi]
        v16_splat(acc, x, y, np.full(t.shape, rng.uniform(0.2, 1.0) / (1 + abs(off) / (spread * V16_K))))
    return acc


def v16_grade(x):
    import numpy as np
    x = x / (1 + 0.35 * np.clip(x - 0.75, 0, None))
    l = x.mean(2, keepdims=True) + 1e-6
    sat = 1 + 0.6 * np.clip((l - 0.25) / 0.35, 0, 1)
    x = l + (x - l) * sat
    x = x * (np.clip(l, 0, 1) ** 0.3) * 1.25
    return np.clip(x, 0, 1)


def v16_tone(a, k):
    import numpy as np
    return 1 - np.exp(-k * a)


def v16_hero_blend(im, out_dir):
    import numpy as np
    from PIL import Image
    global _V16_HB, _V16_HB_SOURCE
    hero_path = Path(out_dir) / "hero.png"
    if not hero_path.is_file():
        hero_path = ASSETS / "hero.png"
    key = str(hero_path)
    if _V16_HB is None or _V16_HB_SOURCE != key:
        with Image.open(hero_path) as hr:
            hr = hr.convert("RGB")
            hs = np.asarray(hr.resize((V16_TARGET_WIDTH, round(hr.height * V16_TARGET_WIDTH / hr.width)),
                                      Image.Resampling.LANCZOS), float)
        n = round(20 * V16_K)
        _V16_HB = hs[::-1][:n]
        _V16_HB_SOURCE = key
    a = np.asarray(im, float)
    n = _V16_HB.shape[0]
    fade = (1 - np.linspace(0, 1, n)) ** 2.2
    a[:n] = a[:n] * (1 - fade[:, None, None]) + _V16_HB * fade[:, None, None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def v16_draw_text(img, text, w, h):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import gaussian_filter
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(v16_font_path("InstrumentSans-Regular.ttf"), round(25 * V16_K))
    f2 = ImageFont.truetype(v16_font_path("InstrumentSans-Bold.ttf", bold=True), round(32 * V16_K))
    sc = np.zeros((h, w))
    sc[int(h * 0.22):int(h * 0.78), int(w * 0.18):int(w * 0.82)] = 1
    sc = gaussian_filter(sc, 16 * V16_K)
    a = np.asarray(im, float) / 255
    field = V16_C(25, 53, 69)
    a = a * (1 - 0.55 * sc[..., None]) + field * 0.55 * sc[..., None]
    im = Image.fromarray((a * 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    for s, f, col, y in ((text[0], f1, (226, 236, 248), 0.30), (text[1], f2, (255, 232, 205), 0.52)):
        tw = d.textlength(s, font=f)
        d.text(((w - tw) / 2, h * y), s, font=f, fill=col)
    return np.asarray(im, float) / 255


def v16_save_gif(frames, png_path, path, colors=V16_COLORS, dither=None):
    import numpy as np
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
    pal = Image.new("P", (1, 1))
    flat = cent.flatten().tolist()
    flat += cent[0].tolist() * (256 - colors)
    pal.putpalette(flat)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
                     dtype=np.float32)
    bayer = bayer / 15.0 - 0.5
    out = []
    for frame in frames:
        a = np.asarray(frame, dtype=np.float32)
        h, w = a.shape[:2]
        amplitude = V16_DITHER if dither is None else dither
        offset = np.tile(bayer, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * amplitude
        a = np.clip(a + offset, 0, 255).astype(np.uint8)
        ti = Image.fromarray(a).quantize(palette=pal, dither=Image.Dither.NONE)
        ti.putpalette(pal.getpalette())
        out.append(ti)
    out[0].save(path, save_all=True, append_images=out[1:], duration=V16_FRAME_MS,
                loop=0, optimize=True, disposal=1)
    with Image.open(path) as gif:
        gif.seek(0)
        gif.convert("RGB").save(png_path, optimize=True)
    return os.path.getsize(path)


def v16_bez(p):
    import numpy as np
    p = [np.array(v, float) * V16_K for v in p]
    def c(t):
        t = t[:, None] if t.ndim == 1 else t
        b = ((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1]
             + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3])
        return b[:, 0], b[:, 1]
    return c


def v16_render_cloud_and_orbs(img, name, text, w, h, phase, cloud_noise):
    import numpy as np
    from scipy.ndimage import gaussian_filter
    C = V16_C
    CYAN_R = (C(37, 77, 100), C(48, 130, 163), C(51, 216, 236))
    EMBER_R = (C(119, 68, 56), C(172, 100, 76), C(240, 157, 98))
    CYAN = CYAN_R[2]
    EMBER = EMBER_R[2]
    WHITE = C(247, 247, 246)
    FIELD_HI = C(36, 66, 86)
    tex = cloud_noise
    f = img.copy()
    cloud_light = np.zeros((h, w))
    for blob in V16_BLOBS[name]:
        cx, cy, rx, ry = blob_state(blob, 0.0)
        x0 = max(0, int((cx - 2.8 * rx) * V16_K))
        x1 = min(w, int((cx + 2.8 * rx) * V16_K) + 1)
        y0 = max(0, int((cy - 2.8 * ry) * V16_K))
        y1 = min(h, int((cy + 2.8 * ry) * V16_K) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        gx = xx_ / V16_K
        gy = yy_ / V16_K
        g = np.exp(-2.2 * (((gx - cx) / rx) ** 2 + ((gy - cy) / ry) ** 2))
        cloud_light[y0:y1, x0:x1] = np.maximum(cloud_light[y0:y1, x0:x1], g)
    cl = np.clip(cloud_light * (0.45 + 0.35 * np.clip(tex, 0, 1.4)), 0, 1)
    warm = np.clip(0.30 + 0.25 * tex, 0, 1)[..., None]
    tint = CYAN_R[1] * (1 - warm) + EMBER_R[1] * warm
    f = f + (0.11 * cl)[..., None] * (tint * 0.85 + FIELD_HI * 0.15)
    for oi in range(len(V16_ORBS[name])):
        px, py, tone = orb_state(name, oi, phase)
        bi = V16_ORBS[name][oi][0]
        cx, cy, rx, ry = blob_state(V16_BLOBS[name][bi], phase)
        hrad = ORB_HALO_BASE * V16_K
        x0 = max(0, int(px * V16_K - 2.6 * hrad))
        x1 = min(w, int(px * V16_K + 2.6 * hrad) + 1)
        y0 = max(0, int(py * V16_K - 2.6 * hrad))
        y1 = min(h, int(py * V16_K + 2.6 * hrad) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        gx = xx_ / V16_K - px
        gy = yy_ / V16_K - py
        r2 = gx * gx + gy * gy
        q = 1.0 - ((xx_ / V16_K - cx) / rx) ** 2 - ((yy_ / V16_K - cy) / ry) ** 2
        cmask = np.clip((q - 0.12) / 0.20, 0, 1)
        core = np.exp(-r2 / (2 * (ORB_CORE_BASE * 0.65) ** 2))
        halo = np.exp(-r2 / (2 * (ORB_CORE_BASE * 1.9) ** 2))
        wisp = np.exp(-r2 / (2 * (ORB_HALO_BASE * 1.15) ** 2))
        col = CYAN if tone == 0 else EMBER
        cm = cmask[..., None]
        glow = (core[..., None] * 0.85 + halo[..., None] * 0.18 * col) * cm
        region = f[y0:y1, x0:x1]
        wisp_tint = CYAN_R[1] if tone == 0 else EMBER_R[1]
        wisp_col = (0.11 * wisp[..., None]
                    * (0.45 + 0.35 * tex[y0:y1, x0:x1][..., None]) * cm * wisp_tint)
        region += glow * (0.85 * col + 0.15 * WHITE) + wisp_col
        f[y0:y1, x0:x1] = np.clip(region, 0, 4)
    if text:
        f = v16_draw_text(np.clip(f, 0, 1), text, w, h)
    return f


def v16_strip(name, BW, BH, curves, junction_t, out_dir, text=None, seed=7):
    import numpy as np
    from PIL import Image, ImageFilter
    from scipy.ndimage import gaussian_filter
    C = V16_C
    CYAN_R = (C(37, 77, 100), C(48, 130, 163), C(51, 216, 236))
    EMBER_R = (C(119, 68, 56), C(172, 100, 76), C(240, 157, 98))
    CYAN = CYAN_R[2]
    EMBER = EMBER_R[2]
    WHITE = C(247, 247, 246)
    FIELD_TOP = C(80, 128, 154)
    FIELD = C(25, 53, 69)
    FIELD_HI = C(36, 66, 86)
    W, H = V16_TARGET_WIDTH, round(BH * V16_K)
    w, h = W, H
    yy = np.linspace(0, 1, h)[:, None, None]
    base = FIELD + (FIELD_TOP - FIELD) * np.exp(-yy * 7) * (0.75 if name == "descent" else 0.0)
    neb = v16_fbm(h, w, seed, 40 * V16_LEG)
    img = base + np.clip(neb * 0.5 + 0.3, 0, 1)[..., None] * (FIELD_HI - FIELD)
    cyan_f = v16_ribbon(w, h, curves[0], seed + 10)
    ember_f = v16_ribbon(w, h, curves[1], seed + 20)
    rng = np.random.default_rng(seed + 50)
    for k in range(7):
        x0 = rng.uniform(0, BW)
        x3 = rng.uniform(0, BW)
        y0s = -10
        if name == "descent":
            if k == 0:
                x0 = 292
            else:
                y0s = BH * 0.3
        side = v16_bez([(x0, y0s), (rng.uniform(0, BW), max(y0s, 0) + BH * 0.3),
                        (rng.uniform(0, BW), BH * 0.7), (x3, BH + 10)])
        f = v16_ribbon(w, h, side, seed + 60 + k, strands=300,
                       spread=rng.uniform(10, 22)) * rng.uniform(0.35, 0.6)
        if k % 2:
            ember_f = ember_f + f
        else:
            cyan_f = cyan_f + f
    cl = np.clip(v16_fbm(h, w, seed + 70, 30 * V16_LEG) + 0.6, 0, None)
    dust = v16_fbm(h, w, seed + 30, 3 * V16_LEG, 2)
    dmask = np.clip(v16_fbm(h, w, seed + 31, 25 * V16_LEG), 0, None)
    hgt = np.zeros((h, w))
    crng = np.random.default_rng(seed + 80)
    ero = v16_fbm(h, w, seed + 81, 2.5 * V16_LEG, 3)

    def dome(ox, oy, R, depth, tgt=None):
        tgt = hgt if tgt is None else tgt
        x0, x1 = int(max(ox - R, 0)), int(min(ox + R + 1, w))
        y0, y1 = int(max(oy - R, 0)), int(min(oy + R + 1, h))
        if x1 <= x0 or y1 <= y0:
            return
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        r2 = ((xx_ - ox) ** 2 + (yy_ - oy) ** 2) / R ** 2
        d = np.sqrt(np.clip(1 - r2, 0, None)) * (R / (34 * V16_K)) ** 0.6
        tgt[y0:y1, x0:x1] = np.maximum(tgt[y0:y1, x0:x1], d)
        if depth < 2:
            for _ in range(crng.integers(3, 6)):
                th = crng.uniform(-math.pi, 0)
                r = R / PHI ** crng.uniform(1, 1.6)
                dome(ox + math.cos(th) * R * 0.8, oy + math.sin(th) * R * 0.8, r, depth + 1, tgt)

    for ci, c in enumerate(curves):
        for t0 in np.linspace(0.03, 0.97, 9):
            px_, py_ = c(np.array([t0]))
            px_, py_ = px_[0], py_[0]
            for _ in range(2):
                side = crng.choice([-1, 1])
                R = crng.choice([13, 21, 21, 34]) * V16_K * crng.uniform(0.85, 1.15)
                dome(px_ + side * (R * 0.6 + crng.uniform(10, 30) * V16_K), py_ + R * 0.5, R, 0)
    hgt = np.clip(hgt + 0.06 * ero * (hgt > 0), 0, None)
    alpha = np.clip((hgt - 0.03) / 0.05, 0, 1)
    gy_, gx_ = np.gradient(gaussian_filter(hgt, 1.0 * V16_LEG))
    lightc = gaussian_filter(cyan_f, 16 * V16_K)
    lighte = gaussian_filter(ember_f, 16 * V16_K)
    lc = v16_tone(lightc, 0.05)
    le = v16_tone(lighte, 0.05)
    lit = np.clip(lc + le, 0, 1)
    ly, lx = np.gradient(gaussian_filter(lightc + lighte, 4 * V16_K))
    nrm = np.hypot(lx, ly) + 1e-9
    facing = np.clip((-(gx_ * lx + gy_ * ly)) / nrm * 30 * V16_K, 0, 1)
    tops = np.clip(-gy_ * 25 * V16_K, 0, 1)
    edge = np.clip(1 - hgt / 0.3, 0, 1) * alpha
    rim = np.clip(edge * np.maximum(facing, tops) * (0.35 + 2.0 * lit), 0, 1)
    warmth = (le / (lc + le + 1e-6))[..., None]
    body_col = C(18, 36, 50) * (1 - warmth) + C(40, 32, 42) * warmth
    lit_col = CYAN_R[1] * (1 - warmth) + EMBER_R[1] * warmth
    rim_col = CYAN_R[2] * (1 - warmth) + EMBER_R[2] * warmth
    shade = np.clip(lit * (0.3 + 0.7 * np.maximum(facing, tops)), 0, 1)[..., None]
    cloud = body_col * (1 - shade) + lit_col * shade
    far = np.zeros((h, w))
    for _ in range(10):
        dome(crng.uniform(0, w), crng.uniform(0.25, 1.1) * h,
             crng.choice([13, 21, 21]) * V16_K, 0, far)
    fa = np.clip((far - 0.03) / 0.05, 0, 1) * 0.3
    fgy, fgx = np.gradient(gaussian_filter(far, 1.0 * V16_LEG))
    ftop = np.clip(-fgy * 25 * V16_K, 0, 1)
    far_col = (FIELD_HI * 1.25 + lit_col * 0.35 * lit[..., None]
               + (ftop * np.clip(1 - far / 0.3, 0, 1) * (0.2 + lit))[..., None] * rim_col * 0.35)
    img = img * (1 - fa[..., None]) + far_col * fa[..., None]
    ridge = (1 - np.abs(v16_fbm(h, w, seed + 90, 2 * V16_K, 4))) ** 5
    for f, R in ((cyan_f, CYAN_R), (ember_f, EMBER_R)):
        gas = v16_tone(gaussian_filter(f, 9 * V16_K), 0.03) * np.clip(ridge * 1.6, 0, 1)
        img = img * (1 - 0.7 * gas[..., None]) + (R[1] * 0.6 + R[2] * 0.4) * 0.7 * gas[..., None]
    img = img * (1 - alpha[..., None]) + cloud * alpha[..., None]
    img = img * (1 - 0.85 * rim[..., None]) + rim[..., None] * rim_col * 0.85 + (rim ** 3)[..., None] * WHITE * 0.35
    for f, R, k, wc in ((cyan_f, CYAN_R, 0.018, 0.5), (ember_f, EMBER_R, 0.014, 0.18)):
        fine = v16_tone(f, k)
        mid = v16_tone(gaussian_filter(f, 1.5 * V16_K), k * 1.2)
        wide = v16_tone(gaussian_filter(f, 14 * V16_K), k * 1.6)
        bank = v16_tone(gaussian_filter(f, 40 * V16_K), k * 2.5) * np.clip(cl * 0.8, 0, 1.2)
        over = lambda im, al, col: im * (1 - al[..., None]) + col * al[..., None]
        img = over(img, 0.18 * wide, R[1] * 0.8)
        img = over(img, 0.35 * mid, R[1])
        img = over(img, np.clip(1.25 * fine, 0, 1), R[2])
        img = over(img, wc * fine ** 3, WHITE)
        img = img + (0.10 * v16_tone(gaussian_filter(f, 2.5 * V16_K), k * 2.2))[..., None] * R[2]
    star_thresh = 1 - 0.0007 * (682000 / (h * w))
    stars = (np.random.default_rng(seed + 40).random((h, w)) > star_thresh) * 0.8
    img = img + gaussian_filter(stars, 0.7 * V16_LEG)[..., None] * 16
    edge = np.minimum(np.linspace(0, 1, w) * 9, 1)[None, :] * np.minimum(np.linspace(1, 0, w) * 9, 1)[None, :]
    img = base + (img - base) * edge[..., None]
    cloud_noise = np.clip(0.5 + 0.35 * v16_fbm(h, w, seed + 120, 22 * V16_LEG), 0, 1.4)
    tt = np.linspace(0, 1, 800)
    ax, ay = curves[0](tt)
    bx, by = curves[1](tt)
    D = np.hypot(ax[:, None] - bx[None, :], ay[:, None] - by[None, :])
    dmin = D.min(1)
    jb = D.argmin(1)
    jpts = []
    for i in range(1, len(tt) - 1):
        if dmin[i] <= dmin[i - 1] and dmin[i] <= dmin[i + 1] and dmin[i] < 8 * V16_K and 0 < ay[i] < h:
            jpts.append(((ax[i] + bx[jb[i]]) / 2, (ay[i] + by[jb[i]]) / 2))
    if not jpts:
        jpts = [(curves[0](np.array([t]))[0][0], curves[0](np.array([t]))[1][0]) for t in junction_t]
    jpts.sort(key=lambda p: p[1])
    print(name, "junctions", len(jpts), flush=True)
    frames = []
    n = V16_FRAMES
    gy, gx = np.mgrid[0:h, 0:w]
    for i in range(n):
        f = img.copy()
        ph = i / n
        for j, (jx, jy) in enumerate(jpts):
            d = (ph - j / len(jpts)) % 1.0
            inten = math.exp(-d * 5.5) + math.exp(-(1 - d) * 20)
            r2 = (gx - jx) ** 2 + (gy - jy) ** 2
            core = np.exp(-r2 / (2 * (2.2 * V16_K) ** 2))
            halo = np.exp(-r2 / (2 * (7 * V16_K) ** 2))
            col = CYAN if j % 2 == 0 else EMBER
            f = f + inten * (core[..., None] * 1.1 + halo[..., None] * 0.35 * col)
        for c, col, off in ((curves[0], CYAN, 0.0), (curves[1], EMBER, 0.5)):
            tt2 = (ph + off) % 1.0
            sx, sy = c(np.array([tt2]))
            r2 = (gx - sx[0]) ** 2 + (gy - sy[0]) ** 2
            f = f + (np.exp(-r2 / (2 * (1.8 * V16_K) ** 2)) * 0.9)[..., None]
            f = f + (np.exp(-r2 / (2 * (5 * V16_K) ** 2)) * 0.3)[..., None] * col
        f = v16_render_cloud_and_orbs(f, name, text, w, h, ph, cloud_noise)
        im = Image.fromarray((v16_grade(f) * 255).astype("uint8")).filter(
            ImageFilter.UnsharpMask(0.7 * V16_K, 140, 2))
        frames.append(v16_hero_blend(im, out_dir) if name == "descent" else im)
        if i == 0 or i == n - 1:
            print(name, "frame", i, flush=True)
    return frames


def render_v16(output):
    """Render the 2048 px Convergence seam strips with moving clouds and contained orbs."""
    curves = {
        "descent": (480, 158, [v16_bez([(183, -14), (196, 50), (20, 110), (160, 168)]),
                               v16_bez([(130, -14), (74, 26), (340, 110), (190, 168)])], [0.34, 0.62, 0.9]),
        "resume": (480, 212, [v16_bez([(160, -10), (40, 90), (460, 120), (300, 222)]),
                              v16_bez([(190, -10), (430, 70), (60, 150), (320, 222)])], [0.25, 0.5, 0.78]),
        "pulse": (480, 158, [v16_bez([(300, -10), (520, 40), (520, 150), (420, 170)]),
                             v16_bez([(320, -10), (-40, 40), (-40, 150), (60, 170)])], [0.12, 0.88]),
    }
    total = 0
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name in ("descent", "resume", "pulse"):
        BW, BH, specs, junctions = curves[name]
        seed = {"descent": 11, "resume": 23, "pulse": 37}[name]
        text = ("Explore the projects.", "Build with me.") if name == "pulse" else None
        frames = v16_strip(name, BW, BH, specs, junctions, output, text=text, seed=seed)
        gif_path = output / f"stitch-{name}.gif"
        png_path = output / f"stitch-{name}.png"
        size = v16_save_gif(frames, png_path, gif_path, colors=64,
                            dither=4 if name == "resume" else V16_DITHER)
        total += size
        print(f"{name}: {frames[0].size[0]}x{frames[0].size[1]}, {len(frames)} frames, {size} bytes", flush=True)
    print(f"total GIF bytes: {total}", flush=True)
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ASSETS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--nexus-footer", action="store_true",
                      help="Animate only the Nexus GIF from stitch-pulse.png in the output directory.")
    mode.add_argument("--nexus-upper", action="store_true",
                      help="Render both upper GIFs and their PNG stills using the v10 Nexus texture.")
    mode.add_argument("--v16", action="store_true",
                      help="Render the 2048 px Convergence seam strips with animated clouds and orbs.")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.nexus_footer:
        render_nexus_footer(args.output)
    elif args.nexus_upper:
        render_nexus_upper(args.output, ASSETS / "profile-releases/v10/assets/stitch-pulse.png")
    elif args.v16:
        render_v16(args.output)
    else:
        render(args.output)


if __name__ == "__main__":
    main()

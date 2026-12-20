"""V15 strips: "Convergence seam".
Continues the approved Cosmic Convergence hero at V10/V11 filament quality.
Ontology kept: navy field, cyan + ember strands, needle-and-seam (two braided
filament ribbons that cross like stitches), linked handoffs whose junction
cores light in turn with halos and afterglow, descending signal, Fibonacci
cadence (21 frames x 130 ms), soft edges that dissolve into neighbours,
centered Instrument Sans invitation. No wireframes, rings or tubes."""
import os, sys, math
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "v15-r3/assets"
os.makedirs(OUT, exist_ok=True)
FONTS = "C:/Users/CheeksMcClappeth/dev/design-references/anthropic-skills/skills/canvas-design/canvas-fonts/"
C = lambda *v: np.array(v) / 255
# sampled from the approved hero (haze, mid, bright)
CYAN_R = (C(37, 77, 100), C(48, 130, 163), C(51, 216, 236)); EMBER_R = (C(119, 68, 56), C(172, 100, 76), C(240, 157, 98))
CYAN = CYAN_R[2]; EMBER = EMBER_R[2]; WHITE = C(247, 247, 246)
FIELD_TOP = C(80, 128, 154); FIELD = C(25, 53, 69); FIELD_HI = C(36, 66, 86)
PHI = (1 + 5 ** 0.5) / 2
SS = 3

def fbm(h, w, seed, scale, octaves=5):
    rng = np.random.default_rng(seed); out = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        s = scale / (PHI ** o)
        n = gaussian_filter(rng.standard_normal((h, w)), max(s, 0.6), mode="wrap")
        out += amp * n / (n.std() + 1e-9); amp /= PHI
    return out / out.std()

def splat(buf, xs, ys, wts):
    h, w = buf.shape
    m = (xs >= 0) & (xs < w - 1) & (ys >= 0) & (ys < h - 1)
    xi = xs[m].astype(int); yi = ys[m].astype(int)
    np.add.at(buf, (yi, xi), wts[m])

def ribbon(w, h, curve, seed, strands=1300, spread=10.0):
    """Bundle of fine filaments around a centre curve, warped by fbm => silky strands."""
    rng = np.random.default_rng(seed)
    warp = fbm(h, w, seed + 1, 18)
    t = np.linspace(0, 1, 1400)
    cx, cy = curve(t)
    dx = np.gradient(cx); dy = np.gradient(cy); L = np.hypot(dx, dy) + 1e-9
    nx, ny = -dy / L, dx / L
    acc = np.zeros((h, w))
    for s in range(strands):
        off = rng.normal(0, spread) * SS
        wob = rng.uniform(1.5, 5) * SS; ph = rng.uniform(0, 6.28); fr = rng.uniform(2, 9)
        o = off * (0.35 + 0.65 * np.abs(np.sin(t * math.pi * PHI * 2 + ph))) + wob * np.sin(t * fr * 6.28 + ph)
        x = cx + nx * o; y = cy + ny * o
        xi = np.clip(x.astype(int), 0, w - 1); yi = np.clip(y.astype(int), 0, h - 1)
        x = x + 6 * SS * warp[yi, xi]
        splat(acc, x, y, np.full(t.shape, rng.uniform(0.2, 1.0) / (1 + abs(off) / (spread * SS))))
    return acc

def grade(x):
    """Hero grade: deep navy blacks, punchy saturated mids, hot highlights."""
    x = x / (1 + 0.35 * np.clip(x - 0.75, 0, None))
    l = x.mean(2, keepdims=True) + 1e-6
    sat = 1 + 0.6 * np.clip((l - 0.25) / 0.35, 0, 1)          # saturate lights only, keep slate field
    x = l + (x - l) * sat
    x = x * (np.clip(l, 0, 1) ** 0.3) * 1.25                  # luminance contrast, no hue shift
    return np.clip(x, 0, 1)

_HB = None
def hero_blend(im):
    global _HB
    if _HB is None:
        hr = Image.open(os.path.join(OUT, "hero.png")).convert("RGB")
        hs = np.asarray(hr.resize((480, round(hr.height * 480 / hr.width)), Image.LANCZOS), float)
        _HB = hs[::-1][:60]                                     # mirrored bottom band
    a = np.asarray(im, float); n = 60
    fade = (1 - np.linspace(0, 1, n)) ** 2.2
    a[:n] = a[:n] * (1 - fade[:, None, None]) + _HB * fade[:, None, None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))

def tone(a, k): return 1 - np.exp(-k * a)

def strip(name, W, H, curves, junction_t, text=None, seed=7):
    w, h = W * SS, H * SS
    yy = np.linspace(0, 1, h)[:, None, None]
    base = FIELD + (FIELD_TOP - FIELD) * np.exp(-yy * 7) * (0.75 if name == "descent" else 0.0)      # dissolve from hero/neighbour
    neb = fbm(h, w, seed, 40)
    img = base + np.clip(neb * 0.5 + 0.3, 0, 1)[..., None] * (FIELD_HI - FIELD)
    cyan_f = ribbon(w, h, curves[0], seed + 10)
    ember_f = ribbon(w, h, curves[1], seed + 20)
    # secondary cosmic-web filaments branching off the seam (V11 density)
    rng = np.random.default_rng(seed + 50)
    for k in range(7):
        x0 = rng.uniform(0, W); x3 = rng.uniform(0, W)
        y0s = -10
        if name == "descent":                      # only traced hero exits may touch the top edge
            if k == 0: x0 = 292
            else: y0s = H * 0.3
        side = bez([(x0, y0s), (rng.uniform(0, W), max(y0s, 0) + H * 0.3), (rng.uniform(0, W), H * 0.7), (x3, H + 10)])
        f = ribbon(w, h, side, seed + 60 + k, strands=300, spread=rng.uniform(10, 22)) * rng.uniform(0.35, 0.6)
        if k % 2: ember_f = ember_f + f
        else: cyan_f = cyan_f + f
    # nebula clouds tinted by the strands they surround (hero's cloud banks)
    cl = np.clip(fbm(h, w, seed + 70, 30) + 0.6, 0, None)

    dust = fbm(h, w, seed + 30, 3, 2)
    dmask = np.clip(fbm(h, w, seed + 31, 25), 0, None)
    # --- cloud banks: stacked domes (cumulus billows) hugging the seam, crisp silhouettes ---
    hgt = np.zeros((h, w)); crng = np.random.default_rng(seed + 80)
    ero = fbm(h, w, seed + 81, 2.5, 3)
    def dome(ox, oy, R, depth, tgt=None):
        tgt = hgt if tgt is None else tgt
        x0, x1 = int(max(ox - R, 0)), int(min(ox + R + 1, w)); y0, y1 = int(max(oy - R, 0)), int(min(oy + R + 1, h))
        if x1 <= x0 or y1 <= y0: return
        yy_, xx_ = np.mgrid[y0:y1, x0:x1]
        r2 = ((xx_ - ox) ** 2 + (yy_ - oy) ** 2) / R ** 2
        d = np.sqrt(np.clip(1 - r2, 0, None)) * (R / (34 * SS)) ** 0.6
        tgt[y0:y1, x0:x1] = np.maximum(tgt[y0:y1, x0:x1], d)
        if depth < 2:                                   # cauliflower: Fibonacci-scaled lobes on the upper rim
            for _ in range(crng.integers(3, 6)):
                th = crng.uniform(-math.pi, 0); r = R / PHI ** crng.uniform(1, 1.6)
                dome(ox + math.cos(th) * R * 0.8, oy + math.sin(th) * R * 0.8, r, depth + 1, tgt)
    for ci, c in enumerate(curves):
        for t0 in np.linspace(0.03, 0.97, 9):
            px_, py_ = c(np.array([t0])); px_, py_ = px_[0], py_[0]
            for _ in range(2):
                side = crng.choice([-1, 1]); R = crng.choice([13, 21, 21, 34]) * SS * crng.uniform(0.85, 1.15)
                dome(px_ + side * (R * 0.6 + crng.uniform(10, 30) * SS), py_ + R * 0.5, R, 0)
    hgt = np.clip(hgt + 0.06 * ero * (hgt > 0), 0, None)
    alpha = np.clip((hgt - 0.03) / 0.05, 0, 1)                        # crisp edge, 1-2 px at output
    gy_, gx_ = np.gradient(gaussian_filter(hgt, 1.0))
    lightc = gaussian_filter(cyan_f, 16 * SS); lighte = gaussian_filter(ember_f, 16 * SS)
    lc = tone(lightc, 0.05); le = tone(lighte, 0.05); lit = np.clip(lc + le, 0, 1)
    ly, lx = np.gradient(gaussian_filter(lightc + lighte, 4 * SS)); nrm = np.hypot(lx, ly) + 1e-9
    facing = np.clip((gx_ * lx + gy_ * ly) / nrm * -1 * 40 * SS, 0, 1)
    facing = np.clip((-(gx_ * lx + gy_ * ly)) / nrm * 30 * SS, 0, 1)
    tops = np.clip(-gy_ * 25 * SS, 0, 1)
    edge = np.clip(1 - hgt / 0.3, 0, 1) * alpha                     # thin outer shell
    rim = np.clip(edge * np.maximum(facing, tops) * (0.35 + 2.0 * lit), 0, 1)
    warmth = (le / (lc + le + 1e-6))[..., None]
    body_col = C(18, 36, 50) * (1 - warmth) + C(40, 32, 42) * warmth
    lit_col = CYAN_R[1] * (1 - warmth) + EMBER_R[1] * warmth
    rim_col = CYAN_R[2] * (1 - warmth) + EMBER_R[2] * warmth
    shade = np.clip(lit * (0.3 + 0.7 * np.maximum(facing, tops)), 0, 1)[..., None]
    cloud = body_col * (1 - shade) + lit_col * shade
    # --- depth: far cloud layer (small, pale, low contrast) + textured lit gas behind the near banks ---
    far = np.zeros((h, w))
    for _ in range(10):
        dome(crng.uniform(0, w), crng.uniform(0.25, 1.1) * h, crng.choice([13, 21, 21]) * SS, 0, far)
    fa = np.clip((far - 0.03) / 0.05, 0, 1) * 0.3
    fgy, fgx = np.gradient(gaussian_filter(far, 1.0)); ftop = np.clip(-fgy * 25 * SS, 0, 1)
    far_col = FIELD_HI * 1.25 + lit_col * 0.35 * lit[..., None] + (ftop * np.clip(1 - far / 0.3, 0, 1) * (0.2 + lit))[..., None] * rim_col * 0.35
    img = img * (1 - fa[..., None]) + far_col * fa[..., None]
    ridge = (1 - np.abs(fbm(h, w, seed + 90, 4 * SS / 2, 4))) ** 5
    for f, R in ((cyan_f, CYAN_R), (ember_f, EMBER_R)):
        gas = tone(gaussian_filter(f, 9 * SS), 0.03) * np.clip(ridge * 1.6, 0, 1)
        img = img * (1 - 0.7 * gas[..., None]) + (R[1] * 0.6 + R[2] * 0.4) * 0.7 * gas[..., None]
    img = img * (1 - alpha[..., None]) + cloud * alpha[..., None]
    img = img * (1 - 0.85 * rim[..., None]) + rim[..., None] * rim_col * 0.85 + (rim ** 3)[..., None] * WHITE * 0.35
    for f, R, k, wc in ((cyan_f, CYAN_R, 0.018, 0.5), (ember_f, EMBER_R, 0.014, 0.18)):
        fine = tone(f, k)
        mid = tone(gaussian_filter(f, 1.5 * SS), k * 1.2)
        wide = tone(gaussian_filter(f, 14 * SS), k * 1.6)
        bank = tone(gaussian_filter(f, 40 * SS), k * 2.5) * np.clip(cl * 0.8, 0, 1.2)
        over = lambda im, al, col: im * (1 - al[..., None]) + col * al[..., None]
        img = over(img, 0.18 * wide, R[1] * 0.8)           # wide haze
        img = over(img, 0.35 * mid, R[1])                  # mid glow
        img = over(img, np.clip(1.25 * fine, 0, 1), R[2])                 # sharp ribbon, saturated
        img = over(img, wc * fine ** 3, WHITE)             # hot core
        img = img + (0.10 * tone(gaussian_filter(f, 2.5 * SS), k * 2.2))[..., None] * R[2]   # bloom
        img = img + (0.0 * np.clip(dust - 1.8, 0, None) * dmask * wide)[..., None] * R[2]
    stars = (np.random.default_rng(seed + 40).random((h, w)) > 0.9993) * 0.8
    img = img + gaussian_filter(stars, 0.7)[..., None] * 1.6
    edge = np.minimum(np.linspace(0, 1, w) * 9, 1)[None, :] * np.minimum(np.linspace(1, 0, w) * 9, 1)[None, :]
    img = base + (img - base) * edge[..., None]
    if text:
        img = draw_text(img, text, w, h)
    # junctions: where the two ribbons cross (the stitches). light in turn, with afterglow
    tt = np.linspace(0, 1, 800); ax, ay = curves[0](tt); bx, by = curves[1](tt)
    D = np.hypot(ax[:, None] - bx[None, :], ay[:, None] - by[None, :]); dmin = D.min(1); jb = D.argmin(1)
    jpts = []
    for i in range(1, len(tt) - 1):
        if dmin[i] <= dmin[i - 1] and dmin[i] <= dmin[i + 1] and dmin[i] < 8 * SS and 0 < ay[i] < h:
            jpts.append(((ax[i] + bx[jb[i]]) / 2, (ay[i] + by[jb[i]]) / 2))
    if not jpts:
        jpts = [(curves[0](np.array([t]))[0][0], curves[0](np.array([t]))[1][0]) for t in junction_t]
    jpts.sort(key=lambda p: p[1])  # light in descending order
    print(name, 'junctions', len(jpts))
    static = Image.fromarray((grade(img) * 255).astype('uint8')).resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.7, 140, 2))
    if name == "descent": static = hero_blend(static)
    frames, still = [], None
    n = 55
    gy, gx = np.mgrid[0:h, 0:w]
    for i in range(n):
        f = img.copy()
        ph = i / n
        for j, (jx, jy) in enumerate(jpts):
            # descending order: each junction peaks in turn; afterglow decays over Fibonacci-ish tail
            d = (ph - j / len(jpts)) % 1.0
            inten = math.exp(-d * 5.5) + math.exp(-(1 - d) * 20)   # quick swell into the flare, so the loop wraps smoothly
            r2 = (gx - jx) ** 2 + (gy - jy) ** 2
            core = np.exp(-r2 / (2 * (2.2 * SS) ** 2)); halo = np.exp(-r2 / (2 * (7 * SS) ** 2))
            col = CYAN if j % 2 == 0 else EMBER
            f = f + inten * (core[..., None] * 1.1 + halo[..., None] * 0.35 * col)
        # descending signal glint along both ribbons
        for c, col, off in ((curves[0], CYAN, 0.0), (curves[1], EMBER, 0.5)):
            tt = (ph + off) % 1.0
            sx, sy = c(np.array([tt])); r2 = (gx - sx[0]) ** 2 + (gy - sy[0]) ** 2
            f = f + (np.exp(-r2 / (2 * (1.8 * SS) ** 2)) * 0.9)[..., None] + (np.exp(-r2 / (2 * (5 * SS) ** 2)) * 0.3)[..., None] * col
        im = Image.fromarray((grade(f) * 255).astype("uint8")).resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(0.7, 140, 2))
        frames.append(hero_blend(im) if name == "descent" else im)
    frames[0].save(f"{OUT}/stitch-{name}.png", optimize=True)
    return frames, static

def draw_text(img, text, w, h):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    f1 = ImageFont.truetype(FONTS + "InstrumentSans-Regular.ttf", 25 * SS)
    f2 = ImageFont.truetype(FONTS + "InstrumentSans-Bold.ttf", 32 * SS)
    # scrim so the invitation stays legible at 255 px
    sc = np.zeros((h, w)); sc[int(h * 0.22):int(h * 0.78), int(w * 0.18):int(w * 0.82)] = 1
    sc = gaussian_filter(sc, 16 * SS)
    a = np.asarray(im, float) / 255; a = a * (1 - 0.55 * sc[..., None]) + FIELD * 0.55 * sc[..., None]
    im = Image.fromarray((a * 255).astype("uint8")); d = ImageDraw.Draw(im)
    for s, f, col, y in ((text[0], f1, (226, 236, 248), 0.30), (text[1], f2, (255, 232, 205), 0.52)):
        tw = d.textlength(s, font=f); d.text(((w - tw) / 2, h * y), s, font=f, fill=col)
    return np.asarray(im, float) / 255

def save_gif(frames, path, colors=64, t=22, static=None):
    st = static if static is not None else frames[0]
    from scipy.cluster.vq import kmeans2
    px = np.asarray(st, float).reshape(-1, 3); rng = np.random.default_rng(1)
    lum = px.max(1); bright = px[lum > 110]
    samp = np.vstack([px[rng.integers(0, len(px), 12000)], bright[rng.integers(0, len(bright), 10000)]])
    cent, _ = kmeans2(samp, colors, seed=1, minit="++")
    pal = Image.new("P", (1, 1)); pal.putpalette(np.clip(cent, 0, 255).astype("uint8").flatten().tolist() + np.clip(cent[0], 0, 255).astype('uint8').tolist() * (256 - colors))
    q0 = np.asarray(st.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG))
    sa = np.asarray(st, np.int16); out = []
    for f in frames:
        qi = np.asarray(f.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG))
        same = np.abs(np.asarray(f, np.int16) - sa).max(2) < t
        im = Image.fromarray(np.where(same, q0, qi).astype("uint8"), "P"); im.putpalette(pal.getpalette())
        out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=50, loop=0, optimize=True)
    return os.path.getsize(path)

def bez(p):
    p = [np.array(v, float) * SS for v in p]
    def c(t):
        t = t[:, None] if t.ndim == 1 else t
        b = (1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t ** 2 * p[2] + t ** 3 * p[3]
        return b[:, 0], b[:, 1]
    return c

# Two ribbons braid downward; exits of one strip meet entries of the next (handoff).
SPECS = {
    "descent": (480, 158, [bez([(183, -14), (196, 50), (20, 110), (160, 168)]),
                           bez([(130, -14), (74, 26), (340, 110), (190, 168)])], [0.34, 0.62, 0.9]),
    "resume":  (480, 212, [bez([(160, -10), (40, 90), (460, 120), (300, 222)]),
                           bez([(190, -10), (430, 70), (60, 150), (320, 222)])], [0.25, 0.5, 0.78]),
    "pulse":   (480, 158, [bez([(300, -10), (520, 40), (520, 150), (420, 170)]),
                           bez([(320, -10), (-40, 40), (-40, 150), (60, 170)])], [0.12, 0.88]),
}
total = 0
for name, (W, H, curves, jt) in SPECS.items():
    text = ("Explore the projects.", "Build with me.") if name == "pulse" else None
    fr, st = strip(name, W, H, curves, jt, text=text, seed={"descent":11,"resume":23,"pulse":37}[name])
    for colors in (128, 96, 80, 64, 56, 48, 40, 32):
        s = save_gif(fr, f"{OUT}/stitch-{name}.gif", colors, static=st)
        if s < 83000: break
    total += s; print(name, colors, s)
print("combined", total)

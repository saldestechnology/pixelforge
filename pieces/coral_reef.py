import math

import numpy as np
from scipy import ndimage

from pixelforge import Doc
from pixelforge.brushes import blob, light_shafts, rock, stamp_texture
from pixelforge.materials import clumps, light_pass
from pixelforge.canvas import ellipse_mask, polygon_mask
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Coral reef with sunbeams",
    "size": "128x96",
    "style": "vibrant underwater scene, depth fog, sunbeams, readable foreground coral",
    "setting": "shallow reef, kelp, school of fish, sandy floor",
}
LIGHT = (-0.4, -1)
FISH = None
SMALL = None


def build():
    pal = PRESETS["ocean"]()
    d = Doc(128, 96, pal)
    global FISH
    o, l, w, e = (pal.char(pal.c(c)) for c in ("coral:1", "coral:3", "glow:2", "deep:0"))
    hi = pal.char(pal.c("coral:4"))
    global SMALL
    SMALL = "\n".join([f"{o}_{o}{o}_", f"{o}{l}{w}{l}{e}", f"{o}_{o}{o}_"])
    FISH = "\n".join([
        f"_{o}_{o}{o}{o}__",
        f"{o}{o}{l}{w}{hi}{l}{o}_",
        f"_{o}{l}{w}{l}{l}{e}{o}",
        f"{o}{o}{l}{w}{l}{l}{o}_",
        f"_{o}_{o}{o}{o}__",
    ])
    W, H = d.w, d.h
    YY, XX = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(21)
    full = np.ones((H, W), bool)
    accents = []

    # water column: light at the surface, deep below
    d.layer("water").gradient(full, "sea", direction=(0, -1), levels=[0, 1, 2, 3], span=(-90, -4), noise=0.1, seed=1, dither=False)
    # surface shimmer
    for x in range(0, W):
        y = int(2 + 1.5 * math.sin(x * 0.35) + math.sin(x * 0.11))
        d.px(x, y, "sea:4")
        if x % 7 < 3:
            d.px(x, y + 1, "sea:5")

    # far reef silhouettes (fogged)
    d.layer("far")
    far = blob(d, 20, 80, 22, n=8, seed=3, squash=0.6) | blob(d, 104, 78, 26, n=9, seed=4, squash=0.5)
    far |= blob(d, 64, 86, 20, n=6, seed=5, squash=0.5)
    d.gradient(far, "sea", direction=(0, -1), levels=[0, 1], span=(-96, -56))

    # sand floor
    d.layer("sand")
    floor = polygon_mask(H, W, [(0, 84), (40, 81), (80, 84), (128, 80), (128, 96), (0, 96)])
    d.gradient(floor, "sand", direction=(0, -1), levels=[0, 1, 2], span=(-96, -80))
    for i in range(22):                                         # ripples: short curved arcs, irregular
        x0 = int(rng.integers(0, W - 8)); y0 = int(rng.integers(85, 95)); L = int(rng.integers(4, 8))
        for k in range(L):
            yy_ = y0 - (1 if 0 < k < L - 1 else 0)
            d.px(x0 + k, yy_, "sand:2")
            d.px(x0 + k, yy_ + 1, "sand:0")

    # kelp
    d.layer("kelp")
    for i, (kx, top) in enumerate([(10, 30), (16, 42), (21, 58), (114, 34), (100, 52)]):
        prev = None
        for y in range(top, 86):
            x = kx + int(round(2.2 * math.sin(y * 0.16 + i)))
            c = "kelp:1" if (y // 3) % 2 else "kelp:2"
            d.px(x - 1, y, "kelp:2")
            d.px(x, y, c)
            d.px(x + 1, y, "kelp:0")
            if y % 6 == (i % 6) and y < 80:                      # leaves
                side = 1 if (y // 6) % 2 else -1
                d.line(x + (2 if side > 0 else -1), y, x + side * 4 + (1 if side > 0 else 0), y - 2, "kelp:2")
                d.px(x + side * 4 + (1 if side > 0 else 0), y - 3, "kelp:3")

    # reef rocks + coral
    d.layer("reef")
    TOP = (-0.3, -1)
    rocks = rock(d, 64, 80, 22, 10, "sea", TOP, [1, 2, 3], seed=8, facets=9)
    rocks |= rock(d, 30, 84, 12, 6, "sea", TOP, [1, 2, 3], seed=9)
    rocks |= rock(d, 96, 85, 14, 6, "sea", TOP, [1, 2, 3], seed=10)
    algae = rocks & ~np.roll(rocks, 3, axis=0)
    clumps(d, ndimage.binary_dilation(algae) & rocks, "kelp", [1, 2, 3], TOP, size=(1.5, 2.5), seed=14, outline_gaps=False)
    # coral heads crowding the top of the reef
    for i, (cx, cy, r, ramp) in enumerate([(36, 77, 5, "coral"), (90, 78, 6, "kelp"), (104, 80, 4, "coral"), (22, 80, 4, "glow")]):
        m = blob(d, cx, cy, r, n=5, seed=40 + i, squash=0.7)
        d.shade(m, ramp, LIGHT, [1, 2, 3] if ramp != "glow" else [0, 1, 2], "dome")
        stamp_texture(d, m, ramp, LIGHT, [1, 2, 3] if ramp != "glow" else [0, 1, 2], density=0.25, seed=50 + i)
    # brain coral (dome with grooves)
    bc = ellipse_mask(H, W, 50, 70, 9, 6)
    d.shade(bc, "sand", LIGHT, [1, 2, 3], "dome")
    for k in range(-8, 9, 3):
        for y in range(64, 77):
            x = 50 + k + int(round(math.sin(y * 0.9 + k) * 1.0))
            if bc[y, x] and (y + k) % 4:
                d.px(x, y, "sand:0")
    # fan coral (pink branching)
    def branch(x, y, ang, length, depth):
        if depth == 0 or length < 2:
            return
        x2 = x + math.cos(ang) * length
        y2 = y + math.sin(ang) * length
        c = "coral:1" if depth > 3 else ("coral:2" if depth > 2 else "coral:3")
        d.line(int(round(x)), int(round(y)), int(round(x2)), int(round(y2)), c)
        if depth > 3:
            d.line(int(round(x)) + 1, int(round(y)), int(round(x2)) + 1, int(round(y2)), "coral:0")
        branch(x2, y2, ang - 0.45, length * 0.72, depth - 1)
        branch(x2, y2, ang + 0.4, length * 0.72, depth - 1)
    branch(72, 72, -math.pi / 2 - 0.2, 11, 4)
    branch(80, 73, -math.pi / 2 + 0.25, 9, 4)
    branch(26, 79, -math.pi / 2 + 0.1, 6, 4)
    # tube corals (orange)
    for tx, th in [(86, 10), (89, 7), (92, 12), (40, 6), (43, 9)]:
        base = 75 if tx > 60 else 78
        d.rect(tx, base - th, 2, th, "coral:1")
        d.rect(tx, base - th, 1, th, "coral:2")
        d.rect(tx - 1, base - th - 1, 4, 1, "coral:4")
    # anemone blob (glow tips)
    for k in range(-5, 6):
        x0, y0 = 62 + k, 71
        sway = int(round(math.sin(k * 0.8) * 2))
        d.line(x0, y0, x0 + sway, y0 - 6 - (5 - abs(k)) // 2, "glow:1")
        d.px(x0 + sway, y0 - 7 - (5 - abs(k)) // 2, "glow:2")
    d.rect(57, 70, 11, 3, "coral:1")
    d.rect(57, 70, 11, 1, "coral:2")
    d.outline(color="deep:1")

    # sunbeams over the scene
    d.flatten()
    region = (YY < 80)
    beams = light_shafts(d, region, angle=-20, width=(5, 8), gap=(22, 34), seed=6, style="bands")
    # where beams reach the floor: caustic pools on the sand and lit reef tops
    for x in range(W):
        col = np.nonzero(beams[:, x])[0]
        if col.size and col.max() > 70:
            for y in range(80, 96):
                if floor[y, x] and (x * 3 + y * 5) % 7 in (0, 1, 3):
                    d.L[y, x] = pal.step(int(d.L[y, x]), 1)
    # value structure: light falls off toward the bottom corners
    lit = ellipse_mask(H, W, 64, 40, 70, 46)
    light_pass(d, lit, shadow=-1, feather=1, keep=np.isin(d.L, [pal.c(f"glow:{i}") for i in range(3)]))

    # school of fish (crossing diagonally)
    # distant school: tiny dark silhouettes, fogged
    sd = pal.char(pal.c("sea:0"))
    for k in range(14):
        fx = int(70 + rng.normal(0, 14))
        fy = int(30 + rng.normal(0, 6))
        d.patch(fx - 2, fy - 1, "\n".join([f"{sd}_{sd}{sd}_", f"_{sd}{sd}{sd}{sd}", f"{sd}_{sd}{sd}_"]))
    # near fish: loose arc with varied spacing, one turned away
    for k, (fx, fy) in enumerate([(22, 46), (33, 41), (40, 47), (52, 38), (61, 43), (75, 36), (88, 40)]):
        d.patch(fx - 2, fy - 1, FISH if k % 3 else SMALL)
    # bubbles
    for bx, by in [(66, 54), (67, 48), (65, 41), (68, 33), (24, 60), (25, 52)]:
        d.ellipse(bx, by, 1, 1, "sea:5", fill=False)
        accents.append((bx, by))
    return d


def IGNORE(d):
    return np.isin(d.L, [d.pal.c("sea:5"), d.pal.c("deep:0")])

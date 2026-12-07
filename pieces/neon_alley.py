import numpy as np

from pixelforge import Doc
from pixelforge.brushes import glow, rain
from pixelforge.canvas import polygon_mask, ellipse_mask
from pixelforge.palette import luminance
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Neon alley in the rain",
    "size": "128x96",
    "style": "cyberpunk night scene, one-point perspective, neon glow, wet reflections",
    "setting": "narrow city alley, lone figure with umbrella backlit by haze",
}
VPX, HOR = 64, 66
LIGHTL, LIGHTR = (1, -0.3), (-1, -0.3)   # walls lit from the alley end          # vanishing x, ground line at the alley end


def lerp(a, b, t):
    return a + (b - a) * t


def wall_line(side, x):
    """(top_y, ground_y) of a wall at column x."""
    if side == "L":
        t = x / 48
        return lerp(-6, 26, t), lerp(96, HOR, t)
    t = (127 - x) / 47
    return lerp(-6, 26, t), lerp(96, HOR, t)


def build():
    pal = PRESETS["neon"]()
    d = Doc(128, 96, pal)
    W, H = d.w, d.h
    YY, XX = np.mgrid[0:H, 0:W]
    full = np.ones((H, W), bool)
    rng = np.random.default_rng(7)

    # sky
    d.layer("sky").gradient(full, "void", direction=(0, 1), levels=[0, 1, 2], span=(0, 40))
    d.L[YY >= HOR] = pal.c("void:0")
    d.gradient((YY >= 38) & (YY < HOR), "pink", direction=(0, 1), levels=[0, 1, 2, 3], span=(38, HOR), noise=0.02, seed=1)

    # pink haze rising from the alley end (behind the skyline)
    # far skyline at the alley end
    d.layer("far")
    for x, w, top in [(44, 10, 28), (57, 8, 12), (68, 9, 22), (79, 8, 30)]:
        d.rect(x, top, w, HOR - top, "void:0")
        for wy in range(top + 2, HOR - 6, 3):
            for wx in range(x + 1, x + w - 1, 2):
                if rng.random() < 0.12:
                    d.rect(wx, wy, 1, 2, "amber:0")
    d.line(59, 14, 59, 8, "void:1")
    # glowing fog swallowing the base of the skyline (backlight for the figure)
    bld = d.L > 0
    d.gradient(bld & (YY >= 54), "void", direction=(0, 1), levels=[1, 2, 3], span=(54, HOR), seed=2)
    d.gradient(bld & (YY >= 60), "pink", direction=(0, 1), levels=[0, 1], span=(60, HOR), seed=2)

    d.flatten()

    # walls
    d.layer("walls")
    left = polygon_mask(H, W, [(-2, -6), (48, 26), (48, HOR), (-2, 96)])
    right = polygon_mask(H, W, [(127, -6), (79, 26), (79, HOR), (127, 96)])
    d.apply_mask(left, "void:1")
    d.apply_mask(right, "void:1")
    d.apply_mask(left & (XX < 20), "void:2")
    d.apply_mask(right & (XX > 107), "void:2")
    # concrete panels with seams (texture instead of flat walls)
    from pixelforge.materials import blocks
    blocks(d, left, "void", [0, 1, 2], LIGHTL, block=(9, 7), jitter=1, bond=False, seed=3, chip=0.1, cracks=0.05, form_profile="flat")
    blocks(d, right, "void", [0, 1, 2], LIGHTR, block=(9, 7), jitter=1, bond=False, seed=4, chip=0.1, cracks=0.05, form_profile="flat")
    # wall top edges catch skylight
    d.line(0, -6, 48, 26, "steel:1")
    d.line(127, -6, 79, 26, "steel:1")
    # floor lines (ledges) converging to the vanishing point
    for f in (0.3, 0.55, 0.78):
        for side, (x0, x1) in (("L", (0, 48)), ("R", (127, 79))):
            t0, g0 = wall_line(side, x0)
            t1, g1 = wall_line(side, x1)
            d.line(x0, int(round(lerp(t0, g0, f))), x1, int(round(lerp(t1, g1, f))), "void:0")
    # windows in perspective
    for side, cols in (("L", [3, 12, 20, 27, 33, 38, 42, 45]), ("R", [124, 115, 107, 100, 94, 89, 85, 82])):
        for i, x in enumerate(cols):
            wdt = max(1, 4 - i // 2)
            for f0 in (0.08, 0.36, 0.6):
                t, g = wall_line(side, x)
                y0, y1 = lerp(t, g, f0 + 0.05), lerp(t, g, f0 + 0.15)
                lit = rng.random() < 0.4
                c = ("amber:1" if rng.random() < .7 else "cyan:0") if lit else "void:0"
                d.rect(x, int(y0), wdt, max(1, int(y1 - y0)), c)
    # pipes, AC units
    for x in (8, 24):
        t, g = wall_line("L", x)
        d.line(x, int(t) + 1, x, int(g) - 1, "steel:0")
    for x, f in ((112, 0.47), (96, 0.47)):
        t, g = wall_line("R", x)
        y = int(lerp(t, g, f))
        d.rect(x, y, 5, 3, "steel:1")
        d.rect(x, y, 5, 1, "steel:2")
    # lit doorway (right)
    x = 102
    t, g = wall_line("R", x)
    d.rect(x, int(lerp(t, g, 0.8)), 4, int(g - lerp(t, g, 0.8)), "amber:1")
    d.rect(x + 1, int(lerp(t, g, 0.83)), 2, int(g - lerp(t, g, 0.83)), "amber:3")

    # street
    d.layer("street")
    road = polygon_mask(H, W, [(48, HOR), (79, HOR), (127, 96), (0, 96)])
    d.gradient(road, "void", direction=(0, 1), levels=[2, 1, 0], span=(HOR, 96))
    d.gradient(road & (YY < HOR + 12), "pink", direction=(0, -1), levels=[0, 1, 2], span=(-HOR - 12, -HOR), noise=0.03, seed=4)
    fade = road & (YY >= HOR + 12) & (YY < HOR + 16) & ((XX + YY) % 2 == 0) & (YY < HOR + 14 + (XX % 3 == 0))
    d.L[fade] = pal.c("pink:0")
    d.line(48, HOR, 0, 96, "steel:0")
    d.line(79, HOR, 127, 96, "steel:0")

    # cables
    d.layer("cables")
    for (x0, y0, x1, y1, sag) in [(0, 10, 127, 12, 7), (14, 28, 114, 30, 4)]:
        pts = [(int(round(lerp(x0, x1, i / 40))), int(round(lerp(y0, y1, i / 40) + sag * 4 * (i / 40) * (1 - i / 40)))) for i in range(41)]
        d.polyline(pts, "void:0")
    # hanging lanterns on the lower cable
    for lx in (40, 88):
        y = int(round(lerp(28, 30, lx / 127) + 4 * 4 * (lx / 127) * (1 - lx / 127)))
        d.rect(lx - 1, y + 1, 3, 3, "amber:2")
        d.px(lx, y + 4, "amber:0")

    # neon signs
    d.layer("neon")
    sx, sy = 104, 20
    d.rect(sx, sy, 9, 27, "void:0")
    d.rect(sx, sy, 9, 27, "pink:2", fill=False)
    for gy in (sy + 4, sy + 12, sy + 19):
        d.rect(sx + 3, gy, 3, 1, "pink:3")
        d.rect(sx + 4, gy, 1, 4, "pink:3")
        d.pixels([(sx + 2, gy + 2), (sx + 6, gy + 2)], "pink:3")
    bx, by = 9, 38
    d.rect(bx, by, 19, 11, "void:0")
    d.rect(bx, by, 19, 11, "cyan:2", fill=False)
    d.polyline([(bx + 4, by + 5), (bx + 14, by + 5), (bx + 12, by + 8), (bx + 6, by + 8)], "cyan:3", closed=True)
    d.line(bx + 8, by + 2, bx + 8, by + 3, "cyan:3")
    d.line(bx + 11, by + 2, bx + 11, by + 3, "cyan:3")
    d.flatten()
    pink = (XX >= 100) & (XX < 117) & (YY >= 16) & (YY < 51) & np.isin(d.L, [pal.c("pink:2"), pal.c("pink:3")])
    cyan = (XX < 32) & (YY >= 34) & (YY < 53) & np.isin(d.L, [pal.c("cyan:2"), pal.c("cyan:3")])
    glow(d, pink, "pink", levels=(0, 1), radius=2, dither=False)
    glow(d, cyan, "cyan", levels=(0, 1), radius=2, dither=False)

    # reflections: only emissive pixels, mirrored about each wall's ground line
    lum = np.array([luminance(c) for c in pal.colors])
    bright = (lum[d.L] > 0.5) & (YY < HOR) & ~road & ~np.isin(d.L, [pal.c(f'steel:{i}') for i in range(4)])
    out = d.L.copy()
    for y, x in zip(*np.nonzero(bright)):
        side = "L" if x < 48 else ("R" if x > 79 else None)
        if side is None:
            continue
        g = wall_line(side, x)[1]
        yr = int(round(g + 1 + (g - y) * 0.15))       # wet ground: compressed, smeared mirror
        for k in range(0, 5):
            Y = yr + k
            if 0 <= Y < H and road[Y, x] and (Y % 2 == 0 or k == 0):
                out[Y, x] = pal.step(int(d.L[y, x]), -1 if k == 0 else -2)
    d.L[:] = out

    # figure with umbrella, silhouetted against the haze
    fx, fy = 64, 63
    fig = ellipse_mask(H, W, fx, fy, 8, 3) & (YY <= fy)             # canopy
    fig |= (XX >= fx - 8) & (XX <= fx + 8) & (YY == fy)
    fig |= (XX == fx) & (YY > fy) & (YY <= fy + 3)                    # shaft
    fig |= ellipse_mask(H, W, fx, fy + 3, 2, 1)                       # head/shoulders
    fig |= (XX >= fx - 2) & (XX <= fx + 2) & (YY >= fy + 3) & (YY <= fy + 11)
    fig |= ((XX == fx - 2) | (XX == fx - 1)) & (YY > fy + 11) & (YY <= fy + 16)
    fig |= ((XX == fx + 1) | (XX == fx + 2)) & (YY > fy + 11) & (YY <= fy + 15)
    d.L[fig] = pal.c("void:0")
    # rim light from the haze behind
    rim = fig & ~np.roll(fig, 1, axis=0) & (YY < fy)
    d.L[rim] = pal.c("pink:1")
    d.L[ellipse_mask(H, W, fx, fy + 17, 7, 0) & road] = pal.c("void:0")

    # rain
    # rain: uniform diagonal streaks, denser and brighter in front of light
    lumL = lum[d.L]
    for i in range(260):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, 92))
        lit = lumL[y, x] > 0.4
        if not lit and rng.random() < 0.8:
            continue
        if ((XX[y, x] >= 100) & (XX[y, x] < 116) & (YY[y, x] >= 16) & (YY[y, x] < 51)) or (x < 32 and 34 <= y < 53):
            continue
        c = "rain:2" if lit else "rain:1"
        for k in range(4):
            X, Y = x - k // 2, y + k
            if 0 <= X < W and Y < H and not fig[Y, X]:
                d.L[Y, X] = pal.c(c)
    return d


def IGNORE(d):
    pal = d.pal
    return np.isin(d.L, [pal.c("rain:1"), pal.c("rain:2"), pal.c("amber:0")])

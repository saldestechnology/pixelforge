import numpy as np
from scipy import ndimage

from pixelforge import Doc
from pixelforge.brushes import blob, rock, light_shafts
from pixelforge.canvas import polygon_mask, ellipse_mask
from pixelforge.materials import clumps, blocks, strands, light_spill, rim_light, cast_shadow
from pixelforge.palette import make_ramp
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Forest shrine at morning",
    "size": "160x90",
    "style": "modern side-view environment, atmospheric depth, god rays",
    "setting": "quiet forest clearing with a red gate and stone lantern",
}
LIGHT = (-1, -0.6)
SPARKS = [(30, 40), (52, 61), (77, 48), (124, 55), (139, 38), (63, 30), (112, 66), (88, 34)]


def build():
    pal = PRESETS["forest"]()
    pal.add_ramp("sky", ["#8fc9b9", "#b5dfc1", "#d8eec3", "#f1f4cf", "#fffbea"])
    pal.add_ramp("mist", make_ramp(175, 4, light=(0.66, 0.88), chroma=0.04, shift_dark=10))
    pal.add_ramp("mid", make_ramp(165, 5, light=(0.36, 0.76), chroma=0.07))
    pal.add_ramp("torii", make_ramp(28, 5, light=(0.3, 0.8), chroma=0.17))
    d = Doc(160, 90, pal)
    W, H = d.w, d.h
    YY, XX = np.mgrid[0:H, 0:W]
    full = np.ones((H, W), bool)

    # 1 sky
    d.layer("sky").gradient(full, "sky", direction=(-0.5, -1))

    # 2 far trees: lighter and cooler than before, leaving a sky gap above the gate
    d.layer("far")
    for i, x in enumerate(range(-6, W + 10, 13)):
        if 84 <= x <= 116:
            continue
        m = blob(d, x, 46 + (i % 3) * 3, 9 + (i * 7) % 5, n=6, seed=10 + i, squash=1.1)
        clumps(d, m, "mist", [0, 1, 2, 3], LIGHT, size=(2, 3), seed=70 + i, outline_gaps=False)
    haze = (YY >= 50) & (YY < 70)
    d.gradient(haze, "mist", direction=(0, 1), levels=[2, 1], span=(52, 64), dither=False)

    # 3 mid trees: varied, overlapping, clumped crowns; none over the gate
    d.layer("mid")
    for i, (x, y, r, sq) in enumerate([(10, 30, 17, 0.75), (30, 18, 12, 1.0), (46, 38, 9, 0.8),
                                       (140, 26, 18, 0.7), (157, 38, 12, 0.9)]):
        tm = polygon_mask(H, W, [(x - 1.5, y + r // 2), (x + 2.5, y + r // 2), (x + 3 + (i % 2), 72), (x - 2, 72)])
        strands(d, tm, "mid", [0, 1, 2], LIGHT, seed=i)
        m = blob(d, x, y, r, n=11, spread=1.0, seed=20 + i, squash=sq)
        m |= blob(d, x + r * 0.6, y + r * 0.5, r * 0.55, n=5, seed=60 + i)
        clumps(d, m, "mid", [0, 1, 2, 3, 4], LIGHT, size=(2, 3.5), seed=30 + i, scallop=True)

    # 4 ground: clumped moss, darker toward the viewer
    d.layer("ground")
    gm = YY >= 66
    clumps(d, gm, "moss", [1, 2, 3], (-0.6, -1), size=(2, 4), squash=0.5, seed=5, profile="flat")
    d.ramp_step(gm & (YY >= 79 + (XX % 7 == 0)), -1)
    from pixelforge.brushes import grass
    grass(d, gm & (YY < 76), "moss", [2, 3], density=0.12, height=(1, 3), seed=3)
    # path of cut stone tapering to the gate
    path = polygon_mask(H, W, [(95, 68), (105, 68), (122, 90), (76, 90)])
    blocks(d, path, "stone", [0, 1, 2, 3, 4], LIGHT, block=(7, 4), jitter=1, seed=7, form_profile="flat")
    edge = ndimage.binary_dilation(path, iterations=1) & ~path & gm
    d.L[edge] = pal.c("moss:0")
    wear = path & (ndimage.binary_dilation(~path, iterations=2)) & ((XX * 7 + YY * 3) % 5 == 0)
    d.L[wear] = pal.c("moss:1")

    # 4b mossy stone terrace the gate stands on
    d.layer("terrace")
    ter = polygon_mask(H, W, [(66, 62), (134, 62), (138, 70), (62, 70)]) & ~path
    blocks(d, ter, "stone", [0, 1, 2, 3], LIGHT, block=(8, 4), jitter=2, seed=11, form_profile="flat",
           moss=("moss", [0, 1, 2, 3]))
    d.outline(color="night:1")

    # 5 shrine gate + lantern
    d.layer("shrine")
    gx, base = 100, 69
    pillars = np.zeros((H, W), bool)
    for px in (gx - 11, gx + 9):
        pm = polygon_mask(H, W, [(px, 46), (px + 3, 46), (px + 3, base), (px, base)])
        pillars |= pm
        d.shade(pm, "torii", LIGHT, [0, 1, 2, 3], "cylinder_y")
    d.rect(gx - 15, 49, 31, 2, "torii:1")
    d.rect(gx - 15, 49, 31, 1, "torii:2")
    beam = polygon_mask(H, W, [(gx - 19, 41), (gx + 20, 41), (gx + 17, 44), (gx - 16, 44)])
    d.apply_mask(beam, "torii:2")
    d.line(gx - 19, 41, gx + 20, 41, "torii:3")
    d.polygon([(gx - 20, 39), (gx + 21, 39), (gx + 20, 41), (gx - 19, 41)], "night:1")
    d.pixels([(gx - 21, 38), (gx + 22, 38)], "night:1")
    d.rect(gx - 1, 44, 2, 5, "torii:1")
    for px in (gx - 12, gx + 8):
        d.rect(px, base - 1, 5, 2, "stone:2")
    lx = 72
    d.rect(lx - 1, 58, 3, 11, "stone:2")
    d.rect(lx - 1, 58, 1, 11, "stone:3")
    d.rect(lx - 3, 54, 7, 4, "stone:3")
    d.rect(lx - 2, 55, 5, 2, "light:1")
    d.polygon([(lx - 4, 54), (lx + 4, 54), (lx, 50)], "stone:3")
    d.rect(lx - 3, 68, 7, 2, "stone:1")
    shrine_mask = d.L > 0
    d.outline(color="night:1")

    # 6 rocks with moss caps, foreground framing
    d.layer("fg")
    for (cx, cy, rx, ry, sd) in [(128, 74, 7, 5, 4), (58, 77, 5, 4, 6)]:
        rm = rock(d, cx, cy, rx, ry, "stone", LIGHT, [1, 2, 3, 4], seed=sd)
        cap = rm & ~np.roll(rm, 2, axis=0)
        clumps(d, ndimage.binary_dilation(cap) & rm, "moss", [1, 2, 3], LIGHT, size=(1.5, 2.5), seed=sd, outline_gaps=False)
    d.outline(color="night:1")
    tr = polygon_mask(H, W, [(1, 0), (12, 0), (11, 90), (0, 90)])
    strands(d, tr, "bark", [0, 1, 2, 3], LIGHT, seed=9, length=(4, 9), density=0.35)
    fg = blob(d, 150, 92, 18, n=8, seed=41) | blob(d, 18, 95, 16, n=7, seed=42)
    clumps(d, fg, "leaf", [0, 1, 2, 3], LIGHT, size=(2, 4), seed=43, scallop=True)
    import math
    def fern(x0, y0, ang, length, seed):
        rng = np.random.default_rng(seed)
        for k in range(length):
            t = k / length
            x = int(round(x0 + math.cos(ang) * k + math.sin(t * 3) * 1.5))
            y = int(round(y0 + math.sin(ang) * k + t * t * 8))
            d.px(x, y, "leaf:1")
            if k % 2 == 0 and k > 1:
                lf = max(1, int((1 - t) * 4))
                for j in range(1, lf + 1):
                    d.px(x - j, y + j // 2 + 1, "leaf:2" if j < lf else "leaf:3")
                    d.px(x + j, y - j // 2 + 1, "leaf:1")
    for (fx, fy, a, L, sd) in [(26, 84, -2.3, 16, 1), (30, 86, -1.4, 14, 2), (134, 84, -0.9, 16, 3),
                               (128, 86, -1.7, 13, 4), (44, 88, -2.0, 10, 5)]:
        fern(fx, fy, a, L, sd)
    vine = tr & ((XX <= 3) | ((YY > 30) & (YY < 46))) & ((XX + YY // 3) % 3 != 0)
    clumps(d, vine & (YY > 20), "moss", [0, 1, 2], LIGHT, size=(1.5, 2), seed=12, outline_gaps=False)
    top = blob(d, 28, -8, 24, n=10, seed=44, squash=0.6) | blob(d, 152, -12, 18, n=8, seed=45, squash=0.6)
    clumps(d, top, "leaf", [0, 1, 2, 3, 4], LIGHT, size=(2, 4), seed=46, scallop=True)

    # 7 light: rays, and what they hit
    d.flatten()
    region = np.zeros((H, W), bool)
    region[:72, 25:125] = True
    rays = light_shafts(d, region, angle=-35, width=(5, 8), gap=(18, 28), seed=2, style="bands")
    # sunlit top beam + left pillar faces, gate shadow on the moss
    rim_light(d, beam, LIGHT, width=1, step=1)
    rim_light(d, pillars, LIGHT, width=1, step=1)
    light_spill(d, 92, 41, 10, region=shrine_mask, strength=1)
    cast_shadow(d, pillars, LIGHT, length=10, ground=gm & ~path)
    # warm pools where rays reach the clearing
    for (cx, cy, r) in [(84, 71, 9), (113, 72, 6), (63, 70, 5)]:
        d.ramp_step(ellipse_mask(H, W, cx, cy, r, 1.5) & gm & ~path & ((XX + YY) % 3 != 0), 1)
    # value structure: the sunlit clearing and the rays stay lit, the framing trees,
    # trunk and foreground fall into shadow (the reference scenes all do this)
    lit = ellipse_mask(H, W, 96, 60, 52, 20) | (rays & (YY < 70)) | (YY < 22) & (XX > 40) & (XX < 140)
    from pixelforge.materials import light_pass
    skyish = np.isin(d.L, [pal.c(f"sky:{i}") for i in range(5)] + [pal.c(f"mist:{i}") for i in range(4)])
    light_pass(d, lit, shadow=-1, feather=3, keep=skyish)
    # lantern glow
    light_spill(d, lx, 56, 9, strength=1, tint=("light", [0, 1]))
    d.rect(lx - 2, 55, 5, 2, "light:2")
    d.despeckle()
    for x, y in SPARKS:
        d.px(x, y, "light:2")
    return d


def IGNORE(d):
    m = np.zeros((d.h, d.w), bool)
    for x, y in SPARKS:
        m[y, x] = True
    return m

import numpy as np

from pixelforge import Doc
from pixelforge.brushes import glow, pine, blob
from pixelforge.canvas import polygon_mask, ellipse_mask
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Winter cabin at night",
    "size": "96x96",
    "style": "cozy night scene, cool moonlight vs warm window light, layered pines",
    "setting": "log cabin in snowy forest, smoke from chimney, falling snow",
}
MOON = (-1, -0.4)


def build():
    pal = PRESETS["snow"]()
    pal.add_ramp("warm", ["#c9a98f", "#f0c98e"])
    d = Doc(96, 96, pal)
    W, H = d.w, d.h
    YY, XX = np.mgrid[0:H, 0:W]
    from pixelforge.canvas import BAYER4
    BAYER = BAYER4[YY % 4, XX % 4]
    rng = np.random.default_rng(11)
    stars = []

    # sky, stars, moon
    d.layer("sky").gradient(np.ones((H, W), bool), "night", direction=(0, 1), levels=[0, 1, 2, 3], span=(0, 70), noise=0.09, seed=1, dither=False)
    for _ in range(26):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, 40))
        stars.append((x, y))
        d.px(x, y, "snow:3" if rng.random() < .7 else "snow:4")
    moon = ellipse_mask(H, W, 18, 14, 6, 6)
    d.apply_mask(moon, "snow:4")
    d.apply_mask(moon & ellipse_mask(H, W, 21, 12, 5, 5), "snow:3")      # soft terminator
    glow(d, moon, "night", levels=(3, 4), radius=4, dither=True)
    d.apply_mask(moon, "snow:4")
    d.apply_mask(moon & ~ellipse_mask(H, W, 16, 15, 5, 5), "snow:3")

    # distant hills + far pines (low contrast)
    d.layer("far")
    hill = polygon_mask(H, W, [(0, 54), (20, 46), (40, 52), (62, 42), (82, 50), (96, 46), (96, 70), (0, 70)])
    d.gradient(hill, "night", direction=(0, 1), levels=[3, 4], span=(42, 62), dither=True)
    for i, x in enumerate(range(-2, W + 4, 6)):
        hgt = 11 + (i * 37) % 7
        pine(d, x + (i * 13) % 3, 64, hgt, 7, "night", MOON, [2], tiers=3, seed=i, flat=True)

    # mid pines
    d.layer("mid")
    for i, (x, b, h, w) in enumerate([(7, 76, 32, 22), (21, 73, 22, 15), (84, 76, 34, 24), (95, 72, 24, 16), (71, 72, 18, 12)]):
        m = pine(d, x, b, h, w, "pine", MOON, [0, 1, 2], tiers=4, seed=10 + i, trunk_ramp="wood")
        # snow sitting on the branch tops
        top = m & ~np.roll(m, 1, axis=0)
        d.apply_mask(top & (rng.random((H, W)) < 0.8), "snow:2")
        d.apply_mask(top & (XX < x), "snow:3")

    # ground snow
    d.layer("ground")
    ground = polygon_mask(H, W, [(0, 70), (30, 67), (60, 69), (96, 66), (96, 96), (0, 96)])
    d.gradient(ground, "snow", direction=(-0.3, -1), levels=[1, 2, 3], span=None)
    for cx, cy, rx, ry in [(10, 72, 16, 4), (88, 70, 14, 4), (70, 90, 20, 5), (20, 92, 18, 4)]:
        drift = ellipse_mask(H, W, cx, cy, rx, ry) & ground
        d.shade(drift, "snow", MOON, [1, 2, 3], "dome")
    # moon shadows of the pines on the snow
    for cx, cy, rx in [(14, 80, 14), (86, 80, 14)]:
        d.ramp_step(ellipse_mask(H, W, cx, cy, rx, 2) & ground, -1)

    # cabin
    d.layer("cabin")
    cx0, cx1, wall_top, base = 34, 64, 58, 78
    walls = (XX >= cx0) & (XX < cx1) & (YY >= wall_top) & (YY < base)
    d.apply_mask(walls, "wood:2")
    for y in range(wall_top, base, 3):                                    # logs
        d.apply_mask(walls & (YY == y), "wood:1")
        d.apply_mask(walls & (YY == y + 1), "wood:3")
    for x in (cx0, cx1 - 1):                                              # log ends
        for y in range(wall_top, base, 3):
            d.rect(x - 1, y, 2, 2, "wood:3")
    d.apply_mask(walls & (XX >= cx1 - 9), None) if False else None
    d.ramp_step(walls & (XX >= cx1 - 8), -1)                              # side away from moon
    # gable roof with thick snow
    roof = polygon_mask(H, W, [(cx0 - 4, wall_top + 1), (49, 42), (cx1 + 3, wall_top + 1)])
    from pixelforge.materials import blocks, clumps, light_spill, strands
    blocks(d, roof, "wood", [0, 1, 2], MOON, block=(4, 2), jitter=0, bond=True, seed=8, chip=0.0, cracks=0.0, form_profile="flat")
    snowroof = polygon_mask(H, W, [(cx0 - 6, wall_top + 1), (49, 39), (cx1 + 5, wall_top + 1), (cx1 + 4, wall_top + 3), (49, 45), (cx0 - 5, wall_top + 3)])
    d.shade(snowroof, "snow", MOON, [2, 3, 4], "bevel")
    for x in range(cx0 - 5, cx1 + 5, 4):                                  # icicles
        d.line(x, wall_top + 2, x, wall_top + 3 + (x % 3), "snow:3")
    # chimney
    d.rect(56, 40, 5, 10, "night:3")
    d.rect(56, 40, 1, 10, "night:4")
    d.rect(55, 38, 7, 3, "snow:3")
    # door and windows (warm)
    d.rect(46, 66, 6, 12, "wood:0")
    d.rect(47, 67, 4, 11, "fire:3")
    d.rect(47, 67, 4, 2, "fire:4")
    d.rect(49, 67, 2, 11, "wood:1")                       # door ajar, lit gap on the left
    for wx in (37, 55):
        d.rect(wx, 64, 6, 6, "wood:0")
        d.rect(wx + 1, 65, 4, 4, "fire:3")
        d.rect(wx + 1, 65, 4, 1, "fire:4")
        d.line(wx + 3, 65, wx + 3, 68, "fire:1")
        d.line(wx + 1, 67, wx + 4, 67, "fire:1")
    # porch light spill
    d.flatten()
    spill = ellipse_mask(H, W, 49, 83, 20, 5) & ground & (YY >= base)
    for wx in (40, 58):
        win = (XX >= wx - 2) & (XX <= wx + 1) & (YY >= 65) & (YY <= 68)
        glow(d, win, "fire", levels=(0, 1), radius=3, dither=False)
    yy_b = BAYER
    for wx, spread in ((49, 10),):
        patch = polygon_mask(H, W, [(wx - 3, base - 1), (wx + 3, base - 1), (wx + spread, base + 13), (wx - spread - 1, base + 13)]) & ground
        dist = YY - base
        dense = np.clip(1.15 - dist / 11.0, 0, 1)
        sel = patch & (BAYER < dense)
        d.L[sel & (dist < 5)] = pal.c("warm:1")
        d.L[sel & (dist >= 5)] = pal.c("warm:0")
    for wx in (37, 55):                                    # thin warm sill light under windows
        d.L[(XX >= wx) & (XX < wx + 6) & (YY == 70)] = pal.c("fire:2")
    door = (XX >= 45) & (XX <= 52) & (YY >= 65) & (YY <= 78)
    light_spill(d, 49, 74, 14, region=(YY >= 56) & (YY <= 92) & ~door, strength=1)
    d.rect(47, 67, 4, 11, "fire:3")
    d.rect(47, 67, 4, 2, "fire:4")
    d.rect(49, 67, 2, 11, "wood:1")
    fgp = pine(d, 90, 99, 46, 26, "pine", MOON, [0, 1], tiers=5, seed=77)
    d.ramp_step(fgp, -1)
    # footprint path to the door
    for i, y in enumerate(range(80, 96, 3)):
        x = 49 + int(round(np.sin(i * 0.9) * 2)) + (i % 2) * 3 - 1
        d.rect(x, y, 2, 1, "snow:0")

    # smoke
    import math
    plume = np.zeros((H, W), bool)
    for k in range(0, 26):
        t = k / 25
        cx = 58.5 + 10 * t * t + math.sin(t * 5) * 1.2
        cy = 37 - k
        r = 1.2 + 3.2 * t
        plume |= ellipse_mask(H, W, cx, cy, r, r * 0.75)
    plume &= YY < 38
    clumps(d, plume, "night", [2, 3, 4], MOON, size=(1.5, 2.5), seed=13, outline_gaps=False)
    d.ramp_step(plume & (YY < 20) & ((XX + YY) % 2 == 0), -1)            # fades as it rises

    # falling snow
    flakes = []
    for _ in range(45):
        x, y = int(rng.integers(0, W)), int(rng.integers(0, H - 8))
        flakes.append((x, y))
        d.px(x, y, "snow:4")
    d.despeckle(keep=_mask(d, stars + flakes))
    return d


def _mask(d, pts):
    m = np.zeros((d.h, d.w), bool)
    for x, y in pts:
        m[y, x] = True
    return m


def IGNORE(d):
    return d.L == d.pal.c("snow:4")

"""Winter street at night: an original scene built for the cinematic pipeline.

Native 320x180 indexed pixel art, layered by depth, then lit by
pixelforge.cinematic (fog, backlit haze, neon scatter, wet-street reflections,
bloom, depth of field, teal/orange grade, snow) at 1280x720.
Style reference: modern cinematic pixel-art games (lighting and mood only;
every building, sign and figure here is original)."""
from pathlib import Path

import numpy as np
from scipy import ndimage

from pixelforge import Doc, Palette
from pixelforge.canvas import ellipse_mask, polygon_mask
from pixelforge.cinematic import Light, Look, render_cinematic
from pixelforge.materials import blocks, clumps
from pixelforge import detail as dt
from pixelforge.palette import make_ramp

BRIEF = {
    "title": "Winter street at night (cinematic)",
    "size": "320x180 native, 1280x720 cinematic render",
    "style": "cinematic pixel art: fog, backlit haze, neon glow, wet reflections, depth of field, film grade",
    "setting": "snowy city street at night, brick shopfront with neon, pedestrians, wet asphalt",
}
W, H = 320, 180
STREET = 126        # sidewalk top / feet line
ROAD = 133          # road starts (reflections from here)

DEPTHS = {"sky": 1.0, "far": 0.9, "haze": 0.97, "mid_left": 0.47, "mid_right": 0.5, "props": 0.42,
          "people": 0.38, "sidewalk": 0.36, "road": 0.2, "car": 0.24, "near": 0.02, "fgpole": 0.04}

FONT = {
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"], "O": [".###.", "#...#", "#...#", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "####."], "L": ["#....", "#....", "#....", "#....", "#####"],
    "E": ["#####", "#....", "####.", "#....", "#####"], "S": [".####", "#....", ".###.", "....#", "####."],
    "P": ["####.", "#...#", "####.", "#....", "#...."], "A": [".###.", "#...#", "#####", "#...#", "#...#"],
    "R": ["####.", "#...#", "####.", "#..#.", "#...#"], "T": ["#####", "..#..", "..#..", "..#..", "..#.."],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "K": ["#...#", "#..#.", "###..", "#..#.", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], " ": ["..", "..", "..", "..", ".."],
    "H": ["#...#", "#...#", "#####", "#...#", "#...#"],
}


def palette():
    return Palette.generated({
        "night": dict(hue=250, n=6, light=(0.1, 0.62), chroma=0.04, shift_dark=10),
        "haze": dict(hue=225, n=4, light=(0.62, 0.9), chroma=0.025),
        "brick": dict(hue=30, n=6, light=(0.18, 0.62), chroma=0.08, dark_target=300),
        "concrete": dict(hue=230, n=5, light=(0.2, 0.62), chroma=0.02),
        "warm": dict(hue=70, n=5, light=(0.45, 0.96), chroma=0.14, dark_target=30, shift_dark=40),
        "pink": dict(hue=355, n=4, light=(0.5, 0.93), chroma=0.2),
        "cyan": dict(hue=205, n=4, light=(0.55, 0.95), chroma=0.13),
        "snow": dict(hue=235, n=4, light=(0.62, 0.97), chroma=0.025),
        "asphalt": dict(hue=240, n=4, light=(0.08, 0.32), chroma=0.02),
        "coat": dict(hue=20, n=4, light=(0.18, 0.5), chroma=0.08),
        "coat2": dict(hue=150, n=4, light=(0.16, 0.45), chroma=0.04),
        "skin": dict(hue=45, n=3, light=(0.35, 0.7), chroma=0.07),
    })


def text_mask(text, scale=1):
    w = sum(len(FONT[c][0]) + 1 for c in text) - 1
    m = np.zeros((5, w), bool)
    x = 0
    for c in text:
        for j, row in enumerate(FONT[c]):
            for i, ch in enumerate(row):
                if ch == "#":
                    m[j, x + i] = True
        x += len(FONT[c][0]) + 1
    return np.kron(m, np.ones((scale, scale), bool))


def place(d, m, x, y, color):
    hh, ww = m.shape
    sub = d.L[y:y + hh, x:x + ww]
    sub[m[:sub.shape[0], :sub.shape[1]]] = d.pal.c(color)


def person(d, x, feet, h, coat, seed, rim="haze:1", facing=1, bag=False, umbrella=False):
    """A walking figure: coat silhouette, stride, rim light on the backlit edge."""
    rng = np.random.default_rng(seed)
    Hh, Ww = d.h, d.w
    head_r = max(1.5, h * 0.11)
    top = feet - h
    m = ellipse_mask(Hh, Ww, x, top + head_r, head_r * 0.9, head_r)
    sh_w, hem_w = h * 0.2, h * 0.26
    m |= polygon_mask(Hh, Ww, [(x - sh_w, top + head_r * 2), (x + sh_w, top + head_r * 2),
                               (x + hem_w, feet - h * 0.3), (x - hem_w, feet - h * 0.3)])
    stride = rng.uniform(0.12, 0.2) * h
    for sgn in (-1, 1):
        lx = x + sgn * stride * 0.5
        m |= polygon_mask(Hh, Ww, [(x + sgn * 1, feet - h * 0.32), (x + sgn * 2.2, feet - h * 0.32),
                                   (lx + 1, feet), (lx - 0.5, feet)])
    if bag:
        m |= (np.abs(np.mgrid[0:Hh, 0:Ww][1] - (x + facing * (sh_w + 1))) <= 1.5) & \
             (np.abs(np.mgrid[0:Hh, 0:Ww][0] - (feet - h * 0.42)) <= 2)
    if umbrella:
        m |= ellipse_mask(Hh, Ww, x + facing, top - 1, h * 0.36, h * 0.12) & (np.mgrid[0:Hh, 0:Ww][0] <= top - 1)
        m |= (np.mgrid[0:Hh, 0:Ww][1] == int(x + facing)) & (np.mgrid[0:Hh, 0:Ww][0] > top - 2) & (np.mgrid[0:Hh, 0:Ww][0] < top + 3)
    d.L[m] = d.pal.c(f"{coat}:1")
    lower = m & (np.mgrid[0:Hh, 0:Ww][0] > feet - h * 0.32)
    d.L[lower] = d.pal.c("night:0")
    face = ellipse_mask(Hh, Ww, x + facing * 0.6, top + head_r * 1.1, head_r * 0.45, head_r * 0.5) & m
    d.L[face] = d.pal.c("skin:0")
    # rim light: edge pixels facing the backlight (left edge if light is to the left)
    edge = m & ~np.roll(m, -rim_dir(x), axis=1)
    d.L[edge & (np.mgrid[0:Hh, 0:Ww][0] < feet - 2)] = d.pal.c(rim)
    return m


WALKERS = {   # 12 x 28 hand-drawn sprites, facing right. H hair/hat, S skin, F scarf, L/C/D coat light/mid/dark,
               # P trousers, B boots, G bag, K backpack
    "coat": """
....HHH.....
...HHHHH....
...HHSSS....
...HSSSS....
....SSS.....
...FFFFF....
..LCCCCDD...
..LCCCCCDD..
.LLCCCCCDD..
.LLCCCCCDD..
.LSCCCCCDD..
..LCCCCCDD..
..LCCCCCDD..
..LCCCCCDDD.
..LCCCCCDDD.
..LCCCCCDDD.
.LLCCCCCCDD.
.LLCCC.CCDD.
..PPP..PPP..
..PP....PP..
..PP....PP..
.PP.....PP..
.PP......PP.
.PP......PP.
.PP......PP.
BBB.....BBB.
BB.......BB.
............
""",
    "pack": """
....HHH.....
...HHHHH....
...HHSSS....
...HSSSS....
....SSS.....
...CCCCC....
.KKLCCCCD...
KKKLCCCCDD..
KKKLCCCCDD..
KKKLCCCCDD..
KKKLSCCCDD..
KKKLCCCCDD..
.KKLCCCCDD..
...LCCCCDD..
...LCCCCDD..
...PPPPPPP..
...PPP.PPP..
...PP...PP..
...PP...PP..
..PP....PP..
..PP.....PP.
..PP.....PP.
.PP......PP.
.PP......PP.
.PP......PP.
BBB.....BBB.
BB.......BB.
............
""",
    "bag": """
.....HHH....
....HHHHH...
....HSSSH...
....SSSSH...
.....SSHH...
....FFFFHH..
...LCCCCDH..
..LLCCCCDD..
..LLCCCCDD..
..LLCCCCDD..
..LSCCCCDDG.
..LLCCCCDDGG
...LCCCCDDGG
...LCCCCDDGG
...LCCCCCDD.
...LCCCCCDD.
..LLCCCCCDD.
..LLCC.CCDD.
...PP...PP..
...PP...PP..
...PP...PP..
..PP.....PP.
..PP.....PP.
..PP.....PP.
..PP.....PP.
..BB.....BB.
.BBB.....BBB
............
""",
}


def walker(d, x, feet, kind, coat, facing=1, rim="haze:2", scarf="pink:1", stretch=0, passing=False):
    rows = WALKERS[kind].strip("\n").split("\n")
    if stretch > 0:                                   # taller: repeat two coat rows
        rows = rows[:12] + rows[12:12 + stretch] + rows[12:]
    elif stretch < 0:                                 # shorter: drop coat rows
        rows = rows[:12] + rows[12 - stretch:]
    if passing:                                       # mid-stride: legs together
        legs_at = next(i for i, r in enumerate(rows) if "P" in r and "C" not in r and "L" not in r)
        n = len(rows) - 1 - legs_at
        rows = rows[:legs_at] + ["....PPPP...."] * (n - 2) + ["....BBBB....", "...BBBBB...."] + [rows[-1]]
    if facing < 0:
        rows = [r[::-1] for r in rows]
    cmap = {"H": "night:0", "S": "skin:1", "F": scarf, "L": f"{coat}:2", "C": f"{coat}:1", "D": f"{coat}:0",
            "P": "night:1", "B": "night:0", "G": "brick:1", "K": "coat2:1"}
    h = len(rows)
    x0, y0 = int(x - 6), int(feet - h + 1)
    m = np.zeros((d.h, d.w), bool)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= y0 + j < d.h and 0 <= x0 + i < d.w:
                d.L[y0 + j, x0 + i] = d.pal.c(cmap[ch])
                m[y0 + j, x0 + i] = True
    # rim light on the edge facing the backlight
    side = rim_dir(x)
    edge = m & ~np.roll(m, -side, axis=1)
    d.L[edge & (np.mgrid[0:d.h, 0:d.w][0] < feet - 12)] = d.pal.c(rim)
    return m


def rim_dir(x):
    """Figures left of the haze gap are lit from the right, others from the left."""
    return 1 if x < 170 else -1


def build():
    pal = palette()
    d = Doc(W, H, pal)
    YY, XX = np.mgrid[0:H, 0:W]

    # sky: pale, foggy, brightest in the gap between buildings
    d.layer("sky").gradient(np.ones((H, W), bool), "night", direction=(0, 1), levels=[3, 4, 5], dither=False, noise=0.05)

    # far city: tall silhouettes + a rooftop billboard frame with blank glowing panels
    d.layer("far")
    rngf = np.random.default_rng(1)
    for (x0, w, top) in [(0, 40, 30), (34, 30, 18), (120, 26, 40), (206, 34, 24), (236, 50, 12), (282, 38, 36)]:
        d.rect(x0, top, w, STREET - top, "night:3")
        for wy in range(top + 3, STREET - 20, 4):
            for wx in range(x0 + 2, x0 + w - 2, 3):
                if rngf.random() < 0.18:
                    d.px(wx, wy, "warm:1" if rngf.random() < 0.7 else "cyan:0")
        d.rect(x0 + w // 2, top - 4, 1, 4, "night:3")                       # antennas
    bx, by = 30, 6
    for x in range(bx, bx + 92, 2):
        d.line(x, by + 22, x, by + 30, "night:2")
    d.line(bx, by + 22, bx + 92, by + 22, "night:2")
    d.line(bx, by + 30, bx + 92, by + 30, "night:2")
    for k in range(bx + 1, bx + 92, 6):                   # frame bulbs
        d.px(k, by + 31, "warm:3")
    for i, (px, pw) in enumerate([(bx + 4, 26), (bx + 34, 22), (bx + 60, 28)]):
        d.rect(px, by + 4, pw, 15, "warm:0" if i != 1 else "pink:0")
        d.rect(px, by + 4, pw, 1, "warm:2" if i != 1 else "pink:2")
        if i == 0:                                       # a steaming bowl
            d.L[ellipse_mask(H, W, px + pw / 2, by + 13, 8, 4) & (YY >= by + 12)] = pal.c("warm:3")
            for k in range(3):
                d.line(px + pw // 2 - 4 + k * 4, by + 7, px + pw // 2 - 3 + k * 4, by + 10, "snow:2")
        elif i == 1:                                     # big lettering
            place(d, text_mask("INN"), px + 5, by + 9, "pink:3")
        else:                                            # a can with a stripe
            d.rect(px + pw // 2 - 4, by + 6, 8, 12, "cyan:2")
            d.rect(px + pw // 2 - 4, by + 10, 8, 2, "warm:3")
            d.rect(px + pw // 2 - 4, by + 6, 8, 1, "snow:3")

    # mid left: dark warehouse with shutters, a few lit windows, graffiti strokes
    d.layer("mid_left")
    wl = (XX < 150) & (YY >= 56) & (YY < STREET)
    blocks(d, wl, "night", [0, 1, 2], (1, -0.4), block=(6, 3), jitter=1, bond=True, seed=2, chip=0.1, cracks=0.05, form_profile="flat")
    d.ramp_step(wl & (YY > 84), -1)
    for (sx, sw) in [(12, 34), (58, 30), (100, 38)]:
        d.rect(sx, 92, sw, STREET - 92, "night:1")
        for y in range(93, STREET, 2):
            d.line(sx, y, sx + sw - 1, y, "night:0")
    for i, (wx, wy) in enumerate([(20, 64), (70, 64), (96, 64), (110, 76), (136, 64)]):
        dt.window(d, wx, wy, 8, 9, lit=i in (1, 3), blinds=(i == 1), curtains=(i == 3), frame="night:3",
                  sill="night:3", seed=20 + i)
    d.rect(6, 84, 56, 6, "night:1")                     # faded painted wall band
    for k in range(8, 60, 6):
        d.rect(k, 85, 4, 4, "brick:1" if k % 12 else "warm:0")
    for fy in (60, 74):                                  # fire escape
        d.rect(30, fy, 30, 1, "night:3")
        d.rect(30, fy + 1, 30, 1, "night:0")
        for x in range(30, 60, 3):
            d.px(x, fy - 1, "night:3")
            d.px(x, fy - 2, "night:2")
        d.line(34, fy + 2, 54, fy + 12, "night:2")
    for px_ in (8, 92, 146):                             # drain pipes
        d.rect(px_, 56, 2, STREET - 56, "night:2")
        d.rect(px_, 56, 1, STREET - 56, "night:3")
    for (ax, ay) in [(72, 82), (118, 60)]:               # AC units
        d.rect(ax, ay, 10, 7, "concrete:2")
        d.rect(ax, ay, 10, 1, "snow:2")
        for k in range(1, 6, 2):
            d.rect(ax + 2, ay + k, 6, 1, "concrete:0")
    for (qx, qy, qc) in [(48, 100, "warm:1"), (54, 103, "cyan:0"), (80, 98, "pink:0"), (124, 101, "warm:0")]:
        d.rect(qx, qy, 6, 8, qc)                         # posters
        d.rect(qx + 1, qy + 2, 4, 1, "night:0")
        d.rect(qx + 1, qy + 4, 3, 1, "night:0")
    wh = d.L > 0
    drips = np.zeros((H, W), bool)
    drips[67, 30:60] = True; drips[81, 30:60] = True; drips[89, 72:82] = True; drips[67, 118:128] = True
    dt.weathering(d, wh & (XX < 150), seed=8, streak_from=drips, soot=0.06, damp_from=STREET, damp_rows=8)
    d.rect(132, 98, 12, STREET - 98, "night:0")                               # lit doorway
    d.gradient((XX >= 134) & (XX < 142) & (YY >= 100) & (YY < STREET), "warm", direction=(0, 1), levels=[3, 2, 1], dither=False)
    lotto = text_mask("LOTTO")
    d.rect(92, 89, lotto.shape[1] + 4, 8, "night:0")
    place(d, lotto, 94, 90, "cyan:3")
    rng = np.random.default_rng(4)
    for gx in (14, 26, 62, 104):                         # graffiti: abstract colour strokes
        for k in range(6):
            c = ["pink:1", "cyan:1", "warm:2"][(gx + k) % 3]
            y = int(110 + rng.integers(-4, 6))
            d.line(gx + k * 2, y, gx + k * 2 + 3, y - 2, c)

    # mid right: brick building with arched windows, cornice, shopfront, neon
    d.layer("mid_right")
    br = (XX >= 196) & (YY >= 22) & (YY < STREET)
    blocks(d, br, "brick", [0, 1, 2, 3, 4], (-1, -0.5), block=(6, 3), jitter=0, bond=True, seed=5, chip=0.15, cracks=0.08)
    for y in (44, 74):                                   # cornices with snow
        d.rect(196, y, 124, 2, "brick:1")
        d.rect(196, y - 1, 124, 1, "snow:2")
    sills = np.zeros((H, W), bool)
    styles = {(1, 50): dict(lit=True, curtains=True), (4, 80): dict(lit=True, figure=True),
              (3, 50): dict(lit=True, blinds=True), (0, 80): dict(lit=True, curtains=True)}
    for i, wx in enumerate(range(204, 318, 22)):         # arched windows, two rows
        for wy in (50, 80):
            st = styles.get((i, wy), {})
            dt.window(d, wx, wy + 2, 12, 15, frame="brick:4", sill="concrete:2", arch=True, seed=i + wy, **st)
            sills[wy + 18, wx - 1:wx + 13] = True
    for y in (44, 74):
        sills[y, 196:] = True
    for i, wx in enumerate(range(204, 318, 22)):         # snow sitting on every sill
        for wy in (50, 80):
            for k in range(wx - 1, wx + 13):
                if (k + wy) % 5:
                    d.px(k, wy + 17, "snow:3")
    d.rect(196, 18, 124, 4, "brick:0")                   # parapet + rooftop water tank
    d.rect(196, 17, 124, 1, "snow:2")
    d.rect(250, 4, 16, 13, "night:2")
    d.rect(248, 2, 20, 2, "night:2")
    d.rect(248, 1, 20, 1, "snow:2")
    for lx_ in (250, 262):
        d.rect(lx_, 16, 2, 4, "night:1")
    # shopfront: big warm window with shelves, door, awning with snow and icicles
    d.rect(200, 98, 116, STREET - 98, "night:1")
    dt.shop_interior(d, 206, 104, 56, STREET - 106, seed=3)
    d.rect(205, 104, 1, STREET - 106, "concrete:3")
    d.rect(233, 104, 1, STREET - 106, "concrete:3")
    d.rect(268, 104, 14, STREET - 104, "night:0")
    d.rect(270, 106, 10, STREET - 108, "warm:1")
    d.rect(288, 104, 26, STREET - 106, "night:0")
    awn = polygon_mask(H, W, [(198, 94), (318, 94), (314, 100), (202, 100)])
    d.apply_mask(awn, "night:2")
    d.rect(198, 93, 120, 1, "snow:3")
    d.rect(200, 101, 116, 3, "night:0")                                       # deep shadow under the awning
    for x in range(202, 316, 3):
        d.line(x, 100, x, 100 + (x * 7) % 4, "snow:2")
    # neon: an arrow in pink and a word sign in cyan (original lettering)
    sign = text_mask("NOODLES")
    d.rect(214, 86, sign.shape[1] + 6, 9, "night:0")
    d.rect(214, 85, sign.shape[1] + 6, 1, "snow:3")
    place(d, sign, 217, 88, "cyan:3")
    for (x, y) in [(296, 60), (296, 64), (296, 68)]:     # vertical blade sign
        pass
    d.rect(292, 54, 10, 34, "night:0")
    d.rect(292, 53, 10, 1, "snow:3")
    place(d, text_mask("O")[:, :], 295, 57, "pink:3")
    place(d, text_mask("P"), 295, 63, "pink:3")
    place(d, text_mask("E"), 295, 69, "pink:3")
    place(d, text_mask("N"), 295, 75, "pink:3")
    d.line(262, 90, 276, 90, "pink:3")                   # arrow
    d.line(276, 90, 272, 86, "pink:3")
    d.line(276, 90, 272, 94, "pink:3")

    brick_mask = np.isin(d.L, [pal.c(f"brick:{i}") for i in range(6)])
    dt.weathering(d, brick_mask, seed=6, streak_from=sills, soot=0.05, damp_from=98, damp_rows=7)
    dt.light_on_surface(d, 297, 70, 14, 20, ("pink", [0, 1]), region=brick_mask)
    dt.light_on_surface(d, 232, 90, 22, 7, ("cyan", [0, 1]), region=brick_mask)
    dt.snow_caps(d, d.L > 0, seed=7, skip=(YY > 100))

    # haze plane in the gap (fog in front of the far city)
    d.layer("haze")
    for (x0, w, top) in [(150, 14, 52), (162, 10, 36), (174, 16, 60), (186, 10, 44)]:
        d.rect(x0, top, w, STREET - top, "night:4")
        for wy in range(top + 4, STREET - 10, 5):
            for wx in range(x0 + 2, x0 + w - 2, 4):
                if (wx * 7 + wy) % 5 == 0:
                    d.rect(wx, wy, 2, 2, "warm:1")

    # props: lamp, utility pole with wires, parking sign, bin, snow piles
    d.layer("props")
    d.rect(176, 52, 2, STREET - 52, "night:0")
    d.rect(170, 50, 10, 2, "night:0")
    d.rect(170, 49, 10, 1, "snow:3")
    d.rect(170, 52, 5, 2, "warm:4")
    d.rect(128, 10, 3, STREET - 10, "night:1")
    d.rect(122, 16, 16, 2, "night:1")
    for (x0, y0, x1, y1, sag) in [(0, 20, 129, 17, 6), (130, 17, 320, 26, 10), (0, 28, 129, 22, 5)]:
        for i in range(0, 61):
            t = i / 60
            d.px(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)), "night:1")
    d.rect(188, 100, 1, STREET - 100, "concrete:1")
    d.rect(185, 96, 7, 6, "concrete:3")
    d.rect(186, 97, 5, 4, "cyan:0")
    d.rect(150, 116, 8, 10, "concrete:1")
    d.rect(150, 116, 8, 1, "snow:2")
    d.rect(64, 112, 20, 14, "coat2:0")                   # dumpster with lid and snow
    d.rect(64, 112, 20, 1, "coat2:2")
    d.rect(63, 110, 22, 2, "coat2:1")
    d.rect(63, 109, 22, 1, "snow:3")
    for k in range(66, 84, 4):
        d.rect(k, 114, 1, 10, "coat2:1")
    dt.trash_bags(d, 86, STREET + 1, n=3, seed=2)
    dt.bicycle(d, 146, STREET + 1)
    d.pixels([(150, STREET - 7), (151, STREET - 7), (155, STREET - 8)], "snow:3")
    dt.newspaper_box(d, 192, STREET + 1)
    d.rect(276, 118, 4, 8, "pink:0")                     # hydrant
    d.rect(275, 117, 6, 2, "pink:1")
    d.rect(276, 116, 4, 1, "snow:3")
    d.rect(104, 118, 18, 2, "wood:1" if "wood" in pal.ramps else "brick:1")   # bench
    d.rect(104, 114, 18, 1, "brick:1")
    d.rect(105, 120, 1, 6, "night:0")
    d.rect(120, 120, 1, 6, "night:0")

    # pedestrians on the sidewalk (silhouettes, rim lit by the haze and the shop)
    d.layer("people")
    foot_shadow = []
    for i, (x, h, coat, facing, bag, umb) in enumerate([
            (42, 27, "coat2", 1, False, False), (60, 25, "coat", 1, True, False), (92, 28, "night", -1, False, True),
            (162, 24, "coat2", 1, False, False), (214, 27, "coat", -1, True, False), (234, 25, "night", 1, False, False),
            (252, 28, "coat2", -1, False, False), (302, 26, "coat", 1, True, False)]):
        rim = "haze:0" if 120 < x < 210 else ("warm:2" if x > 200 else "night:4")
        kind = "bag" if bag else ("pack" if i % 3 == 1 else "coat")
        stretch = [0, -2, 2, -1, 1, -2, 2, 0][i]
        m = walker(d, x, STREET + 1, kind, coat, facing=facing, rim=rim, scarf=["pink:1", "cyan:1", "warm:1"][i % 3],
                   stretch=stretch, passing=(i % 2 == 1))
        foot_shadow.append((x, STREET + 1))
        top_y = STREET + 1 - (28 + stretch)
        if i in (0, 3):                                  # umbrellas (walkers in the open), snow on top
            um = ellipse_mask(H, W, x + facing, top_y - 2, 9, 3.5) & (YY <= top_y - 2)
            d.L[um] = pal.c("night:1" if i == 0 else "pink:0")
            d.L[um & ~np.roll(um, 1, axis=0)] = pal.c("snow:3")
            d.rect(int(x + facing), top_y - 2, 1, 6, "night:0")
        elif i % 2 == 0:                                 # breath in the cold air
            bx = int(x + facing * 5)
            d.pixels([(bx, top_y + 3), (bx + facing, top_y + 2), (bx + 2 * facing, top_y + 2)], "haze:2")

    # sidewalk with snow edge
    d.layer("sidewalk")
    sw = (YY >= STREET) & (YY < ROAD)
    d.gradient(sw, "concrete", direction=(0, 1), levels=[2, 1], dither=False)
    d.rect(0, STREET, W, 1, "snow:2")
    for i, (px, pw) in enumerate([(6, 22), (100, 14), (178, 20), (286, 24)]):
        dt.dirty_snowbank(d, px, ROAD - 2, pw, seed=8 + i)
    rngs = np.random.default_rng(12)
    for _ in range(40):                                  # grey slush patches
        x, y = int(rngs.integers(0, W)), int(rngs.integers(STREET + 1, ROAD - 3))
        d.rect(x, y, int(rngs.integers(2, 6)), 1, "snow:0")
    for x in range(20, W - 10, 9):                       # footprints along the walk line
        y = STREET + 3 + (x // 9) % 2
        d.rect(x, y, 2, 1, "concrete:0")
    dt.light_on_surface(d, 234, STREET + 3, 30, 4, ("warm", [0, 1]), region=sw)
    d.rect(0, ROAD - 1, W, 1, "concrete:0")
    d.ramp_step((YY >= ROAD - 3) & (YY < ROAD - 1), -1)                       # curb in shadow
    for (fx, fy) in foot_shadow:                                              # contact shadows
        d.ramp_step(ellipse_mask(H, W, fx, fy + 1, 6, 1) & sw, -1)
    pool = ellipse_mask(H, W, 174, STREET + 3, 16, 2.5) & sw                  # lamp light pool
    d.ramp_step(pool, 1)
    d.ramp_step(ellipse_mask(H, W, 174, STREET + 3, 8, 1.5) & sw, 1)

    # road: wet asphalt (the cinematic pass adds the reflections)
    d.layer("road")
    road = YY >= ROAD
    clumps(d, road, "asphalt", [0, 1, 2], (-1, -1), size=(1.5, 3), squash=0.4, seed=9, profile="flat", outline_gaps=False)
    dt.street_surface(d, ROAD, 162, seed=4, lane_y=150)
    for x in range(W):                                   # tyre ruts catching light
        for ty in (140, 156):
            if (x * 3) % 7 < 5:
                d.px(x, ty - 1, "asphalt:2")
    d.layer("car")
    cx0, cy0 = 36, 146
    body = polygon_mask(H, W, [(cx0, cy0), (cx0 + 2, cy0 - 7), (cx0 + 14, cy0 - 8), (cx0 + 20, cy0 - 14), (cx0 + 40, cy0 - 14),
                               (cx0 + 47, cy0 - 8), (cx0 + 56, cy0 - 7), (cx0 + 58, cy0), (cx0, cy0)])
    d.shade(body, "coat", (-0.5, -1), [0, 1, 2, 3], "cylinder_x")
    d.L[body & (YY == cy0 - 7)] = pal.c("coat:3")                             # lit shoulder line
    d.L[body & (YY == cy0 - 3)] = pal.c("coat:0")                             # door sill shadow
    for (wx0, wx1) in ((cx0 + 21, cx0 + 29), (cx0 + 31, cx0 + 39)):
        win = polygon_mask(H, W, [(wx0, cy0 - 8), (wx0 + 1, cy0 - 13), (wx1 - 1, cy0 - 13), (wx1, cy0 - 8)])
        d.apply_mask(win, "night:2")
    d.rect(cx0 + 18, cy0 - 15, 24, 1, "snow:3")          # snow on the roof
    for wx in (cx0 + 12, cx0 + 46):
        d.L[ellipse_mask(H, W, wx, cy0, 4, 4) & (YY >= cy0 - 3)] = pal.c("night:0")
        d.L[ellipse_mask(H, W, wx, cy0, 1.5, 1.5)] = pal.c("concrete:2")
    d.rect(cx0 + 55, cy0 - 6, 3, 2, "warm:4")             # headlight
    d.rect(cx0, cy0 - 6, 2, 2, "pink:2")                 # tail light
    d.layer("near")
    near = YY >= 162
    clumps(d, near, "asphalt", [1, 2, 3], (-1, -1), size=(2, 4), squash=0.5, seed=10, profile="flat", outline_gaps=False)


    # foreground utility pole (out of focus in the cinematic pass)
    d.layer("fgpole")
    d.rect(10, 0, 9, H, "night:1")
    d.rect(10, 0, 2, H, "night:2")
    for y in range(8, H, 14):
        d.rect(10, y, 9, 1, "night:0")
        d.px(16, y + 4, "night:3")                       # bolts
    for (py, pc) in [(84, "warm:1"), (96, "cyan:1"), (104, "pink:1")]:   # stapled flyers
        d.rect(11, py, 7, 8, pc)
        d.rect(12, py + 2, 5, 1, "night:0")
        d.rect(12, py + 4, 4, 1, "night:0")
    d.rect(10, 120, 9, 1, "snow:3")
    return d


LOOK = dict(
    fog_color=(0.42, 0.48, 0.55), fog_density=0.55, fog_ground=0.18, ground_y=STREET,
    bloom=0.45, bloom_threshold=0.78, rays=0.22, reflect_from_y=ROAD, reflect_strength=0.9,
    reflect_smear=6.0, focus_depth=0.4, dof=3.5, near_blur=7.0, snow=140, snow_size=0.8, exposure=0.82,
    shadows=(0.02, 0.06, 0.08), highlights=(1.08, 0.97, 0.86), contrast=1.22, vignette=0.45, seed=2,
)


def lights():
    return [
        Light(172, 44, (0.75, 0.82, 0.95), radius=55, intensity=0.38),  # backlit haze in the gap
        Light(234, 112, (1.0, 0.7, 0.35), radius=38, intensity=0.55),   # shop window
        Light(172, 53, (1.0, 0.75, 0.4), radius=16, intensity=0.6),     # street lamp
        Light(232, 90, (0.4, 0.9, 1.0), radius=20, intensity=0.45),     # cyan sign
        Light(297, 70, (1.0, 0.35, 0.55), radius=18, intensity=0.5),    # pink blade sign
        Light(269, 90, (1.0, 0.35, 0.55), radius=12, intensity=0.35),   # arrow
        Light(138, 110, (1.0, 0.7, 0.4), radius=22, intensity=0.45),    # left doorway
        Light(108, 92, (0.4, 0.9, 1.0), radius=14, intensity=0.35),     # left cyan sign
        Light(174, 126, (1.0, 0.75, 0.45), radius=14, intensity=0.25),  # lamp pool on the sidewalk
        Light(98, 141, (1.0, 0.92, 0.75), radius=26, intensity=0.55),   # car headlight
        Light(36, 140, (1.0, 0.25, 0.35), radius=8, intensity=0.4),     # tail light
    ]


def cinematic(d=None):
    d = d or build()
    return render_cinematic(d, DEPTHS, Look(lights=lights(), **LOOK))


def extra(outdir):
    cinematic().save(Path(outdir) / "cinematic.png")

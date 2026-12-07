"""Winter street at night: an original scene built for the cinematic pipeline.

Native 320x180 indexed pixel art, built in depth layers from the sky to the
camera, then lit by pixelforge.cinematic (fog, backlit haze, neon scatter,
wet-street reflections, bloom, depth of field, teal/orange grade, snow) at
1280x720. The layers double as a parallax stack: `parallax(outdir)` writes the
layer PNGs and an animated camera drift.

Style reference: modern cinematic pixel-art games (lighting and mood only;
every building, sign and figure here is original)."""
from pathlib import Path

import numpy as np

from pixelforge import Doc, Palette
from pixelforge import detail as dt
from pixelforge import fonts
from pixelforge.canvas import ellipse_mask, polygon_mask
from pixelforge.cinematic import Light, Look, layer_stack, render_cinematic, render_parallax
from pixelforge.materials import blocks, clumps

BRIEF = {
    "title": "Winter street at night (cinematic)",
    "size": "320x180 native, 1280x720 cinematic render",
    "style": "cinematic pixel art: fog, backlit haze, neon glow, wet reflections, depth of field, film grade",
    "setting": "snowy city street at night, brick shopfront with neon, pedestrians, wet asphalt",
}
W, H = 320, 180
STREET = 126        # sidewalk top / feet line
ROAD = 133          # road starts (reflections from here)
VP = (173, 100)     # vanishing point of the side street

# depth per layer: 1 = horizon, 0 = camera. Also drives parallax and depth of field.
DEPTHS = {"sky": 1.0, "clouds": 0.99, "skyline_far": 0.95, "skyline_mid": 0.84, "train": 0.72,
          "alley_far": 0.8, "alley_mid": 0.66, "alley_near": 0.56,
          "mid_left": 0.47, "mid_right": 0.5, "signs": 0.49, "props": 0.42, "people": 0.38, "sidewalk": 0.36,
          "road": 0.2, "car": 0.26, "fg_figure": 0.13, "near": 0.02, "fgpole": 0.04}

PARALLAX_GROUPS = {
    "0_sky": ["sky", "clouds"], "1_skyline_far": ["skyline_far"], "2_skyline_mid": ["skyline_mid"],
    "3_train": ["train"], "4_side_street": ["alley_far", "alley_mid", "alley_near"],
    "5_buildings": ["mid_left", "mid_right", "signs"], "6_street": ["props", "people", "sidewalk", "road", "car"],
    "7_foreground": ["fg_figure", "near", "fgpole"],
}


def palette():
    return Palette.generated({
        "night": dict(hue=250, n=6, light=(0.1, 0.62), chroma=0.04, shift_dark=10),
        "haze": dict(hue=225, n=4, light=(0.62, 0.9), chroma=0.025),
        "brick": dict(hue=32, n=6, light=(0.2, 0.62), chroma=0.085, dark_target=300),
        "brick2": dict(hue=18, n=5, light=(0.18, 0.5), chroma=0.07, dark_target=300),
        "paint": dict(hue=85, n=3, light=(0.5, 0.78), chroma=0.04),
        "concrete": dict(hue=230, n=5, light=(0.2, 0.62), chroma=0.02),
        "warm": dict(hue=70, n=5, light=(0.45, 0.96), chroma=0.14, dark_target=30, shift_dark=40),
        "pink": dict(hue=355, n=4, light=(0.5, 0.93), chroma=0.2),
        "cyan": dict(hue=205, n=4, light=(0.55, 0.95), chroma=0.13),
        "snow": dict(hue=235, n=4, light=(0.62, 0.97), chroma=0.025),
        "asphalt": dict(hue=240, n=4, light=(0.08, 0.32), chroma=0.02),
        "coat": dict(hue=20, n=4, light=(0.18, 0.5), chroma=0.08),
        "coat2": dict(hue=150, n=4, light=(0.16, 0.45), chroma=0.04),
        "coat3": dict(hue=260, n=4, light=(0.2, 0.5), chroma=0.05),
        "coat4": dict(hue=60, n=4, light=(0.22, 0.55), chroma=0.06),
        "skin": dict(hue=45, n=3, light=(0.35, 0.7), chroma=0.07),
        "skin2": dict(hue=50, n=3, light=(0.5, 0.82), chroma=0.06),
    })


# ------------------------------------------------------------------ walkers
# 14 x 30 hand-drawn sprites, facing right. Key:
#   T trim/pompom  H/h hat or hair (mid/light)  S/s skin (lit/shade)  e eye
#   F/f scarf  L/C/D coat light/mid/dark  X seam or fold  b button/belt
#   P/p trousers  B boots  w boot highlight  G/g bag  K/k backpack
SPRITES = {
    "coat": """
......TT......
.....hhhh.....
....hHHHHH....
....HHHHHHh...
....HHHSSSS...
....HHSSSeS...
.....sSSSSS...
.....ssSSS....
....fFFFFFF...
...LFFFFFfDD..
..LLCFfCCCDD..
..LCCFfCCCCDD.
..LDCCCCCbCDD.
..LDCCCCCCCDD.
..LDCCCCCbCDD.
..LDCCCCCCCDD.
..SDCCCCCCXDD.
...LCCCCCCXDD.
...LCCCCCCXDD.
..LLCCCCCCXDD.
..LLCCC..CXDD.
...pPP...pPP..
...pPP...pPP..
..pPP.....pPP.
..pPP.....pPP.
.pPP......pPP.
.pPP.......pPP
BBBw.......BBB
BBB........BBw
..............
""",
    "pack": """
..............
.....hhhh.....
....hHHHHH....
...hHHHHHHT...
...HHHHSSSST..
...HHHHSSeST..
...HHHHsSSST..
....HHHHTTT...
..kKLLCCCCCD..
.kKKLCCCCCCDD.
.kKKLXXXXXXDD.
.kKKLCCCCCCDD.
.kKKLCCCCCCDD.
.kKKLXXXXXXDD.
.kKKLCCCCCCDD.
..kKLCCCCCCDD.
...LDCCCCCCDD.
...LDXXXXXXDD.
...SDCCCCCCDD.
...pPPPPPPPP..
...pPP..pPPP..
...pPP...pPP..
...pPP...pPP..
..pPP....pPP..
..pPP.....pPP.
..pPP.....pPP.
.pPP......pPP.
.pPP.......pPP
BBBw.......BBB
BBB........BBw
""",
    "bag": """
..............
.....hhhh.....
....hHHHHH....
....HHHHSSH...
...HHHHSSSS...
...HHHHSSeS...
...HHHHsSSS...
...HHHHHss....
...HHHFFFFF...
...HHLFFFfDD..
..gHLCFfCCCD..
..gLLCFfCCCDD.
.g.LDCCCCCCDD.
.g.LDCCCCCCDD.
g..LDbbbbbbDD.
gGGLDCCCCCCDD.
GGGSDCCCCCXDD.
GGG.LCCCCCXDD.
ggg.LCCCCCXDD.
...LLCCCCCXDD.
...LLCCCCCCXDD
...LLCCC.CCXDD
....PPp...PPp.
....pP....pP..
....pP.....pP.
...pP......pP.
...pP......pP.
..pP........pP
.BBw.......BBw
BBB........BBB
""",
    "cap": """
..............
..............
....HHHHHH....
...hhhhhhhhh..
....HHHHSSS...
....HHHSSSeS..
.....HSSSSSS..
.....ssSSSs...
.....sSSSs....
....LFFFFFC...
...LLCFfCCCD..
..LLCCbCCbCDD.
..LDCCCCCCCDD.
..LDCCbCCbCDD.
..LDCCCCCCCDD.
..LDCCbCCbCDD.
..LDCCCCCCCDD.
..LDXCCCCCCDD.
...LCCCCCCCDD.
...pPPPPPPPP..
...pPP..pPPP..
...pPP...pPP..
...pPP...pPP..
..pPP....pPP..
..pPP.....pPP.
..pPP.....pPP.
.pPP......pPP.
.pPP.......pPP
BBBw.......BBB
BBB........BBw
""",
}
LEGS_PASSING = [
    "....pPPPP.....", "....pPPPP.....", "....pPPP......", "....pPPP......", "....pPPP......",
    "....pPPP......", "....pPPP......", "....pPPP......", "...BBBBw......", "..BBBBB.......",
]


def walker(d, x, feet, kind, coat, facing=1, rim="haze:2", scarf="pink", hat="night", skin="skin",
           pack="brick", passing=False, stretch=0):
    rows = SPRITES[kind].strip("\n").split("\n")
    if stretch > 0:
        rows = rows[:13] + rows[13:13 + stretch] + rows[13:]
    elif stretch < 0:
        rows = rows[:13] + rows[13 - stretch:]
    if passing:
        rows = rows[:len(rows) - len(LEGS_PASSING)] + LEGS_PASSING
    if facing < 0:
        rows = [r[::-1] for r in rows]
    cmap = {"T": "snow:2", "H": f"{hat}:1", "h": f"{hat}:2", "S": f"{skin}:1", "s": f"{skin}:0", "e": "night:0",
            "F": f"{scarf}:1", "f": f"{scarf}:0", "L": f"{coat}:2", "C": f"{coat}:1", "D": f"{coat}:0",
            "X": "night:0", "b": "concrete:2", "P": "night:1", "p": "night:0", "B": "night:0", "w": "concrete:1",
            "G": "brick:1", "g": "brick:0", "K": f"{pack}:1", "k": f"{pack}:0"}
    h = len(rows)
    x0, y0 = int(x - 7), int(feet - h + 1)
    m = np.zeros((d.h, d.w), bool)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != "." and 0 <= y0 + j < d.h and 0 <= x0 + i < d.w:
                d.L[y0 + j, x0 + i] = d.pal.c(cmap[ch])
                m[y0 + j, x0 + i] = True
    YY = np.mgrid[0:d.h, 0:d.w][0]
    side = rim_dir(x)
    edge = m & ~np.roll(m, -side, axis=1)
    d.L[edge & (YY < feet - 12)] = d.pal.c(rim)
    topm = m & ~np.roll(m, 1, axis=0) & (YY < feet - 18)          # snow-light on hats and shoulders
    d.L[topm & ~edge] = d.pal.c("haze:0")
    return m


def rim_dir(x):
    """Figures left of the side street are lit from the right, others from the left."""
    return 1 if x < 170 else -1


def _perspective_x(t, x_front, x_back):
    return x_front + (x_back - x_front) * t


# ------------------------------------------------------------------ car
def draw_car(d, pal, x0, gy, depth=(8, -4)):
    """A sedan in three-quarter view. The near side is a profile; the far side is
    the same profile offset by `depth` (toward the vanishing point), and the top
    surfaces and the nose are the quads between them. Drawn back to front:
    shadow, far wheels, top surfaces, nose, near side, near wheels."""
    H_, W_ = d.h, d.w
    YY, XX = np.mgrid[0:H_, 0:W_]
    vx, vy = depth
    P = lambda x, y: (x0 + x, gy + y)
    # near-side profile, rear to front (top edge), then down the nose
    top = [P(0, -9), P(2, -11), P(14, -12), P(20, -17), P(38, -17), P(46, -12), P(56, -11), P(58, -9)]
    side = polygon_mask(H_, W_, top + [P(58, -3), P(57, -1), P(1, -1), P(0, -3)])
    far = lambda pt: (pt[0] + vx, pt[1] + vy)
    quad = lambda a, b: polygon_mask(H_, W_, [a, b, far(b), far(a)])

    # contact shadow: the whole footprint, darkest right under the body
    foot = polygon_mask(H_, W_, [P(-1, 0), P(59, 0), P(59 + vx, vy), P(-1 + vx, vy)])
    d.L[foot] = pal.c("asphalt:0")
    d.L[ellipse_mask(H_, W_, x0 + 30 + vx / 2, gy - 1 + vy / 2, 30, 2.5)] = pal.c("night:0")
    # far wheels peek out under the body
    for wx in (12, 47):
        d.L[ellipse_mask(H_, W_, x0 + wx + vx, gy - 2.5 + vy, 4, 3.5)] = pal.c("night:0")

    # top surfaces: trunk, rear glass, roof, windshield, hood
    tones = ["coat:3", "coat:3", "glass", "roof", "glass", "coat:3", "coat:2"]   # per top-edge segment
    for i in range(len(top) - 1):
        q = quad(top[i], top[i + 1])
        t = tones[i] if i < len(tones) else "coat:2"
        if t == "glass":
            d.L[q] = pal.c("night:2")
            d.L[q & (XX - YY * 0.6 > x0 + i * 6 + 8 - gy * 0.6) & (XX - YY * 0.6 < x0 + i * 6 + 11 - gy * 0.6)] = pal.c("haze:1")
        elif t == "roof":
            d.L[q] = pal.c("coat:3")
            snow = q & (YY < gy - 17)
            d.L[snow] = pal.c("snow:3")
            d.L[snow & ((XX * 7 + YY * 3) % 9 == 0)] = pal.c("snow:1")
        else:
            d.L[q] = pal.c(t)
    hood = quad(top[5], top[6])
    rngc = np.random.default_rng(5)
    for _ in range(5):                                                    # clumps of snow on the hood
        hx = x0 + 47 + int(rngc.integers(0, 8)); hy = gy - 12 - int(rngc.integers(0, 4))
        d.L[ellipse_mask(H_, W_, hx, hy, 1.5, 0.8) & hood] = pal.c("snow:2")
    trunk = quad(top[1], top[2])
    d.L[trunk & ((XX + 2 * YY) % 11 == 0)] = pal.c("coat:2")             # trunk lid seam
    d.line(*P(47, -12), *far(P(47, -12)), "coat:3")                       # hood crease catches the lamp

    # nose: grille, both headlights, bumper and plate, foreshortened
    nose = polygon_mask(H_, W_, [top[-1], P(58, -3), P(57, -1), far(P(57, -1)), far(P(58, -3)), far(top[-1])])
    d.L[nose] = pal.c("coat:0")
    for k in range(1, vx):
        gx, gy_ = x0 + 58 + k, gy - 7 + round(vy * k / vx)
        d.px(gx, gy_, "night:0")                                          # grille slats
        d.px(gx, gy_ + 1, "night:1" if k % 2 else "night:0")
    d.rect(x0 + 57, gy - 9, 2, 2, "warm:4")                               # near headlight
    d.rect(x0 + 57 + vx - 1, gy - 9 + vy, 1, 2, "warm:4")                 # far headlight, foreshortened
    d.line(*P(58, -3), *far(P(58, -3)), "concrete:3")                     # chrome bumper
    d.px(x0 + 58 + vx // 2, gy - 4 + vy // 2, "snow:2")                   # plate

    # near side: volume from light to dark, crisp shoulder crease, greenhouse
    d.L[side] = pal.c("coat:1")
    d.L[side & (YY <= gy - 9)] = pal.c("coat:2")
    d.L[side & (YY >= gy - 4)] = pal.c("coat:0")
    d.L[side & (YY == gy - 8)] = pal.c("coat:3")                          # shoulder line, lit from above
    d.L[side & (YY == gy - 5) & (XX % 3 != 0)] = pal.c("night:2")         # a dim reflection of the street
    glass = polygon_mask(H_, W_, [P(20, -11), P(22, -16), P(37, -16), P(44, -11)])
    d.L[glass] = pal.c("night:1")
    d.L[glass & (YY == gy - 15)] = pal.c("night:2")
    d.rect(x0 + 31, gy - 16, 2, 6, "coat:0")                              # B-pillar
    d.line(*P(24, -12), *P(27, -15), "haze:1", mask=glass)                # glare
    d.line(*P(35, -12), *P(37, -14), "warm:2", mask=glass)                # the lamp in the glass
    for sx in (19, 31, 45):                                               # door seams and handles
        d.rect(x0 + sx, gy - 10, 1, 7, "night:0")
    for hx in (26, 39):
        d.rect(x0 + hx, gy - 7, 2, 1, "concrete:3")
    d.rect(x0 + 45, gy - 12, 2, 1, "coat:0")                              # side mirror
    d.rect(x0 + 45, gy - 11, 2, 1, "night:0")
    d.rect(x0, gy - 9, 2, 3, "pink:3")                                    # tail light
    d.px(x0 + 1, gy - 9, "pink:2")
    d.rect(x0 - 1, gy - 4, 4, 1, "concrete:2")                            # rear bumper

    # near wheels: tyre with visible tread width, rim and hub, arch shadow
    for wx in (12, 47):
        cx, cy = x0 + wx, gy - 2.5
        d.L[ellipse_mask(H_, W_, cx, cy, 5.5, 5.2) & side & (YY < gy - 1)] = pal.c("night:0")   # arch
        d.L[ellipse_mask(H_, W_, cx + 1, cy - 0.5, 4.2, 4) & (YY < gy + 1)] = pal.c("night:0")  # tread (far edge)
        d.L[ellipse_mask(H_, W_, cx, cy, 4.2, 4) & (YY < gy + 1)] = pal.c("night:1")            # sidewall
        d.L[ellipse_mask(H_, W_, cx, cy, 2.4, 2.4)] = pal.c("concrete:1")                       # rim
        d.L[ellipse_mask(H_, W_, cx - 0.6, cy - 0.6, 1.2, 1.2)] = pal.c("concrete:3")           # rim highlight
        d.px(int(cx), int(cy), "night:1")                                                      # hub
        d.px(int(cx) - 3, int(cy) - 3, "night:2")                                              # tyre top catching light

    # headlight beams fanning out on the wet road
    d.layer("road")
    beam = polygon_mask(H_, W_, [(x0 + 59, gy - 8), (x0 + 59 + vx, gy - 9 + vy), (x0 + 120, gy - 12), (x0 + 120, gy + 6)])
    d.ramp_step(beam & (YY >= ROAD), 1)
    d.ramp_step(beam & (YY >= ROAD) & (XX < x0 + 90), 1)
    d.layer("car")


# ------------------------------------------------------------------ build
def build():
    pal = palette()
    d = Doc(W, H, pal)
    YY, XX = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(1)

    # ---- sky: city glow from below, low snow clouds lit from underneath
    d.layer("sky").gradient(np.ones((H, W), bool), "night", direction=(0, 1), levels=[2, 3, 4, 5], dither=False,
                            noise=0.04)
    d.layer("clouds")
    from scipy import ndimage
    n = ndimage.gaussian_filter(rng.random((H, W)), (2.0, 9.0))
    n = (n - n.min()) / np.ptp(n)
    band = (YY < 40)
    d.L[band & (n > 0.62)] = pal.c("night:3")
    d.L[band & (n > 0.62) & ~np.roll(n > 0.62, -1, axis=0)] = pal.c("night:4")     # lit undersides

    # ---- far skyline: pale towers dissolving into fog, beacons on the tallest
    d.layer("skyline_far")
    for (x0, w, top) in [(0, 22, 38), (18, 16, 24), (50, 20, 32), (92, 14, 28), (128, 12, 34), (152, 22, 14),
                         (184, 16, 30), (210, 22, 26), (240, 26, 12), (274, 18, 30), (296, 24, 20)]:
        d.rect(x0, top, w, STREET - top, "night:4")
        d.rect(x0 + w - 2, top, 2, STREET - top, "night:3")             # shaded side
        for wy in range(top + 3, STREET, 3):
            for wx in range(x0 + 2, x0 + w - 2, 2):
                if rng.random() < 0.08:
                    d.px(wx, wy, "warm:0" if rng.random() < 0.7 else "haze:1")
        if top < 25:
            d.rect(x0 + w // 2, top - 7, 1, 7, "night:4")               # spire
            d.px(x0 + w // 2, top - 8, "pink:2")                         # aircraft beacon
    # ---- mid skyline: darker rooftops, water towers, chimneys, a rooftop billboard
    d.layer("skyline_mid")
    for (x0, w, top) in [(0, 30, 34), (28, 40, 40), (66, 26, 30), (90, 34, 38), (122, 30, 32)]:
        d.rect(x0, top, w, STREET - top, "night:3")
        d.rect(x0, top, w, 1, "snow:0")
        for wy in range(top + 3, STREET, 4):
            for wx in range(x0 + 2, x0 + w - 2, 3):
                if rng.random() < 0.12:
                    d.rect(wx, wy, 2, 2, "warm:1" if rng.random() < 0.75 else "cyan:0")
    for (tx, ty) in [(8, 24), (104, 28)]:                                  # water towers on legs
        d.rect(tx, ty, 10, 7, "night:2")
        d.L[polygon_mask(H, W, [(tx - 1, ty), (tx + 5, ty - 4), (tx + 11, ty)])] = pal.c("night:2")
        d.rect(tx - 1, ty - 1, 12, 1, "snow:1")
        for lx in (tx + 1, tx + 8):
            d.rect(lx, ty + 7, 1, 4, "night:2")
    for cx in (40, 72, 128):                                               # chimneys
        d.rect(cx, 30 if cx != 72 else 24, 3, 8, "night:2")
        d.rect(cx, 29 if cx != 72 else 23, 3, 1, "snow:1")
    bx, by = 30, 4                                                         # billboard
    for x in range(bx, bx + 92, 2):
        d.line(x, by + 22, x, by + 32, "night:2")
    d.line(bx, by + 22, bx + 92, by + 22, "night:2")
    for k in range(bx + 1, bx + 92, 6):
        d.px(k, by + 21, "warm:3")
    for i, (px, pw) in enumerate([(bx + 4, 26), (bx + 34, 22), (bx + 60, 28)]):
        d.rect(px, by + 4, pw, 16, "warm:0" if i != 1 else "pink:0")
        d.rect(px, by + 4, pw, 1, "warm:2" if i != 1 else "pink:2")
        d.rect(px, by + 3, pw, 1, "snow:2")
        if i == 0:                                                         # a steaming bowl
            d.L[ellipse_mask(H, W, px + pw / 2, by + 13, 8, 4) & (YY >= by + 12)] = pal.c("warm:3")
            d.rect(px + pw // 2 - 8, by + 12, 17, 1, "warm:4")
            for k in range(3):
                d.line(px + pw // 2 - 4 + k * 4, by + 6, px + pw // 2 - 3 + k * 4, by + 10, "snow:2")
        elif i == 1:
            fonts.channel(d, fonts.text_mask("INN", bold=True), px + 2, by + 7, "pink:3", "pink:0", depth=(1, 1))
        else:                                                              # a can with a stripe
            d.rect(px + pw // 2 - 4, by + 6, 8, 13, "cyan:2")
            d.rect(px + pw // 2 - 4, by + 10, 8, 2, "warm:3")
            d.rect(px + pw // 2 + 2, by + 6, 2, 13, "cyan:1")
            d.rect(px + pw // 2 - 4, by + 6, 8, 1, "snow:3")

    # ---- elevated railway with a lit train crossing the city
    d.layer("train")
    deck_y = 47
    d.rect(0, deck_y, 196, 3, "night:1")
    d.rect(0, deck_y - 1, 196, 1, "snow:2")
    d.rect(0, deck_y + 3, 196, 1, "night:0")
    for x in range(0, 196, 6):                                             # lattice girder
        d.line(x, deck_y + 4, x + 3, deck_y + 8, "night:1")
        d.line(x + 3, deck_y + 8, x + 6, deck_y + 4, "night:1")
    d.rect(0, deck_y + 8, 196, 1, "night:1")
    for px_ in (24, 84, 168):                                              # piers
        d.rect(px_, deck_y + 9, 5, STREET - deck_y - 9, "night:2")
        d.rect(px_ + 4, deck_y + 9, 1, STREET - deck_y - 9, "night:1")
    for k, x0 in enumerate((28, 74, 120)):                                 # three cars
        cw = 44
        d.rect(x0, deck_y - 12, cw, 11, "concrete:1")
        d.rect(x0, deck_y - 13, cw, 1, "snow:3")                           # snow on the roof
        d.rect(x0, deck_y - 12, cw, 1, "concrete:3")
        d.rect(x0, deck_y - 3, cw, 2, "night:1")
        d.rect(x0, deck_y - 4, cw, 1, "pink:0")                            # livery stripe
        for wx in range(x0 + 3, x0 + cw - 4, 6):
            lit = "warm:2" if (wx // 6 + k) % 4 else "haze:2"
            d.rect(wx, deck_y - 10, 4, 4, lit)
            if rng.random() < 0.35:                                        # a passenger in the window
                d.rect(wx + 1, deck_y - 9, 2, 3, "night:1")
                d.px(wx + 1, deck_y - 10, "night:1")
        d.rect(x0 + cw // 2 - 1, deck_y - 10, 3, 7, "night:1")            # doors
        d.rect(x0 + cw, deck_y - 9, 2, 6, "night:0")                       # coupling
    d.L[polygon_mask(H, W, [(164, deck_y - 12), (170, deck_y - 9), (172, deck_y - 2), (164, deck_y - 2)])] = pal.c("concrete:1")
    d.rect(169, deck_y - 6, 2, 2, "warm:4")                                # headlight

    # ---- side street receding to a vanishing point
    lf, lb = (150, 56, 126), (166, 80, 117)      # left facade: x, top y, bottom y (front / back)
    rf, rb = (196, 40, 126), (181, 74, 117)
    d.layer("alley_far")
    d.rect(163, 70, 22, 48, "night:4")                                     # buildings closing the street
    for wy in range(73, 112, 4):
        for wx in range(165, 183, 3):
            if rng.random() < 0.35:
                d.rect(wx, wy, 2, 2, "warm:1")
    d.L[polygon_mask(H, W, [(166, 117), (181, 117), (184, 119), (163, 119)])] = pal.c("concrete:2")
    d.rect(171, 104, 1, 13, "night:2")                                     # far traffic light
    d.rect(170, 101, 3, 4, "night:1")
    d.px(171, 102, "cyan:3")
    for layer, t0, t1 in (("alley_mid", 0.5, 1.0), ("alley_near", 0.0, 0.5)):
        d.layer(layer)
        for (f, b, tone, line, lit_side) in ((lf, lb, "night:2", "night:1", 1), (rf, rb, "night:1", "night:0", -1)):
            xa, xb = _perspective_x(t0, f[0], b[0]), _perspective_x(t1, f[0], b[0])
            ta, tb = f[1] + (b[1] - f[1]) * t0, f[1] + (b[1] - f[1]) * t1
            ba, bb = f[2] + (b[2] - f[2]) * t0, f[2] + (b[2] - f[2]) * t1
            wall = polygon_mask(H, W, [(xa, ta), (xb, tb), (xb, bb), (xa, ba)])
            d.L[wall] = pal.c(tone)
            for fr in np.linspace(0.06, 0.96, 16):                         # courses receding to the vanishing point
                d.line(int(xa), int(ta + (ba - ta) * fr), int(xb), int(tb + (bb - tb) * fr), line, mask=wall)
            for t in np.linspace(t0 + 0.1, t1 - 0.08, 3):                  # perspective windows
                wx = _perspective_x(t, f[0], b[0])
                top_y = f[1] + (b[1] - f[1]) * t
                bot_y = f[2] + (b[2] - f[2]) * t
                ww = max(1, int(round(2 * (1 - t) + 0.6)))
                wh = max(1, int(round(3 * (1 - t) + 0.6)))
                for fr in (0.15, 0.32, 0.49, 0.66):
                    wy = int(top_y + (bot_y - top_y) * fr)
                    r = rng.random()
                    c = "warm:2" if r < 0.18 else ("warm:0" if r < 0.45 else "night:0")
                    d.rect(int(wx) - (ww if lit_side < 0 else 0), wy, ww, wh, c)
            d.L[wall & ~np.roll(wall, 1, axis=0)] = pal.c("snow:1")         # snow along the roofline
        ground = polygon_mask(H, W, [(_perspective_x(t0, 150, 166), 126 - 9 * t0), (_perspective_x(t0, 196, 181), 126 - 9 * t0),
                                     (_perspective_x(t1, 196, 181), 126 - 9 * t1), (_perspective_x(t1, 150, 166), 126 - 9 * t1)])
        d.L[ground] = pal.c("snow:0")
        for k in (0.3, 0.42, 0.58, 0.7):                                   # tyre tracks converging
            xa = _perspective_x(t0, 150 + 46 * k, 166 + 15 * k)
            xb = _perspective_x(t1, 150 + 46 * k, 166 + 15 * k)
            d.line(int(xa), int(126 - 9 * t0), int(xb), int(126 - 9 * t1), "concrete:1", mask=ground)
        t = (t0 + t1) / 2                                                  # an alley lamp, smaller with distance
        lx = int(_perspective_x(t, 153, 167))
        lh = int(24 * (1 - t) + 8)
        ly = int(126 - 9 * t)
        d.rect(lx, ly - lh, 1, lh, "night:0")
        d.rect(lx, ly - lh, 3 if t < 0.5 else 2, 1, "night:0")
        d.px(lx + 1, ly - lh + 1, "warm:4")

    # ---- mid left: dark warehouse with shutters, windows, fire escape, ghost sign
    d.layer("mid_left")
    wl = (XX < 150) & (YY >= 56) & (YY < STREET)
    dt.brick_wall(d, wl, ramp="night", alt="coat3", mortar="night:0", joint="night:0", deep="night:0", seed=2,
                  levels=(0, 1, 2), x0=0, y0=56, salt_from=STREET - 1, salt_rows=6, salt="night:3", cracks=3)
    d.ramp_step(wl & (YY > 90) & (d.L != pal.c("night:0")), -1)
    d.rect(0, 55, 150, 2, "night:2")                                       # parapet coping
    d.rect(0, 54, 150, 1, "snow:2")
    for (sx, sw) in [(12, 34), (58, 30), (100, 30)]:
        d.rect(sx, 92, sw, STREET - 92, "night:1")
        for y in range(93, STREET, 2):
            d.line(sx, y, sx + sw - 1, y, "night:0")
        d.rect(sx, 91, sw, 1, "concrete:1")
    for i, (wx, wy) in enumerate([(20, 62), (70, 62), (96, 62), (110, 74), (136, 62)]):
        dt.window(d, wx, wy, 8, 9, lit=i in (1, 3), blinds=(i == 1), curtains=(i == 3), frame="night:3",
                  sill="night:3", seed=20 + i)
    band = (XX >= 22) & (XX < 87) & (YY >= 82) & (YY < 90)
    d.L[band] = pal.c("night:1")                                           # faded painted wall band
    cold = fonts.text_mask("COLD STORAGE", font="3x5", bold=True)          # block letters with a painted drop shadow
    fonts.painted(d, cold, 26, 85, "night:0", wear=0.15, seed=4, region=band)
    fonts.painted(d, cold, 25, 84, "paint:2", wear=0.2, seed=3, shade="paint:1", region=band)
    for fy in (60, 72):                                                    # fire escape
        d.rect(30, fy, 30, 1, "night:3")
        d.rect(30, fy + 1, 30, 1, "night:0")
        for x in range(30, 60, 3):
            d.px(x, fy - 1, "night:3")
            d.px(x, fy - 2, "night:2")
        d.line(34, fy + 2, 54, fy + 10, "night:2")
        d.rect(30, fy - 1, 30, 1, "snow:2")
    for px_ in (8, 92, 146):                                               # drain pipes
        d.rect(px_, 56, 2, STREET - 56, "night:2")
        d.rect(px_, 56, 1, STREET - 56, "night:3")
    for (ax, ay) in [(118, 60), (2, 66)]:                                  # AC units
        d.rect(ax, ay, 10, 7, "concrete:2")
        d.rect(ax, ay, 10, 1, "snow:2")
        for k in range(1, 6, 2):
            d.rect(ax + 2, ay + k, 6, 1, "concrete:0")
    for (qx, qy, qc) in [(48, 100, "warm:1"), (54, 103, "cyan:0"), (80, 98, "pink:0"), (118, 101, "warm:0")]:
        d.rect(qx, qy, 6, 8, qc)                                           # posters
        d.rect(qx + 1, qy + 2, 4, 1, "night:0")
        d.rect(qx + 1, qy + 4, 3, 1, "night:0")
        d.px(qx + 5, qy + 7, "night:1")                                    # a torn corner
    wh = d.L > 0
    drips = np.zeros((H, W), bool)
    drips[65, 30:60] = True; drips[77, 30:60] = True; drips[67, 118:128] = True
    dt.weathering(d, wh & (XX < 150), seed=8, streak_from=drips, soot=0.06, damp_from=STREET, damp_rows=8)
    d.rect(132, 98, 12, STREET - 98, "night:0")                            # lit doorway
    d.gradient((XX >= 134) & (XX < 142) & (YY >= 100) & (YY < STREET), "warm", direction=(0, 1), levels=[3, 2, 1],
               dither=False)
    d.rect(131, 97, 14, 1, "concrete:2")
    for gx in (14, 26, 62, 104):                                           # graffiti strokes
        for k in range(6):
            c = ["pink:1", "cyan:1", "warm:2"][(gx + k) % 3]
            y = int(110 + rng.integers(-4, 6))
            d.line(gx + k * 2, y, gx + k * 2 + 3, y - 2, c)

    # ---- mid right: worn brick building, ghost sign, arched windows, shopfront
    d.layer("mid_right")
    br = (XX >= 196) & (YY >= 22) & (YY < 94)
    faces = dt.brick_wall(d, br, seed=5, x0=196, y0=22, patch=(286, 30, 26, 12), salt_from=93, salt_rows=8, cracks=2)
    ghost = (XX >= 198) & (XX < 319) & (YY >= 23) & (YY < 42)
    hotel = fonts.text_mask("HOTEL", font="didone", spacing=2)           # tall high-contrast serif
    fonts.painted(d, fonts.outline(hotel), 234, 25, "paint:0", wear=0.3, seed=10, region=ghost)   # dark keyline
    fonts.painted(d, hotel, 235, 26, "paint:2", wear=0.16, seed=11, shade="paint:1", region=ghost)
    fonts.painted(d, "HARBOR", 206, 33, "paint:1", wear=0.25, seed=12, font="3x5", shade="paint:0", region=ghost)
    fonts.painted(d, "BATHS", 290, 33, "paint:1", wear=0.25, seed=13, font="3x5", shade="paint:0", region=ghost)
    d.rect(196, 43, 124, 2, "concrete:1")                                  # stone string course with snow
    d.rect(196, 45, 124, 1, "night:1")
    d.rect(196, 42, 124, 1, "snow:3")
    sills = np.zeros((H, W), bool)
    styles = {(1, 48): dict(lit=True, curtains=True), (4, 64): dict(lit=True, figure=True),
              (3, 48): dict(lit=True, blinds=True), (0, 64): dict(lit=True, curtains=True)}
    for i, wx in enumerate(range(204, 318, 22)):                           # arched windows, two rows
        for wy in (48, 64):
            st = styles.get((i, wy), {})
            dt.window(d, wx, wy + 1, 12, 14, frame="brick:4", sill="concrete:2", arch=True, seed=i + wy, **st)
            sills[wy + 16, wx - 1:wx + 13] = True
            d.rect(wx - 1, wy - 1, 14, 1, "concrete:1")                    # stone lintel
            for k in range(wx - 1, wx + 13):
                if (k + wy) % 5:
                    d.px(k, wy + 15, "snow:3")
    d.rect(196, 18, 124, 4, "concrete:1")                                  # parapet + water tank
    d.rect(196, 21, 124, 1, "night:1")
    d.rect(196, 17, 124, 1, "snow:3")
    d.rect(250, 4, 16, 13, "night:2")
    d.rect(258, 4, 8, 13, "night:1")
    d.rect(248, 2, 20, 2, "night:2")
    d.rect(248, 1, 20, 1, "snow:2")
    for lx_ in (250, 262):
        d.rect(lx_, 16, 2, 4, "night:1")
    # fascia, shopfront, door, awning
    d.rect(198, 83, 120, 11, "coat2:0")
    d.rect(198, 83, 120, 1, "coat2:2")
    d.rect(198, 93, 120, 1, "night:0")
    d.rect(198, 82, 120, 1, "snow:3")
    d.rect(200, 98, 116, STREET - 98, "night:1")
    dt.shop_interior(d, 206, 104, 56, STREET - 106, seed=3)
    d.rect(205, 104, 1, STREET - 106, "concrete:3")
    d.rect(233, 104, 1, STREET - 106, "concrete:3")
    d.rect(205, STREET - 3, 57, 1, "concrete:2")                           # window ledge
    d.rect(268, 104, 14, STREET - 104, "night:0")
    d.rect(270, 106, 10, STREET - 108, "warm:1")
    d.rect(274, 106, 1, STREET - 108, "warm:0")
    d.px(272, 116, "concrete:3")                                           # door handle
    d.rect(288, 104, 26, STREET - 106, "night:0")
    awn = polygon_mask(H, W, [(198, 94), (318, 94), (314, 100), (202, 100)])
    d.apply_mask(awn, "coat:0")
    for x in range(200, 318, 6):                                           # awning stripes
        d.L[awn & (XX >= x) & (XX < x + 3)] = pal.c("coat:1")
    d.rect(198, 93, 120, 1, "snow:3")
    d.rect(200, 101, 116, 3, "night:0")
    for x in range(202, 316, 3):                                           # icicles
        d.line(x, 100, x, 100 + (x * 7) % 4, "snow:2")
    dt.weathering(d, faces, seed=6, streak_from=sills, soot=0.05)
    dt.light_on_surface(d, 310, 64, 12, 20, ("pink", [0, 1]), region=faces)
    dt.snow_caps(d, d.L > 0, seed=7, skip=(YY > 100))

    # ---- signs: original lettering in three styles
    d.layer("signs")
    fonts.channel(d, fonts.text_mask("NOODLE BAR", font="round"), 203, 84, "warm:4", "warm:0", edge="snow:3", depth=(2, 1))
    for x in range(205, 270, 8):                                           # mounting bolts
        d.px(x, 92, "night:2")
    d.rect(304, 43, 14, 42, "night:0")                                     # vertical blade with neon
    d.rect(304, 42, 14, 1, "snow:3")
    d.rect(303, 50, 1, 2, "night:2"); d.rect(303, 76, 1, 2, "night:2")    # wall brackets
    frame = np.zeros((41, 12), bool)                                        # cyan tube around the blade's edge
    frame[0, :] = frame[-1, :] = frame[:, 0] = frame[:, -1] = True
    fonts.neon(d, frame, 305, 44, "cyan", clips=None)
    fonts.neon(d, fonts.stack_mask("OPEN", font="deco"), 309, 45, "pink")  # tall narrow monoline neon
    arrow = np.zeros((9, 15), bool)                                        # neon arrow over the door
    arrow[4, 0:14] = True
    for k in range(5):
        arrow[4 - k, 13 - k] = True
        arrow[4 + k, 13 - k] = True
    fonts.neon(d, arrow, 279, 95 - 9, "pink")
    fonts.neon(d, fonts.script_word("ramen"), 237, 107, "cyan")           # lowercase script neon in the window
    fonts.lightbox(d, fonts.italic(fonts.text_mask("LOTTO", bold=True)), 86, 84, "cyan", snow="snow:3")   # slanted italic
    d.rect(186, 96, 7, 6, "concrete:3")                                    # parking sign
    d.rect(187, 97, 5, 4, "cyan:0")
    fonts.painted(d, "P", 188, 97, "snow:3", wear=0.0, font="3x5")

    # ---- props: lamp, utility pole + wires, bin, dumpster, bags, bike, hydrant, bench
    d.layer("props")
    d.rect(176, 52, 2, STREET - 52, "night:0")
    d.rect(177, 52, 1, STREET - 52, "night:1")
    d.rect(175, STREET - 3, 4, 3, "night:0")                               # base
    d.rect(170, 50, 10, 2, "night:0")
    d.rect(170, 49, 10, 1, "snow:3")
    d.rect(170, 52, 5, 2, "warm:4")
    d.rect(128, 10, 3, STREET - 10, "night:1")
    d.rect(128, 10, 1, STREET - 10, "night:2")
    d.rect(122, 16, 16, 2, "night:1")
    d.rect(122, 15, 16, 1, "snow:2")
    for k in (123, 136):
        d.rect(k, 13, 1, 2, "concrete:2")                                  # insulators
    for (x0, y0, x1, y1, sag) in [(0, 20, 129, 17, 6), (130, 17, 320, 26, 10), (0, 28, 129, 22, 5)]:
        for i in range(0, 61):
            t = i / 60
            d.px(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)), "night:1")
    d.rect(189, 100, 1, STREET - 100, "concrete:1")
    d.rect(150, 116, 8, 10, "concrete:1")
    d.rect(150, 116, 8, 1, "snow:2")
    d.rect(64, 112, 20, 14, "coat2:0")
    d.rect(64, 112, 20, 1, "coat2:2")
    d.rect(63, 110, 22, 2, "coat2:1")
    d.rect(63, 109, 22, 1, "snow:3")
    for k in range(66, 84, 4):
        d.rect(k, 114, 1, 10, "coat2:1")
    dt.trash_bags(d, 86, STREET + 1, n=3, seed=2)
    dt.bicycle(d, 146, STREET + 1)
    d.pixels([(150, STREET - 7), (151, STREET - 7), (155, STREET - 8)], "snow:3")
    dt.newspaper_box(d, 194, STREET + 1)
    d.rect(104, 118, 18, 2, "brick:1")
    d.rect(104, 114, 18, 1, "brick:1")
    d.rect(104, 113, 18, 1, "snow:3")
    d.rect(105, 120, 1, 6, "night:0")
    d.rect(120, 120, 1, 6, "night:0")

    # ---- pedestrians
    d.layer("people")
    foot_shadow = []
    cast = [  # x, kind, coat, hat, scarf, skin, facing, passing, umbrella, stretch
        (40, "coat", "coat3", "brick", "warm", "skin2", 1, False, True, 0),
        (62, "pack", "coat2", "night", "pink", "skin", 1, True, False, -1),
        (98, "cap", "coat4", "night", "pink", "skin2", -1, False, False, 1),
        (160, "coat", "coat", "night", "cyan", "skin", 1, True, False, -2),
        (214, "bag", "coat3", "night", "cyan", "skin2", -1, False, False, 0),
        (244, "cap", "coat", "night", "warm", "skin", 1, True, False, 0),
        (270, "pack", "night", "night", "pink", "skin2", -1, False, True, 1),
    ]
    for i, (x, kind, coat, hat, scarf, skin, facing, passing, umb, stretch) in enumerate(cast):
        rim = "haze:0" if 120 < x < 210 else ("warm:2" if x > 200 else "night:4")
        walker(d, x, STREET + 1, kind, coat, facing=facing, rim=rim, scarf=scarf, hat=hat, skin=skin,
               passing=passing, stretch=stretch, pack="brick" if i % 2 else "coat2")
        foot_shadow.append((x, STREET + 1))
        top_y = STREET + 1 - (30 + stretch)
        if umb:
            um = ellipse_mask(H, W, x + facing, top_y - 1, 10, 4) & (YY <= top_y - 1)
            d.L[um] = pal.c("night:1" if i == 0 else "pink:0")
            for k in range(-8, 9, 4):                                     # ribs
                d.px(int(x + facing + k), top_y - 2, "night:0")
            d.L[um & ~np.roll(um, 1, axis=0)] = pal.c("snow:3")
            d.rect(int(x + facing), top_y - 1, 1, 7, "night:0")
        elif i % 2 == 0:                                                   # breath in the cold air
            bx = int(x + facing * 5)
            d.pixels([(bx, top_y + 4), (bx + facing, top_y + 3), (bx + 2 * facing, top_y + 3)], "haze:2")

    # ---- sidewalk
    d.layer("sidewalk")
    sw = (YY >= STREET) & (YY < ROAD)
    d.gradient(sw, "concrete", direction=(0, 1), levels=[2, 1], dither=False)
    for x in range(0, W, 16):                                              # paving joints
        d.line(x, STREET + 1, x - 2, ROAD - 2, "concrete:0", mask=sw)
    d.rect(0, STREET, W, 1, "snow:2")
    for i, (px, pw) in enumerate([(6, 22), (100, 14), (178, 20), (286, 24)]):
        dt.dirty_snowbank(d, px, ROAD - 2, pw, seed=8 + i)
    rngs = np.random.default_rng(12)
    for _ in range(40):
        x, y = int(rngs.integers(0, W)), int(rngs.integers(STREET + 1, ROAD - 3))
        d.rect(x, y, int(rngs.integers(2, 6)), 1, "snow:0")
    for x in range(20, W - 10, 9):
        y = STREET + 3 + (x // 9) % 2
        d.rect(x, y, 2, 1, "concrete:0")
    dt.light_on_surface(d, 234, STREET + 3, 30, 4, ("warm", [0, 1]), region=sw)
    d.rect(0, ROAD - 1, W, 1, "concrete:0")
    d.ramp_step((YY >= ROAD - 3) & (YY < ROAD - 1), -1)
    for (fx, fy) in foot_shadow:
        d.ramp_step(ellipse_mask(H, W, fx, fy + 1, 6, 1) & sw, -1)
    pool = ellipse_mask(H, W, 174, STREET + 3, 16, 2.5) & sw
    d.ramp_step(pool, 1)
    d.ramp_step(ellipse_mask(H, W, 174, STREET + 3, 8, 1.5) & sw, 1)

    # ---- road
    d.layer("road")
    road = YY >= ROAD
    clumps(d, road, "asphalt", [0, 1, 2], (-1, -1), size=(1.5, 3), squash=0.4, seed=9, profile="flat", outline_gaps=False)
    dt.street_surface(d, ROAD, 168, seed=4, lane_y=158)
    for x in range(W):
        for ty in (140, 164):
            if (x * 3) % 7 < 5:
                d.px(x, ty - 1, "asphalt:2")
    d.rect(150, 152, 18, 2, "concrete:1")                                  # manhole cover
    d.rect(152, 151, 14, 4, "asphalt:0")
    d.rect(153, 152, 12, 2, "concrete:0")

    # ---- car: three-quarter view, receding toward the side street's vanishing point
    draw_car(d, pal, 34, 152)

    # ---- foreground: a figure under an umbrella, backlit by the shop (left)
    d.layer("fg_figure")
    fx, ftop = 300, 120
    fig = ellipse_mask(H, W, fx + 1, ftop + 5, 4.5, 5.5)                   # hooded head
    fig |= polygon_mask(H, W, [(fx - 8, ftop + 11), (fx + 10, ftop + 11), (fx + 12, ftop + 16),   # shoulders + coat
                               (fx + 14, H + 2), (fx - 12, H + 2), (fx - 10, ftop + 16)])
    arm = polygon_mask(H, W, [(fx - 9, ftop + 13), (fx - 5, ftop + 12), (fx - 1, ftop + 3), (fx - 4, ftop + 2)])
    fig |= arm
    d.L[fig] = pal.c("night:0")
    d.L[fig & (YY >= ftop + 9) & (YY < ftop + 12) & (XX > fx - 6)] = pal.c("pink:0")   # scarf
    for k, y in enumerate(range(ftop + 22, H, 8)):                         # coat folds
        d.line(fx - 4 + 2 * (k % 2), y, fx - 2 + 2 * (k % 2), y + 6, "night:1", mask=fig)
    d.rect(fx + 1, ftop + 16, 1, H - ftop - 16, "night:1")                 # coat opening
    edge = fig & ~np.roll(fig, 1, axis=1) & (YY < ftop + 40)
    d.L[edge] = pal.c("warm:1")                                            # rim from the shop window
    d.L[fig & ~np.roll(fig, 1, axis=1) & (YY >= ftop + 40)] = pal.c("warm:0")
    d.L[fig & ~np.roll(fig, 2, axis=1) & ~edge & (YY < ftop + 30)] = pal.c("night:2")   # soft second rim pixel
    d.rect(fx - 3, ftop + 4, 2, 4, "skin:0")                               # cheek catching the light
    d.px(fx - 3, ftop + 5, "skin:1")
    d.rect(fx - 3, ftop + 2, 2, 2, "skin:1")                               # hand on the shaft
    for (dx_, dy_) in ((-26, 2), (-17, 4), (-8, 3), (12, 2), (20, 5)):    # drips off the umbrella edge
        d.px(fx - 2 + dx_, ftop + dy_, "haze:1")
    um = np.zeros((H, W), bool)                                            # domed umbrella with scalloped edge
    for x in range(fx - 26, fx + 23):
        u = (x - (fx - 2)) / 24.5
        ytop = ftop - 3 - 9 * (1 - u * u) ** 0.7
        ybot = ftop - 1 + (1 if (x - fx) % 8 in (0, 1, 7) else 0)
        for y in range(int(ytop), int(ybot) + 1):
            if 0 <= y < H and 0 <= x < W:
                um[y, x] = True
    d.L[um] = pal.c("night:1")
    for k in (-18, -9, 0, 9, 18):                                          # ribs
        d.line(fx - 2, ftop - 12, fx - 2 + k, ftop - 1, "night:0", mask=um)
    d.L[um & (XX < fx - 2) & (YY > ftop - 6)] = pal.c("night:2")           # panel facing the light
    d.L[um & ~np.roll(um, 1, axis=0)] = pal.c("snow:2")                    # snow on top
    d.L[um & ~np.roll(um, 1, axis=1)] = pal.c("warm:1")
    d.rect(fx - 2, ftop - 13, 1, 2, "night:0")                             # ferrule
    d.rect(fx - 2, ftop - 1, 1, 5, "night:1")                              # shaft to the hand

    # ---- near ground and the foreground pole
    d.layer("near")
    near = YY >= 168
    clumps(d, near, "asphalt", [1, 2, 3], (-1, -1), size=(2, 4), squash=0.5, seed=10, profile="flat", outline_gaps=False)

    d.layer("fgpole")
    d.rect(10, 0, 9, H, "night:1")
    d.rect(10, 0, 2, H, "night:2")
    d.rect(18, 0, 1, H, "night:0")
    for y in range(8, H, 14):
        d.rect(10, y, 9, 1, "night:0")
        d.px(16, y + 4, "night:3")
    for (py, pc) in [(84, "warm:1"), (96, "cyan:1"), (104, "pink:1")]:
        d.rect(11, py, 7, 8, pc)
        d.rect(12, py + 2, 5, 1, "night:0")
        d.rect(12, py + 4, 4, 1, "night:0")
        d.px(17, py + 7, "night:1")
    d.rect(10, 120, 9, 1, "snow:3")
    return d


LOOK = dict(
    fog_color=(0.42, 0.48, 0.55), fog_density=0.6, fog_ground=0.18, ground_y=STREET,
    bloom=0.45, bloom_threshold=0.78, rays=0.22, reflect_from_y=ROAD, reflect_strength=0.9,
    reflect_smear=6.0, wet_depths=(0.2, 0.02), focus_depth=0.42, dof=3.8, near_blur=7.0, snow=140, snow_size=0.8, exposure=0.82,
    shadows=(0.02, 0.06, 0.08), highlights=(1.08, 0.97, 0.86), contrast=1.22, vignette=0.45, grain=0.015, seed=2,
)


def lights():
    return [
        Light(173, 90, (0.75, 0.82, 0.95), radius=50, intensity=0.36),  # backlit haze down the side street
        Light(234, 112, (1.0, 0.7, 0.35), radius=38, intensity=0.55),   # shop window
        Light(172, 53, (1.0, 0.75, 0.4), radius=16, intensity=0.6),     # street lamp
        Light(234, 88, (1.0, 0.8, 0.5), radius=22, intensity=0.4),      # channel letters
        Light(310, 64, (1.0, 0.35, 0.55), radius=20, intensity=0.5),    # pink blade sign
        Light(286, 90, (1.0, 0.35, 0.55), radius=12, intensity=0.35),   # arrow
        Light(138, 110, (1.0, 0.7, 0.4), radius=22, intensity=0.45),    # left doorway
        Light(109, 90, (0.4, 0.9, 1.0), radius=15, intensity=0.38),     # lotto box
        Light(174, 126, (1.0, 0.75, 0.45), radius=14, intensity=0.25),  # lamp pool on the sidewalk
        Light(94, 143, (1.0, 0.92, 0.75), radius=26, intensity=0.55),   # car headlight
        Light(35, 144, (1.0, 0.25, 0.35), radius=8, intensity=0.4),     # tail light
        Light(100, 39, (1.0, 0.8, 0.55), radius=40, intensity=0.18),    # train windows
        Light(170, 41, (1.0, 0.9, 0.7), radius=10, intensity=0.35),     # train headlight
    ]


def cinematic(d=None, **over):
    d = d or build()
    return render_cinematic(d, DEPTHS, Look(lights=lights(), **{**LOOK, **over}))


def extra(outdir):
    cinematic().save(Path(outdir) / "cinematic.png")


def parallax(outdir, frames=72, fps=24):
    """Parallax layer PNGs plus an animated camera drift (MP4)."""
    out = Path(outdir)
    d = build()
    layer_stack(d, DEPTHS, PARALLAX_GROUPS, out / "parallax_layers")
    return render_parallax(d, DEPTHS, Look(lights=lights(), **LOOK), out / "parallax.mp4", frames=frames, fps=fps)

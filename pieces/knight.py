import numpy as np

from pixelforge import Doc
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Chibi knight sprite",
    "size": "32x32",
    "style": "modern game sprite, sel-out outline, 3-4 tone shading, top-left light",
    "setting": "fantasy RPG character, transparent background",
}


def _map():
    g = [["."] * 32 for _ in range(32)]

    def put(ch, cells):
        for x, y in cells:
            g[y][x] = ch

    def span(ch, y, x0, x1):
        put(ch, [(x, y) for x in range(x0, x1 + 1)])

    # plume sweeping back
    for y, (a, b) in {1: (13, 14), 2: (12, 15), 3: (13, 16), 4: (14, 16)}.items():
        span("p", y, a, b)
    # helmet
    for y, (a, b) in {5: (12, 19), 6: (11, 20), 7: (10, 21), 8: (10, 21), 9: (10, 21), 10: (10, 21),
                      11: (10, 21), 12: (10, 21), 13: (11, 20), 14: (12, 19)}.items():
        span("h", y, a, b)
    span("v", 10, 11, 20)                       # visor slit
    span("v", 11, 14, 17)
    span("v", 12, 15, 16)
    span("n", 14, 13, 18)                       # gorget ring
    # torso + tabard + belt
    for y in range(15, 23):
        span("a", y, 12, 19)
    for y in range(16, 25):
        span("T", y, 14, 17)
    span("b", 21, 12, 19)
    span("g", 21, 15, 16)                       # buckle
    span("g", 15, 14, 17)                       # collar trim
    # pauldrons
    for y, (a, b) in {15: (10, 13), 16: (10, 13), 17: (11, 12)}.items():
        span("P", y, a, b)
    for y, (a, b) in {15: (18, 21), 16: (18, 21), 17: (19, 20)}.items():
        span("Q", y, a, b)
    # sword arm -> gauntlet around the grip
    for y, (a, b) in {16: (21, 23), 17: (21, 24), 18: (22, 24)}.items():
        span("r", y, a, b)
    for y in (17, 18):
        span("f", y, 25, 28)
    # sword: blade, guard, visible grip, pommel
    for y in range(3, 16):
        put("s", [(26, y)])
        put("t", [(27, y)])
    put("s", [(26, 2)])
    span("x", 16, 24, 29)
    span("G", 19, 26, 27)
    span("x", 20, 26, 27)
    # legs (separate) + knee plates + boots
    for y in range(23, 28):
        span("l", y, 12, 14)
        span("l", y, 17, 19)
    span("K", 25, 12, 14)
    span("K", 25, 17, 19)
    for y in (28, 29):
        span("k", y, 11, 14)
        span("k", y, 17, 20)
    # kite shield
    for y, (a, b) in {15: (5, 10), 16: (4, 11), 17: (4, 11), 18: (4, 11), 19: (4, 11), 20: (4, 11),
                      21: (5, 10), 22: (6, 9), 23: (7, 8)}.items():
        span("w", y, a, b)
    for y in range(16, 22):
        span("c", y, 7, 8)
    span("c", 18, 5, 10)
    return "\n".join("".join(r) for r in g)


MAP = _map()
STEEL = {"ramp": "stone"}


def build():
    d = Doc(32, 32, PRESETS["dusk"]())
    d.layer("char")
    d.paint_regions(0, 0, MAP, {
        "p": {"ramp": "red", "levels": [1, 2, 3, 4], "profile": "cylinder_y"},
        "h": {**STEEL, "levels": [0, 1, 2, 3, 4], "profile": "dome", "shares": [0.12, 0.25, 0.3, 0.23, 0.1], "light": (-1.6, -1.2)},
        "v": "ink:0",
        "n": "stone:1",
        "a": {**STEEL, "levels": [1, 2, 3, 4], "profile": "cylinder_y", "shares": [0.25, 0.35, 0.3, 0.1]},
        "T": {"ramp": "red", "levels": [1, 2, 3], "profile": "cylinder_y"},
        "b": "wood:1",
        "g": {"ramp": "gold", "levels": [2, 3, 4], "profile": "cylinder_x"},
        "P": {**STEEL, "levels": [2, 3, 4], "profile": "dome"},
        "Q": {**STEEL, "levels": [1, 2, 3], "profile": "dome"},
        "r": {**STEEL, "levels": [1, 2, 3], "profile": "cylinder_x"},
        "f": {**STEEL, "levels": [2, 3, 4], "profile": "dome"},
        "s": "stone:4",
        "t": "stone:2",
        "x": {"ramp": "gold", "levels": [1, 2, 3], "profile": "cylinder_x"},
        "G": "wood:0",
        "l": {**STEEL, "levels": [1, 2, 3], "profile": "cylinder_y"},
        "K": "stone:4",
        "k": {"ramp": "wood", "levels": [0, 1, 2], "profile": "cylinder_y"},
        "w": {"ramp": "sky", "levels": [1, 2, 3], "profile": "bevel"},
        "c": {"ramp": "gold", "levels": [2, 3], "profile": "bevel"},
    })
    # hand pass: visor eye glints, helmet specular, tabard emblem, shield rim
    d.pixels([(13, 10), (18, 10)], "gold:4")
    d.pixels([(13, 6), (14, 6), (12, 7)], "stone:4")
    d.pixels([(15, 18), (16, 18), (15, 19)], "gold:3")
    d.pixels([(5, 16), (4, 17), (4, 18)], "sky:4")
    d.pixels([(15, 23), (16, 23)], "red:1")              # tabard fold
    # legs: plate seams + specular on the lit side
    d.pixels([(12, 23), (12, 24), (17, 23), (17, 24), (12, 27), (17, 27)], "stone:4")
    d.pixels([(14, 26), (19, 26), (13, 26), (18, 26)], "stone:1")
    # fist on the grip: lit knuckles over a darker palm
    d.pixels([(25, 17), (26, 17), (27, 17)], "stone:4")
    d.pixels([(25, 18), (26, 18), (27, 18), (28, 18)], "stone:2")
    d.pixels([(28, 17)], "stone:3")
    d.outline(color="auto")
    hand_pass(d)
    return d


HELMET = {  # polished metal: hot highlight top-left, sharp dark reflection band, bounce light low right
    5: (11, "uxxwwvvvut"),
    6: (10, "uxxxwwvvvuut"),
    7: (9, "uxxxwvvvuuuutt"),
    8: (9, "uxwvuutttttutt"),
    9: (9, "uvuttttuuvvwtt"),
    10: (9, "uw00i0000i00tt"),
    11: (9, "uxwv000000vwut"),
    12: (9, "uwvvvu00uvvutt"),
    13: (10, "uvvvvuuvuttt"),
}
LEGS = {  # greaves: lit left edges, knee plates, a dark plate break
    23: (11, "uxvtbauwvt"),
    24: (11, "uxvt..uwvt"),
    25: (11, "uxxt..uxwt"),
    26: (11, "tuut..tuut"),
    27: (11, "uxvt..uwvt"),
}


TORSO = {  # plume curl + torso plates lit from the top-left, arm feeding the fist
    0: (13, "a9"),
    1: (12, "adc9"),
    2: (11, "acdcb9"),
    3: (12, "acbb99"),
    4: (14, "ba9"),
    15: (11, "uxwghhgvwxwvt"),
    16: (11, "uxwcbbauxwvvu"),
    17: (11, "uwvcbbauvwwvv"),
    18: (11, "uvvbhhatuvvvu"),
    19: (11, "uvubhaaut...."),
    20: (11, "uuubbaaut"),
}


GRIP = {  # gauntlet wrapped around the grip between guard and pommel
    16: (24, "ehhhgge"),
    17: (21, "vvvuuxxwvt."),
    18: (21, "uvuuwvvvut."),
    19: (24, "tuuut"),
    20: (25, "ehge"),
    21: (26, "ee"),
}


def hand_pass(d):
    """Pixel-level edits from the judge's located fixes (round 7)."""
    for y, (x0, px) in {**HELMET, **LEGS, **TORSO, **GRIP}.items():
        d.patch(x0, y, px)
    # shield: swap the sky ramp for one whose shadows shift toward the armour's blue-grey
    d.pal.add_ramp("shield", ["#232838", "#34476a", "#4a6f99", "#7ba2c4", "#c2dcec"])
    a = d.L
    for lv in range(5):
        src, dst = d.pal.c(f"sky:{lv}"), d.pal.c(f"shield:{lv}")
        a[(a == src)] = dst
    # shield rim: lit top-left edge, darker right edge (same light as the helmet)
    for x in range(5, 10):
        a[15, x] = d.pal.c("shield:3")
    for y in range(16, 21):
        a[y, 4] = d.pal.c("shield:3")
        a[y, 10] = d.pal.c("shield:1")
    # contact shadow under the boots anchors the figure
    sh = d.pal.c("ink:1")
    for y, (x0, x1) in {30: (9, 22)}.items():          # one row, inside the canvas
        for x in range(x0, x1 + 1):
            if a[y, x] == 0:
                a[y, x] = sh


def IGNORE(d):
    m = np.zeros((d.h, d.w), bool)
    for x, y in [(13, 10), (18, 10)]:
        m[y, x] = True
    return m

import numpy as np

from pixelforge import Doc
from pixelforge.canvas import ellipse_mask, polygon_mask
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "RPG item icons 16x16",
    "size": "4 icons at 16x16 (76x20 sheet)",
    "style": "clean inventory icons, sel-out outline, strong silhouette, top-left light",
    "setting": "fantasy loot: potion, gem, coins, mushroom",
}
LIGHT = (-1, -1)
GLINTS = []


def build():
    d = Doc(76, 20, PRESETS["dusk"]())
    H, W = d.h, d.w
    YY, XX = np.mgrid[0:H, 0:W]

    def M(fn):
        return fn

    # ---- potion
    ox, oy = 2, 2
    d.layer("potion")
    body = ellipse_mask(H, W, ox + 7.5, oy + 10, 5, 4)
    neck = (XX >= ox + 6) & (XX <= ox + 9) & (YY >= oy + 3) & (YY <= oy + 6)
    cork = (XX >= ox + 5) & (XX <= ox + 10) & (YY >= oy + 1) & (YY <= oy + 2)
    liquid = body & (YY >= oy + 9)
    glass = (body | neck) & ~liquid
    d.shade(glass, "sky", LIGHT, [2, 3], "dome")
    d.shade(liquid, "red", LIGHT, [1, 2, 3], "dome")
    d.apply_mask(((YY == oy + 9) & liquid), "red:4")                   # meniscus
    d.shade(cork, "wood", LIGHT, [1, 2, 3], "cylinder_x")
    d.pixels([(ox + 4, oy + 10), (ox + 4, oy + 11)], "red:4")       # glint on liquid
    d.pixels([(ox + 5, oy + 6), (ox + 5, oy + 7)], "sky:4")           # glint on glass
    d.pixels([(ox + 9, oy + 12), (ox + 10, oy + 11)], "red:3")        # bubbles
    d.outline(color="auto")

    # ---- gem
    ox = 20
    d.layer("gem")
    pts = [(ox + 7.5, oy + 1), (ox + 13, oy + 6), (ox + 7.5, oy + 14), (ox + 2, oy + 6)]
    gem = polygon_mask(H, W, pts)
    top = gem & (YY <= oy + 6)
    left = gem & (YY > oy + 6) & (XX <= ox + 7)
    right = gem & (YY > oy + 6) & (XX > ox + 7)
    table = gem & (YY <= oy + 4) & (abs(XX - (ox + 7.5)) <= 2.5)
    d.apply_mask(top & (XX <= ox + 7), "sky:3")
    d.apply_mask(top & (XX > ox + 7), "sky:2")
    d.apply_mask(table, "sky:4")
    d.apply_mask(left & (XX <= ox + 5), "sky:2")
    d.apply_mask(left & (XX > ox + 5), "sky:3")
    d.apply_mask(right & (XX <= ox + 10), "sky:1")
    d.apply_mask(right & (XX > ox + 10), "sky:0")
    d.line(ox + 3, oy + 6, ox + 12, oy + 6, "sky:4")                    # girdle
    # sparkle: a small cross inside the outline
    d.pixels([(ox + 6, oy + 3), (ox + 5, oy + 4), (ox + 7, oy + 4), (ox + 6, oy + 5)], "sky:4")
    d.px(ox + 6, oy + 4, "stone:4")
    d.outline(color="auto")

    # ---- coin stack + one upright coin
    ox = 38
    d.layer("coins")
    for i, cyy in enumerate((oy + 10, oy + 7, oy + 4)):          # bottom coin first
        cx0 = ox + (1, 0, 1)[i]
        d.rect(cx0 + 1, cyy, 5, 1, "gold:3")
        d.rect(cx0, cyy + 1, 7, 1, "gold:3")
        d.pixels([(cx0 + 1, cyy + 1), (cx0 + 2, cyy + 1)], "gold:4")
        d.rect(cx0, cyy + 2, 7, 1, "gold:2")
        d.rect(cx0, cyy + 3, 7, 1, "gold:1")
        d.rect(cx0 + 1, cyy + 4, 5, 1, "gold:0")
    up = ellipse_mask(H, W, ox + 13, oy + 10, 3, 4)
    d.apply_mask(ellipse_mask(H, W, ox + 14, oy + 10, 3, 4) & ~up, "gold:1")
    d.apply_mask(up, "gold:2")
    d.apply_mask(ellipse_mask(H, W, ox + 13, oy + 10, 2, 3), "gold:3")
    d.pixels([(ox + 12, oy + 8), (ox + 12, oy + 9)], "gold:4")
    d.pixels([(ox + 13, oy + 10), (ox + 14, oy + 10)], "gold:1")         # emblem
    d.outline(color="auto")

    # ---- mushroom
    ox = 56
    d.layer("shroom")
    cap = ellipse_mask(H, W, ox + 7.5, oy + 7, 6, 5) & (YY <= oy + 8)
    stem = polygon_mask(H, W, [(ox + 5, oy + 8), (ox + 10, oy + 8), (ox + 11, oy + 14), (ox + 4, oy + 14)])
    d.shade(stem, "skin", LIGHT, [1, 2, 3, 4], "cylinder_y")
    d.apply_mask(stem & (YY == oy + 9), "skin:1")                       # shadow under the cap
    d.shade(cap, "red", LIGHT, [1, 2, 3], "dome")
    d.apply_mask((YY == oy + 8) & cap, "red:0")                         # cap underside
    for x, y in [(ox + 5, oy + 4), (ox + 6, oy + 4), (ox + 5, oy + 5), (ox + 10, oy + 5), (ox + 11, oy + 5),
                 (ox + 8, oy + 3), (ox + 9, oy + 3), (ox + 3, oy + 7), (ox + 12, oy + 7)]:
        d.px(x, y, "skin:4")
    d.outline(color="auto")
    return d

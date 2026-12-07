"""16x16 seamless tileset with variants, shown in a composed platformer level.

v3: several variants per tile + edge pieces + decorations, a layered background
(sky, clouds, far mountains, misty tree line, light rays) and real tree sprites
instead of a square of tiled leaves."""
import importlib.util
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

from pixelforge import Doc
from pixelforge.anim import sheet
from pixelforge.brushes import blob, light_shafts
from pixelforge.canvas import ellipse_mask, polygon_mask
from pixelforge.materials import clumps, strands
from pixelforge.palette import make_ramp
from pixelforge.presets import PRESETS

BRIEF = {
    "title": "Forest ruin tileset in use",
    "size": "16x16 tiles, shown in a 256x144 level",
    "style": "seamless platformer tiles with variants, layered background, consistent top-left light",
    "setting": "mossy forest ruin: grass, dirt, brick, planks, water, trees",
}
T = 16
LIGHT = (-1, -1)


def _pal():
    pal = PRESETS["forest"]()
    pal.add_ramp("dirt", make_ramp(45, 5, light=(0.22, 0.62), chroma=0.07))
    pal.add_ramp("sky", ["#8ccbc2", "#aedcc6", "#d0eccb", "#eef6d6", "#fffbe8"])
    pal.add_ramp("cloud", ["#c4e2d6", "#e6f3e2", "#fdfdf4"])
    pal.add_ramp("mtn", make_ramp(200, 4, light=(0.6, 0.82), chroma=0.04, shift_dark=10))
    pal.add_ramp("hill", make_ramp(165, 4, light=(0.46, 0.74), chroma=0.06))
    pal.add_ramp("far", make_ramp(175, 4, light=(0.42, 0.64), chroma=0.03, shift_dark=8, shift_light=8))
    for k, v in PRESETS["dusk"]().ramps.items():                      # knight colours
        if k not in pal.ramps:
            pal.add_ramp(k, v)
    pal.add_ramp("shield", ["#232838", "#34476a", "#4a6f99", "#7ba2c4", "#c2dcec"])
    return pal


# ------------------------------------------------------------------ tiles
def _periodic_clumps(pal, ramp, levels, base_level, seed, r=(1.6, 2.8), n=14):
    """Clumps on a torus: every clump is stamped at its wrapped positions."""
    rng = np.random.default_rng(seed)
    big = np.full((3 * T, 3 * T), pal.c(f"{ramp}:{levels[base_level]}"), np.uint8)
    yy, xx = np.mgrid[0:3 * T, 0:3 * T]
    lx, ly = LIGHT[0] / math.hypot(*LIGHT), LIGHT[1] / math.hypot(*LIGHT)
    pts = sorted([(rng.uniform(0, T), rng.uniform(0, T), rng.uniform(*r)) for _ in range(n)], key=lambda p: p[1])
    k = len(levels)
    lut = np.array([pal.c(f"{ramp}:{levels[i]}") for i in range(k)], np.uint8)
    for (cx, cy, rr) in pts:
        L = min(k - 1, base_level + 1 + int(rng.random() < 0.3))
        for ox in (-T, 0, T):
            for oy in (-T, 0, T):
                X, Y = cx + T + ox, cy + T + oy
                sx, sy = xx - X, yy - Y
                m = (sx / (rr + .5)) ** 2 + (sy / (rr * .8 + .5)) ** 2 <= 1
                d = (sx * lx + sy * ly) / rr
                lv = np.where(d > 0.35, min(L + 1, k - 1), np.where(d < -0.45, max(L - 1, 0), L))
                big[m] = lut[lv[m]]
                under = m & ~np.roll(m, -1, axis=0) & (sy > 0)
                big[under] = lut[max(L - 2, 0)]
    return big[T:2 * T, T:2 * T].copy()


def _dirt(pal, seed):
    t = _periodic_clumps(pal, "dirt", [0, 1, 2, 3], 1, seed=seed, r=(1.2, 2.2), n=12)
    rng = np.random.default_rng(seed + 100)
    for _ in range(int(rng.integers(0, 2))):                 # embedded pebbles (sparse; big rocks placed per level)
        x, y = int(rng.integers(1, T - 3)), int(rng.integers(2, T - 3))
        t[y:y + 2, x:x + 3] = pal.c("stone:2")
        t[y, x:x + 2] = pal.c("stone:3")
        t[y + 2 if y + 2 < T else y, x:x + 3] = pal.c("dirt:0")
    if rng.random() < 0.5:                                    # a root
        x = int(rng.integers(2, T - 2))
        for y in range(0, int(rng.integers(4, 9))):
            t[y, (x + (y // 3)) % T] = pal.c("bark:1")
    return t


def _grass(pal, seed):
    t = _dirt(pal, seed + 7)
    top = _periodic_clumps(pal, "leaf", [0, 1, 2, 3, 4], 1, seed=seed, r=(1.8, 2.8), n=10)
    ph = seed * 0.7
    edge = np.array([5 + int(1.4 * math.sin(x * 2 * math.pi / T + ph) + 1.1 * math.sin(x * 4 * math.pi / T + 1 + ph))
                     for x in range(T)])
    for x in range(T):
        t[:edge[x], x] = top[:edge[x], x]
        t[edge[x], x] = pal.c("leaf:0")
        if (x + seed) % 5 == 2:
            t[edge[x] + 1, x] = pal.c("leaf:0")
    t[0, :] = np.where((np.arange(T) + seed) % 3 == 0, pal.c("leaf:4"), t[0, :])
    return t


def _bricks(pal, seed, moss=False, missing=0.0):
    rng = np.random.default_rng(seed)
    lut = [pal.c(f"stone:{l}") for l in range(5)]
    t = np.full((T, T), lut[0], np.uint8)
    bw, bh = 8, 4
    for row in range(T // bh):
        off = (bw // 2) if row % 2 else 0
        for col in range(-1, T // bw + 1):
            x0 = col * bw + off
            if rng.random() < missing:
                continue                                       # missing brick shows mortar/darkness
            L = 2 + int(rng.choice([-1, 0, 0, 1]))
            for y in range(row * bh + 1, row * bh + bh):
                for x in range(x0 + 1, x0 + bw):
                    v = L
                    if y == row * bh + 1 or x == x0 + 1:
                        v = min(L + 1, 4)
                    if y == row * bh + bh - 1 or x == x0 + bw - 1:
                        v = max(L - 1, 1)
                    t[y, x % T] = lut[v]
            if rng.random() < 0.25:                            # crack
                cx, cy = (x0 + int(rng.integers(2, bw - 2))) % T, row * bh + 1
                for k in range(3):
                    if cy + k < row * bh + bh:
                        t[cy + k, (cx + k // 2) % T] = lut[0]
    if moss:
        mtop = _periodic_clumps(pal, "moss", [0, 1, 2, 3], 1, seed=seed + 4, r=(1.2, 2.0), n=10)
        for x in range(T):
            h = 2 + (x * 7 + seed) % 4
            t[:h, x] = mtop[:h, x]
            if (x + seed) % 6 == 0:                            # moss drip
                t[h:h + 3, x] = pal.c("moss:1")
    return t


def _plank(pal):
    t = np.zeros((8, T), np.uint8)
    for y in range(8):
        for x in range(T):
            v = 3 if y == 0 else (0 if y == 7 else (1 if (x * 5 + y * 3) % 11 == 0 else 2))
            t[y, x] = pal.c(f"bark:{v}")
    t[2, 2] = t[2, 13] = pal.c("stone:3")
    t[1:7, 7] = pal.c("bark:0")                                 # plank seam
    return t


def _water(pal, phase=0):
    t = np.zeros((T, T), np.uint8)
    for y in range(T):
        for x in range(T):
            t[y, x] = pal.c(f"water:{3 if y < 2 else (2 if y < 7 else 1)}")
    for x in range(T):
        t[0, x] = pal.c("water:4") if ((x + phase) // 2) % 3 == 0 else pal.c("water:3")
        y = 5 + int(round(math.sin((x + phase) * 2 * math.pi / T) * 1.5))
        if (x + phase) % 4 != 3:
            t[y, x] = pal.c("water:2")
        y2 = 11 + int(round(math.sin((x + phase + 5) * 2 * math.pi / T)))
        if (x + phase) % 5 == 0:
            t[y2, x] = pal.c("water:2")
    return t


def tiles(pal):
    return {
        "grass": [_grass(pal, s) for s in (1, 2, 3)],
        "dirt": [_dirt(pal, s) for s in (11, 12, 13)],
        "brick": [_bricks(pal, 3), _bricks(pal, 5, missing=0.12), _bricks(pal, 8)],
        "brick_moss": [_bricks(pal, 4, moss=True), _bricks(pal, 6, moss=True, missing=0.1)],
        "plank": [_plank(pal)],
        "water": [_water(pal, 0), _water(pal, 5)],
    }


def _round_edge(tile, side, pal):
    """Grass/dirt column at a ledge: round the outer corner and close it with an outline."""
    t = tile.copy()
    cols = range(0, 3) if side == "L" else range(T - 3, T)
    for i, x in enumerate(cols):
        cut = (3 - i) if side == "L" else (i + 1)
        t[:cut, x] = 0
    return t


# ------------------------------------------------------------------ sprites
def tree(d, x, base, h, r, seed, light=LIGHT, leaf="leaf", levels=(0, 1, 2, 3, 4), bark=(0, 1, 2), bark_ramp="wood"):
    """Broadleaf tree: flared trunk with roots, two visible branches and a lumpy,
    scalloped crown made of several lobes (never a tiled block)."""
    rng = np.random.default_rng(seed)
    H, W = d.h, d.w
    top = base - h
    tw = max(4, r // 3)
    bend = rng.uniform(-2.5, 2.5)
    y_top = top + r * 0.6
    left, right = [], []
    for k in range(9):                                            # tapered, slightly curved trunk
        t = k / 8
        y = y_top + (base - y_top) * t
        cx = x + bend * math.sin(t * math.pi)
        half = tw / 2 * (0.75 + 0.25 * t) + (tw * 0.9 * (t - 0.8) / 0.2 if t > 0.8 else 0)   # root flare
        left.append((cx - half, y))
        right.append((cx + half, y))
    trunk = polygon_mask(H, W, left + right[::-1] + [left[0]][:0])
    trunk |= polygon_mask(H, W, [(x - tw * 1.6, base + 1), (x - tw * 0.4, base - 4), (x - tw * 0.2, base + 1)])  # roots
    trunk |= polygon_mask(H, W, [(x + tw * 1.7, base + 1), (x + tw * 0.4, base - 3), (x + tw * 0.2, base + 1)])
    strands(d, trunk, bark_ramp, list(bark), light, seed=seed, length=(3, 6), density=0.35)
    edge_l = trunk & ~np.roll(trunk, 1, axis=1)                   # lit left rim, dark right rim
    edge_r = trunk & ~np.roll(trunk, -1, axis=1)
    d.L[edge_l] = d.pal.c(f"{bark_ramp}:{bark[-1]}")
    d.L[edge_r] = d.pal.c(f"{bark_ramp}:{bark[0]}")
    for sgn in (-1, 1):                                         # branches under the crown
        bx0, by0 = x + sgn, top + r * 0.9 + rng.integers(-2, 3)
        bx1, by1 = x + sgn * r * 0.6, top + r * 0.45
        d.line(int(bx0), int(by0), int(bx1), int(by1), f"{bark_ramp}:{bark[1]}")
        d.line(int(bx0), int(by0) + 1, int(bx1), int(by1) + 1, f"{bark_ramp}:{bark[0]}")
    crown = np.zeros((H, W), bool)
    lobes = [(0, 0, 1.0)] + [(rng.uniform(-0.75, 0.75), rng.uniform(-0.45, 0.35), rng.uniform(0.5, 0.75)) for _ in range(4)]
    for (ox, oy, s) in lobes:
        crown |= blob(d, x + ox * r, top + r * 0.45 + oy * r, r * s, n=6, seed=seed + int(s * 100), squash=0.8)
    crown &= ~((np.mgrid[0:H, 0:W][0] > top + r * 1.25))        # flat-ish underside reveals the branches
    clumps(d, crown, leaf, list(levels), light, size=(2, 3.5), seed=seed + 3, scallop=True)
    # a few holes in the crown let the sky/branches through
    for _ in range(int(rng.integers(1, 3))):
        ys, xs = np.nonzero(crown)
        i = rng.integers(len(ys))
        hy, hx = ys[i], xs[i]
        if hy > top + r * 0.6:
            d.L[ellipse_mask(H, W, hx, hy, 1.5, 1) & crown] = d.pal.c(f"{leaf}:{levels[0]}")
    return crown | trunk


def _knight():
    spec = importlib.util.spec_from_file_location("knight", Path(__file__).with_name("knight.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def build():
    pal = _pal()
    tl = tiles(pal)
    d = Doc(256, 144, pal)
    H, W = d.h, d.w
    YY, XX = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(42)

    # --- background: sky, sun glow, clouds
    d.layer("sky").gradient(np.ones((H, W), bool), "sky", direction=(-0.45, -1), dither=False, noise=0.07, seed=1)
    d.layer("clouds")
    for (cx, cy, r, sd) in [(60, 18, 14, 1), (150, 12, 18, 2), (226, 26, 11, 3), (110, 30, 8, 4)]:
        c = blob(d, cx, cy, r, n=7, seed=sd, squash=0.45)
        c &= YY < cy + r * 0.3                                  # flat cloud bottoms
        clumps(d, c, "cloud", [0, 1, 2], LIGHT, size=(2, 3.5), squash=0.7, seed=sd, outline_gaps=False)

    # --- far mountains (two ridges, cool and pale)
    d.layer("mtn")
    for (base_y, amp, seed, lv) in [(70, 26, 5, [1, 2, 3]), (82, 18, 6, [0, 1, 2])]:
        r_ = np.random.default_rng(seed)
        ys = base_y - amp * (0.5 + 0.5 * np.sin(np.linspace(0, 6.3, W) * 1.3 + seed)) \
             - 6 * np.abs(np.sin(np.linspace(0, 20, W) + seed)) - r_.normal(0, 0.6, W)
        m = YY >= np.round(ys)[None, :]
        d.shade(m, "mtn", (-1, -0.4), lv, "cylinder_x")
        # snow-free ridge highlight on the lit flanks
        ridge = m & ~np.roll(m, 1, axis=0)
        d.L[ridge & (np.gradient(ys)[None, :] < 0)] = pal.c(f"mtn:{lv[-1]}")

    # --- misty tree line (varied silhouettes, atmospheric colours)
    d.layer("treeline")
    tl_mask = np.zeros((H, W), bool)
    x = -6
    while x < W + 6:
        r = int(rng.integers(6, 12))
        cy = 92 - int(rng.integers(0, 10))
        if rng.random() < 0.35:                                   # conifer
            pts = [(x, cy - r * 1.6), (x + r * 0.7, cy + 4), (x - r * 0.7, cy + 4)]
            tl_mask |= polygon_mask(H, W, pts)
        else:
            tl_mask |= blob(d, x, cy, r, n=5, seed=int(x) + 50, squash=0.9)
        x += int(rng.integers(7, 13))
    tl_mask |= YY >= 94
    clumps(d, tl_mask, "far", [0, 1, 2, 3], LIGHT, size=(1.6, 2.6), seed=9, scallop=False, outline_gaps=False)
    # soft rays over the background only
    rays = light_shafts(d, (YY < 100) & (XX > 30) & (XX < 200), angle=-30, width=(6, 10), gap=(26, 40), seed=3, style="bands")

    # --- big background trees (darker, behind the level)
    d.layer("bgtrees")
    tree(d, 76, 100, 62, 22, seed=21, levels=(0, 1, 2, 3), bark=(0, 1, 2))
    tree(d, 222, 92, 60, 20, seed=22, levels=(0, 1, 2, 3), bark=(0, 1, 2))
    bgt = d.L > 0
    d.ramp_step(bgt, -1)                                         # push them back

    # --- foreground trees: drawn BEHIND the ground tiles so the grass covers the trunk base
    heights = [6, 6, 6, 6, 5, 5, 8, 8, 8, 5, 6, 6, 5, 5, 5, 5]   # ground top row per column
    d.layer("trees")
    TREES = [(22, 21, 58, 31), (170, 17, 54, 32)]               # x, crown radius, height, seed
    for (tx, tr, th, sd) in TREES:
        gy = heights[tx // T] * T                               # grass surface under the tree
        tree(d, tx, gy + 2, th, tr, seed=sd)
    tree_mask = d.L > 0

    # --- level tiles
    d.layer("tiles")
    pick = lambda name: tl[name][int(rng.integers(len(tl[name])))]
    for c, hrow in enumerate(heights):
        for r in range(hrow, 9):
            if r == hrow and hrow < 8:
                t = pick("grass")
                left_lower = c > 0 and heights[c - 1] > hrow
                right_lower = c < 15 and heights[c + 1] > hrow
                if left_lower:
                    t = _round_edge(t, "L", pal)
                if right_lower:
                    t = _round_edge(t, "R", pal)
            else:
                t = pick("dirt")
            d.L[r * T:(r + 1) * T, c * T:(c + 1) * T] = np.where(t > 0, t, d.L[r * T:(r + 1) * T, c * T:(c + 1) * T])
        # exposed dirt face where a column steps down to its neighbour
    for c in (6, 7, 8):                                          # pond
        d.L[7 * T:8 * T, c * T:(c + 1) * T] = tl["water"][c % 2]
    # bridge of planks over the pond with rope posts
    by = 5 * T + 2                                                # deck level: between the two ledges
    for c in (6, 7, 8):
        d.L[by:by + 8, c * T:(c + 1) * T] = tl["plank"][0]
    d.L[by:by + 8, 6 * T - 4:6 * T] = tl["plank"][0][:, :4]       # tuck into the ledges
    d.L[by:by + 8, 9 * T:9 * T + 4] = tl["plank"][0][:, :4]
    for px in (6 * T + 1, 9 * T - 3):                             # posts
        d.rect(px, by - 9, 2, 9, "bark:1")
        d.rect(px, by - 9, 1, 9, "bark:2")
    for k in range(6 * T + 3, 9 * T - 3):                         # rope with a sag
        t = (k - 6 * T - 3) / (3 * T - 6)
        d.px(k, int(by - 8 + 4 * 4 * t * (1 - t)), "wood:2")

    # ruin on the raised right side: brick wall with an arch, moss on top, vines
    for c in (13, 14, 15):
        for r in (2, 3, 4):
            t = pick("brick_moss") if r == 2 else pick("brick")
            d.L[r * T:(r + 1) * T, c * T:(c + 1) * T] = t
    arch = ellipse_mask(H, W, 14 * T + 8, 5 * T, 9, 14) & (YY < 5 * T) & (YY > 3 * T)
    d.L[arch] = 0
    d.L[ndimage.binary_dilation(arch, iterations=1) & ~arch & (d.L > 0) & (YY < 5 * T)] = pal.c("stone:0")
    for vx in (13 * T + 3, 13 * T + 11, 15 * T + 6):              # hanging vines
        L = int(rng.integers(8, 18))
        for k in range(L):
            X = vx + int(round(math.sin(k * 0.6) * 1))
            d.px(X, 2 * T + 3 + k, "moss:2" if k % 3 else "moss:3")
            if k % 4 == 1:
                d.px(X + 1, 2 * T + 3 + k, "leaf:3")
    # earth gets darker with depth (strata), with a few big rocks and roots per level
    soil = (d.L > 0) & np.isin(d.L, [pal.c(f"dirt:{i}") for i in range(4)])
    d.ramp_step(soil & (YY >= 7 * T + 4), -1)
    d.ramp_step(soil & (YY >= 8 * T + 6) & ((XX + YY) % 2 == 0), -1)
    for (rx, ry, rw, rh) in [(20, 120, 9, 6), (178, 116, 11, 7), (236, 128, 8, 5), (70, 132, 7, 5)]:
        rk = ellipse_mask(H, W, rx, ry, rw / 2, rh / 2) & soil
        d.shade(rk, "stone", LIGHT, [1, 2, 3], "bevel")
        d.L[ndimage.binary_dilation(rk) & ~rk & soil] = pal.c("dirt:0")
    for (rx, ry, L_) in [(52, 100, 14), (200, 84, 18), (120, 132, 10)]:
        for k in range(L_):
            X = rx + int(round(math.sin(k * 0.5) * 2)) + k // 4
            if soil[ry + k, X]:
                d.px(X, ry + k, "bark:1")
                d.px(X + 1, ry + k, "bark:0")
    # shading under grass lips on exposed side faces (anchors the platforms)
    for c in range(16):
        for side, nb in (("L", c - 1), ("R", c + 1)):
            if 0 <= nb < 16 and heights[nb] > heights[c] and heights[c] < 8:
                x0 = c * T if side == "L" else (c + 1) * T - 3
                band = (XX >= x0) & (XX < x0 + 3) & (YY >= heights[c] * T + 6) & (YY < heights[nb] * T)
                d.ramp_step(band & (d.L > 0), -1)
    # pond: depth bands, waterline glints, reflection of the bridge deck
    pond = np.isin(d.L, [pal.c(f"water:{i}") for i in range(5)])
    d.ramp_step(pond & (YY >= 7 * T + 9), -1)
    deck = d.L[5 * T + 2:5 * T + 10, 6 * T:9 * T].copy()
    for j in range(deck.shape[0]):
        Y = 7 * T + 2 + j
        for i in range(deck.shape[1]):
            if pond[Y, 6 * T + i] and deck[deck.shape[0] - 1 - j, i] and (j % 2 == 0):
                d.L[Y, 6 * T + i] = pal.c("water:1")
    for x in range(6 * T, 9 * T, 5):
        d.L[7 * T, x:x + 2] = pal.c("water:4")
    # wet banks on the pit walls and foam where water meets them
    walls = (d.L > 0) & ~pond & (YY >= 5 * T + 10) & (YY < 8 * T) & \
            (((XX >= 6 * T - 3) & (XX < 6 * T)) | ((XX >= 9 * T) & (XX < 9 * T + 3)))
    d.ramp_step(walls, -1)
    d.ramp_step(walls & (YY >= 7 * T - 4), -1)
    for (fx, fy) in [(6 * T, 7 * T), (6 * T + 1, 7 * T), (6 * T, 7 * T + 1), (9 * T - 1, 7 * T), (9 * T - 2, 7 * T), (9 * T - 1, 7 * T + 1)]:
        d.L[fy, fx] = pal.c("water:4")
    # ledge outlines where tiles meet the air
    solid = d.L > 0
    rim = ndimage.binary_dilation(solid) & ~solid & ~tree_mask     # no ground outline across a trunk
    d.L[rim] = pal.c("night:1")
    # contact shadow on the grass, cast away from the light (to the right of each trunk)
    for (tx, tr, th, sd) in TREES:
        gy = heights[tx // T] * T
        sh = ellipse_mask(H, W, tx + tr * 0.35, gy + 1, tr * 0.55, 1.6) & solid
        d.ramp_step(sh, -1)


    # --- decorations on grass tops: tufts, flowers, pebbles, mushrooms
    d.layer("decor")
    tops = []
    for c, hrow in enumerate(heights):
        if hrow < 8:
            tops += [(x, hrow * T + 3) for x in range(c * T + 1, (c + 1) * T - 1)]
    for (x, y) in tops:
        rnum = rng.random()
        if rnum < 0.08:                                           # tuft
            for k, dx in enumerate((-1, 0, 1)):
                d.line(x + dx, y, x + dx * 2, y - 2 - (k == 1), "leaf:3" if dx < 1 else "leaf:2")
        elif rnum < 0.11:                                         # flower
            d.line(x, y, x, y - 3, "leaf:2")
            d.pixels([(x - 1, y - 4), (x + 1, y - 4), (x, y - 5), (x, y - 3)], "flower:1")
            d.px(x, y - 4, "gold:4")
        elif rnum < 0.125:                                        # pebble
            d.rect(x, y - 1, 3, 2, "stone:2")
            d.rect(x, y - 1, 2, 1, "stone:4")
        elif rnum < 0.135:                                        # mushroom
            d.line(x, y, x, y - 2, "skin:4")
            d.rect(x - 1, y - 4, 3, 2, "red:2")
            d.px(x - 1, y - 4, "red:3")
            d.px(x, y - 4, "skin:4")

    # grass blades growing in front of each trunk base (the tree grows out of the ground)
    for (tx, tr, th, sd) in TREES:
        gy = heights[tx // T] * T
        r_ = np.random.default_rng(sd)
        for bx in range(tx - 7, tx + 8):
            if r_.random() < 0.55:
                hgt = int(r_.integers(1, 4))
                lean = int(r_.choice([-1, 0, 1]))
                for k in range(hgt):
                    d.px(bx + (lean if k == hgt - 1 else 0), gy - k, "leaf:3" if k < hgt - 1 else "leaf:4")

    # --- the knight standing on the left grass
    k = _knight().composite()
    kpal = _knight().pal
    kp = {v: pal.c(f"{r}:{l}") for v, (r, l) in enumerate(kpal.info) if r}
    for y in range(32):
        for x in range(32):
            v = k[y, x]
            if v and 0 <= 6 * T - 31 + y < H:
                d.L[6 * T - 31 + y, 30 + x] = kp[v]
    km = np.zeros((H, W), bool)
    km[6 * T - 31:6 * T + 1, 30:62] = k[:32 - max(0, 6 * T + 1 - H), :] > 0 if False else (k > 0)
    ring = ndimage.binary_dilation(km) & ~km & (YY < 6 * T)
    d.L[ring] = pal.c("night:0")
    shadow = ellipse_mask(H, W, 46, 6 * T + 2, 12, 1.2) & ~km
    d.ramp_step(shadow & (d.L > 0), -1)
    return d


def extra(outdir):
    pal = _pal()
    tl = tiles(pal)
    docs = []
    for name in ("grass", "dirt", "brick", "brick_moss", "water"):
        for t_ in tl[name]:
            dd = Doc(T, T, pal)
            dd.L[:] = t_
            docs.append(dd)
    sh = sheet(docs, gap=1)
    from pixelforge.views import render
    render(sh, 1, checker=False).save(Path(outdir) / "tiles_1x.png")
    render(sh, 6, checker=True).save(Path(outdir) / "tiles_6x.png")
    big = Doc(T * 6, T * 2, pal)                                  # seam check: random variants side by side
    rng = np.random.default_rng(0)
    for i in range(6):
        big.L[0:T, i * T:(i + 1) * T] = tl["grass"][rng.integers(3)]
        big.L[T:2 * T, i * T:(i + 1) * T] = tl["dirt"][rng.integers(3)]
    render(big, 6, checker=False).save(Path(outdir) / "seam_check.png")

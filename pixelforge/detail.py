"""Detail passes for realism: wear, snow, windows, interiors, street surface, clutter.

Realistic scenes are dense with small, believable detail: grime where rain
runs, damp at the base of walls, snow on every upward ledge, life behind the
windows, marks on the road, and things left on the pavement. Each pass works on
the active layer and takes colours as 'ramp:level'.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from .canvas import BAYER4, ellipse_mask


def _grid(d):
    return np.mgrid[0:d.h, 0:d.w]


# ---------------------------------------------------------------- weathering
def weathering(d, mask, seed=0, streak_from=None, soot=0.06, damp_rows=6, damp_from=None):
    """Grime that follows physics: dark streaks running down from ledges/sills
    (`streak_from` = mask of edges water drips from), a damp darker band at the
    base (`damp_from` = y of the ground), and clustered soot patches."""
    rng = np.random.default_rng(seed)
    YY, XX = _grid(d)
    if streak_from is not None:
        ys, xs = np.nonzero(streak_from)
        for i in rng.choice(len(ys), size=min(len(ys), int(len(ys) * 0.35)), replace=False):
            x, y = xs[i], ys[i]
            L = int(rng.integers(4, 16))
            for k in range(1, L):
                if 0 <= y + k < d.h and mask[y + k, x] and rng.random() > k / (L + 2):
                    d.L[y + k, x] = d.pal.step(int(d.L[y + k, x]), -1)
    if damp_from is not None:
        band = mask & (YY >= damp_from - damp_rows) & (YY < damp_from)
        t = (YY - (damp_from - damp_rows)) / max(damp_rows, 1)
        sel = band & (BAYER4[YY % 4, XX % 4] < t)
        for (y, x) in zip(*np.nonzero(sel)):
            d.L[y, x] = d.pal.step(int(d.L[y, x]), -1)
    if soot:
        n = ndimage.gaussian_filter(rng.random(mask.shape), 2.5)
        patch = mask & (n > np.quantile(n[mask], 1 - soot)) if mask.any() else mask
        for (y, x) in zip(*np.nonzero(patch)):
            d.L[y, x] = d.pal.step(int(d.L[y, x]), -1)


def snow_caps(d, solid, color="snow:3", shade="snow:1", depth=2, seed=0, skip=None):
    """Snow on every upward-facing edge of `solid`: a lit top row and a shaded
    lip, with irregular thickness and the odd drip."""
    rng = np.random.default_rng(seed)
    top = solid & ~np.roll(solid, 1, axis=0)
    top[0, :] = False
    if skip is not None:
        top &= ~skip
    ys, xs = np.nonzero(top)
    for y, x in zip(ys, xs):
        h = int(rng.integers(1, depth + 1))
        for k in range(h):
            if y - k - 1 >= 0 and not solid[y - k - 1, x]:
                d.L[y - k - 1, x] = d.pal.c(color if k == h - 1 else shade)
        d.L[y, x] = d.pal.c(shade)


# ---------------------------------------------------------------- windows
def window(d, x, y, w, h, lit=False, frame="concrete:3", glass_dark="night:0", warm="warm",
           curtains=False, figure=False, blinds=False, mullion=True, sill="concrete:2", seed=0, arch=False):
    """A believable window: frame, mullions, sill; dark glass with a cool sky
    reflection, or a lit interior with gradient, curtains, blinds or a figure."""
    rng = np.random.default_rng(seed)
    YY, XX = _grid(d)
    glass = (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)
    if arch:
        glass |= ellipse_mask(d.h, d.w, x + (w - 1) / 2, y, (w - 1) / 2, max(2, w / 3)) & (YY < y + 1)
    if lit:
        d.gradient(glass, warm, direction=(0, 1), levels=[3, 2, 1], dither=False)
        if blinds:
            for yy in range(y, y + h, 2):
                d.L[yy, x:x + w][glass[yy, x:x + w]] = d.pal.c(f"{warm}:1")
        if curtains:
            cw = max(1, w // 4)
            for xx in list(range(x, x + cw)) + list(range(x + w - cw, x + w)):
                col = glass[:, xx]
                d.L[col, xx] = d.pal.c(f"{warm}:0" if xx % 2 else f"{warm}:1")
        if figure:
            fx = x + w // 2 + int(rng.integers(-1, 2))
            fig = ellipse_mask(d.h, d.w, fx, y + h * 0.45, 1.3, 1.6) | \
                ((XX >= fx - 2) & (XX <= fx + 2) & (YY >= y + h * 0.45 + 1) & (YY < y + h))
            d.L[fig & glass] = d.pal.c("night:1")
    else:
        d.apply_mask(glass, glass_dark)
        # cool reflection: a diagonal glint across the upper glass
        for k in range(min(w, h)):
            gx, gy = x + 1 + k, y + 1 + k // 2
            if glass[gy, gx] if (0 <= gy < d.h and 0 <= gx < d.w) else False:
                d.L[gy, gx] = d.pal.c("night:2")
    if mullion:
        mx = x + w // 2
        d.L[glass & (XX == mx)] = d.pal.c(frame)
        if h > 6:
            d.L[glass & (YY == y + h // 2)] = d.pal.c(frame)
    ring = ndimage.binary_dilation(glass) & ~glass
    d.L[ring] = d.pal.c(frame)
    d.rect(x - 1, y + h + 1, w + 2, 1, sill)
    return glass


# ---------------------------------------------------------------- shop interior
def shop_interior(d, x, y, w, h, seed=0, items=("pink:1", "cyan:1", "warm:3", "coat:2", "snow:3", "coat2:2")):
    """Lit interior: warm gradient, shelves stacked with small varied goods,
    hanging lamps, a counter and a figure behind it, condensation at the base."""
    rng = np.random.default_rng(seed)
    YY, XX = _grid(d)
    box = (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)
    d.gradient(box, "warm", direction=(0, 1), levels=[3, 2, 1], dither=False)
    for sy in range(y + 4, y + h - 6, 5):
        d.rect(x + 1, sy, w - 2, 1, "warm:0")
        xx = x + 2
        while xx < x + w - 3:
            iw = int(rng.integers(1, 3))
            ih = int(rng.integers(2, 4))
            d.rect(xx, sy - ih, iw, ih, items[int(rng.integers(len(items)))])
            xx += iw + int(rng.integers(0, 2))
    for lx in range(x + 6, x + w - 4, 14):                 # hanging lamps
        d.rect(lx, y, 1, 2, "night:0")
        d.rect(lx - 1, y + 2, 3, 1, "warm:4")
    cy = y + h - 6                                           # counter + figure
    d.rect(x + 2, cy, w // 2, 6, "night:1")
    d.rect(x + 2, cy, w // 2, 1, "warm:2")
    fx = x + w // 3
    d.L[ellipse_mask(d.h, d.w, fx, cy - 6, 1.5, 1.8)] = d.pal.c("night:1")
    d.rect(fx - 2, cy - 4, 5, 4, "night:1")
    cond = box & (YY >= y + h - 3) & ((XX + YY) % 2 == 0)    # condensation
    d.apply_mask(cond, "warm:4")


# ---------------------------------------------------------------- street surface
def street_surface(d, y0, y1, seed=0, lane_y=None, ramp="asphalt"):
    """Road detail: tyre slush tracks, a dashed lane line, cracks, a manhole."""
    rng = np.random.default_rng(seed)
    YY, XX = _grid(d)
    for ty in (y0 + (y1 - y0) // 4, y0 + (y1 - y0) // 2):  # slush tracks
        for x in range(d.w):
            yy = ty + int(round(np.sin(x * 0.05 + ty) * 1))
            if rng.random() < 0.85:
                d.L[yy, x] = d.pal.c(f"{ramp}:0")
                d.L[yy + 1, x] = d.pal.c(f"{ramp}:0") if rng.random() < 0.5 else d.L[yy + 1, x]
    if lane_y is not None:
        for x in range(4, d.w, 22):
            d.rect(x, lane_y, 12, 1, "snow:0")
    for _ in range(6):                                       # cracks
        x, y = int(rng.integers(0, d.w)), int(rng.integers(y0 + 2, y1))
        for k in range(int(rng.integers(4, 10))):
            x += int(rng.choice([-1, 0, 1, 1]))
            y += int(rng.choice([0, 0, 1]))
            if 0 <= x < d.w and y0 <= y < y1:
                d.L[y, x] = d.pal.c(f"{ramp}:0")
    mx, my = int(d.w * 0.62), y0 + (y1 - y0) // 3          # manhole
    mh = ellipse_mask(d.h, d.w, mx, my, 6, 1.5)
    d.apply_mask(mh, f"{ramp}:2")
    d.L[mh & ((XX + YY) % 2 == 0)] = d.pal.c(f"{ramp}:1")


def dirty_snowbank(d, x, y, w, seed=0):
    """Plowed snow at the curb: clean top, grey slushy base."""
    from .materials import clumps
    YY, XX = _grid(d)
    bank = ellipse_mask(d.h, d.w, x + w / 2, y, w / 2, 3) & (YY <= y + 1)
    clumps(d, bank, "snow", [0, 1, 2, 3], (-1, -1), size=(1.5, 2.5), seed=seed, outline_gaps=False)
    d.L[bank & (YY >= y)] = d.pal.c("concrete:2")


# ---------------------------------------------------------------- clutter
def trash_bags(d, x, y, n=3, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        bx = x + i * 4 + int(rng.integers(-1, 2))
        r = rng.uniform(2.2, 3.2)
        m = ellipse_mask(d.h, d.w, bx, y - r, r, r * 0.85)
        d.shade(m, "night", (-1, -1), [0, 1, 2], "dome")
        d.px(int(bx), int(y - 2 * r), "night:0")


def bicycle(d, x, y, color="cyan:1"):
    for cx in (x, x + 9):
        ring = ellipse_mask(d.h, d.w, cx, y - 3, 3, 3) & ~ellipse_mask(d.h, d.w, cx, y - 3, 2, 2)
        d.apply_mask(ring, "night:0")
    d.line(x, y - 3, x + 4, y - 7, color)
    d.line(x + 4, y - 7, x + 9, y - 3, color)
    d.line(x + 4, y - 7, x + 7, y - 7, color)
    d.line(x + 3, y - 8, x + 5, y - 8, "night:0")
    d.line(x + 8, y - 9, x + 9, y - 3, color)


def newspaper_box(d, x, y, color="coat:2"):
    d.rect(x, y - 9, 6, 9, color)
    d.rect(x + 1, y - 8, 4, 3, "snow:1")
    d.rect(x, y - 10, 6, 1, "snow:3")
    d.rect(x + 1, y, 1, 1, "night:0")


def light_on_surface(d, cx, cy, rx, ry, tint, region=None, steps=1):
    """Coloured light landing on a surface (neon on brick, window light on
    snow). Solid zones, no dither: the core takes the light's colour at a
    matching value, the rim only steps one tone lighter on its own ramp."""
    YY, XX = _grid(d)
    base = (d.L > 0) if region is None else (region & (d.L > 0))
    dist = ((XX - cx) / max(rx, 1)) ** 2 + ((YY - cy) / max(ry, 1)) ** 2
    core = base & (dist <= 0.45)
    rim = base & (dist > 0.45) & (dist <= 1.0)
    tr, tl = tint
    for (y, x) in zip(*np.nonzero(core)):
        name, lvl = d.pal.info[int(d.L[y, x])]
        n = len(d.pal.ramps[name])
        frac = lvl / max(n - 1, 1)
        d.L[y, x] = d.pal.c(f"{tr}:{tl[min(len(tl) - 1, int(frac * len(tl)))]}")
    for (y, x) in zip(*np.nonzero(rim)):
        d.L[y, x] = d.pal.step(int(d.L[y, x]), steps)


# ---------------------------------------------------------------- brick wall
def brick_wall(d, mask, ramp="brick", alt="brick2", mortar="concrete:1", joint="concrete:0",
               deep="night:0", seed=0, brick=(7, 3), x0=0, y0=0, wear=1.0, patch=None,
               salt="haze:0", salt_from=None, salt_rows=10, cracks=2, levels=(1, 2, 3)):
    """A realistic, worn running-bond brick wall in `mask`.

    Each brick gets its own tone (mostly `ramp`, some from `alt`, a few burnt
    ones), a lit top edge, a shaded bottom edge and a speck or two of texture.
    Then wear is added: chipped corners, spalled faces, eroded joints, the odd
    missing brick, stepped cracks along the joints, salt bloom
    (efflorescence) rising from `salt_from` (a y) and an optional repair
    `patch` (x, y, w, h) of newer, more even brick.

    Returns a mask of brick faces (no mortar), useful for light and grime passes."""
    rng = np.random.default_rng(seed)
    bw, bh = brick
    cw, chh = bw + 1, bh + 1
    YY, XX = _grid(d)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return np.zeros_like(mask)
    top, bot, left, right = ys.min(), ys.max(), xs.min(), xs.max()
    pal = d.pal
    out = np.zeros_like(mask)
    nmax = len(pal.ramps[ramp]) - 1
    namax = len(pal.ramps[alt]) - 1 if alt in pal.ramps else nmax

    def put(x, y, c):
        if top <= y <= bot and left <= x <= right and mask[y, x]:
            d.L[y, x] = pal.c(c)
            return True
        return False

    def inpatch(x, y):
        if patch is None:
            return False
        px, py, pw, ph = patch
        return px <= x < px + pw and py <= y < py + ph

    # mortar everywhere first
    d.L[mask] = pal.c(mortar)
    course = 0
    for cy in range(top - ((top - y0) % chh), bot + 1, chh):
        off = (cw // 2) if (course % 2) else 0
        course += 1
        for cx in range(left - ((left - x0 - off) % cw) - cw, right + 1, cw):
            fresh = inpatch(cx + 3, cy + 1)
            r = rng.random()
            if fresh:
                rp, L = ramp, int(rng.choice([3, 4]))
            elif r < 0.78:
                rp, L = ramp, int(rng.choice(levels, p=[0.25, 0.5, 0.25] if len(levels) == 3 else None))
            elif r < 0.95 and alt in pal.ramps:
                rp, L = alt, int(rng.choice([1, 2, 3]))
            else:
                rp, L = ramp, 0
            top_n = min((nmax if rp == ramp else namax), L + 1)
            low_n = max(0, L - 1)
            missing = (not fresh) and rng.random() < 0.006 * wear
            for j in range(bh):
                for i in range(bw):
                    x, y = cx + i, cy + j
                    if missing:
                        c = deep if j < bh - 1 else f"{rp}:{low_n}"
                    elif j == 0 and i < bw - 1:
                        c = f"{rp}:{top_n}"
                    elif j == bh - 1 and (i > 0 or rng.random() < 0.5):
                        c = f"{rp}:{low_n}" if rng.random() < 0.75 else f"{rp}:{L}"
                    elif i == bw - 1:
                        c = f"{rp}:{low_n}"
                    else:
                        c = f"{rp}:{L}"
                    if put(x, y, c) and not missing:
                        out[y, x] = True
            if missing or fresh:
                if fresh:
                    for i in range(bw + 1):
                        put(cx + i, cy + bh, "concrete:2")
                continue
            # texture specks
            for _ in range(int(rng.integers(0, 3))):
                put(cx + int(rng.integers(1, bw - 1)), cy + 1, f"{rp}:{rng.choice([low_n, top_n])}")
            # chipped corner
            if rng.random() < 0.16 * wear:
                ci, cj = rng.choice([0, bw - 1]), rng.choice([0, bh - 1])
                put(cx + ci, cy + cj, joint)
            # spalled face: a recessed scar with a lit lower lip
            if rng.random() < 0.05 * wear:
                sx = cx + int(rng.integers(0, bw - 3))
                for i in range(int(rng.integers(2, 4))):
                    put(sx + i, cy, f"{rp}:{max(0, L - 2)}")
                    put(sx + i, cy + 1, f"{rp}:{low_n}")
            # eroded joint: the mortar below has washed out to a dark gap
            if rng.random() < 0.18 * wear:
                for i in range(int(rng.integers(2, cw))):
                    put(cx + i, cy + bh, joint)
        # vertical joints are a touch darker than bed joints
    vj = mask & ~out & (np.roll(out, 1, axis=0) | np.roll(out, -1, axis=0)) & np.roll(out, 1, axis=1) & np.roll(out, -1, axis=1)
    d.L[vj & (d.L == pal.c(mortar))] = pal.c(joint)

    # stepped cracks following the joints
    for _ in range(int(cracks)):
        x = int(rng.integers(left + 10, right - 10))
        y = int(rng.integers(top + 4, max(top + 5, (top + bot) // 2)))
        for _ in range(int(rng.integers(3, 7))):
            for k in range(int(rng.integers(1, 4))):
                put(x + k, y, deep)
            x += int(rng.integers(1, 4))
            for k in range(chh):
                put(x, y + k, deep)
            y += chh
    # salt bloom rising from the ground / under sills: pale specks thinning upward
    if salt_from is not None:
        rows = (YY <= salt_from) & (YY > salt_from - salt_rows)
        p = 1 - (salt_from - YY) / max(1, salt_rows)
        n = ndimage.gaussian_filter(rng.random(mask.shape), 1.0)
        n = (n - n.min()) / (np.ptp(n) + 1e-6)
        speck = rng.random(mask.shape) < 0.45
        bloom = mask & rows & (n * p > 0.42) & speck
        d.L[bloom] = pal.c(salt)
    return out

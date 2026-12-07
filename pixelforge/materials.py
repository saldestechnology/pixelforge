"""Material textures that follow form: the main gap against reference art.

Every material is built from shaped clusters lit by the same light direction:
- clumps: foliage, moss, bushes, coral heads, clouds (scalloped, lit tops, dark gaps)
- blocks: cut stone, bricks, carved walls (bevelled blocks, mortar, chips, cracks)
- strands: bark, wood grain, hair, kelp (directional streaks)
Plus light interaction: light_spill, rim_light, cast_shadow.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from .canvas import BAYER4, ellipse_mask


def _unit(v):
    n = math.hypot(*v) or 1.0
    return v[0] / n, v[1] / n


def _lut(doc, ramp, levels):
    return np.array([doc.pal.c(f"{ramp}:{l}") for l in levels], np.uint8)


def _form_level(doc, mask, light, k, profile="dome", lz=2.0):
    """Per-pixel level index 0..k-1 from the shape's overall form."""
    nx, ny, nz = doc.normals(mask, profile)
    lx, ly = light
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lam = (nx * lx + ny * ly + nz * lz) / ln
    v = lam[mask]
    if not v.size:
        return np.zeros(mask.shape, int)
    lo, hi = np.quantile(v, 0.04), np.quantile(v, 0.97)
    t = np.clip((lam - lo) / max(hi - lo, 1e-6), 0, 1)
    return np.clip((t * (k - 0.01)).astype(int), 0, k - 1)


def _darts(mask, r, rng, tries=4000):
    """Blue-noise points inside mask with min spacing ~r."""
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return []
    pts = []
    grid = {}
    cell = max(1, int(math.ceil(r)))
    for _ in range(tries):
        i = rng.integers(len(ys))
        x, y = int(xs[i]), int(ys[i])
        gx, gy = x // cell, y // cell
        ok = True
        for ax in range(gx - 2, gx + 3):
            for ay in range(gy - 2, gy + 3):
                for (px, py) in grid.get((ax, ay), ()):
                    if (px - x) ** 2 + (py - y) ** 2 < r * r:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            pts.append((x, y))
            grid.setdefault((gx, gy), []).append((x, y))
    return pts


def clumps(doc, mask, ramp, levels=None, light=(-1, -1), size=(2, 4), spacing=None, seed=0,
           profile="dome", squash=0.8, gap_level=0, outline_gaps=True, scallop=False):
    """Scalloped clump texture (foliage, moss, bushes).

    The shape is first filled with its darkest tones (the gaps between clumps).
    Clumps are then stamped top to bottom, so each lower clump covers the
    underside of the one above. Each clump takes its tone from the overall form
    and is lit on its own light-facing edge, darker on the far edge."""
    rng = np.random.default_rng(seed)
    n = len(doc.pal.ramps[ramp])
    levels = list(range(n)) if levels is None else list(levels)
    k = len(levels)
    lut = _lut(doc, ramp, levels)
    form = _form_level(doc, mask, light, k, profile)
    # gaps: dark base following the form, but two steps down
    base = np.clip(form - 2, 0, k - 1) if k > 2 else np.zeros_like(form)
    base = np.maximum(base, gap_level)
    doc.L[mask] = lut[base[mask]]
    lx, ly = _unit(light)
    spacing = spacing or (size[0] + size[1]) * 0.9
    pts = _darts(mask, spacing, rng)
    pts.sort(key=lambda p: (p[1], p[0]))
    H, W = mask.shape
    yy, xx = np.mgrid[0:H, 0:W]
    draw = ndimage.binary_dilation(mask, iterations=int(size[1])) if scallop else mask
    if scallop:
        form = np.where(draw & ~mask, ndimage.grey_dilation(form, size=(5, 5)), form)
    for (cx, cy) in pts:
        r = rng.uniform(*size)
        x0, x1 = max(0, int(cx - r - 2)), min(W, int(cx + r + 3))
        y0, y1 = max(0, int(cy - r - 2)), min(H, int(cy + r + 3))
        sx, sy = xx[y0:y1, x0:x1] - cx, yy[y0:y1, x0:x1] - cy
        m = ((sx / (r + 0.5)) ** 2 + (sy / (r * squash + 0.5)) ** 2 <= 1.0) & draw[y0:y1, x0:x1]
        if not m.any():
            continue
        L = int(form[cy, cx])
        d = (sx * lx + sy * ly) / max(r, 1)          # >0: toward the light
        lv = np.full(m.shape, L)
        lv = np.where(d > 0.35, np.minimum(L + 1, k - 1), lv)
        lv = np.where(d < -0.45, np.maximum(L - 1, 0), lv)
        reg = doc.L[y0:y1, x0:x1]
        reg[m] = lut[lv[m]]
        if outline_gaps:
            # 1-px dark rim under each clump separates it from the clump below
            under = m & ~np.roll(m, -1, axis=0)
            under &= (sy > 0)
            ui = np.maximum(lv - 2, 0)
            reg[under] = lut[ui[under]]
    doc.despeckle(draw)
    return pts


def blocks(doc, mask, ramp, levels=None, light=(-1, -1), block=(9, 6), jitter=2, bond=True, seed=0,
           mortar=0, chip=0.35, cracks=0.12, form_profile="cylinder_y", moss=None):
    """Cut stone: bevelled blocks in a running bond, mortar lines, chipped
    corners, a few cracks. Block tone follows the overall form + small random
    variation; each block is lit on its light-facing edges."""
    rng = np.random.default_rng(seed)
    n = len(doc.pal.ramps[ramp])
    levels = list(range(n)) if levels is None else list(levels)
    k = len(levels)
    lut = _lut(doc, ramp, levels)
    form = _form_level(doc, mask, light, k - 1, form_profile) + 1   # level 0 reserved for mortar
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    doc.L[mask] = lut[min(mortar, k - 1)]
    lx, ly = _unit(light)
    bw, bh = block
    row = 0
    y = y0
    while y < y1:
        h = bh + int(rng.integers(-1, 2)) if jitter else bh
        x = x0 - (bw // 2 if (bond and row % 2) else 0)
        while x < x1:
            w = bw + int(rng.integers(-jitter, jitter + 1)) if jitter else bw
            bx0, by0 = x + 1, y + 1                            # leave 1 px mortar
            bx1, by1 = x + w, y + h
            cell = np.zeros(mask.shape, bool)
            cell[max(by0, 0):max(by1, 0), max(bx0, 0):max(bx1, 0)] = True
            cell &= mask
            if cell.sum() >= 4:
                cy_, cx_ = np.nonzero(cell)
                L = int(np.median(form[cell])) + int(rng.choice([-1, 0, 0, 0, 1]))
                L = int(np.clip(L, 1, k - 1))
                doc.L[cell] = lut[L]
                # bevel: light-facing edges up a step, far edges down
                er = cell & ~ndimage.binary_erosion(cell)
                for (py, px) in zip(*np.nonzero(er)):
                    ox = (px - (cx_.min() + cx_.max()) / 2) / max(cx_.max() - cx_.min(), 1)
                    oy = (py - (cy_.min() + cy_.max()) / 2) / max(cy_.max() - cy_.min(), 1)
                    f = ox * lx + oy * ly
                    if f > 0.15:
                        doc.L[py, px] = lut[min(L + 1, k - 1)]
                    elif f < -0.15:
                        doc.L[py, px] = lut[max(L - 1, 1)]
                # chipped corners
                if rng.random() < chip:
                    corner = (cx_.max(), cy_.max()) if rng.random() < .5 else (cx_.min(), cy_.max())
                    doc.L[corner[1], corner[0]] = lut[min(mortar, k - 1)]
                # crack
                if rng.random() < cracks and len(cy_) > 12:
                    i = rng.integers(len(cy_))
                    px, py = cx_[i], cy_[i]
                    for s in range(int(rng.integers(2, 4))):
                        X, Y = px + s * rng.choice([-1, 1]), py + s
                        if 0 <= X < doc.w and 0 <= Y < doc.h and cell[Y, X]:
                            doc.L[Y, X] = lut[max(L - 2, 0)]
            x += w
        y += h
        row += 1
    if moss:
        # moss creeping down from the top edges of the wall
        mramp, mlevels = moss
        top = mask & ~np.roll(mask, 1, axis=0)
        cover = ndimage.binary_dilation(top, iterations=2) & mask
        drips = np.zeros(mask.shape, bool)
        for (py, px) in zip(*np.nonzero(top)):
            if rng.random() < 0.35:
                L = int(rng.integers(2, 6))
                drips[py:py + L, px] = True
        cover |= drips & mask
        clumps(doc, cover, mramp, mlevels, light, size=(1.5, 2.5), seed=seed + 5, outline_gaps=False)


def strands(doc, mask, ramp, levels=None, light=(-1, -1), direction="v", length=(3, 7), density=0.25,
            seed=0, profile="cylinder_y"):
    """Bark, wood grain, hair, kelp: form shading + directional streak clusters."""
    rng = np.random.default_rng(seed)
    n = len(doc.pal.ramps[ramp])
    levels = list(range(n)) if levels is None else list(levels)
    k = len(levels)
    lut = _lut(doc, ramp, levels)
    form = _form_level(doc, mask, light, k, profile)
    doc.L[mask] = lut[form[mask]]
    ys, xs = np.nonzero(mask)
    cnt = int(len(ys) * density / ((length[0] + length[1]) / 2))
    for i in rng.choice(len(ys), size=min(cnt, len(ys)), replace=False):
        x, y = int(xs[i]), int(ys[i])
        L = int(form[y, x])
        dark = rng.random() < 0.65
        lv = max(L - 1, 0) if dark else min(L + 1, k - 1)
        for s in range(int(rng.integers(length[0], length[1] + 1))):
            X, Y = (x, y + s) if direction == "v" else (x + s, y)
            if 0 <= X < doc.w and 0 <= Y < doc.h and mask[Y, X]:
                doc.L[Y, X] = lut[lv]
    doc.despeckle(mask)


# ------------------------------------------------------------- light interaction
def light_spill(doc, cx, cy, radius, region=None, strength=2, tint=None, dither=True):
    """A light source brightens what is near it: step colours up their own ramp
    (strength near the source, fading out with a dithered edge). With
    tint=(ramp, levels) the innermost zone is recoloured to the light's colour."""
    H, W = doc.h, doc.w
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - cx, yy - cy) / max(radius, 1)
    region = np.ones((H, W), bool) if region is None else region
    a = doc.L
    thr = BAYER4[yy % 4, xx % 4]
    amt = np.clip((1 - d) * (strength + 0.6), 0, strength)
    if dither:
        amt = np.floor(amt + thr * 0.999)
    else:
        amt = np.round(amt)
    out = a.copy()
    for s in range(1, strength + 1):
        sel = region & (amt >= s) & (a > 0)
        for (y, x) in zip(*np.nonzero(sel)):
            out[y, x] = doc.pal.step(int(out[y, x]), 1)
    if tint:
        tr, tl = tint
        inner = region & (d < 0.35) & (a > 0)
        for (y, x) in zip(*np.nonzero(inner)):
            name, lvl = doc.pal.info[int(out[y, x])]
            n = len(doc.pal.ramps[name])
            t = lvl / max(n - 1, 1)
            out[y, x] = doc.pal.c(f"{tr}:{tl[min(len(tl) - 1, int(t * len(tl)))]}")
    a[:] = out


def rim_light(doc, mask, light=(-1, -1), width=1, step=1, color=None):
    """Light-facing silhouette edge of a shape, one or two ramp steps brighter
    (or a fixed colour): the edge-light a strong source puts on objects."""
    lx, ly = _unit(light)
    edge = mask.copy()
    for _ in range(width):
        pass
    inner = mask & ~ndimage.binary_erosion(mask, iterations=width)
    blur = ndimage.gaussian_filter(mask.astype(float), 1.5)
    gy, gx = np.gradient(blur)
    facing = (-gx * lx - gy * ly) > 0.02
    sel = inner & facing
    if color is not None:
        doc.L[sel] = doc.pal.c(color)
    else:
        for (y, x) in zip(*np.nonzero(sel)):
            doc.L[y, x] = doc.pal.step(int(doc.L[y, x]), step)
    return sel


def cast_shadow(doc, mask, light=(-1, -1), length=6, ground=None, squash=0.35, step=1):
    """Project a shape's shadow away from the light onto the ground region and
    darken it one ramp step (the object itself is left alone)."""
    lx, ly = _unit(light)
    H, W = mask.shape
    sh = np.zeros((H, W), bool)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return sh
    base = ys.max()
    for (y, x) in zip(ys, xs):
        hgt = base - y
        X = int(round(x - lx * hgt * 0.9))
        Y = int(round(base + hgt * squash * 0.25 - ly * 0))
        for t in range(0, max(1, int(length * 0.15) + 1)):
            if 0 <= X < W and 0 <= Y + t < H:
                sh[Y + t, X] = True
    sh = ndimage.binary_closing(sh, iterations=1) & ~mask
    if ground is not None:
        sh &= ground
    for (y, x) in zip(*np.nonzero(sh)):
        if doc.L[y, x] > 0:
            doc.L[y, x] = doc.pal.step(int(doc.L[y, x]), -step)
    return sh


def light_pass(doc, lit, shadow=-1, boost=0, core=None, feather=2, keep=None):
    """Scene value structure: everything outside the lit area drops `shadow`
    ramp steps, the lit area (optionally its `core`) rises `boost` steps.
    The edge is feathered with ordered dither so it reads as soft light.
    `keep` protects emissive pixels (lamps, signs) from being darkened."""
    H, W = doc.h, doc.w
    yy, xx = np.mgrid[0:H, 0:W]
    d_out = ndimage.distance_transform_edt(~lit)
    thr = BAYER4[yy % 4, xx % 4]
    dark = (~lit) & ((d_out > feather) | (thr < d_out / max(feather, 1)))
    if keep is not None:
        dark &= ~keep
    a = doc.L
    out = a.copy()
    for (y, x) in zip(*np.nonzero(dark & (a > 0))):
        out[y, x] = doc.pal.step(int(a[y, x]), shadow)
    if boost:
        sel = (core if core is not None else lit) & (a > 0)
        for (y, x) in zip(*np.nonzero(sel)):
            out[y, x] = doc.pal.step(int(out[y, x]), boost)
    a[:] = out

"""Procedural brushes for environment art: foliage, trees, rocks, grass, light.

Each brush builds a mask, then reuses the engine's light-aware shading, so the
results follow one light direction and avoid noise."""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from .canvas import ellipse_mask, polygon_mask, BAYER4

LEAF_STAMPS = [
    np.array([[0, 1, 1], [1, 1, 0]], bool),
    np.array([[1, 1, 0], [0, 1, 1]], bool),
    np.array([[0, 1, 0], [1, 1, 1]], bool),
    np.array([[1, 1], [1, 0]], bool),
    np.array([[0, 1, 1, 0], [1, 1, 1, 1]], bool),
]


def blob(doc, cx, cy, r, n=7, spread=0.8, seed=0, squash=0.8):
    """Union of ellipses: a cloud/canopy/bush silhouette."""
    rng = np.random.default_rng(seed)
    m = ellipse_mask(doc.h, doc.w, cx, cy, r, r * squash)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(0.3, spread) * r
        rr = rng.uniform(0.35, 0.6) * r
        m |= ellipse_mask(doc.h, doc.w, cx + math.cos(a) * d, cy + math.sin(a) * d * squash, rr, rr * squash)
    return m


def stamp_texture(doc, mask, ramp, light=(-1, -1), levels=None, density=0.18, seed=0,
                  profile="dome", lz=2.0):
    """Leaf-cluster texture: small stamps coloured by the lit/unlit side.
    Gives foliage that reads as leaves rather than pixel noise."""
    rng = np.random.default_rng(seed)
    n = len(doc.pal.ramps[ramp])
    levels = list(range(n)) if levels is None else list(levels)
    nx, ny, nz = doc.normals(mask, profile)
    lx, ly = light
    ln = math.sqrt(lx * lx + ly * ly + lz * lz)
    lam = (nx * lx + ny * ly + nz * lz) / ln
    vals = lam[mask]
    if not vals.size:
        return
    lo, hi = np.quantile(vals, 0.05), np.quantile(vals, 0.97)
    ys, xs = np.nonzero(mask)
    k = int(len(ys) * density / 4)
    for i in rng.choice(len(ys), size=min(k, len(ys)), replace=False):
        x, y = xs[i], ys[i]
        st = LEAF_STAMPS[rng.integers(len(LEAF_STAMPS))]
        t = (lam[y, x] - lo) / max(hi - lo, 1e-6)
        lvl = int(np.clip(round(t * (len(levels) - 1) + rng.choice([-0.4, 0, 0.6])), 0, len(levels) - 1))
        c = doc.pal.c(f"{ramp}:{levels[lvl]}")
        for j in range(st.shape[0]):
            for ii in range(st.shape[1]):
                X, Y = x + ii, y + j
                if st[j, ii] and doc._in(X, Y) and mask[Y, X]:
                    doc.L[Y, X] = c
    doc.despeckle(mask)


def canopy(doc, cx, cy, r, ramp, light=(-1, -1), levels=None, seed=0, n=8, texture=True,
           outline=None, squash=0.8):
    m = blob(doc, cx, cy, r, n=n, seed=seed, squash=squash)
    doc.shade(m, ramp, light, levels, "dome", shares=None)
    if texture:
        stamp_texture(doc, m, ramp, light, levels, seed=seed + 1)
    if outline:
        ring = ndimage.binary_dilation(m) & ~m & (doc.L == 0)
        doc.L[ring] = doc.pal.c(outline)
    return m


def trunk(doc, x, y0, y1, w, ramp, light=(-1, -1), levels=None, taper=0.6, bend=0.0, seed=0):
    pts_l, pts_r = [], []
    for i, y in enumerate(range(y0, y1 + 1)):
        t = i / max(y1 - y0, 1)
        ww = w * (taper + (1 - taper) * t)
        cx = x + bend * (1 - t) ** 2
        pts_l.append((cx - ww / 2, y))
        pts_r.append((cx + ww / 2, y))
    m = polygon_mask(doc.h, doc.w, pts_l + pts_r[::-1])
    doc.shade(m, ramp, light, levels, "cylinder_y")
    # bark grooves
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    dark = doc.pal.c(f"{ramp}:{(levels or [0])[0]}")
    for _ in range(max(1, len(ys) // 25)):
        i = rng.integers(len(ys))
        gx, gy = xs[i], ys[i]
        for k in range(rng.integers(2, 5)):
            if doc._in(gx, gy + k) and m[gy + k, gx]:
                doc.L[gy + k, gx] = dark
    return m


def pine(doc, x, base, height, width, ramp, light=(-1, -1), levels=None, tiers=4, seed=0, flat=False,
         trunk_ramp=None):
    """Symmetric tiered conifer with serrated tier edges."""
    rng = np.random.default_rng(seed)
    m = np.zeros((doc.h, doc.w), bool)
    trunk_h = max(1, height // 10)
    tiers_masks = []
    crown_base = base - trunk_h
    tier_h = height / tiers
    for t in range(tiers):
        top = crown_base - height + trunk_h + t * tier_h * 0.72
        bot = top + tier_h * 1.35
        half = width / 2 * (0.35 + 0.65 * (t + 1) / tiers)
        n = max(2, int(half))
        pts = [(x, top)]
        for k in range(-n, n + 1):                               # serrated bottom, right -> left
            px = x - half * k / n
            sag = (bot - top) * 0.12 * (1 - abs(k) / n)          # tiers droop at the tips
            pts.append((px, bot - sag - (1 if k % 2 else 0)))
        tm = polygon_mask(doc.h, doc.w, pts)
        tm[crown_base + 1:, :] = False
        tiers_masks.append(tm)
        m |= tm
    m[crown_base + 1:, :] = False
    if trunk_ramp:
        doc.rect(int(x) - 1, crown_base, 2, trunk_h + 1, f"{trunk_ramp}:0")
    if flat:
        doc.apply_mask(m, f"{ramp}:{(levels or [0])[0]}")
    else:
        for tm in tiers_masks:                     # each tier its own form, lower tiers in front
            doc.shade(tm, ramp, light, levels, "cylinder_y", shares=None, ao=0.5)
    return m


def rock(doc, cx, cy, rx, ry, ramp, light=(-1, -1), levels=None, seed=0, facets=7):
    """Faceted rock: a fan of flat planes around an off-centre peak, each plane
    one ramp level by its normal vs the light (crisp, not pillowy)."""
    rng = np.random.default_rng(seed)
    n_lv = len(doc.pal.ramps[ramp])
    levels = list(range(n_lv)) if levels is None else list(levels)
    pts = []
    for k in range(facets):
        a = 2 * math.pi * k / facets + rng.uniform(-0.2, 0.2)
        rr = rng.uniform(0.8, 1.05)
        pts.append((cx + math.cos(a) * rx * rr, cy + math.sin(a) * ry * rr * (0.7 if math.sin(a) > 0 else 1)))
    m = polygon_mask(doc.h, doc.w, pts)
    peak = (cx - rx * 0.15, cy - ry * 0.35)
    lx, ly = light
    ln = math.hypot(lx, ly) or 1
    for i in range(facets):
        p1, p2 = pts[i], pts[(i + 1) % facets]
        tri = polygon_mask(doc.h, doc.w, [peak, p1, p2]) & m
        mx, my = (p1[0] + p2[0]) / 2 - peak[0], (p1[1] + p2[1]) / 2 - peak[1]
        mn = math.hypot(mx, my) or 1
        facing = -(mx * lx + my * ly) / (mn * ln) * -1   # outward facet normal vs light
        facing = (mx * lx + my * ly) / (mn * ln)
        t = (facing + 1) / 2
        lvl = levels[int(np.clip(round(t * (len(levels) - 1)), 0, len(levels) - 1))]
        doc.apply_mask(tri, f"{ramp}:{lvl}")
    # bottom contact shadow
    yy = np.mgrid[0:doc.h, 0:doc.w][0]
    bottom = m & (yy >= cy + ry * 0.45)
    doc.apply_mask(bottom, f"{ramp}:{levels[0]}")
    return m


def grass(doc, mask, ramp, levels=None, density=0.25, height=(2, 5), seed=0, lean=0):
    """Blades growing up from the top edge of `mask`."""
    rng = np.random.default_rng(seed)
    levels = levels or list(range(len(doc.pal.ramps[ramp])))
    top = mask & ~np.roll(mask, 1, axis=0)
    ys, xs = np.nonzero(top)
    for i in range(len(xs)):
        if rng.random() > density:
            continue
        x, y = xs[i], ys[i]
        hgt = rng.integers(height[0], height[1] + 1)
        c = doc.pal.c(f"{ramp}:{levels[min(len(levels) - 1, rng.integers(len(levels) - 1, len(levels) + 1) - 1)]}")
        for k in range(hgt):
            X = x + int(round(lean * k / max(hgt, 1)))
            if doc._in(X, y - k):
                doc.L[y - k, X] = c


def light_shafts(doc, region, angle=-60, width=(3, 7), gap=(8, 16), strength=1, seed=0, x_range=None, style="dither"):
    """Diagonal god rays: step colours along their ramp inside slanted bands,
    edges dithered with a Bayer pattern."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:doc.h, 0:doc.w]
    a = math.radians(angle)
    u = xx * math.sin(a) + yy * math.cos(a)        # coordinate across the bands
    lo, hi = u[region].min(), u[region].max()
    p = lo
    allbands = np.zeros(region.shape, bool)
    while p < hi:
        w = rng.uniform(*width)
        band = (u >= p) & (u < p + w)
        edge = ((u >= p) & (u < p + 1)) | ((u >= p + w - 1) & (u < p + w))
        inner = band & ~edge
        allbands |= band & region
        if style == "bands":
            # soft value bands: whole band one step up, its core one more step
            core = (u >= p + w * 0.3) & (u < p + w * 0.7)
            doc.ramp_step(band & region, strength)
            doc.ramp_step(core & region & (yy < np.percentile(yy[region], 55)), 1)
            p += w + rng.uniform(*gap)
            continue
        dith = edge & (BAYER4[yy % 4, xx % 4] < 0.5)
        sel = (inner | dith) & region
        # fade with height (strongest at top)
        sel &= rng.random(sel.shape) < 1.0
        doc.ramp_step(sel, strength)
        p += w + rng.uniform(*gap)
    return allbands


def glow(doc, mask, ramp, levels=(0, 1), radius=4, dither=True):
    """Coloured halo around an emissive mask (neon, fire, lamps). Only darkens-to-
    lightens: a pixel is recoloured only if the glow colour is lighter than it."""
    from .palette import luminance
    lum = np.array([luminance(c) for c in doc.pal.colors])
    a = doc.L
    dist = ndimage.distance_transform_edt(~mask)
    yy, xx = np.mgrid[0:doc.h, 0:doc.w]
    thr = BAYER4[yy % 4, xx % 4]
    levels = list(levels)
    for y, x in zip(*np.nonzero((dist > 0) & (dist <= radius))):
        t = 1 - dist[y, x] / (radius + 0.5)            # 1 near source
        f = t * len(levels)
        k = int(f)
        if dither and (f - k) > thr[y, x] * 0.999:
            k += 1
        k = min(k, len(levels)) - 1
        if k < 0:
            continue
        c = doc.pal.c(f"{ramp}:{levels[k]}")
        if lum[c] > lum[a[y, x]] or a[y, x] == 0:
            a[y, x] = c


def reflect(doc, src_y0, src_y1, dst_y0, darken=1, wobble=1, seed=0, mask=None, stripe=True):
    """Mirror rows [src_y0, src_y1) downward starting at dst_y0 (wet ground),
    darkened along each ramp, with horizontal wobble and broken scanlines."""
    rng = np.random.default_rng(seed)
    a = doc.L
    src = a.copy()
    n = src_y1 - src_y0
    for k in range(n):
        y = dst_y0 + k
        if not (0 <= y < doc.h):
            break
        row = src[src_y1 - 1 - k].copy()
        if wobble:
            row = np.roll(row, int(rng.integers(-wobble, wobble + 1)))
        for x in range(doc.w):
            if mask is not None and not mask[y, x]:
                continue
            if row[x] == 0:
                continue
            if stripe and (k % 3 == 2) and rng.random() < 0.6:
                continue
            a[y, x] = doc.pal.step(int(row[x]), -darken)


def rain(doc, mask, c, n=120, length=(2, 4), slant=1, seed=0):
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(mask)
    for i in rng.choice(len(ys), size=min(n, len(ys)), replace=False):
        x, y = xs[i], ys[i]
        L = rng.integers(length[0], length[1] + 1)
        for k in range(L):
            X, Y = x - (k * slant) // 2, y + k
            if doc._in(X, Y) and mask[Y, X]:
                doc.L[Y, X] = doc.pal.c(c)

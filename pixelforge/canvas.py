"""Indexed, layered canvas with pixel-art drawing operations."""
from __future__ import annotations

import copy
import json
import math
from collections import OrderedDict

import numpy as np
from scipy import ndimage

from .palette import Palette, CHARS

BAYER4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


# ---------------------------------------------------------------- geometry
def bresenham(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        pts.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy
    return pts


def pixel_perfect(pts):
    """Remove L-shaped corner pixels from a stroke (Aseprite 'pixel perfect')."""
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    i = 1
    while i < len(pts) - 1:
        a, b, c = out[-1], pts[i], pts[i + 1]
        if (a[0] == b[0] or a[1] == b[1]) and (b[0] == c[0] or b[1] == c[1]) and a[0] != c[0] and a[1] != c[1]:
            i += 1          # skip the corner pixel b
            continue
        out.append(b)
        i += 1
    out.append(pts[-1])
    return out


def even_line(x0, y0, x1, y1):
    """Line whose run lengths are as uniform as possible (no 3-1-3 jaggies).
    Distributes the major-axis length into equal runs."""
    dx, dy = x1 - x0, y1 - y0
    if dx == 0 or dy == 0 or abs(dx) == abs(dy):
        return bresenham(x0, y0, x1, y1)
    major_x = abs(dx) >= abs(dy)
    L, S = (abs(dx), abs(dy)) if major_x else (abs(dy), abs(dx))
    steps = S + 1
    q = (L + 1) / steps
    runs = [int(math.floor((i + 1) * q + 0.5)) - int(math.floor(i * q + 0.5)) for i in range(steps)]
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    pts, x, y = [], x0, y0
    for r in runs:
        for _ in range(r):
            pts.append((x, y))
            if major_x:
                x += sx
            else:
                y += sy
        if major_x:
            y += sy
        else:
            x += sx
    return pts[: L + 1]


def ellipse_points(cx, cy, rx, ry):
    """Midpoint ellipse outline points (symmetric, clean)."""
    pts = set()
    if rx <= 0 or ry <= 0:
        return [(cx, cy)]
    x, y = 0, ry
    rx2, ry2 = rx * rx, ry * ry
    d1 = ry2 - rx2 * ry + 0.25 * rx2
    dx, dy = 2 * ry2 * x, 2 * rx2 * y
    while dx < dy:
        pts.update({(cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y), (cx - x, cy - y)})
        if d1 < 0:
            x += 1
            dx += 2 * ry2
            d1 += dx + ry2
        else:
            x += 1
            y -= 1
            dx += 2 * ry2
            dy -= 2 * rx2
            d1 += dx - dy + ry2
    d2 = ry2 * (x + 0.5) ** 2 + rx2 * (y - 1) ** 2 - rx2 * ry2
    while y >= 0:
        pts.update({(cx + x, cy + y), (cx - x, cy + y), (cx + x, cy - y), (cx - x, cy - y)})
        if d2 > 0:
            y -= 1
            dy -= 2 * rx2
            d2 += rx2 - dy
        else:
            y -= 1
            x += 1
            dx += 2 * ry2
            dy -= 2 * rx2
            d2 += dx - dy + rx2
    return list(pts)


def ellipse_mask(h, w, cx, cy, rx, ry):
    """Filled ellipse; radius r spans 2r+1 px with no single-pixel nubs."""
    yy, xx = np.mgrid[0:h, 0:w]
    return ((xx - cx) / (max(rx, 0) + 0.5)) ** 2 + ((yy - cy) / (max(ry, 0) + 0.5)) ** 2 <= 1.0


def polygon_mask(h, w, pts):
    from skimage.draw import polygon
    m = np.zeros((h, w), bool)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    rr, cc = polygon(np.array(ys) + 0.5, np.array(xs) + 0.5, (h, w))
    m[rr, cc] = True
    return m


# ------------------------------------------------------------------ document
class Doc:
    def __init__(self, w, h, palette: Palette, bg=None):
        self.w, self.h = w, h
        self.pal = palette
        self.layers: "OrderedDict[str, np.ndarray]" = OrderedDict()
        self.hidden = set()
        self.active = None
        self.snapshots = {}
        self.regions = {}          # name -> bool mask (named selections)
        self.add_layer("bg")
        if bg is not None:
            self.layers["bg"][:] = self.pal.c(bg)

    # -- layers
    def add_layer(self, name):
        self.layers[name] = np.zeros((self.h, self.w), np.uint8)
        self.active = name
        return self

    def layer(self, name):
        if name not in self.layers:
            self.add_layer(name)
        self.active = name
        return self

    @property
    def L(self):
        return self.layers[self.active]

    def composite(self, layers=None):
        out = np.zeros((self.h, self.w), np.uint8)
        for name, arr in self.layers.items():
            if name in self.hidden or (layers and name not in layers):
                continue
            out = np.where(arr > 0, arr, out)
        return out

    def flatten(self):
        c = self.composite()
        self.layers = OrderedDict(bg=c)
        self.active = "bg"

    # -- snapshots
    def snapshot(self, name):
        self.snapshots[name] = (copy.deepcopy(self.layers), self.active)

    def restore(self, name):
        layers, active = self.snapshots[name]
        self.layers, self.active = copy.deepcopy(layers), active

    # -- helpers
    def _c(self, c):
        return self.pal.c(c)

    def _in(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def _plot(self, pts, c, mask=None):
        c = self._c(c)
        for x, y in pts:
            if self._in(x, y) and (mask is None or mask[y, x]):
                self.L[y, x] = c
        return self

    def apply_mask(self, mask, c, dither=None, clip=None):
        """Paint colour c where mask is True (optionally only where `clip` true)."""
        c = self._c(c)
        m = mask.copy()
        if clip is not None:
            m &= clip
        self.L[m] = c
        return self

    # -- primitives
    def px(self, x, y, c):
        return self._plot([(x, y)], c)

    def pixels(self, pts, c):
        return self._plot(pts, c)

    def line(self, x0, y0, x1, y1, c, mode="even", mask=None):
        pts = {"even": even_line, "bresenham": bresenham}[mode](x0, y0, x1, y1)
        if mode != "bresenham":
            pts = pixel_perfect(pts)
        return self._plot(pts, c, mask)

    def polyline(self, pts, c, closed=False, mode="even"):
        seq = list(pts) + ([pts[0]] if closed else [])
        stroke = []
        for a, b in zip(seq, seq[1:]):
            seg = even_line(*a, *b) if mode == "even" else bresenham(*a, *b)
            stroke.extend(seg if not stroke else seg[1:])
        return self._plot(pixel_perfect(stroke), c)

    def rect(self, x, y, w, h, c, fill=True):
        if fill:
            self.L[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = self._c(c)
            return self
        pts = [(i, y) for i in range(x, x + w)] + [(i, y + h - 1) for i in range(x, x + w)]
        pts += [(x, j) for j in range(y, y + h)] + [(x + w - 1, j) for j in range(y, y + h)]
        return self._plot(pts, c)

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        if fill:
            return self.apply_mask(ellipse_mask(self.h, self.w, cx, cy, rx, ry), c)
        return self._plot(ellipse_points(cx, cy, rx, ry), c)

    def polygon(self, pts, c, fill=True):
        if fill:
            return self.apply_mask(polygon_mask(self.h, self.w, pts), c)
        return self.polyline(pts, c, closed=True)

    def fill(self, x, y, c, sample="layer"):
        src = self.L if sample == "layer" else self.composite()
        target = src[y, x]
        lab, _ = ndimage.label(src == target)
        return self.apply_mask(lab == lab[y, x], c)

    def replace(self, old, new, mask=None):
        m = self.L == self._c(old)
        if mask is not None:
            m &= mask
        self.L[m] = self._c(new)
        return self

    def patch(self, x0, y0, text):
        """Write a text block. Chars from the grid view; '.' clears, ' ' or '_' skips."""
        for j, row in enumerate(text.strip("\n").split("\n")):
            for i, ch in enumerate(row):
                if ch in " _":
                    continue
                x, y = x0 + i, y0 + j
                if self._in(x, y):
                    self.L[y, x] = 0 if ch == "." else CHARS.index(ch) + 1
        return self

    def mirror(self, axis="x", center=None, direction="lr"):
        """Copy one half onto the other. axis='x' mirrors left->right."""
        a = self.L
        if axis == "x":
            cx = self.w / 2 if center is None else center
            for x in range(self.w):
                mx = int(round(2 * cx - 1 - x))
                if 0 <= mx < self.w and ((direction == "lr" and x < cx) or (direction == "rl" and x >= cx)):
                    a[:, mx] = a[:, x]
        else:
            cy = self.h / 2 if center is None else center
            for y in range(self.h):
                my = int(round(2 * cy - 1 - y))
                if 0 <= my < self.h and ((direction == "lr" and y < cy) or (direction == "rl" and y >= cy)):
                    a[my, :] = a[y, :]
        return self

    def copy_region(self, x, y, w, h, dx, dy, flip=None, transparent=True):
        reg = self.L[y:y + h, x:x + w].copy()
        if flip == "x":
            reg = reg[:, ::-1]
        elif flip == "y":
            reg = reg[::-1, :]
        for j in range(reg.shape[0]):
            for i in range(reg.shape[1]):
                if transparent and reg[j, i] == 0:
                    continue
                if self._in(dx + i, dy + j):
                    self.L[dy + j, dx + i] = reg[j, i]
        return self

    # -- region maps: the main sprite workflow
    def region_masks(self, x0, y0, text):
        """Parse a block of letters into {char: mask}. '.' and ' ' are empty."""
        out = {}
        for j, row in enumerate(text.strip("\n").split("\n")):
            for i, ch in enumerate(row):
                if ch in ". ":
                    continue
                x, y = x0 + i, y0 + j
                if self._in(x, y):
                    out.setdefault(ch, np.zeros((self.h, self.w), bool))[y, x] = True
        return out

    def paint_regions(self, x0, y0, text, mapping, light=(-1, -1)):
        """Draw a material map. mapping[char] is either a colour ('ramp:level') or
        {'ramp':..., 'profile':'dome'|'cylinder_x'|'cylinder_y'|'bevel'|'flat',
         'levels':[...], 'shares':[...], 'ao':0.3, 'group': 'name'}.
        Chars sharing a 'group' are shaded as one form."""
        masks = self.region_masks(x0, y0, text)
        groups = {}
        for ch, m in masks.items():
            spec = mapping.get(ch)
            if spec is None:
                raise KeyError(f"no mapping for '{ch}'")
            if isinstance(spec, dict):
                g = spec.get("group", ch)
                groups.setdefault(g, [spec, np.zeros_like(m)])[1] |= m
            else:
                self.apply_mask(m, spec)
        for g, (spec, m) in groups.items():
            self.shade(m, spec["ramp"], spec.get("light", light), spec.get("levels"), spec.get("profile", "dome"),
                       spec.get("depth", 1.0), spec.get("shares"), spec.get("ao", 0.0), spec.get("dither", False))
        # flat colours painted after shading only if they were not shaded groups
        for ch, m in masks.items():
            spec = mapping[ch]
            if not isinstance(spec, dict):
                self.apply_mask(m, spec)
        return masks

    def despeckle(self, mask=None, keep=None):
        """Replace orphan pixels (no matching 8-neighbour) with the majority of
        their 4-neighbours. `keep` = mask of intentional accents."""
        a = self.L
        h, w = a.shape
        m = (a > 0) if mask is None else (mask & (a > 0))
        changed = 0
        for y, x in zip(*np.nonzero(m)):
            c = a[y, x]
            nb8 = [a[y + dy, x + dx] for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
                   if 0 <= x + dx < w and 0 <= y + dy < h]
            if c in nb8 or (keep is not None and keep[y, x]):
                continue
            nb4 = [v for v in nb8[:4] if v > 0]
            if nb4:
                vals, cnts = np.unique(nb4, return_counts=True)
                a[y, x] = vals[cnts.argmax()]
                changed += 1
        return changed

    # -- masks
    def mask_of(self, layer=None, color=None):
        arr = self.layers[layer] if layer else self.L
        if color is None:
            return arr > 0
        return arr == self._c(color)

    # -- ramp-aware tools
    def ramp_step(self, mask, delta):
        """Move every pixel in mask `delta` steps along its own ramp."""
        a = self.L
        ys, xs = np.nonzero(mask & (a > 0))
        for y, x in zip(ys, xs):
            a[y, x] = self.pal.step(int(a[y, x]), delta)
        return self

    def gradient(self, mask, ramp, direction=(0, 1), levels=None, dither=True, span=None, noise=0.0, seed=0):
        """Fill mask with a ramp gradient along `direction` using ordered dithering
        between neighbouring levels (great for skies, water, light falloff)."""
        n = len(self.pal.ramps[ramp])
        levels = list(range(n)) if levels is None else list(levels)
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        dx, dy = direction
        norm = math.hypot(dx, dy) or 1
        t = (xx * dx + yy * dy) / norm
        if span is None:
            tv = t[mask]
            lo, hi = (tv.min(), tv.max()) if tv.size else (0, 1)
        else:
            lo, hi = span
        t = np.clip((t - lo) / max(hi - lo, 1e-6), 0, 1)
        if noise:
            rng = np.random.default_rng(seed)
            t = np.clip(t + ndimage.gaussian_filter(rng.standard_normal(t.shape), 2) * noise, 0, 1)
        f = t * (len(levels) - 1)
        base = np.floor(f).astype(int)
        frac = f - base
        if dither:
            thr = BAYER4[yy % 4, xx % 4]
            # only dither a narrow band around each transition (modern, restrained);
            # a low-frequency wobble keeps the band from forming a ruler-straight checker row
            wob = ndimage.gaussian_filter(np.random.default_rng(seed + 7).standard_normal(t.shape), 3) * 0.9
            frac = np.clip(frac + wob * 0.25, 0, 1)
            frac = np.where(frac < 0.42, 0, np.where(frac > 0.58, 1, (frac - 0.42) / 0.16))
            base = base + (frac > thr)
        else:
            base = np.round(f).astype(int)
        base = np.clip(base, 0, len(levels) - 1)
        lut = np.array([self.pal.c(f"{ramp}:{l}") for l in levels], np.uint8)
        self.L[mask] = lut[base[mask]]
        return self

    def normals(self, mask, profile="dome", depth=1.0):
        """Surface normals for a flat mask treated as a raised shape.
        profile: 'dome' (hemisphere-like), 'cylinder_x'/'cylinder_y', 'bevel', 'flat'."""
        d = ndimage.distance_transform_edt(mask)
        R = max(d.max(), 1.0)
        if profile == "dome":
            r = R - d
            hgt = np.sqrt(np.clip(R * R - r * r, 0, None))
        elif profile == "bevel":
            hgt = np.minimum(d, max(2.0, R * 0.35))
        elif profile == "cylinder_x":   # axis runs horizontally -> curvature in y
            hgt = np.zeros_like(d)
            for x in range(self.w):
                col = np.nonzero(mask[:, x])[0]
                if col.size:
                    c0, c1 = col.min(), col.max()
                    rr = max((c1 - c0) / 2, 0.5)
                    t = (np.arange(self.h) - (c0 + c1) / 2) / rr
                    hgt[:, x] = np.sqrt(np.clip(1 - t * t, 0, None)) * rr
        elif profile == "cylinder_y":
            hgt = np.zeros_like(d)
            for y in range(self.h):
                row = np.nonzero(mask[y, :])[0]
                if row.size:
                    c0, c1 = row.min(), row.max()
                    rr = max((c1 - c0) / 2, 0.5)
                    t = (np.arange(self.w) - (c0 + c1) / 2) / rr
                    hgt[y, :] = np.sqrt(np.clip(1 - t * t, 0, None)) * rr
        else:
            hgt = np.zeros_like(d)
        hgt = ndimage.gaussian_filter(hgt * depth, max(0.8, R / 5.0))
        gy, gx = np.gradient(hgt)
        nz = np.ones_like(gx)
        nrm = np.sqrt(gx ** 2 + gy ** 2 + nz ** 2)
        return -gx / nrm, -gy / nrm, nz / nrm

    def shade(self, mask, ramp, light=(-1, -1), levels=None, profile="dome", depth=1.0,
              shares=None, ao=0.0, dither=False, lz=2.0, clean=True):
        """Form shading from a light direction (avoids pillow shading).

        Normals come from `profile`; Lambert term is ranked inside the shape and
        split into ramp levels by `shares` (fraction of area per level, dark->light).
        Default shares keep highlights small and shadows readable."""
        n_all = len(self.pal.ramps[ramp])
        levels = list(range(n_all)) if levels is None else list(levels)
        k = len(levels)
        if shares is None:
            if k == 1:
                shares = [1]
            elif k == 2:
                shares = [0.4, 0.6]
            else:
                mid = (1 - 0.22 - 0.07) / (k - 2)
                shares = [0.22] + [mid] * (k - 2) + [0.07]
        nx, ny, nz = self.normals(mask, profile, depth)
        lx, ly = light
        ln = math.sqrt(lx * lx + ly * ly + lz * lz)
        lam = (nx * lx + ny * ly + nz * lz) / ln
        if ao:
            yy, _ = np.mgrid[0:self.h, 0:self.w]
            ys = yy[mask]
            if ys.size:
                t = (yy - ys.min()) / max(ys.max() - ys.min(), 1)
                lam = lam - np.clip(t - 0.55, 0, 1) * ao
        if dither:
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            lam = lam + (BAYER4[yy % 4, xx % 4] - 0.5) * 0.06
        vals = lam[mask]
        if not vals.size:
            return self
        cuts = np.quantile(vals, np.cumsum(shares)[:-1] / sum(shares))
        q = np.searchsorted(cuts, lam, side="right")
        lut = np.array([self.pal.c(f"{ramp}:{l}") for l in levels], np.uint8)
        q = np.clip(q, 0, k - 1)
        if clean:
            q = self._clean_levels(q, mask)
        self.L[mask] = lut[q[mask]]
        return self

    @staticmethod
    def _clean_levels(q, mask, passes=2):
        """Remove isolated level pixels (shading 'noise') by neighbour majority."""
        q = q.copy()
        h, w = q.shape
        for _ in range(passes):
            ys, xs = np.nonzero(mask)
            changed = 0
            for y, x in zip(ys, xs):
                nb = [q[y + dy, x + dx] for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))
                      if 0 <= x + dx < w and 0 <= y + dy < h and mask[y + dy, x + dx]]
                if len(nb) >= 2 and q[y, x] not in nb:
                    vals, cnts = np.unique(nb, return_counts=True)
                    q[y, x] = vals[cnts.argmax()]
                    changed += 1
            if not changed:
                break
        return q

    def outline(self, layer=None, color="auto", inner=False, selective=True, light=(-1, -1), corners=False,
                pixel_perfect=True):
        """Outline a layer's shape. color='auto' gives a modern sel-out: each
        outline pixel takes the darkest level of the ramp it touches; with
        selective=True the lit side uses one level lighter. Isolated colour
        flips along the outline are cleaned up."""
        name = layer or self.active
        a = self.layers[name]
        m = a > 0
        st = np.ones((3, 3), bool) if corners else ndimage.generate_binary_structure(2, 1)
        ring = (m & ~ndimage.binary_erosion(m, st)) if inner else (ndimage.binary_dilation(m, st) & ~m)
        if color != "auto":
            a[ring] = self._c(color)
            ys, xs = np.nonzero(ring)
            if pixel_perfect:
                for y, x in zip(ys, xs):
                    nb = [(dx, dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
                          if self._in(x + dx, y + dy) and ring[y + dy, x + dx]]
                    if len(nb) == 2 and all(dx * dy == 0 for dx, dy in nb) and (nb[0][0] == 0) != (nb[1][0] == 0):
                        a[y, x] = 0
                        ring[y, x] = False
            return self
        # lit side from the shape's smoothed normal field
        blur = ndimage.gaussian_filter(m.astype(float), 2.0)
        gy, gx = np.gradient(blur)
        lx, ly = light
        lit = (-gx * lx - gy * ly) > 0   # outward normal (-grad) faces the light
        src = a.copy()
        ys, xs = np.nonzero(ring)
        for y, x in zip(ys, xs):
            best = None
            for ddx, ddy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                X, Y = x + ddx, y + ddy
                if self._in(X, Y) and src[Y, X] > 0 and (inner or not ring[Y, X]):
                    best = int(src[Y, X])
                    break
            if best is None:
                continue
            dark = self.pal.c(f"{self.pal.info[best][0]}:0")
            a[y, x] = self.pal.step(dark, 1) if (selective and lit[y, x]) else dark
        if pixel_perfect:
            # drop L-corner pixels so the outline reads as a clean 1-px line
            for _ in range(2):
                for y, x in zip(*np.nonzero(ring)):
                    nb = [(dx, dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
                          if self._in(x + dx, y + dy) and ring[y + dy, x + dx]]
                    if len(nb) == 2 and all(dx * dy == 0 for dx, dy in nb) and (nb[0][0] == 0) != (nb[1][0] == 0):
                        a[y, x] = 0
                        ring[y, x] = False
            ys, xs = np.nonzero(ring)
        # clean single-pixel flips along the ring
        for _ in range(2):
            for y, x in zip(ys, xs):
                nb = [a[y + dy, x + dx] for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1))
                      if self._in(x + dx, y + dy) and ring[y + dy, x + dx]]
                if nb and a[y, x] not in nb:
                    vals, cnts = np.unique(nb, return_counts=True)
                    a[y, x] = vals[cnts.argmax()]
        return self

    def scatter(self, mask, c, density=0.05, seed=0, cluster=1, min_gap=1):
        """Clustered texture marks (cluster>1 avoids single-pixel noise)."""
        rng = np.random.default_rng(seed)
        ys, xs = np.nonzero(mask)
        if not len(ys):
            return self
        k = int(len(ys) * density / max(cluster, 1))
        idx = rng.choice(len(ys), size=min(k, len(ys)), replace=False)
        for i in idx:
            x, y = xs[i], ys[i]
            pts = [(x, y)]
            if cluster >= 2:
                pts.append((x + 1, y))
            if cluster >= 3:
                pts.append((x, y + 1) if rng.random() < .5 else (x - 1, y))
            for (px, py) in pts:
                if self._in(px, py) and mask[py, px]:
                    self.L[py, px] = self._c(c)
        return self

    # -- serialization
    def to_json(self):
        return json.dumps({
            "w": self.w, "h": self.h, "palette": self.pal.to_dict(),
            "layers": {k: v.tolist() for k, v in self.layers.items()},
            "hidden": list(self.hidden), "active": self.active,
            "regions": {k: np.argwhere(v).tolist() for k, v in self.regions.items()},
        })

    @classmethod
    def from_json(cls, s):
        d = json.loads(s)
        doc = cls(d["w"], d["h"], Palette.from_dict(d["palette"]))
        doc.layers = OrderedDict((k, np.array(v, np.uint8)) for k, v in d["layers"].items())
        doc.hidden = set(d["hidden"])
        doc.active = d["active"]
        for k, pts in d.get("regions", {}).items():
            m = np.zeros((doc.h, doc.w), bool)
            for y, x in pts:
                m[y, x] = True
            doc.regions[k] = m
        return doc

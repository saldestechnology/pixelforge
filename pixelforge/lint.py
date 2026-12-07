"""Pixel-art critique. Finds the technical mistakes that are hard to spot by eye
in a text grid: orphans, doubled corners, jaggies, banding, pillow shading,
flat (non hue-shifted) ramps, noise and weak value contrast.

The score is a *technique* score. It does not judge composition or appeal;
the eval loop pairs it with a vision rubric for that."""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from .palette import rgb_to_oklab

import json as _json
from pathlib import Path as _Path
_W = _Path(__file__).with_name("lint_weights.json")
WEIGHTS = _json.loads(_W.read_text()) if _W.exists() else {}

N8 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]


def _shift(a, dx, dy, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    out[yd, xd] = a[ys, xs]
    return out


def orphans(arr, ignore=None):
    same = np.zeros(arr.shape, int)
    for dx, dy in N8:
        same += (_shift(arr, dx, dy, fill=255) == arr)
    m = (arr > 0) & (same == 0)
    if ignore is not None:
        m &= ~ignore
    return list(zip(*np.nonzero(m)[::-1]))


def doubles(arr):
    """L-corners in 1-px strokes (pixel-perfect violations)."""
    found = []
    h, w = arr.shape
    cnt = np.zeros(arr.shape, int)
    for dx, dy in N8:
        cnt += (_shift(arr, dx, dy, fill=255) == arr)
    ys, xs = np.nonzero((arr > 0) & (cnt == 2))
    for y, x in zip(ys, xs):
        c = arr[y, x]
        nb = [(dx, dy) for dx, dy in N8 if 0 <= x + dx < w and 0 <= y + dy < h and arr[y + dy, x + dx] == c]
        if len(nb) == 2:
            (ax, ay), (bx, by) = nb
            if ax * ay == 0 and bx * by == 0 and (ax == 0) != (bx == 0):
                found.append((int(x), int(y)))
    return found


def _chain(pixels):
    """Order the pixels of a thin 8-connected component into a walk."""
    s = set(pixels)
    deg = {p: sum((p[0] + dx, p[1] + dy) in s for dx, dy in N8) for p in s}
    start = min(s, key=lambda p: (deg[p], p))
    walk, seen = [start], {start}
    cur = start
    while True:
        nxt = [(cur[0] + dx, cur[1] + dy) for dx, dy in N8 if (cur[0] + dx, cur[1] + dy) in s and (cur[0] + dx, cur[1] + dy) not in seen]
        if not nxt:
            break
        nxt.sort(key=lambda p: abs(p[0] - cur[0]) + abs(p[1] - cur[1]))  # prefer orthogonal
        cur = nxt[0]
        walk.append(cur)
        seen.add(cur)
    return walk


def jaggies(arr, min_len=6):
    """Irregular run lengths in 1-px lines, e.g. 3-1-3 or 1-3-1."""
    issues = []
    cnt = np.zeros(arr.shape, int)
    for dx, dy in N8:
        cnt += (_shift(arr, dx, dy, fill=255) == arr)
    thin = (arr > 0) & (cnt <= 2)
    for c in np.unique(arr[thin]):
        lab, n = ndimage.label(thin & (arr == c), structure=np.ones((3, 3)))
        for i in range(1, n + 1):
            ys, xs = np.nonzero(lab == i)
            if len(ys) < min_len:
                continue
            walk = _chain(list(zip(xs.tolist(), ys.tolist())))
            if len(walk) < min_len:
                continue
            steps = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(walk, walk[1:])]
            runs, r, prev = [], 1, None
            for st in steps:
                if st[0] != 0 and st[1] != 0:      # diagonal: run ends
                    runs.append(r)
                    r, prev = 1, None
                elif prev is None or st == prev:
                    r += 1
                    prev = st
                else:                               # orthogonal turn = corner
                    runs.append(r)
                    r, prev = 1, st
            runs.append(r)
            for k in range(1, len(runs) - 1):
                a, m, b = runs[k - 1], runs[k], runs[k + 1]
                if m + 2 <= a and m + 2 <= b:
                    issues.append({"at": walk[min(sum(runs[:k]), len(walk) - 1)], "runs": runs[max(0, k - 2):k + 3]})
    return issues


def banding(arr, pal, min_len=4):
    """1-px intermediate steps that run parallel to their neighbours (ramp levels
    stacked like contour lines)."""
    info = pal.info
    h, w = arr.shape
    ramp = np.array([hash(info[i][0]) if info[i][0] else 0 for i in range(len(info))])
    lvl = np.array([info[i][1] if info[i][1] is not None else -9 for i in range(len(info))])
    R, Lv = ramp[arr], lvl[arr]
    hits = np.zeros(arr.shape, bool)
    for dx, dy in ((1, 0), (0, 1)):
        Ra, La = _shift(R, dx, dy, 0), _shift(Lv, dx, dy, -9)
        Rb, Lb = _shift(R, -dx, -dy, 0), _shift(Lv, -dx, -dy, -9)
        mid = (arr > 0) & (Ra == R) & (Rb == R) & (((La == Lv - 1) & (Lb == Lv + 1)) | ((La == Lv + 1) & (Lb == Lv - 1)))
        hits |= mid
    lab, n = ndimage.label(hits, structure=np.ones((3, 3)))
    bands = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) >= min_len:
            bands.append({"at": (int(xs[0]), int(ys[0])), "len": int(len(ys))})
    return bands


def pillow(arr, pal, min_size=40):
    """Shading that follows distance-to-edge rather than a light direction."""
    info = pal.info
    names = {}
    rid = np.zeros(arr.shape, int)
    for i, (r, _) in enumerate(info):
        if r:
            names.setdefault(r, len(names) + 1)
    lut = np.array([names.get(info[i][0], 0) for i in range(len(info))])
    lvl = np.array([info[i][1] if info[i][1] is not None else 0 for i in range(len(info))])
    rid = lut[arr]
    out = []
    for r, k in names.items():
        lab, n = ndimage.label(rid == k)
        for i in range(1, n + 1):
            m = lab == i
            if m.sum() < min_size:
                continue
            L = lvl[arr][m].astype(float)
            if L.std() < 0.3 or len(np.unique(L)) < 3:
                continue
            d = ndimage.distance_transform_edt(m)[m]
            yy, xx = np.nonzero(m)
            c_dist = np.corrcoef(L, d)[0, 1] if d.std() > 0 else 0
            best = 0
            for ang in range(0, 360, 45):
                p = xx * math.cos(math.radians(ang)) + yy * math.sin(math.radians(ang))
                if p.std() > 0:
                    best = max(best, np.corrcoef(L, p)[0, 1])
            if c_dist > 0.55 and c_dist > best + 0.15:
                out.append({"ramp": r, "at": (int(xx.mean()), int(yy.mean())), "size": int(m.sum()),
                            "corr_edge": round(float(c_dist), 2), "corr_light": round(float(best), 2)})
    return out


def ramp_report(pal, used):
    flat = []
    for name, cols in pal.ramps.items():
        if len(cols) < 3:
            continue
        a = rgb_to_oklab(cols[0])
        b = rgb_to_oklab(cols[-1])
        ha = math.degrees(math.atan2(a[2], a[1]))
        hb = math.degrees(math.atan2(b[2], b[1]))
        ca, cb = math.hypot(a[1], a[2]), math.hypot(b[1], b[2])
        dh = abs((hb - ha + 180) % 360 - 180)
        if min(ca, cb) > 0.03 and dh < 8:
            flat.append(name)
    return {"unique_colors_used": int(len(used)), "flat_ramps": flat}


def noise(arr):
    """Average number of distinct colours in 3x3 windows (opaque areas)."""
    h, w = arr.shape
    vals = []
    for y in range(0, h - 2, 2):
        for x in range(0, w - 2, 2):
            blk = arr[y:y + 3, x:x + 3]
            if (blk > 0).all():
                vals.append(len(np.unique(blk)))
    return float(np.mean(vals)) if vals else 0.0


def contrast(arr, pal):
    lum = np.array([rgb_to_oklab(c)[0] for c in pal.colors])
    v = lum[arr][arr > 0]
    if not v.size:
        return 0.0
    return float(np.percentile(v, 97) - np.percentile(v, 3))


EMISSIVE = ("light", "fire", "glow", "amber", "pink", "cyan", "sun")


def unlit_lights(arr, pal):
    """Bright emissive clusters whose surroundings are not lighter than the
    scene average: a light source that lights nothing."""
    lum = np.array([rgb_to_oklab(c)[0] for c in pal.colors])
    em = np.zeros(arr.shape, bool)
    for i, (r, lv) in enumerate(pal.info):
        if r in EMISSIVE and lv is not None and lv >= len(pal.ramps[r]) - 2 and lum[i] > 0.75:
            em |= arr == i
    lab, n = ndimage.label(em)
    L = lum[arr]
    base = L[arr > 0].mean() if (arr > 0).any() else 0
    out = []
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() < 2:
            continue
        ring = ndimage.binary_dilation(m, iterations=6) & ~ndimage.binary_dilation(m, iterations=1) & (arr > 0)
        if ring.sum() < 8:
            continue
        if L[ring].mean() <= base + 0.02:
            ys, xs = np.nonzero(m)
            out.append((int(xs.mean()), int(ys.mean())))
    return out


def outline_weight(arr, pal):
    """Share of the silhouette edge that is 2+ px of outline-dark colour
    (uneven line weight). Only meaningful for sprites on transparency."""
    opaque = arr > 0
    if opaque.all():
        return 0.0
    lvl = np.array([lv if lv is not None else 9 for _, lv in pal.info])
    dark = opaque & (lvl[arr] == 0)
    edge = opaque & ~ndimage.binary_erosion(opaque)
    second = ndimage.binary_erosion(opaque) & ~ndimage.binary_erosion(opaque, iterations=2)
    e_dark = dark & edge
    if e_dark.sum() == 0:
        return 0.0
    thick = ndimage.binary_dilation(e_dark) & second & dark
    return float(thick.sum() / e_dark.sum())


def focal_contrast(arr, pal, tile=16):
    """Value range of the most contrasty tile minus the median tile's range."""
    lum = np.array([rgb_to_oklab(c)[0] for c in pal.colors])
    L = lum[arr]
    h, w = arr.shape
    rngs = []
    for y in range(0, h - tile + 1, tile // 2):
        for x in range(0, w - tile + 1, tile // 2):
            blk = L[y:y + tile, x:x + tile][arr[y:y + tile, x:x + tile] > 0]
            if blk.size > tile:
                rngs.append(np.percentile(blk, 95) - np.percentile(blk, 5))
    if len(rngs) < 4:
        return 1.0
    return float(max(rngs) - np.median(rngs))


def lint(doc, ignore=None, arr=None):
    arr = doc.composite() if arr is None else arr
    opaque = int((arr > 0).sum()) or 1
    o = orphans(arr, ignore)
    d = doubles(arr)
    j = jaggies(arr)
    b = banding(arr, doc.pal)
    p = pillow(arr, doc.pal)
    rr = ramp_report(doc.pal, np.unique(arr[arr > 0]))
    nz = noise(arr)
    ct = contrast(arr, doc.pal)
    ul = unlit_lights(arr, doc.pal)
    ow = outline_weight(arr, doc.pal)
    fc = focal_contrast(arr, doc.pal)
    pen = {
        "orphans": min(20, len(o) / opaque * 1500),
        "doubles": min(10, len(d) * 0.5),
        "jaggies": min(15, len(j) * 1.5),
        "banding": min(15, sum(x["len"] for x in b) * 0.4),
        "pillow": min(20, len(p) * 7),
        "flat_ramps": min(9, len(rr["flat_ramps"]) * 3),
        "noise": min(10, max(0, nz - 3.6) * 8),
        "contrast": min(10, max(0, 0.45 - ct) * 40),
        "unlit_lights": min(10, len(ul) * 4),
        "outline_weight": min(8, max(0, ow - 0.15) * 30),
        "focal_contrast": min(8, max(0, 0.18 - fc) * 60),
    }
    pen = {k: v * WEIGHTS.get(k, 1.0) for k, v in pen.items()}
    score = max(0, round(100 - sum(pen.values())))
    return {
        "score": score,
        "penalties": {k: round(v, 1) for k, v in pen.items()},
        "orphans": {"count": len(o), "sample": [tuple(map(int, t)) for t in o[:15]]},
        "doubles": {"count": len(d), "sample": d[:15]},
        "jaggies": j[:12],
        "banding": b[:12],
        "pillow": p[:8],
        "palette": rr,
        "noise_3x3": round(nz, 2),
        "value_range": round(ct, 3),
        "unlit_lights": ul[:8],
        "outline_weight": round(ow, 3),
        "focal_contrast": round(fc, 3),
    }


def summarize(rep):
    lines = [f"technique score {rep['score']}/100  penalties: " +
             ", ".join(f"{k} -{v}" for k, v in rep["penalties"].items() if v > 0)]
    if rep["orphans"]["count"]:
        lines.append(f"orphans: {rep['orphans']['count']} e.g. {rep['orphans']['sample'][:6]}")
    if rep["doubles"]["count"]:
        lines.append(f"doubled corners: {rep['doubles']['count']} e.g. {rep['doubles']['sample'][:6]}")
    for jg in rep["jaggies"][:5]:
        lines.append(f"jaggy at {jg['at']} runs {jg['runs']}")
    for bd in rep["banding"][:5]:
        lines.append(f"banding at {bd['at']} length {bd['len']}")
    for pl in rep["pillow"]:
        lines.append(f"pillow shading in '{pl['ramp']}' near {pl['at']} (edge corr {pl['corr_edge']} vs light {pl['corr_light']})")
    if rep["palette"]["flat_ramps"]:
        lines.append(f"ramps without hue shift: {rep['palette']['flat_ramps']}")
    for u in rep.get("unlit_lights", [])[:4]:
        lines.append(f"light source at {u} lights nothing around it")
    lines.append(f"colours used {rep['palette']['unique_colors_used']}, noise {rep['noise_3x3']}, value range {rep['value_range']}")
    return "\n".join(lines)

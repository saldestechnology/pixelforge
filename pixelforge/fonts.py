"""Pixel fonts and sign-lettering styles.

Two original bitmap fonts:
  - "5x7": the main sign font (A-Z, 0-9, a few symbols)
  - "3x5": a small font for distant signs and fine print

Lettering styles, each drawn into a Doc:
  - neon(): glass tubes, with a bright core, a 1-px glow halo and dark mounting clips
  - channel(): 3-D channel letters, with a lit face and an extruded side that gives depth
  - painted(): a faded painted sign, worn away by noise
  - lightbox(): a backlit box sign with a frame and lettering cut out of the glow
"""
from __future__ import annotations

import numpy as np

F57 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": [".#.", "##.", ".#.", ".#.", ".#.", ".#.", "###"],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
    "-": ["...", "...", "...", "###", "...", "...", "..."],
    ".": [".", ".", ".", ".", ".", ".", "#"],
    "!": ["#", "#", "#", "#", "#", ".", "#"],
    "'": ["#", "#", ".", ".", ".", ".", "."],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
}

F35 = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": [".##", "#..", "#.#", "#.#", ".##"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "J": ["..#", "..#", "..#", "#.#", ".#."],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"], "N": ["##.", "#.#", "#.#", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."], "P": ["##.", "#.#", "##.", "#..", "#.."],
    "Q": [".#.", "#.#", "#.#", "##.", ".##"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    "W": ["#.#", "#.#", "###", "###", "#.#"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "Z": ["###", "..#", ".#.", "#..", "###"],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"],
    "2": ["##.", "..#", ".#.", "#..", "###"], "3": ["##.", "..#", ".#.", "..#", "##."],
    "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "##.", "..#", "##."],
    "6": [".##", "#..", "###", "#.#", "###"], "7": ["###", "..#", ".#.", ".#.", ".#."],
    "8": ["###", "#.#", "###", "#.#", "###"], "9": ["###", "#.#", "###", "..#", "##."],
    " ": ["..", "..", "..", "..", ".."], "-": ["...", "...", "###", "...", "..."],
    ".": [".", ".", ".", ".", "#"], "!": ["#", "#", "#", ".", "#"], "&": [".#.", "#.#", ".#.", "#.#", ".##"],
    "'": ["#", "#", ".", ".", "."],
}

FONTS = {"5x7": F57, "3x5": F35}


def text_mask(text: str, font: str = "5x7", spacing: int = 1, scale: int = 1, bold: bool = False,
              serif: bool = False) -> np.ndarray:
    """Boolean mask of `text`. Unknown characters render as spaces.

    bold: 2-px vertical stems. scale: integer upscaling (2 gives display
    lettering with 2-px strokes). serif: slab serifs on the stem ends, added
    after scaling (leave extra `spacing` for them)."""
    if serif:
        ms = [text_mask(c, font, 0, scale, bold) for c in text]
        ms = [add_serifs(m) for m in ms]
        h = ms[0].shape[0]
        sp = spacing * scale
        w = sum(m.shape[1] for m in ms) + sp * (len(ms) - 1)
        out = np.zeros((h, w), bool)
        x = 0
        for m in ms:
            out[:, x:x + m.shape[1]] = m
            x += m.shape[1] + sp
        return out
    f = FONTS[font]
    glyphs = [f.get(c, f.get(c.upper(), f[" "])) for c in text]
    h = len(f[" "])
    w = sum(len(g[0]) + spacing + (1 if bold else 0) for g in glyphs) - spacing
    m = np.zeros((h, max(w, 1)), bool)
    x = 0
    for g in glyphs:
        gw = len(g[0])
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "#":
                    m[j, x + i] = True
                    if bold:
                        m[j, x + i + 1] = True
        x += gw + spacing + (1 if bold else 0)
    if scale > 1:
        m = np.kron(m, np.ones((scale, scale), bool))
    return m


def add_serifs(m: np.ndarray) -> np.ndarray:
    """Slab serifs: widen the top and bottom ends of vertical stems by 1 px each
    side (the mask is padded by 1 px left and right to make room)."""
    m = np.pad(m, ((0, 0), (1, 1)))
    out = m.copy()
    h, w = m.shape
    for y in range(h):
        for x in range(1, w - 1):
            if not m[y, x]:
                continue
            up = y > 0 and m[y - 1, x]
            dn = y < h - 1 and m[y + 1, x]
            if (dn and not up and y <= 1) or (up and not dn and y >= h - 2):
                if not m[y, x - 1]:
                    out[y, x - 1] = True
                if not m[y, x + 1]:
                    out[y, x + 1] = True
    return out


def outline(m: np.ndarray, width: int = 1) -> np.ndarray:
    """Hollow letters: the 1-px ring just outside the glyph (padded to fit)."""
    m = np.pad(m, width)
    from scipy import ndimage
    grown = ndimage.binary_dilation(m, structure=np.ones((3, 3), bool), iterations=width)
    return grown & ~m


def stack_mask(text: str, font: str = "5x7", gap: int = 1) -> np.ndarray:
    """Letters stacked vertically and centred (for blade signs)."""
    ms = [text_mask(c, font) for c in text]
    w = max(m.shape[1] for m in ms)
    h = sum(m.shape[0] for m in ms) + gap * (len(ms) - 1)
    out = np.zeros((h, w), bool)
    y = 0
    for m in ms:
        x = (w - m.shape[1]) // 2
        out[y:y + m.shape[0], x:x + m.shape[1]] = m
        y += m.shape[0] + gap
    return out


def _put(d, m, x, y, color):
    H, W = d.h, d.w
    hh, ww = m.shape
    ys, xs = np.nonzero(m)
    ys, xs = ys + y, xs + x
    ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
    d.L[ys[ok], xs[ok]] = d.pal.c(color)


def _shift(m, dy, dx):
    out = np.zeros_like(m)
    h, w = m.shape
    ys, ye = max(0, dy), min(h, h + dy)
    xs, xe = max(0, dx), min(w, w + dx)
    out[ys:ye, xs:xe] = m[ys - dy:ye - dy, xs - dx:xe - dx]
    return out


def _pad(m, p):
    return np.pad(m, p)


def neon(d, text_or_mask, x, y, ramp, font="5x7", backing=None, clips="night:2"):
    """Glass-tube neon: a bright core, a 1-px glow halo on the backing, and small
    mounting clips. Returns the full footprint mask in doc coordinates."""
    m = text_mask(text_or_mask, font) if isinstance(text_or_mask, str) else text_or_mask
    m = _pad(m, 1)
    halo = (m | _shift(m, 1, 0) | _shift(m, -1, 0) | _shift(m, 0, 1) | _shift(m, 0, -1)) & ~m
    if backing:
        _put(d, halo, x - 1, y - 1, f"{ramp}:1")
    _put(d, m, x - 1, y - 1, f"{ramp}:3")
    # tube ends and corners cool off a little: they read as bent glass
    ends = m & ((_shift(m, 0, 1) ^ _shift(m, 0, -1)) & ~(_shift(m, 1, 0) | _shift(m, -1, 0)) |
                (_shift(m, 1, 0) ^ _shift(m, -1, 0)) & ~(_shift(m, 0, 1) | _shift(m, 0, -1)))
    _put(d, ends, x - 1, y - 1, f"{ramp}:2")
    if clips:
        ys, xs = np.nonzero(m & ~_shift(m, -1, 0) & ~_shift(m, 1, 0) | (m & ~_shift(m, 0, -1) & ~_shift(m, 0, 1)))
        for k, (yy, xx) in enumerate(zip(ys, xs)):
            if k % 5 == 0 and halo.shape[0] > yy + 1 and not m[min(yy + 1, m.shape[0] - 1), xx]:
                d.px(x - 1 + xx, y + yy, clips)
    full = np.zeros((d.h, d.w), bool)
    ys, xs = np.nonzero(m | halo)
    ys, xs = ys + y - 1, xs + x - 1
    ok = (ys >= 0) & (ys < d.h) & (xs >= 0) & (xs < d.w)
    full[ys[ok], xs[ok]] = True
    return full


def channel(d, text_or_mask, x, y, face, side, edge=None, font="5x7", depth=(1, 1)):
    """3-D channel letters: the side is extruded down and to the right by `depth`
    (dy, dx) in the side colour, the face goes on top, and an optional lit top edge."""
    m = text_mask(text_or_mask, font) if isinstance(text_or_mask, str) else text_or_mask
    dy, dx = depth
    for k in range(1, max(dy, dx) + 1):
        _put(d, m, x + min(k, dx), y + min(k, dy), side)
    _put(d, m, x, y, face)
    if edge:
        top = m & ~_shift(m, 1, 0)
        _put(d, top, x, y, edge)
    return m


def painted(d, text_or_mask, x, y, color, wear=0.25, seed=0, font="5x7", shade=None, region=None):
    """Faded painted lettering. `wear` removes paint in clumps; `shade` (optional)
    is used for partly worn pixels. Only paints inside `region` if given."""
    m = text_or_mask if not isinstance(text_or_mask, str) else text_mask(text_or_mask, font)
    rng = np.random.default_rng(seed)
    from scipy import ndimage
    noise = ndimage.gaussian_filter(rng.random(m.shape), 0.8)
    noise = (noise - noise.min()) / (np.ptp(noise) + 1e-6)
    keep = m & (noise > wear)
    thin = m & (noise > wear * 0.6) & ~keep
    full = np.zeros((d.h, d.w), bool)
    hh, ww = m.shape
    sl = (slice(max(0, y), min(d.h, y + hh)), slice(max(0, x), min(d.w, x + ww)))
    sub = (slice(sl[0].start - y, sl[0].stop - y), slice(sl[1].start - x, sl[1].stop - x))
    reg = np.ones((d.h, d.w), bool) if region is None else region
    k2 = np.zeros((d.h, d.w), bool); k2[sl] = keep[sub]
    t2 = np.zeros((d.h, d.w), bool); t2[sl] = thin[sub]
    d.L[k2 & reg] = d.pal.c(color)
    if shade:
        d.L[t2 & reg] = d.pal.c(shade)
    full[sl] = m[sub]
    return full


def lightbox(d, text, x, y, glow_ramp, frame="night:1", font="5x7", pad=(2, 3), letter="night:0", snow=None, **kw):
    """A backlit box sign: a frame, a glowing panel (bright in the middle and
    darker at the ends) and dark letters (text or a mask; extra keywords go to
    text_mask, e.g. bold=True). Returns (x, y, w, h)."""
    m = text_mask(text, font, **kw) if isinstance(text, str) else text
    ph, pw = pad
    w, h = m.shape[1] + 2 * pw + 2, m.shape[0] + 2 * ph + 2
    d.rect(x, y, w, h, frame)
    xs = np.arange(w - 2)
    lvl = np.where(np.abs(xs - (w - 3) / 2) < (w - 2) * 0.3, 3, 2)
    for i, lv in enumerate(lvl):
        d.rect(x + 1 + i, y + 1, 1, h - 2, f"{glow_ramp}:{lv}")
    d.rect(x + 1, y + h - 2, w - 2, 1, f"{glow_ramp}:1")
    _put(d, m, x + 1 + pw, y + 1 + ph, letter)
    if snow:
        d.rect(x, y - 1, w, 1, snow)
    return x, y, w, h


# ------------------------------------------------------------ display faces
# Each face has its own construction, so signs differ in more than weight.
ROUND = {   # heavy rounded display face, 2-px strokes, 6x8: shopfront letters
    "N": ["##..##", "###.##", "###.##", "######", "##.###", "##.###", "##..##", "##..##"],
    "O": [".####.", "######", "##..##", "##..##", "##..##", "##..##", "######", ".####."],
    "D": ["#####.", "######", "##..##", "##..##", "##..##", "##..##", "######", "#####."],
    "L": ["##....", "##....", "##....", "##....", "##....", "##....", "######", "######"],
    "E": ["######", "######", "##....", "#####.", "#####.", "##....", "######", "######"],
    "B": ["#####.", "######", "##..##", "#####.", "######", "##..##", "######", "#####."],
    "A": [".####.", "######", "##..##", "##..##", "######", "######", "##..##", "##..##"],
    "R": ["#####.", "######", "##..##", "######", "#####.", "##.##.", "##..##", "##..##"],
    "S": [".#####", "######", "##....", "#####.", ".#####", "....##", "######", "#####."],
    "I": ["##", "##", "##", "##", "##", "##", "##", "##"],
    " ": ["...", "...", "...", "...", "...", "...", "...", "..."],
}
DIDONE = {  # tall high-contrast serif, 13 rows: thick 2-px stems, 1-px hairlines, bracketed serifs
    "H": ["####.####", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".#######.",
          ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.", "####.####"],
    "O": ["..#####..", ".##...##.", "##.....##", "##.....##", "##.....##", "##.....##", "##.....##",
          "##.....##", "##.....##", "##.....##", "##.....##", ".##...##.", "..#####.."],
    "T": ["########", "#..##..#", "...##...", "...##...", "...##...", "...##...", "...##...",
          "...##...", "...##...", "...##...", "...##...", "...##...", "..####.."],
    "E": ["########", ".##....#", ".##.....", ".##.....", ".##..#..", ".#####..", ".##..#..",
          ".##.....", ".##.....", ".##.....", ".##.....", ".##....#", "########"],
    "L": ["####....", ".##.....", ".##.....", ".##.....", ".##.....", ".##.....", ".##.....",
          ".##.....", ".##.....", ".##.....", ".##.....", ".##....#", "########"],
    " ": ["....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "...."],
}
DECO = {    # tall narrow monoline face, 5x9: drawn as single neon tubes
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "#...#", "####.", "#....", "#....", "#....", "#...."],
    "E": ["#####", "#....", "#....", "#....", "###..", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#.#.#", "#.#.#", "#..##", "#..##", "#...#"],
    " ": ["..", "..", "..", "..", "..", "..", "..", "..", ".."],
}
SCRIPT = {  # lowercase script, x-height 5: one continuous neon line in a window
    "r": ["#.##", "##..", "#...", "#...", "#..."],
    "a": [".##.", "#..#", "#..#", "#.##", ".#.#"],
    "m": ["##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    "e": [".##.", "#..#", "####", "#...", ".###"],
    "n": ["#.#.", "##.#", "#..#", "#..#", "#..#"],
    " ": ["..", "..", "..", "..", ".."],
}
FONTS.update({"round": ROUND, "didone": DIDONE, "deco": DECO, "script": SCRIPT})


def italic(m: np.ndarray, slope: int = 3) -> np.ndarray:
    """Shear a mask to the right by one pixel every `slope` rows (from the bottom up)."""
    h, w = m.shape
    extra = (h - 1) // slope
    out = np.zeros((h, w + extra), bool)
    for y in range(h):
        dx = (h - 1 - y) // slope
        out[y, dx:dx + w] = m[y]
    return out


def script_word(text: str, swash: bool = True) -> np.ndarray:
    """Lowercase script, letters joined at the baseline, with an underline swash."""
    m = text_mask(text, "script", spacing=1)
    h, w = m.shape
    out = np.zeros((h + (2 if swash else 0), w + 2), bool)
    out[:h, 1:w + 1] = m
    for x in range(1, w):                       # joins: baseline ligatures between letters
        if out[h - 1, x] and not out[h - 1, x + 1] and out[h - 1, x + 2]:
            out[h - 1, x + 1] = True
    if swash:
        out[h + 1, 0:w + 2] = True
        out[h, 0] = True
        out[h, w + 1] = True
    return out

"""Build the README welcome card (docs/images/banner.png) with pixelforge itself.

A crop of the tileset level with the knight, plus a pixel-font title.
    python docs/make_banner.py
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pixelforge import Doc, render  # noqa: E402

FONT5x7 = {  # 5 wide x 7 tall, '#' = on
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
}
FONT3x5 = {
    "A": [".#.", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
    "C": [".##", "#..", "#..", "#..", ".##"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "I": ["###", ".#.", ".#.", ".#.", "###"], "L": ["#..", "#..", "#..", "#..", "###"],
    "M": ["#.#", "###", "###", "#.#", "#.#"], "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "P": ["##.", "#.#", "##.", "#..", "#.."], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": [".##", "#..", ".#.", "..#", "##."], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "N": ["#.#", "###", "###", "###", "#.#"],
    "W": ["#.#", "#.#", "###", "###", "#.#"], "H": ["#.#", "#.#", "###", "#.#", "#.#"],
    " ": ["...", "...", "...", "...", "..."], "-": ["...", "...", "###", "...", "..."],
}


def text_mask(text, font, scale, gap):
    rows = len(next(iter(font.values())))
    w = sum((len(font[c][0]) + gap) * scale for c in text) - gap * scale
    m = np.zeros((rows * scale, w), bool)
    x = 0
    for c in text:
        g = font[c]
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "#":
                    m[j * scale:(j + 1) * scale, x + i * scale:x + (i + 1) * scale] = True
        x += (len(g[0]) + gap) * scale
    return m


def stamp(d, m, x0, y0, fill_levels, ramp, outline="night:0", shadow=True):
    H, W = d.h, d.w
    big = np.zeros((H, W), bool)
    big[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = m
    if shadow:
        sh = np.roll(np.roll(big, 1, 0), 1, 1)
        ring_s = ndimage.binary_dilation(sh) & ~big
        d.L[ring_s] = d.pal.c(outline)
    ring = ndimage.binary_dilation(big, structure=np.ones((3, 3))) & ~big
    d.L[ring] = d.pal.c(outline)
    ys = np.nonzero(big.any(1))[0]
    for y in range(ys.min(), ys.max() + 1):                 # vertical gradient: light top, darker base
        t = (y - ys.min()) / max(ys.max() - ys.min(), 1)
        lv = fill_levels[min(len(fill_levels) - 1, int(t * len(fill_levels)))]
        d.L[y][big[y]] = d.pal.c(f"{ramp}:{lv}")
    top = big & ~np.roll(big, 1, 0)                          # lit top edge
    d.L[top] = d.pal.c(f"{ramp}:{fill_levels[0]}")


def main():
    spec = importlib.util.spec_from_file_location("tileset", ROOT / "pieces" / "tileset.py")
    ts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ts)
    level = ts.build()
    y0, h = 14, 96
    d = Doc(256, h, level.pal)
    d.L[:] = level.composite()[y0:y0 + h]
    title = text_mask("PIXELFORGE", FONT5x7, 2, 1)
    stamp(d, title, (256 - title.shape[1]) // 2, 6, [4, 3, 3, 2, 2, 1], "gold")
    sub = text_mask("A PIXEL ART EDITOR BUILT FOR AI", FONT3x5, 1, 1)
    stamp(d, sub, (256 - sub.shape[1]) // 2, 26, [2], "cloud", outline="night:1", shadow=False)
    out = ROOT / "docs" / "images"
    render(d, 1, checker=False).save(out / "banner_1x.png")
    render(d, 4, checker=False).save(out / "banner.png")
    print(out / "banner.png")


if __name__ == "__main__":
    main()

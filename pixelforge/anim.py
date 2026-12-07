"""Frames: sprite sheets, animated GIF export and onion-skin previews."""
from __future__ import annotations

import numpy as np
from PIL import Image

from .canvas import Doc


def sheet(frames: list[Doc], gap=0) -> Doc:
    """Lay frames side by side in one Doc (same palette as frame 0)."""
    f0 = frames[0]
    W = sum(f.w for f in frames) + gap * (len(frames) - 1)
    d = Doc(W, f0.h, f0.pal)
    x = 0
    for f in frames:
        d.L[:, x:x + f.w] = f.composite()
        x += f.w + gap
    return d


def to_gif(frames: list[Doc], path, scale=8, ms=140, bg=(40, 40, 48)):
    imgs = []
    for f in frames:
        arr = f.composite()
        lut = np.array([bg] + [c for c in f.pal.colors[1:]], np.uint8)
        im = Image.fromarray(lut[arr], "RGB").resize((f.w * scale, f.h * scale), Image.NEAREST)
        imgs.append(im.convert("P", palette=Image.ADAPTIVE))
    imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=ms, loop=0, disposal=2)
    return path


def onion(frames: list[Doc], i: int, scale=8):
    """Frame i over a faded copy of frame i-1 (for checking motion arcs)."""
    cur, prev = frames[i], frames[i - 1]
    lut = np.array([(0, 0, 0)] + list(cur.pal.colors[1:]), np.uint8)
    a = lut[cur.composite()].astype(float)
    b = lut[prev.composite()].astype(float)
    m_a = (cur.composite() > 0)[..., None]
    m_b = (prev.composite() > 0)[..., None]
    out = np.full(a.shape, 40.0)
    out = np.where(m_b, out * 0.6 + b * 0.4, out)
    out = np.where(m_a, a, out)
    im = Image.fromarray(out.astype(np.uint8), "RGB")
    return im.resize((cur.w * scale, cur.h * scale), Image.NEAREST)


def shift_region(arr, y0, y1, x0, x1, dy=0, dx=0):
    """Move a rectangular region (transparent pixels stay transparent)."""
    out = arr.copy()
    reg = arr[y0:y1, x0:x1].copy()
    out[y0:y1, x0:x1] = 0
    h, w = arr.shape
    for j in range(reg.shape[0]):
        for i in range(reg.shape[1]):
            v = reg[j, i]
            Y, X = y0 + j + dy, x0 + i + dx
            if v and 0 <= Y < h and 0 <= X < w:
                out[Y, X] = v
    return out

"""Views a language model can actually use: labelled text grid + upscaled PNGs."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .palette import luminance


def grid_text(doc, x0=0, y0=0, w=None, h=None, layer=None, legend=True):
    """Palette-index grid with row numbers and a column ruler every 8 px."""
    arr = doc.layers[layer] if layer else doc.composite()
    w = w or doc.w - x0
    h = h or doc.h - y0
    sub = arr[y0:y0 + h, x0:x0 + w]
    pad = len(str(y0 + h))
    tens = " " * (pad + 1) + "".join(
        (str((x // 8) % 10) if x % 8 == 0 else " ") for x in range(x0, x0 + w))
    ruler = " " * (pad + 1) + "".join(("|" if x % 8 == 0 else ("+" if x % 4 == 0 else "-")) for x in range(x0, x0 + w))
    lines = [f"region x={x0}..{x0 + w - 1} y={y0}..{y0 + h - 1}  (ruler digit = x//8)", tens, ruler]
    for j, row in enumerate(sub):
        lines.append(str(y0 + j).rjust(pad) + " " + "".join(doc.pal.char(int(v)) for v in row))
    if legend:
        lines.append("")
        lines.append(doc.pal.legend())
    return "\n".join(lines)


def to_rgba(doc, arr=None, bg=None):
    arr = doc.composite() if arr is None else arr
    lut = np.array([(*c, 255) for c in doc.pal.colors], np.uint8)
    lut[0] = (0, 0, 0, 0) if bg is None else (*bg, 255)
    return Image.fromarray(lut[arr], "RGBA")


def render(doc, scale=8, grid=False, checker=True, arr=None):
    img = to_rgba(doc, arr)
    w, h = img.size
    big = img.resize((w * scale, h * scale), Image.NEAREST)
    if checker:
        bgc = Image.new("RGBA", big.size, (60, 60, 68, 255))
        d = ImageDraw.Draw(bgc)
        s = max(scale * 2, 8)
        for y in range(0, big.size[1], s):
            for x in range(0, big.size[0], s):
                if (x // s + y // s) % 2:
                    d.rectangle([x, y, x + s - 1, y + s - 1], fill=(74, 74, 84, 255))
        big = Image.alpha_composite(bgc, big)
    if grid and scale >= 6:
        d = ImageDraw.Draw(big)
        for x in range(0, w * scale, scale):
            d.line([(x, 0), (x, h * scale)], fill=(0, 0, 0, 40) if (x // scale) % 8 else (255, 60, 60, 110))
        for y in range(0, h * scale, scale):
            d.line([(0, y), (w * scale, y)], fill=(0, 0, 0, 40) if (y // scale) % 8 else (255, 60, 60, 110))
    return big


def silhouette(doc, layers=None, scale=4):
    arr = doc.composite(layers)
    img = np.where(arr > 0, 20, 235).astype(np.uint8)
    return Image.fromarray(img, "L").convert("RGBA").resize((doc.w * scale, doc.h * scale), Image.NEAREST)


def value_map(doc, scale=4):
    """Greyscale by perceptual lightness: checks value structure / readability."""
    lum = np.array([luminance(c) for c in doc.pal.colors])
    arr = doc.composite()
    g = (lum[arr] * 255).clip(0, 255).astype(np.uint8)
    g[arr == 0] = 128
    return Image.fromarray(g, "L").convert("RGBA").resize((doc.w * scale, doc.h * scale), Image.NEAREST)


def review_sheet(doc, scale=None, title=""):
    """One image with: big render, 1x and 2x previews, value map, silhouette."""
    if scale is None:
        scale = max(2, min(10, 640 // max(doc.w, doc.h)))
    big = render(doc, scale=scale, checker=True)
    small_s = max(1, scale // 3)
    one = render(doc, scale=1, checker=False)
    two = render(doc, scale=2, checker=False)
    val = value_map(doc, scale=small_s)
    sil = silhouette(doc, scale=small_s)
    pad = 10
    side_w = max(two.size[0], val.size[0], sil.size[0]) + pad * 2
    H = max(big.size[1], one.size[1] + two.size[1] + val.size[1] + sil.size[1] + pad * 5) + 24
    sheet = Image.new("RGBA", (big.size[0] + side_w + pad, H), (28, 28, 34, 255))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 4), title or f"{doc.w}x{doc.h}", fill=(220, 220, 220, 255))
    sheet.alpha_composite(big, (0, 22))
    x = big.size[0] + pad
    y = 22
    for im, lab in ((one, "1x"), (two, "2x"), (val, "value"), (sil, "silhouette")):
        sheet.alpha_composite(im, (x, y))
        d.text((x + im.size[0] + 2, y), lab, fill=(150, 150, 150, 255))
        y += im.size[1] + pad
    return sheet

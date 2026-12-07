"""4-frame front walk cycle built from the finished knight sprite.

Frame plan (front view): contact, lift-left (body bobs down 1 px), contact,
lift-right. The lifted leg rises 2 px and its boot tucks; arms counter-swing:
shield and sword bob opposite to the body."""
import importlib.util
from pathlib import Path

import numpy as np

from pixelforge import Doc
from pixelforge.anim import sheet, shift_region, to_gif

BRIEF = {
    "title": "Knight walk cycle",
    "size": "4 frames of 32x32 (sheet 128x32)",
    "style": "game-ready sprite animation, readable bob and leg lift",
    "setting": "same knight as the static sprite, walking toward the viewer",
}


def _knight():
    spec = importlib.util.spec_from_file_location("knight", Path(__file__).with_name("knight.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def frames():
    base = _knight()
    a0 = base.composite()
    out = []
    for k in range(4):
        a = a0.copy()
        if k in (1, 3):
            lift_left = k == 1
            # body bobs down 1 px (everything above the hips)
            a = shift_region(a, 0, 23, 0, 32, dy=1)
            # lifted leg: raise 2 px, the other leg carries the weight
            x0, x1 = (10, 15) if lift_left else (16, 22)
            a = shift_region(a, 23, 31, x0, x1, dy=-2)
            # tuck the lifted boot (one row shorter) and darken its sole
            ys = np.nonzero(a[:, x0:x1].any(1))[0]
            if ys.size:
                a[ys.max(), x0:x1] = 0
            # counter-swing: shield up a pixel on the left-lift, sword up on the right-lift
            if lift_left:
                a = shift_region(a, 13, 27, 2, 11, dy=-1)
            else:
                a = shift_region(a, 0, 23, 23, 31, dy=-1)
        d = Doc(32, 32, base.pal)
        d.L[:] = a
        out.append(d)
    return out


def build():
    return sheet(frames())


def extra(outdir):
    to_gif(frames(), Path(outdir) / "walk.gif", scale=8, ms=150)

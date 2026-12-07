"""Cinematic post-processing: depth from layers, output size, lighting effects."""
import numpy as np

from pixelforge import Doc
from pixelforge.cinematic import Light, Look, depth_map, render_cinematic
from pixelforge.presets import PRESETS


def small_scene():
    d = Doc(40, 24, PRESETS["neon"]())
    d.layer("sky").rect(0, 0, 40, 24, "void:1")
    d.layer("wall").rect(20, 4, 20, 14, "steel:1")
    d.layer("sign").rect(26, 8, 6, 3, "pink:3")
    d.layer("street").rect(0, 18, 40, 6, "void:0")
    return d


def test_depth_map_uses_topmost_layer():
    d = small_scene()
    dm = depth_map(d, {"sky": 1.0, "wall": 0.5, "sign": 0.45, "street": 0.1})
    assert dm[2, 2] == 1.0 and dm[6, 22] == 0.5 and dm[9, 28] == 0.45 and dm[20, 5] == 0.1


def test_render_size_and_mode():
    d = small_scene()
    img = render_cinematic(d, {"sky": 1, "wall": .5, "sign": .45, "street": .1}, Look(scale=3, snow=0, grain=0))
    assert img.size == (120, 72) and img.mode == "RGB"


def test_light_brightens_its_surroundings():
    d = small_scene()
    dep = {"sky": 1, "wall": .5, "sign": .45, "street": .1}
    base = np.asarray(render_cinematic(d, dep, Look(scale=2, snow=0, grain=0, bloom=0, vignette=0)), float)
    lit = np.asarray(render_cinematic(d, dep, Look(scale=2, snow=0, grain=0, bloom=0, vignette=0,
                                                    lights=[Light(29, 9, (1, .3, .5), 10, 0.8)])), float)
    assert lit[18, 58].mean() > base[18, 58].mean() + 5          # near the sign
    assert abs(lit[2, 2].mean() - base[2, 2].mean()) < 3          # far corner barely changes


def test_wet_street_reflects_the_sign():
    d = small_scene()
    dep = {"sky": 1, "wall": .5, "sign": .45, "street": .1}
    dry = np.asarray(render_cinematic(d, dep, Look(scale=2, snow=0, grain=0, dof=0, near_blur=0, vignette=0)), float)
    wet = np.asarray(render_cinematic(d, dep, Look(scale=2, snow=0, grain=0, dof=0, near_blur=0, vignette=0,
                                                    reflect_from_y=18, reflect_strength=1.0)), float)
    col = slice(52, 64)
    assert wet[37:44, col, 0].mean() > dry[37:44, col, 0].mean()  # pink shows up mirrored below the line

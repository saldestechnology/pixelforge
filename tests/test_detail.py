"""Detail passes add believable structure without breaking the canvas."""
import numpy as np

from pixelforge import Doc
from pixelforge import detail as dt
from pixelforge.presets import PRESETS


def doc():
    pal = PRESETS["snow"]()
    pal.add_ramp("concrete", ["#2a2f3a", "#4a5160", "#6e7686", "#98a0ae"])
    pal.add_ramp("warm", ["#5a2a10", "#a5561d", "#e0943c", "#ffd27a", "#fff1c8"])
    d = Doc(48, 32, pal)
    d.layer("a").rect(0, 8, 48, 24, "wood:2")
    return d


def test_snow_caps_sit_on_top_edges():
    d = doc()
    dt.snow_caps(d, d.L > 0, seed=1)
    snow = np.isin(d.L, [d.pal.c(f"snow:{i}") for i in range(5)])
    assert snow[5:9].any() and not snow[12:].any()


def test_weathering_only_darkens_inside_mask():
    d = doc()
    before = d.L.copy()
    m = d.L > 0
    drips = np.zeros_like(m); drips[8, 10:30] = True
    dt.weathering(d, m, seed=2, streak_from=drips, damp_from=31)
    changed = d.L != before
    assert changed.any() and not (changed & ~m).any()


def test_window_lit_and_dark():
    d = doc()
    g1 = dt.window(d, 4, 12, 8, 10, lit=True, curtains=True, frame="concrete:3", sill="concrete:2")
    g2 = dt.window(d, 20, 12, 8, 10, lit=False, frame="concrete:3", sill="concrete:2")
    warm = [d.pal.c(f"warm:{i}") for i in range(5)]
    assert np.isin(d.L[g1], warm).mean() > 0.4
    assert not np.isin(d.L[g2], warm).any()


def test_light_on_surface_tints_the_core():
    d = doc()
    dt.light_on_surface(d, 24, 20, 8, 6, ("warm", [1, 2]))
    assert d.pal.info[int(d.L[20, 24])][0] == "warm"
    assert d.pal.info[int(d.L[30, 2])][0] == "wood"

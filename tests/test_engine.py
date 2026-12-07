"""Unit tests for the drawing engine and lint."""
import numpy as np
from scipy import ndimage

from pixelforge import Doc, Palette, lint
from pixelforge.canvas import ellipse_mask, even_line, pixel_perfect, bresenham
from pixelforge.ops import apply_ops
from pixelforge.palette import make_ramp, rgb_to_oklab, CHARS
from pixelforge.presets import PRESETS


def test_presets_build_and_fit_grid_chars():
    for name, f in PRESETS.items():
        pal = f()
        assert len(pal.colors) - 1 <= len(CHARS), name
        for ramp, cols in pal.ramps.items():
            lum = [rgb_to_oklab(c)[0] for c in cols]
            assert lum == sorted(lum), f"{name}:{ramp} is not dark->light"


def test_ramp_is_hue_shifted():
    cols = make_ramp(140, 5, chroma=0.12)
    a, b = rgb_to_oklab(cols[0]), rgb_to_oklab(cols[-1])
    ha = np.degrees(np.arctan2(a[2], a[1]))
    hb = np.degrees(np.arctan2(b[2], b[1]))
    assert abs((hb - ha + 180) % 360 - 180) > 8


def test_color_refs_and_steps():
    pal = Palette.generated({"red": dict(hue=25, n=5)})
    assert pal.c("red:0") == 1 and pal.c("red:-1") == 5
    assert pal.step(pal.c("red:2"), 1) == pal.c("red:3")
    assert pal.step(pal.c("red:4"), 3) == pal.c("red:4")      # clamped


def test_even_line_has_uniform_runs():
    pts = even_line(0, 0, 11, 3)
    rows = [sum(1 for p in pts if p[1] == y) for y in range(4)]
    assert max(rows) - min(rows) <= 1
    assert pts[0] == (0, 0) and pts[-1] == (11, 3)


def test_pixel_perfect_removes_l_corners():
    pts = pixel_perfect([(0, 0), (1, 0), (1, 1), (2, 1)])
    assert (1, 0) not in pts or (1, 1) not in pts


def test_ellipse_has_no_single_pixel_nubs():
    m = ellipse_mask(32, 32, 16, 16, 6, 6)
    top = np.nonzero(m.any(1))[0].min()
    assert m[top].sum() >= 3


def test_shade_follows_light_not_edges():
    pal = Palette.generated({"red": dict(hue=25, n=5)})
    d = Doc(32, 32, pal)
    d.layer("ball")
    m = ellipse_mask(32, 32, 15.5, 15.5, 11, 11)
    d.shade(m, "red", light=(-1, -1), levels=[1, 2, 3, 4])
    lvl = np.array([pal.info[v][1] if v else -1 for v in d.L.ravel()]).reshape(32, 32)
    assert lvl[10, 10] > lvl[21, 21]                         # lit top-left, dark bottom-right
    assert lint(d)["pillow"] == []


def test_lint_flags_pillow_shading():
    pal = Palette.generated({"red": dict(hue=25, n=5)})
    d = Doc(32, 32, pal)
    d.layer("b")
    m = ellipse_mask(32, 32, 15.5, 15.5, 11, 11)
    q = np.clip((ndimage.distance_transform_edt(m) / 3).astype(int), 0, 4)
    d.L[m] = np.array([pal.c(f"red:{i}") for i in range(5)])[q[m]]
    assert lint(d)["pillow"], "concentric shading should be flagged"


def test_lint_flags_orphans():
    pal = Palette.generated({"g": dict(hue=140, n=3)})
    d = Doc(8, 8, pal, bg="g:1")
    d.px(4, 4, "g:2")
    assert lint(d)["orphans"]["count"] == 1


def test_outline_auto_is_sel_out():
    d = Doc(16, 16, PRESETS["dusk"]())
    d.layer("x").ellipse(8, 8, 4, 4, "red:2")
    d.outline(color="auto")
    ring = (d.L > 0) & ~ellipse_mask(16, 16, 8, 8, 4, 4)
    ramps = {d.pal.info[v][0] for v in d.L[ring]}
    assert ramps == {"red"}


def test_ops_batch_reports_errors_without_stopping():
    d = Doc(16, 16, PRESETS["dusk"]())
    log = apply_ops(d, [{"op": "layer", "name": "a"}, {"op": "bogus"}, {"op": "rect", "x": 1, "y": 1, "w": 3, "h": 3, "c": "gold:2"}])
    assert "ERROR" in log[1] and log[2].endswith("ok")
    assert (d.L == d.pal.c("gold:2")).sum() == 9


def test_doc_json_roundtrip():
    d = Doc(8, 8, PRESETS["dusk"]())
    d.layer("a").rect(1, 1, 4, 4, "sky:3")
    d.regions["box"] = d.L > 0
    e = Doc.from_json(d.to_json())
    assert (e.composite() == d.composite()).all()
    assert e.regions["box"].sum() == 16

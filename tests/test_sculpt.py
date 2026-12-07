import numpy as np

from pixelforge import Palette
from pixelforge.sculpt import Camera, Material, Model, frame_from, render, rot, to_doc


def _scene():
    m = Model()
    m.ellipsoid((0, 1, 0), (0.5, 0.8, 0.4), "body", k=0.0)
    m.capsule((0, 1.4, 0), (0.6, 1.6, 0), 0.12, 0.05, "horn", k=0.05)
    return m


MATS = {"body": Material("body", bump=0.2), "horn": Material("horn", spec=0.5)}
PAL = Palette.generated({"body": dict(hue=120, n=6, light=(0.2, 0.8), chroma=0.08),
                         "horn": dict(hue=80, n=5, light=(0.3, 0.9), chroma=0.04),
                         "shadow": dict(hue=260, n=2, light=(0.08, 0.2), chroma=0.02)})


def test_distance_signs_and_materials():
    m = _scene()
    d, mid = m.dist(np.array([[0.1, 1.2, 0.05], [3, 3, 3]], np.float32), mats=True)
    assert d[0] < 0 < d[1]
    assert m.prims[mid[0]].mat == "body"


def test_rotation_helpers_are_orthonormal():
    for R in (rot(0.3, -0.5, 0.2), frame_from((1, -1, 0.2))):
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-5)


def test_render_lights_from_upper_left_and_casts_shadow():
    cam = Camera(target=(0, 1, 0), ext=1.3, shadow_center=(0, 0), shadow_radius=2.0)
    res = render(_scene(), MATS, size=40, ss=2, cam=cam)
    assert res.hit.mean() > 0.1
    ys, xs = np.nonzero(res.hit)
    lum = res.lum[res.hit]
    left_top = lum[(xs < xs.mean()) & (ys < ys.mean())].mean()
    right_bot = lum[(xs > xs.mean()) & (ys > ys.mean())].mean()
    assert left_top > right_bot
    assert res.shadow.max() > 0.3


def test_to_doc_quantizes_to_ramps():
    cam = Camera(target=(0, 1, 0), ext=1.3)
    res = render(_scene(), MATS, size=40, ss=2, cam=cam)
    d = to_doc(res, MATS, PAL, 40, 2)
    used = set(np.unique(d.layers["body"])) - {0}
    body_cols = {PAL.c(f"body:{k}") for k in range(6)} | {PAL.c(f"horn:{k}") for k in range(5)}
    assert used and used <= body_cols
    assert len(used) >= 5

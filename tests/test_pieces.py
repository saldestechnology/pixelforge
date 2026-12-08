"""Every example piece builds, renders and lints; tiles are seamless."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

from pixelforge import lint, render

PIECES = sorted(p for p in (Path(__file__).resolve().parents[1] / "pieces").glob("*.py"))


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("path", PIECES, ids=[p.stem for p in PIECES])
def test_piece_builds(path):
    if path.stem.endswith("_blender"):
        pytest.importorskip("bpy")
    mod = load(path)
    assert {"title", "size", "style", "setting"} <= set(mod.BRIEF)
    d = mod.build()
    assert (d.composite() > 0).any()
    img = render(d, 2, checker=False)
    assert img.size == (d.w * 2, d.h * 2)
    rep = lint(d)
    assert 0 <= rep["score"] <= 100


def test_tiles_are_seamless():
    mod = load(next(p for p in PIECES if p.stem == "tileset"))
    pal = mod._pal()
    tl = mod.tiles(pal)
    lum = np.array([__import__("pixelforge.palette", fromlist=["x"]).rgb_to_oklab(c)[0] for c in pal.colors])
    for name in ("grass", "dirt", "brick", "brick_moss", "water"):
        for t in tl[name]:
            L = lum[t]
            # wrap seam differences should look like any interior neighbour difference
            seam = np.abs(L[:, 0] - L[:, -1]).mean()
            inner = np.abs(np.diff(L, axis=1)).mean()
            assert seam <= inner * 2.5 + 0.02, f"{name} has a horizontal seam"


def test_walk_cycle_frames():
    mod = load(next(p for p in PIECES if p.stem == "knight_walk"))
    fr = mod.frames()
    assert len(fr) == 4
    assert not (fr[0].composite() == fr[1].composite()).all()

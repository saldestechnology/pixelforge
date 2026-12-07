import numpy as np

from pixelforge import Doc, Palette, fonts
from pixelforge import detail as dt
from pixelforge.cinematic import Look, render_cinematic, _composite_parallax


def _pal():
    return Palette.generated({
        "night": dict(hue=250, n=6, light=(0.1, 0.62), chroma=0.04),
        "brick": dict(hue=32, n=6, light=(0.2, 0.62), chroma=0.085),
        "brick2": dict(hue=18, n=5, light=(0.18, 0.5), chroma=0.07),
        "concrete": dict(hue=230, n=5, light=(0.2, 0.62), chroma=0.02),
        "haze": dict(hue=225, n=4, light=(0.62, 0.9), chroma=0.025),
        "snow": dict(hue=235, n=4, light=(0.62, 0.97), chroma=0.025),
        "pink": dict(hue=355, n=4, light=(0.5, 0.93), chroma=0.2),
        "warm": dict(hue=70, n=5, light=(0.45, 0.96), chroma=0.14),
    })


def test_fonts_have_consistent_glyph_heights():
    for f in fonts.FONTS.values():
        h = len(f[" "])
        for ch, g in f.items():
            assert len(g) == h, ch
            assert len({len(r) for r in g}) == 1, ch


def test_text_mask_width_and_stack():
    m = fonts.text_mask("AB")
    assert m.shape == (7, 11)
    s = fonts.stack_mask("OPEN")
    assert s.shape[0] == 4 * 7 + 3


def test_sign_styles_draw():
    d = Doc(80, 40, _pal()); d.layer("a")
    fonts.neon(d, "HI", 2, 2, "pink")
    fonts.channel(d, "HI", 20, 2, "warm:4", "warm:1")
    fonts.lightbox(d, "HI", 40, 2, "warm")
    fonts.painted(d, "HI", 2, 20, "snow:2", wear=0.0)
    assert (d.L > 0).sum() > 60


def test_brick_wall_is_varied_and_worn():
    d = Doc(64, 40, _pal()); d.layer("a")
    faces = dt.brick_wall(d, np.ones((40, 64), bool), seed=1, salt_from=39)
    assert faces.mean() > 0.5
    assert len(np.unique(d.L[faces])) >= 6


def test_parallax_moves_near_layers_more():
    d = Doc(40, 20, _pal())
    d.layer("far").rect(10, 5, 4, 4, "night:3")
    d.layer("near").rect(20, 5, 4, 4, "warm:3")
    idx, dep = _composite_parallax(d, {"far": 0.9, "near": 0.1}, 2, (5.0, 0.0))
    far_x = np.nonzero(idx == d.pal.c("night:3"))[1].min()
    near_x = np.nonzero(idx == d.pal.c("warm:3"))[1].min()
    assert far_x == 20 - 1          # shifted 0.5 native px
    assert near_x == 40 - 9         # shifted 4.5 native px
    img = render_cinematic(d, {"far": 0.9, "near": 0.1}, Look(scale=2, snow=0, camera=(5.0, 0.0), zoom=1.05))
    assert img.size == (80, 40)


def test_serif_bold_and_outline_variants():
    plain = fonts.text_mask("HI")
    bold = fonts.text_mask("HI", bold=True)
    serif = fonts.text_mask("HI", scale=2, serif=True)
    assert bold.sum() > plain.sum() and bold.shape[1] > plain.shape[1]
    assert serif.shape[0] == 14 and serif.sum() > 4 * plain.sum()
    ring = fonts.outline(fonts.text_mask("O"))
    assert ring.shape == (9, 7) and not (ring & np.pad(fonts.text_mask("O"), 1)).any()


def test_display_faces_are_distinct_designs():
    for name in ("round", "didone", "deco", "script"):
        f = fonts.FONTS[name]
        h = len(f[" "])
        assert all(len(g) == h and len({len(r) for r in g}) == 1 for g in f.values()), name
    heights = {len(fonts.FONTS[n][" "]) for n in ("5x7", "round", "didone", "deco", "script")}
    assert len(heights) == 5                       # every face has its own proportions
    assert fonts.italic(fonts.text_mask("L")).shape[1] > fonts.text_mask("L").shape[1]
    w = fonts.script_word("ramen")
    assert w[-1].all()                             # the underline swash

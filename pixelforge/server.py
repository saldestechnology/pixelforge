"""MCP server: pixel-art tools designed for a language model.

Run:  python -m pixelforge.server        (stdio)
Docs live in memory and are autosaved as JSON under $PIXELFORGE_DIR (default ./work).
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path

try:
    from mcp.server.mcpserver import MCPServer as _Server, Image
except ImportError:  # mcp < 2
    from mcp.server.fastmcp import FastMCP as _Server, Image

from .canvas import Doc
from .lint import lint, summarize
from .ops import apply_ops
from .palette import Palette
from .presets import PRESETS
from .views import grid_text, render, review_sheet, silhouette

WORK = Path(os.environ.get("PIXELFORGE_DIR", "work"))
WORK.mkdir(parents=True, exist_ok=True)
DOCS: dict[str, Doc] = {}
UNDO: dict[str, list[str]] = {}
UNDO_DEPTH = 15

mcp = _Server("pixelforge", instructions=(
    "Pixel-art editor for models. Workflow: new_canvas -> apply (batched ops) -> "
    "review (image + lint) -> fix with apply/patch -> export. Colours are 'ramp:level' "
    "(0 = darkest). Materials: clumps (foliage/moss), blocks (stone), strands (bark/hair). "
    "Light: shade, light_spill, rim_light, cast_shadow. Hand passes: crop_view a region, patch it, "
    "compare/undo. outline(color='auto') for sel-out."))


def _png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Image(data=buf.getvalue(), format="png")


def _doc(name):
    if name not in DOCS:
        p = WORK / f"{name}.json"
        if not p.exists():
            raise ValueError(f"no canvas '{name}'")
        DOCS[name] = Doc.from_json(p.read_text())
    return DOCS[name]


def _save(name):
    (WORK / f"{name}.json").write_text(DOCS[name].to_json())


@mcp.tool()
def new_canvas(name: str, width: int, height: int, palette: str | dict = "dusk", bg: str | None = None) -> str:
    """Create a canvas. palette: preset name (see list_presets) or {ramp: [hex dark->light]}
    or {ramp: {"hue":deg,"n":5,"chroma":0.12}} to generate hue-shifted ramps."""
    if isinstance(palette, str):
        pal = PRESETS[palette]()
    elif all(isinstance(v, dict) for v in palette.values()):
        pal = Palette.generated(palette)
    else:
        pal = Palette.from_dict(palette)
    DOCS[name] = Doc(width, height, pal, bg)
    _save(name)
    return f"created {name} {width}x{height}\n" + pal.legend()


@mcp.tool()
def list_presets() -> str:
    """Palette presets with their ramps."""
    return "\n\n".join(f"[{k}]\n{f().legend()}" for k, f in PRESETS.items())


@mcp.tool()
def add_ramp(name: str, ramp: str, colors: list[str] | None = None, hue: float | None = None,
             n: int = 5, chroma: float = 0.12) -> str:
    """Add a ramp: explicit hex colours (dark->light) or a generated hue-shifted ramp."""
    from .palette import make_ramp
    d = _doc(name)
    d.pal.add_ramp(ramp, colors if colors else make_ramp(hue, n, chroma=chroma))
    _save(name)
    return d.pal.legend()


@mcp.tool()
def apply(name: str, ops: list[dict]) -> str:
    """Apply a batch of operations (see ops.py doc). Returns per-op status plus a
    one-line lint summary so you can catch problems early."""
    d = _doc(name)
    UNDO.setdefault(name, []).append(d.to_json())
    del UNDO[name][:-UNDO_DEPTH]
    log = apply_ops(d, ops)
    _save(name)
    rep = lint(d)
    errs = [l for l in log if "ERROR" in l]
    return f"{len(log) - len(errs)} ok, {len(errs)} errors\n" + "\n".join(errs) + f"\n{summarize(rep).splitlines()[0]}"


@mcp.tool()
def undo(name: str, steps: int = 1) -> str:
    """Undo the last `steps` apply calls on this canvas."""
    st = UNDO.get(name, [])
    if not st:
        return "nothing to undo"
    for _ in range(min(steps, len(st))):
        state = st.pop()
    DOCS[name] = Doc.from_json(state)
    _save(name)
    return f"undone; {len(st)} more steps available"


@mcp.tool()
def crop_view(name: str, x: int, y: int, w: int, h: int, grid: bool = True) -> list:
    """Zoomed image of one region plus its text grid with absolute coordinates.
    The main view for hand passes on large canvases."""
    from PIL import Image as PI
    d = _doc(name)
    scale = max(4, min(24, 480 // max(w, h)))
    img = render(d, scale=1, checker=False).crop((x, y, x + w, y + h))
    big = img.resize((w * scale, h * scale), PI.NEAREST)
    if grid and scale >= 8:
        from PIL import ImageDraw
        dr = ImageDraw.Draw(big)
        for i in range(w):
            c = (255, 60, 60, 120) if (x + i) % 8 == 0 else (0, 0, 0, 40)
            dr.line([(i * scale, 0), (i * scale, h * scale)], fill=c)
        for j in range(h):
            c = (255, 60, 60, 120) if (y + j) % 8 == 0 else (0, 0, 0, 40)
            dr.line([(0, j * scale), (w * scale, j * scale)], fill=c)
    return [_png(big), grid_text(d, x, y, w, h, legend=True)]


@mcp.tool()
def define_region(name: str, region: str, mask: dict) -> str:
    """Name a selection (any mask spec) so later ops can use {"region": region}."""
    from .ops import build_mask
    d = _doc(name)
    d.regions[region] = build_mask(d, mask)
    _save(name)
    return f"region '{region}': {int(d.regions[region].sum())} px"


@mcp.tool()
def view_grid(name: str, x: int = 0, y: int = 0, w: int | None = None, h: int | None = None,
              layer: str | None = None) -> str:
    """Text grid of palette chars with row numbers and an 8-px column ruler.
    Use a region for canvases larger than ~64 px."""
    d = _doc(name)
    return grid_text(d, x, y, w, h, layer)


@mcp.tool()
def view_image(name: str, scale: int = 8, grid: bool = False, layer: str | None = None):
    """Upscaled render (nearest neighbour) returned as an image."""
    d = _doc(name)
    return _png(render(d, scale=scale, grid=grid, arr=d.layers[layer] if layer else None))


@mcp.tool()
def review(name: str) -> list:
    """Review sheet (big render, 1x, 2x, value map, silhouette) + full lint report."""
    d = _doc(name)
    return [_png(review_sheet(d, title=name)), summarize(lint(d))]


@mcp.tool()
def lint_report(name: str) -> str:
    """Full lint JSON: orphans, doubled corners, jaggies, banding, pillow shading, ramps."""
    return json.dumps(lint(_doc(name)), indent=1, default=str)


@mcp.tool()
def layers(name: str) -> str:
    d = _doc(name)
    return "\n".join(f"{'*' if k == d.active else ' '} {k}{' (hidden)' if k in d.hidden else ''}" for k in d.layers)


@mcp.tool()
def snapshot(name: str, tag: str) -> str:
    """Save a named version you can restore or compare."""
    d = _doc(name)
    (WORK / f"{name}@{tag}.json").write_text(d.to_json())
    return f"saved {name}@{tag}"


@mcp.tool()
def restore(name: str, tag: str) -> str:
    DOCS[name] = Doc.from_json((WORK / f"{name}@{tag}.json").read_text())
    _save(name)
    return f"restored {name}@{tag}"


@mcp.tool()
def compare(name: str, tag_a: str, tag_b: str | None = None, scale: int = 4):
    """Side-by-side of two versions (tag_b=None means current)."""
    from PIL import Image as PI
    a = Doc.from_json((WORK / f"{name}@{tag_a}.json").read_text())
    b = _doc(name) if tag_b is None else Doc.from_json((WORK / f"{name}@{tag_b}.json").read_text())
    ia, ib = render(a, scale), render(b, scale)
    out = PI.new("RGBA", (ia.size[0] + ib.size[0] + 8, max(ia.size[1], ib.size[1])), (20, 20, 24, 255))
    out.alpha_composite(ia, (0, 0))
    out.alpha_composite(ib, (ia.size[0] + 8, 0))
    return _png(out)


@mcp.tool()
def export(name: str, path: str | None = None, scale: int = 1) -> str:
    """Export PNG (scale 1 = true pixels)."""
    d = _doc(name)
    p = Path(path) if path else WORK / f"{name}{'' if scale == 1 else f'@{scale}x'}.png"
    render(d, scale=scale, checker=False).save(p)
    return str(p)


def main():
    mcp.run()


if __name__ == "__main__":
    main()

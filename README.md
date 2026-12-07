# pixelforge

[![CI](https://github.com/saldestechnology/pixelforge/actions/workflows/ci.yml/badge.svg)](https://github.com/saldestechnology/pixelforge/actions/workflows/ci.yml)

A pixel-art editor built for a language model to drive, with an eval loop that
measures the art against real pixel art. Use it as a Python library, as an MCP
server, or through the bundled Claude skill.

| | |
|---|---|
| ![forest](docs/images/forest_shrine_big.png) | ![tileset level](docs/images/tileset_big.png) |
| ![neon](docs/images/neon_alley_big.png) | ![reef](docs/images/coral_reef_big.png) |

![knight walk](docs/images/knight_walk.gif)

## Why

A model drawing pixels by hand can't see exact coordinates, tends toward pillow
shading, fills textures with noise and grades its own work too kindly.
pixelforge gives it:

- **Views:** a labelled text grid (row numbers, 8-px ruler), a zoomed `crop_view`, and a review sheet with the big render, 1x and 2x previews, a value map and a silhouette.
- **Palettes as named ramps:** colours are written as `ramp:level`, generated with a hue shift in OKLCH.
- **Shading from a light direction:** `shade` with dome, cylinder or bevel normals, and a sel-out `outline`.
- **Materials:** `clumps` (foliage, moss), `blocks` (cut stone), `strands` (bark, hair).
- **Light:** `light_pass`, `light_spill`, `rim_light`, `cast_shadow`, soft band `light_shafts`.
- **Region maps** for sprites, a **hand pass** with `patch`, and animation (`sheet`, `to_gif`).
- **Lint:** orphans, doubled corners, jaggies, banding, pillow shading, light sources that light nothing, and focal contrast. The weights are refit against judge scores.

## Quick start
```bash
pip install -e .                 # numpy scipy scikit-image pillow mcp
python evals/run.py knight       # render + lint -> evals/results/knight/v1/
python -m pixelforge.server      # MCP server (stdio)
```
MCP tools: `new_canvas`, `apply` (batched ops), `view_grid`, `crop_view`, `view_image`, `review`,
`lint_report`, `define_region`, `snapshot`, `restore`, `compare`, `undo`, `export`.

## Eval loop
1. `python evals/run.py <piece> --note "..."` renders a new version and lints it.
2. `python evals/pairwise.py build NAME piece:vA piece:vB` builds an A/B image. Two fresh judge models pick one, and a new version is kept only if it wins.
3. `python evals/blind.py build ROUND pieces...` mixes the pieces anonymously with reference art in `evals/references/`, which you supply and keep private. Two judges score the set using `evals/rubric.md`, then `python evals/final_report.py ROUND <pairwise answers file>` combines their scores. A run is valid only if the reference mean stays within 0.5 of its calibration.
4. Stop a piece after two rounds that gain less than 0.2, or after four rounds.

## Results so far
Blind, against eight reference pieces by working pixel artists that averaged
7.5–7.8, the pieces here score 5.1–6.8 out of 10. The best is the hand-finished
knight sprite at 6.81, which tied the weakest reference. Light and value
structure plus form-following materials helped most. Texture that ignores form
lost every time. Absolute judge scores move about ±0.5 between runs, so the
side-by-side picks decide which version is kept.

## How it was built
See [docs/how-we-built-it.md](docs/how-we-built-it.md) for the build story and results, and
[docs/prompts.md](docs/prompts.md) for the prompts that drove the session.

## Claude skill
`skill/pixel-art-studio/` holds the skill (SKILL.md and an API reference).
`python skill/build_skill.py` bundles the project into `dist/pixel-art-studio.skill`.

Reference images from other artists are never committed (see `.gitignore`).

## Development
```bash
pip install -e . pytest
pytest -q          # engine, lint, every example piece, seamless tiles, MCP server round trip
```
CI (GitHub Actions) runs the tests on Python 3.11–3.13, renders every example piece, builds the
skill, and uploads the renders and `pixel-art-studio.skill` as an artifact.

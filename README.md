<p align="center">
  <img src="docs/images/banner.png" alt="pixelforge: a pixel-art editor built for AI. A knight stands in a forest level with a rope bridge and a mossy ruin." width="100%">
</p>

<p align="center">
  <a href="https://github.com/saldestechnology/pixelforge/actions/workflows/ci.yml"><img alt="Build" src="https://img.shields.io/github/actions/workflow/status/saldestechnology/pixelforge/ci.yml?branch=main&style=for-the-badge&label=build&logo=data:image/svg%2bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA4IDgiIHNoYXBlLXJlbmRlcmluZz0iY3Jpc3BFZGdlcyI+PHJlY3QgeD0iMyIgeT0iMCIgd2lkdGg9IjIiIGhlaWdodD0iMSIgZmlsbD0iI2UwNTMyZiIvPjxyZWN0IHg9IjIiIHk9IjEiIHdpZHRoPSIyIiBoZWlnaHQ9IjEiIGZpbGw9IiNlMDUzMmYiLz48cmVjdCB4PSI0IiB5PSIxIiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjZjM3NzViIi8+PHJlY3QgeD0iMSIgeT0iMiIgd2lkdGg9IjYiIGhlaWdodD0iMSIgZmlsbD0iIzk1YTNhZiIvPjxyZWN0IHg9IjAiIHk9IjMiIHdpZHRoPSIxIiBoZWlnaHQ9IjEiIGZpbGw9IiM5NWEzYWYiLz48cmVjdCB4PSIxIiB5PSIzIiB3aWR0aD0iMiIgaGVpZ2h0PSIxIiBmaWxsPSIjZTZlZWYyIi8+PHJlY3QgeD0iMyIgeT0iMyIgd2lkdGg9IjMiIGhlaWdodD0iMSIgZmlsbD0iIzk1YTNhZiIvPjxyZWN0IHg9IjYiIHk9IjMiIHdpZHRoPSIxIiBoZWlnaHQ9IjEiIGZpbGw9IiM0ZDU1NjMiLz48cmVjdCB4PSI3IiB5PSIzIiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjOTVhM2FmIi8+PHJlY3QgeD0iMCIgeT0iNCIgd2lkdGg9IjEiIGhlaWdodD0iMSIgZmlsbD0iIzk1YTNhZiIvPjxyZWN0IHg9IjEiIHk9IjQiIHdpZHRoPSI2IiBoZWlnaHQ9IjEiIGZpbGw9IiMxNDEyMWMiLz48cmVjdCB4PSI3IiB5PSI0IiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjOTVhM2FmIi8+PHJlY3QgeD0iMCIgeT0iNSIgd2lkdGg9IjEiIGhlaWdodD0iMSIgZmlsbD0iIzk1YTNhZiIvPjxyZWN0IHg9IjEiIHk9IjUiIHdpZHRoPSIxIiBoZWlnaHQ9IjEiIGZpbGw9IiNlNmVlZjIiLz48cmVjdCB4PSIyIiB5PSI1IiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjOTVhM2FmIi8+PHJlY3QgeD0iMyIgeT0iNSIgd2lkdGg9IjIiIGhlaWdodD0iMSIgZmlsbD0iIzE0MTIxYyIvPjxyZWN0IHg9IjUiIHk9IjUiIHdpZHRoPSIxIiBoZWlnaHQ9IjEiIGZpbGw9IiM5NWEzYWYiLz48cmVjdCB4PSI2IiB5PSI1IiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjNGQ1NTYzIi8+PHJlY3QgeD0iNyIgeT0iNSIgd2lkdGg9IjEiIGhlaWdodD0iMSIgZmlsbD0iIzk1YTNhZiIvPjxyZWN0IHg9IjEiIHk9IjYiIHdpZHRoPSI1IiBoZWlnaHQ9IjEiIGZpbGw9IiM5NWEzYWYiLz48cmVjdCB4PSI2IiB5PSI2IiB3aWR0aD0iMSIgaGVpZ2h0PSIxIiBmaWxsPSIjNGQ1NTYzIi8+PHJlY3QgeD0iMiIgeT0iNyIgd2lkdGg9IjQiIGhlaWdodD0iMSIgZmlsbD0iIzRkNTU2MyIvPjwvc3ZnPg==&labelColor=272130"></a>
  <a href="pyproject.toml"><img alt="Python" src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-4a6f99?style=for-the-badge&labelColor=272130"></a>
  <a href="pixelforge/server.py"><img alt="MCP server" src="https://img.shields.io/badge/MCP-server-b88517?style=for-the-badge&labelColor=272130"></a>
  <a href="skill/pixel-art-studio/SKILL.md"><img alt="Claude skill" src="https://img.shields.io/badge/Claude-skill-c6413f?style=for-the-badge&labelColor=272130"></a>
  <a href="docs/how-we-built-it.md"><img alt="Made with pixelforge" src="https://img.shields.io/badge/art-made%20with%20pixelforge-48883a?style=for-the-badge&labelColor=272130"></a>
</p>

# pixelforge

A pixel-art editor built for a language model to drive, with an eval loop that
measures the art against real pixel art. Use it as a Python library, as an MCP
server, or through the bundled Claude skill.

![winter street at night, cinematic render](docs/images/winter_street_cinematic.png)

*Winter street at night: 320x180 indexed pixel art, lit by the cinematic renderer.
It is built in 19 depth layers: sky and clouds, two skylines, an elevated train,
a side street in perspective, worn brick buildings, signs with five distinct
typefaces, hand-drawn walkers, a three-quarter-view car on a wet street, and
foreground framing.*

![parallax camera drift](docs/images/winter_street_parallax.gif)

The same layers drive the fog, depth of field and a parallax camera drift
([MP4](docs/images/winter_street_parallax.mp4)). They also export as separate
PNGs for a game background:

![the parallax layers](docs/images/winter_street_layers.png)

| Pixel detail | Native art, 3x |
|---|---|
| ![signs close-up](docs/images/winter_street_signs_closeup.png) | ![native pixel art](docs/images/winter_street_art_big.png) |

### Pre-rendered isometric creature

An original marsh troll in the style of late-90s isometric fantasy strategy
games. It is modelled in 3-D with `pixelforge.sculpt`, rigged, and rendered to
192 px indexed sprites with idle, attack and walk cycles (he drags the club behind him on the walk). It has a two-handed smash, built hands and anatomy detail. The frost upgrade is a palette swap.

![marsh troll battle](docs/images/marsh_troll_battle.gif)

![smash key poses](docs/images/marsh_troll_smash_keys.png)

![two-handed grip close-ups](docs/images/marsh_troll_grips.png)

*Choosing the grip: the rigid wind-up grip (top) against "knuckles away from the body" (bottom), at wind-up, swing and impact.*

![grip rule comparison](docs/images/marsh_troll_grip_rule.png)

| Attack | Walk | Frost attack |
|---|---|---|
| ![attack](docs/images/marsh_troll_base_attack.gif) | ![walk](docs/images/marsh_troll_base_walk.gif) | ![frost attack](docs/images/marsh_troll_frost_attack.gif) |

**Eight directions.** Every animation renders in 8 directions, 45° apart on screen. The light stays at the upper left and the feet stay on the same pixel in every facing (`python pieces/marsh_troll.py directions OUTDIR`):

| Walk | Smash |
|---|---|
| ![walk, 8 directions](docs/images/marsh_troll_compass_walk.gif) | ![smash, 8 directions](docs/images/marsh_troll_compass_attack.gif) |

**Blender bridge (optional).** The same troll can also be skinned to a Blender armature and rendered headless with Cycles. Blender supplies geometry passes and pixelforge does the lighting and pixel conversion (`pip install pixelforge[blender]`, `pieces/marsh_troll_blender.py`). In a blind test the two pipelines came out level, 1–1:

![Blender (top) vs sculpt (bottom)](docs/images/marsh_troll_blender_vs_sculpt.png)

More pieces:

| | |
|---|---|
| ![forest](docs/images/forest_shrine_big.png) | ![tileset level](docs/images/tileset_big.png) |
| ![neon](docs/images/neon_alley_big.png) | ![reef](docs/images/coral_reef_big.png) |

![knight walk](docs/images/knight_walk.gif)

### Pre-rendered RPG hero

An original human hero, Wayfarer, in the style of late-90s pre-rendered isometric RPGs: human
scale, realistic proportions, a painted pre-rendered finish with no outlines and a soft contact
shadow. He wears a chain hauberk (a pixel-scale ring pattern), a slate surcoat with a gold hem,
steel pauldron lames and a draped red cloak, and carries a longsword and a round shield. The
templar variant is a palette swap. He has idle, walk and a diagonal sword slash, built on the
shared rig helpers in `pixelforge/rig.py` (`pieces/wayfarer_hero.py`).

![party on a dirt clearing](docs/images/wayfarer_party.gif)

| Idle | Walk | Attack | Templar |
|---|---|---|---|
| ![idle](docs/images/wayfarer_base_idle.gif) | ![walk](docs/images/wayfarer_base_walk.gif) | ![attack](docs/images/wayfarer_base_attack.gif) | ![templar](docs/images/wayfarer_templar_attack.gif) |

**Eight directions** (`python pieces/wayfarer_hero.py directions OUTDIR`, built on `pixelforge/directions.py`):

| Walk | Attack |
|---|---|
| ![walk, 8 directions](docs/images/wayfarer_compass_walk.gif) | ![attack, 8 directions](docs/images/wayfarer_compass_attack.gif) |

## Why

A model drawing pixels by hand can't see exact coordinates, tends toward pillow
shading, fills textures with noise and grades its own work too kindly.
pixelforge gives it:

- **Views:** a labelled text grid (row numbers, 8-px ruler), a zoomed `crop_view`, and a review sheet with the big render, 1x and 2x previews, a value map and a silhouette.
- **Palettes as named ramps:** colours are written as `ramp:level`, generated with a hue shift in OKLCH.
- **Shading from a light direction:** `shade` with dome, cylinder or bevel normals, and a sel-out `outline`.
- **Materials:** `clumps` (foliage, moss), `blocks` (cut stone), `strands` (bark, hair).
- **Light:** `light_pass`, `light_spill`, `rim_light`, `cast_shadow`, soft band `light_shafts`.
- **Cinematic stage** (`pixelforge.cinematic`): depth fog, light scatter, god rays, wet-street reflections, bloom, depth of field and a film grade over crisp pixel art.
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
`skill/isometric-prerendered-characters/` is a standalone skill on the method for pre-rendered isometric characters: modelling, rigging, hands on weapons, walk and attack recipes, directions, variants and how to evaluate them.
`python skill/build_skill.py` bundles the project into `dist/pixel-art-studio.skill`.

Reference images from other artists are never committed (see `.gitignore`).

## Development
```bash
pip install -e . pytest
pytest -q          # engine, lint, every example piece, seamless tiles, MCP server round trip
```
CI (GitHub Actions) runs the tests on Python 3.11–3.13, renders every example piece, builds the
skill, and uploads the renders and `pixel-art-studio.skill` as an artifact.

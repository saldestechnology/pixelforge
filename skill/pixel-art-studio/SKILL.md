---
name: pixel-art-studio
description: Make high-quality modern pixel art (sprites, characters, items/icons, scenes, environments, tilesets, walk cycles and other sprite animations) with pixelforge, a bundled pixel editor built for a model to drive, and improve it through a measured eval loop. Use this whenever the user asks for pixel art, a sprite, a game asset, a tileset or tiles, an icon set, a pixel scene or background, a sprite sheet or animation, or wants existing pixel art improved, critiqued or judged against references, even if they don't say "pixel art" explicitly (e.g. "make a 32x32 knight for my game", "draw a retro forest level", "my tiles look repetitive").
---

# Pixel Art Studio

Pixel art made by a model goes wrong in predictable ways. The model can't see
exact coordinates, it shades by distance to the edge ("pillow shading"), it
fills textures with noise and tiles them into patterns, and it grades its own
work too kindly. This skill counters each of those with a tool:

| Problem | Tool |
|---|---|
| Can't see exact pixels | Text grid with row numbers and an 8-px ruler, plus a zoomed `crop_view` |
| Picking raw colours | Named ramps (`leaf:3`), hue-shifted, so tone changes are "one step lighter" |
| Pillow shading | `shade` with a light direction and form profiles (dome, cylinder, bevel) |
| Noise textures and blobs | Material brushes: `clumps` (foliage/moss), `blocks` (stone), `strands` (bark/hair) |
| Flat, unlit scenes | `light_pass`, `light_spill`, `rim_light`, `cast_shadow`, soft band `light_shafts` |
| Grading its own work | Lint, then **independent judge subagents**, blind against references, side by side |

## 1. Set up a working project

The skill folder is read-only, so copy the project template into the working
directory once:

```bash
cp -r <skill-dir>/project ./pixelforge-work && cd pixelforge-work
pip install numpy scipy scikit-image pillow mcp --break-system-packages -q
```

Everything after this runs inside `pixelforge-work/`. Each artwork is one
Python file in `pieces/` with a `BRIEF` dict and a `build()` that returns a
`Doc`. The existing pieces are worked examples; read the closest one before
starting (see the table in section 4).

Optionally, register the MCP server (`python -m pixelforge.server`) with a
client to drive the same tools interactively. Its main tools are `new_canvas`,
`apply` (batched ops), `view_grid`, `crop_view`, `review`, `lint_report`,
`snapshot`, `undo` and `export`.

## 2. Plan before drawing

Settle these with the user (or decide and state them) before writing code:

- **Size and use:** a 16x16 icon, 32x32 sprite, 128x96 scene, 16x16 tiles, or frames.
- **Palette:** a preset (`dusk`, `forest`, `neon`, `desert`, `ocean`, `snow`) plus extra ramps via `make_ramp(hue, n, light, chroma)`. Keep it to roughly 8–12 ramps.
- **One light direction for the whole piece**, written as a constant (`LIGHT = (-1, -1)` means top-left).
- **Focal point and value plan:** what is lit, what falls into shadow, and what reads first at 1x.

## 3. Draw by asset type

### Sprites and characters (16–48 px)

Draw a **region map**: a block of letters, one per material (`h` helmet,
`a` armour, `T` tabard, …). Map each letter to a shading spec with
`paint_regions`. Then `outline(color="auto")` gives a sel-out outline: the
darkest tone of each ramp, one step lighter on the lit side, with corners
cleaned to a 1-px line.

Then do a **hand pass**: patch exact rows (`d.patch(x, y, "uxxwv…")`) for:

- **Metal:** a hot highlight, a sharp dark reflection band and bounce light. Soft banded gradients read as plastic.
- **Hands:** a fist that wraps the grip, with the grip visible between the guard and the pommel.
- **Legs:** split legs, knee plates and one plate break.
- **Colour accent:** one focal colour (a tabard, a shield) that breaks up a grey mass.
- **Ground:** contact shadow under the feet, kept fully inside the canvas. A shadow cut off at the canvas edge reads as a defect.

`pieces/knight.py` shows the full region map → outline → hand pass flow.

### Scenes and environments

Build back to front in layers. Each layer uses materials, not flat fills:

1. Sky with `gradient(..., dither=False, noise=0.07)`. Organic bands look better than checkerboard dither rows, which judges flag every time.
2. Distant layers with low contrast and desaturated, cool ramps.
3. Mid layers with `clumps(..., scallop=True)` for foliage, so crowns get lumpy silhouettes instead of blobs.
4. Focal objects with `shade`, `blocks` and `strands`.
5. Foreground framing in darker values.
6. `light_pass`: keep the focal area and rays lit and drop the rest one ramp step. Pass `keep=` for the sky and emissive pixels. This was the single biggest win on scenes.
7. Light that touches things: `rim_light` on lit edges, `light_spill` around lamps, `cast_shadow` on the ground, and light pools where rays land.

`pieces/forest_shrine.py` shows all of this.

### Tilesets and levels

Generate textures **on a torus**: stamp every clump at its wrapped positions
on a 3x3 field and keep the centre tile, so tiles repeat with no seams. Make
2–3 variants per tile and pick at random. Add rounded ledge edges, dirt that
darkens with depth, a few level-scale rocks and roots, and decorations on grass
tops.

Trees are **sprites, never tiled leaf blocks**, which read as a repeating
pattern. Draw each tree on a layer *behind* the ground tiles, based 2 px below
the grass surface, so the grass covers the trunk. Only the roots sit on the
surface, a few grass blades go in front, and a contact shadow falls away from
the light.

`pieces/tileset.py` has the torus generator, the `tree()` sprite, and the bridge
and pond details.

### Animation

Use `pixelforge.anim`: build frames as Docs, then `sheet()` for a sprite sheet
and `to_gif()` for a preview. A front walk cycle needs:

- a 1-px body bob on the passing frames
- the lifted leg raised 2 px with its boot tucked
- the shield and sword swinging against the step

See `pieces/knight_walk.py`. Pieces can define `extra(outdir)` to write GIFs or
tile sheets beside the render.

### Cinematic scenes (fog, bloom, wet streets, depth of field)

For the modern "cinematic pixel art" look, draw the scene as normal indexed
pixel art at native size (e.g. 320x180), with **one layer per depth plane**.
Then light it with `pixelforge.cinematic.render_cinematic(doc, depths, Look(...))`:

- `depths` maps each layer to a depth from 0 (camera) to 1 (horizon).
- The `Look` holds the lights and every setting below.

It upscales to the output size and adds:

- depth fog and a ground fog band
- light scatter per `Light`
- god rays from the strongest light
- wet-street reflections with puddles and ripples
- bloom
- depth of field
- teal/orange grading, snow, grain and a vignette

Lessons from the winter street piece (`pieces/winter_street.py`):

- **Expose low:** `exposure` around 0.8, a dark fog colour, and a high bloom threshold (around 0.78). A bright fog washes everything out.
- **Make figures hand-drawn sprites** of about 28 px with a rim light on the backlit edge. Generated cone shapes read as blobs. Vary their height and stride.
- **Light needs places to land:** a pool under each lamp, deep shadow under awnings, darker curbs and contact shadows.
- **Balance the frame** with a second bright accent on the opposite side of the main light.
- **Detail sells realism.** `pixelforge.detail` has passes for it: `window` (frames, sills, curtains, blinds, a figure), `shop_interior`, `weathering` (soot, streaks, damp at the base), `snow_caps`, `street_surface` (cracks, patches, lane marks), `dirty_snowbank`, small props (`trash_bags`, `bicycle`, `newspaper_box`) and `light_on_surface` (solid light zones, no dither). Let snow settle on every ledge, sign and lamp; add slush, footprints and tyre ruts; add one moving element such as a car with lit head and tail lights.
- **Use long vertical reflections** on wet ground (`Look.reflect_smear` around 6).
- **Build depth in layers, then use them for parallax.** Sky, far skyline, mid skyline, a horizontal middle-ground band (an elevated train), a street receding to a vanishing point in a gap, the main buildings, the street, and foreground framing on both sides (a pole, a figure under an umbrella). Give every layer a depth. `Look(camera=(x, y))` shifts each layer by `camera * (1 - depth)`. `render_parallax()` writes a camera-drift MP4, and `layer_stack()` exports the layers as PNGs.
- **Signs use `pixelforge.fonts`:** a 5x7 and a 3x5 bitmap font, `neon()` tubes, 3-D `channel()` letters, `lightbox()` signs and worn `painted()` ghost signs. A ghost sign paints over the mortar too. **Give every sign its own typeface, not just a bolder or outlined version of one font.** `fonts.py` has `round` (heavy rounded shop lettering), `didone` (tall high-contrast serif for painted hotel signs), `deco` (tall narrow monoline for neon tubes), `script` with `script_word()` (lowercase window neon with a swash) and `italic()`. Use `bold=True` for 2-px stems and `outline()` for hollow letters. Add a dark keyline or an extruded side for depth.
- **Brick walls use `detail.brick_wall()`:** each brick gets its own tone, a lit top and a shaded bottom. Wear comes from chips, spalls, eroded joints, missing bricks, stepped cracks, salt bloom and a repair patch. A dark warehouse uses the same pass on the `night` ramp.
- **Characters are 14x30 sprites** with a hat or hair, face shading, an eye, a scarf, coat folds, buttons, hands and boot highlights. Hats and shoulders catch a top light. Set `wet_depths` so people and cars stay dry when reflections are added.
- **Draw vehicles and boxy props in three-quarter view, not flat profile.** Offset the profile by a small vector toward the scene's vanishing point to get the far side. Fill the quads between the near and far edges as top surfaces: lighter tones, with glass and snow on them. Draw back to front: shadow, far wheels, tops, nose, near side, near wheels (see `draw_car` in `pieces/winter_street.py`).
- **Keep the indexed `Doc` as the editable source.** The cinematic output is RGB and isn't linted.

### Icons and items

Use 16x16 with a strong silhouette and sel-out outlines. Glints are 2-px clusters
or a small cross *inside* the outline, never a single stray pixel. Stagger
stacked items such as coins so each one reads. See `pieces/item_icons.py`.

## 4. Examples to read first

| Asking for | Read |
|---|---|
| character / sprite | `pieces/knight.py` |
| animation | `pieces/knight_walk.py` |
| icons / items | `pieces/item_icons.py` |
| outdoor scene | `pieces/forest_shrine.py` |
| night / neon / emissive light | `pieces/neon_alley.py`, `pieces/winter_cabin.py` |
| underwater / atmospheric | `pieces/coral_reef.py` |
| tileset / platformer level | `pieces/tileset.py` |

`references/api.md` lists every engine call, op and mask spec. Read it when
writing a new piece or driving the MCP `apply` tool.

## 5. Check the work: the eval loop

You can't judge your own picture reliably. This loop is what turned guesses
into measured progress, so run it for anything beyond a quick sketch.

1. **Render and lint:** `python evals/run.py <piece> --note "what changed"`. This writes a numbered version with `art.png`, `art_big.png`, `sheet.png` and `lint.json`. Look at `sheet.png` yourself (big render, 1x, 2x, value map, silhouette). Fix lint hits that are real: orphan pixels, doubled corners, jaggies, pillow shading, and light sources that light nothing. Doubled corners and unlit lights are the two lint penalties that tracked the judges.
2. **Side-by-side judge** (the keep-or-discard signal): `python evals/pairwise.py build NAME piece:vOLD piece:vNEW`. Then spawn **two fresh subagents** that see only the A/B image and pick the better one with a reason. Keep the new version only if it wins on majority; a tie keeps the old one. Record each pick with `pairwise.py result NAME A|B`.
3. **Blind level check, when references exist:** `python evals/blind.py build ROUND piece ...` mixes the pieces with the reference images under anonymous names. Two fresh judge subagents follow `evals/judge_blind.md` and `evals/rubric.md`. Then `python evals/final_report.py ROUND <pairwise answers file>` unblinds and averages them. The first run saves the reference mean as the calibration target. A later run is valid only if the reference mean stays within 0.5 of that target.
4. **Apply the judges' located fixes,** all of them, not just the first. Judges return boxes; `crop_view` the region and patch it.
5. **Stopping rule:** stop a piece after two rounds that gain less than 0.2, or after four rounds, and keep its best version.

Why this matters:

- **Absolute scores drift about ±0.5 between runs of the same judge,** so pick versions on side-by-side results and use blind means only to read the level.
- **Fresh subagents catch what you miss,** such as a shadow cut off at the canvas edge or rain that hides a sign.
- **References keep the scale honest.** Ask the user for 6–10 pieces they admire. Store them privately in `evals/references/` and never redistribute them or copy their characters.

`python evals/lint_fit.py` refits lint weights against the judged versions and
reports a leave-one-out correlation. Rerun it once about 20 versions have been
judged.

## 6. Hard-won rules

- **Texture must follow form and stay calm near the focal point.** Brick panelling on walls and clustered smoke both lost 0–2 because judges read them as noise.
- **Use dither only in narrow, wobbly transition bands.** Full checker rows look mechanical.
- **Match glow to its source:** keep glow halos small and solid around signs. Wet reflections go under their source, compressed toward the ground line, not mirrored off the canvas.
- **Don't let lights recolour their own frames:** keep spill off the object it comes from (a door frame, a lamp housing).
- **Keep palettes hue-shifted:** cool, darker shadows and warm lights. Lint flags ramps without a hue shift.
- **Copyright:** never reproduce known characters, logos or a specific artwork, and keep user-supplied reference images private.

## 7. Deliver

Send the 1x PNG plus an upscaled PNG, and a GIF and sheet for animations. Say
honestly where the work stands: the blind level against references if measured,
and the remaining fixes the judges named. The user is the final judge; for
anything shipping, a human review by an artist is the last gate.

---
name: pixel-art-studio
description: Make high-quality modern pixel art (sprites, characters, items/icons, scenes, environments, tilesets, walk cycles and other sprite animations) with pixelforge, a bundled pixel editor built for a model to drive, and improve it through a measured eval loop. Use this whenever the user asks for pixel art, a sprite, a game asset, a tileset or tiles, an icon set, a pixel scene or background (including cinematic, atmospheric or parallax backgrounds with fog, neon signs and wet streets), a sprite sheet or animation, an isometric or pre-rendered strategy-game creature or unit, or wants existing pixel art improved, critiqued or judged against references, even if they don't say "pixel art" explicitly (e.g. "make a 32x32 knight for my game", "draw a retro forest level", "my tiles look repetitive").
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

### Cinematic scenes (depth layers, parallax, fog, neon, wet streets)

This is the modern "cinematic pixel art" look: crisp indexed pixel art at a
native size (320x180), lit at 4x like a film still. `pieces/winter_street.py` is
the fully worked example. Read it before starting a scene like this.

**1. Plan the depth stack before drawing.** Make one `Doc` layer per depth plane
and give each a depth from 0 (camera) to 1 (horizon). Depth drives fog, depth of
field and parallax, so more planes means more depth. A good stack, back to front:

| Plane | Depth | What goes there |
|---|---|---|
| sky, clouds | 1.0 | gradient lit from below by the city; cloud bands with lit undersides |
| far skyline | ~0.95 | pale low-contrast towers, sparse window dots, beacons on spires |
| mid skyline | ~0.84 | darker rooftops, water towers, chimneys, a billboard |
| middle-ground band | ~0.7 | a horizontal element that crosses the frame (an elevated train with lit windows) |
| receding street | 0.55–0.8 | a street in a gap between buildings, converging on a **vanishing point** and split into 2–3 depth slices |
| main buildings, signs | ~0.5 | the detailed facades |
| props, people, sidewalk | ~0.4 | the action plane, in focus |
| road, vehicles | 0.2–0.26 | wet ground for reflections |
| foreground framing | 0.02–0.13 | dark shapes at both edges (a pole, a figure under an umbrella), soft from depth of field |

Frame the focal area between the foreground shapes, and balance the main light
with a second bright accent on the opposite side.

**2. Render.** `render_cinematic(doc, depths, Look(...))` upscales the art and adds:

- depth fog and a ground fog band
- light scatter for each `Light`
- god rays from the strongest light
- wet-street reflections: elongated puddles, ripples and long vertical streaks (`reflect_smear` around 6)
- bloom and depth of field
- teal/orange grading, falling snow, grain and a vignette

Expose low: `exposure` around 0.8, a dark fog colour and `bloom_threshold`
around 0.78. Set `wet_depths` to the road layers only, so people and cars don't
get reflections. Keep the indexed `Doc` as the editable source, because the
cinematic output is RGB and isn't linted.

**3. Parallax.**
- `Look(camera=(x, y))` shifts each layer by `camera * (1 - depth)`, so near layers move more.
- `render_parallax(doc, depths, look, "out.mp4")` renders an eased camera drift with falling snow. It takes about 3 minutes for 72 frames.
- `layer_stack(doc, depths, groups, dir)` exports transparent PNGs per group, for use as a parallax background in a game.

**4. Detail that sells realism** (`pixelforge.detail`):
- `brick_wall()`: per-brick tone, a lit top, a shaded bottom, chips, spalls, eroded joints, missing bricks, stepped cracks, salt bloom and a repair patch. It returns the brick faces for later passes. Use it on dark walls too (`ramp="night"`). A flat repeating block texture was the judges' top complaint.
- `window()`: frames, sills, curtains, blinds and a figure inside. Also `shop_interior()`.
- `weathering()`: streaks running down from sills, soot, damp at the base.
- `snow_caps()`: snow on every upward ledge, sign, lamp and roof.
- `street_surface()`: cracks, patches and lane marks. Add slush, footprints, tyre ruts and a manhole cover.
- Props: `dirty_snowbank`, `trash_bags`, `bicycle`, `newspaper_box`.
- `light_on_surface()`: solid light zones, no dither.
- Give light somewhere to land: pools under lamps, deep shadow under awnings, contact shadows under feet and cars.

**5. Signs: give every sign its own typeface** (`pixelforge.fonts`). One font
everywhere, even made bolder or outlined, reads as one style. Pair a face with a
rendering style:

| Face | Construction | Good for |
|---|---|---|
| `round` | heavy, rounded, 2-px strokes | shopfront letters with `channel()` (lit face + extruded side) |
| `didone` | tall serif, thick stems, hairlines | a faded `painted()` ghost sign with an `outline()` keyline |
| `deco` | tall, narrow, monoline | `neon()` tubes, for example a vertical blade sign in a neon frame |
| `script` + `script_word()` | lowercase, joined, with a swash | small window neon |
| `5x7` + `bold=True`, `italic()` | 2-px stems, slanted | `lightbox()` cut-out letters |
| `3x5` + `bold=True` | small block letters | painted stencils with a drop shadow, fine print |

Ghost signs paint across the mortar too. Neon gets its glow from the renderer's
bloom, so keep the tube itself 1 px and add a `Light` at each sign.

**6. Characters** are hand-drawn 14x30 sprites (see `SPRITES` in the example). They have:
- a hat or hair with a highlight, and face shading with an eye
- a two-tone scarf, coat light/mid/dark with folds and buttons
- hands, trousers in two tones, and boots with a highlight

Each sprite has a passing frame and stretch rows for height variety. Rim-light
the edge facing the main light, add a top light on hats and shoulders, and give
some walkers umbrellas or breath in the cold air. Generated cone or blob figures
always read as blobs.

**7. Vehicles and boxy props in three-quarter view.** Take the side profile
and offset it by a small vector toward the vanishing point to get the far side.
Fill the quads between the near and far top edges as visible top surfaces: a
lit roof with snow, glass, a hood. Draw back to front: shadow, far wheels, top
surfaces, nose, near side, near wheels with tread width. Add headlight beams on
the road. See `draw_car()`.

**8. Judge it.** Run side-by-side rounds with two fresh judges, as for any piece.
On scenes like this the judges reliably catch flat repeated textures, unreadable
foreground shapes, stray blobs at the frame edge and signs that share one style.

### Pre-rendered isometric creatures (late-90s fantasy strategy look)

For the general method (any character, not just this example), see the
`isometric-prerendered-characters` skill in `skill/isometric-prerendered-characters/`.

Classic fantasy strategy games built their creatures as 3-D models and rendered
them down to small, richly shaded sprites. `pixelforge.sculpt` does the same, so
every animation frame is a lit pose of one model. `pieces/marsh_troll.py` is the
worked example.

1. **Model** with `Model()`: `capsule(a, b, r1, r2, mat, k)`, `ellipsoid(c, radii, mat, k, R=rot(...))`,
   `sphere(c, r, mat)`. `k` is the smooth-blend radius: 0.05–0.14 joins flesh,
   0 keeps gear hard-edged (bracers, buckles, weapon). Give each part a
   material name.
2. **Rig** with a few forward-kinematics joints: a two-bone `_limb` helper for arms and
   legs, a hunched spine from `rot()`, and the weapon direction from an angle.
   Keep the lower foot on the ground by shifting the pelvis each frame.
3. **Materials** (`Material(ramp, gain, bias, spec, shine, bump, bump_freq, emissive)`):
   - matte skin with gentle bump
   - glossy metal (high `spec`)
   - emissive eyes inside a dark socket
   - a `rules(P, n, names)` hook to repaint hits by position and normal (moss on upward-facing back skin, sparse warts)
4. **Camera and light:** `Camera(yaw=32, pitch=26, target, ext)` gives the three-quarter view.
   The key light is from the upper left, high enough that shadows stay short.
   A weak fill from the right-front keeps shadow sides readable.
   `contrast` about 1.25 sets the value range, and `shadow_radius` keeps the ground shadow compact.
5. **Quantize** with `to_doc(res, materials, pal, size, ss)`: a majority material per pixel and light
   mapped onto that material's ramp, with light ordered dither. The silhouette gets a selective
   outline (near-black on the shadow side) and the ground shadow gets two tones with a dithered falloff.
6. **Variants are palette swaps:** keep the ramp names and change only skin and
   ice or moss, plus the spines, horns and impact debris. Keep the gear the same.

What the judges taught (scores went from about 4/10 to beating every earlier version):
- **Form first:** large lit and shadow planes per body part, near-black creases
  under the jaw, arms and legs, and specular highlights on metal and tusks. Keep texture
  amplitude well below the lighting contrast. Even camouflage blotches read as noise.
- **The head must break the silhouette:** a big skull pushed forward on a neck,
  a brow that casts a shadow, a bulbous nose, an underbite with tusks, and eyes as bright
  pixels in dark sockets. Keep the far arm behind the body.
- **Give attacks weight:**
  - a wind-up that leans back on the rear leg with the weapon behind the head and the jaw open
  - a lunge forward on the strike
  - an impact where the weapon head stays visible and debris flies outward in a ring
- **Two-handed swings use IK.** A free far arm swinging forward reads as an extra limb.
  Solve the far arm with two-bone IK (`_ik(shoulder, target, l1, l2, pole)`) so its hand grips
  the haft below the near hand, and swing along the body's centre line.
- **Shape comes from anatomy primitives, not from more noise.** Add deltoids, biceps and triceps,
  a forearm muscle, an elbow, traps, pecs, quadriceps, kneecaps, calves, ankles, separate toes
  and a heel spur. Gear hugs the limb: a bracer just wider than a *tapered* forearm, with metal
  rims and studs. A wide hard tube looks like a separate limb.
- **Hands are built, never a sphere** (`hand()` in the example). Use a **hammer grip**: the back
  of the hand faces away from the body, the knuckle row sits on the *front* of the haft, the
  fingers wrap forward and round it with the tips tucked back toward the palm, and the thumb
  closes over them. Fingers that point up read wrong at once. An open hand hangs half-curled
  with claws.
- **Pose from body mechanics, not joint angles.** Key a weapon attack by grip points (where the
  near hand is, relative to the pelvis, plus the weapon angle) and solve both arms by IK.
  The rig needs:
  - a wide, bent-knee, toes-out stance (`stance`, `toe_out`)
  - torso `lean` (arch back as well as forward), `twist` and `roll`
  - a head that tilts up to roar

  A smash reads as: lift over the shoulder, weight on the back leg with the
  torso arched and the weapon behind the head, the torso upright and rotating
  as the arms pull the weapon over the top, and only then the deep forward fold
  and lunge at impact with the arms extended down the haft. Add an arc smear
  built from in-between poses on the fastest frame. Wide stances need a
  front/back split as well as a lateral one, because the three-quarter camera
  foreshortens lateral spread.
- **Feet never glide.** For any animation that moves a foot, key *foot targets* and a pelvis
  position, and solve the legs by IK. A grounded foot keeps the same spot between frames, and a
  foot moves only on frames where it is lifted (raise the knee, tip the toes down), then plants.
  Joint-angle legs with "drop the body onto the lower foot" make feet slide. Add a test that fails
  if a grounded foot moves between consecutive frames (see `tests/test_marsh_troll.py`).
  Make a step **one motion**: the foot stays planted until the knee comes up, travels through the
  air in one arc, and lands once. Don't plant it at an in-between spot.
- **Two hands on one weapon must read as two.** Key the *midpoint* between the fists, keep a
  hand-width of bare haft between them, and keep the fists narrow along the haft. Then check
  visibility. Give each hand its own material in a small test render, count each fist's pixels,
  and search the grip point, torso twist and head angle for the pose where the *less* visible
  fist shows most, while both hands stay on the haft. Elbows flaring toward the camera and a
  head dropped over the hands are the usual culprits.
- **Walk cycles in place use foot targets too.** A planted foot is carried back at constant
  ground speed (equal steps every frame) and a swinging foot lifts and reaches forward. Give
  the ground about 60% of the cycle and bob the pelvis low on each contact. To drag a weapon,
  IK the hand to a point behind the hip, then solve the weapon direction so its head rests on
  the ground at its own radius. Trail a furrow and dust *behind* the head (away from the
  body), and keep the trail inside the sprite cell. Test the foot steps and the head height.
- **Drive the weapon from the wrists, not from a free angle.** Key each frame by a grip point
  and a *wrist angle*. Then compute the haft direction from the solved forearms: 0 = square to
  the forearm with the head on the thumb side (cocked), positive = uncocked toward the forearm
  line. Keep it between about −35° and 75°: cocked through the top, upright and lagging behind
  the hands on the downswing, released at impact with the arms reaching down. A free club angle
  lets the haft run straight out of the forearm or flip to the pinky side between keys, and the
  fist then looks as if it teleported or held the weapon upside down, whatever the fist roll.
  Measure the angle per frame and add a test for the range.
- **One grip through the whole motion: make it rigid.** Each fist keeps the *same roll around the
  haft* in every frame and is carried round with the weapon. Set it up in the frame that looks
  best (here the wind-up): back of the hand along the swing-plane normal, knuckles along
  haft × normal. Two rules look plausible but fail. Deriving the roll from the forearm flips
  it when the forearm lines up with the haft. "Knuckles away from the body" turns the fist half
  a turn relative to the weapon, so at impact the finger side faces the camera and the weapon
  reads as held upside down. Join each forearm to its fist with a short wrist capsule so the
  wrist can bend. When in doubt, render the hands close up from the game camera and compare the
  options side by side. If the fists sit in the body's shadow, give them a slightly lighter
  material so they read.
- **Eight directions:** `cam_for(d)` gives the camera for `DIRS[d]` (E, SE, S, SW, W, NW, N, NE),
  45 deg apart on screen. It orbits the camera around the anchor between the feet, so the
  screen-space light stays at the upper left, and it centres a wider `DSIZE` cell on the anchor.
  `python pieces/marsh_troll.py directions OUTDIR` renders all three animations in every direction
  (cached, resumable, about 45 s a frame) into per-direction sheets and compass GIFs.
- **Frame every frame:** check that no body or shadow pixel touches the cell edge,
  across all animations, before rendering the sheet.

Outputs from `extra()`: a sheet per variant (rows idle, walk, attack, with 8 frames each),
GIFs per animation, a variant card with swatches, and a battlefield GIF on grass with a faint
pointy-top hex grid. With about 120 primitives, a 192 px frame takes about 8 s. Use `evals/run.py --no-extra` for a quick single frame.

### Blender for the model, pixelforge for the pre-render

For production creatures, model and render in Blender and let pixelforge do the
pixel-art conversion (`pixelforge.blender_bridge`; run with `pip install bpy OpenEXR`,
which works headless). `pieces/marsh_troll_blender.py` is the worked example: the same
troll and animation as the sculpt version, rendered through Blender.

- **Split of work.** Blender does meshes, an armature with dual-quaternion skinning
  (volume holds at shoulders and hips), rigid attachments, and Cycles light (soft sun
  shadows, ambient occlusion, a shadow-catcher ground). pixelforge does the camera and
  light conventions, material IDs mapped to palette ramps, dither, the selective outline,
  two-tone shadows, palette swaps, sheets and GIFs, and the eval loop.
- **Model:** tag sculpt primitives with `m.at(bone=..., part=...)`.
  - `mesh_from_model()` meshes a part with marching cubes.
  - `vertex_bone_weights()` skins it from the tags.
  - `face_materials()` assigns materials, using the same `rules` hook as the sculpt renderer.
  - A hand-made `.blend` or `.glb` can replace this step. Keep the material names, so the
    palette mapping still works.
- **Rigid parts:** fists and weapons are separate meshes built in the hand bone's frame
  (`to_local`) and placed each frame with `set_matrix`, so a grip cannot drift. A hand that
  switches between open and gripping gets two meshes, toggled per frame.
- **Animation:** the pose solver keeps driving everything (foot locks, IK, grip points).
  `pose_armature()` sets each bone's frame from the solved joints, parents first, using
  the same Y-along-bone / Z-reference convention at rest and when posed, so the rest
  pose deforms nothing.
- **Blender supplies geometry, pixelforge supplies light.** Render the *geometry passes*
  (material index, normals, ambient occlusion, the key light's shadow and the shadow
  catcher) with only the key sun on neutral white materials. `render_passes()` recovers the
  key shadow as Combined / (albedo · N·L) and lights every pixel with `sculpt.shade()`,
  the same wrapped key, fill, contrast curve, spec and rim as the sculpt renderer.
  Letting Blender light the troll and curve-fitting the result looked washed out and
  banded, and judges picked the sculpt version 2–0. With shared shading the look matches,
  and the frames stay consistent.
- **Materials are neutral white:** colour comes from the palette ramps through the
  Material Index pass (`pass_index` = position + 1). A noise bump on Generated
  coordinates gives texture that sticks to the skin as it deforms, and shows in the
  normal pass.
- **Cost:** about 15 s to build the scene, then about 19 s per 192 px frame on CPU
  (24 samples, denoised, 3x supersampled).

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
| cinematic scene, depth layers, parallax, signs, vehicles | `pieces/winter_street.py` |
| pre-rendered isometric creature, 3-D model, animation, upgrade palette | `pieces/marsh_troll.py` |
| the same creature modelled and rendered in Blender | `pieces/marsh_troll_blender.py` |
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

Send the 1x PNG plus an upscaled PNG, and a GIF and sheet for animations. For cinematic scenes, also send the cinematic render, and the parallax MP4 or layer PNGs if they're wanted. Say
honestly where the work stands: the blind level against references if measured,
and the remaining fixes the judges named. The user is the final judge; for
anything shipping, a human review by an artist is the last gate.

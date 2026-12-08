# pixelforge API reference

Generated from the code's own signatures and docstrings. Colours are `'ramp:level'` (0 = darkest), an int index, or a grid char. Masks are boolean numpy arrays (Python) or mask specs (ops).


## pixelforge.canvas


### class Doc

- `Doc.add_layer(self, name)`
- `Doc.apply_mask(self, mask, c, dither=None, clip=None)` — Paint colour c where mask is True (optionally only where `clip` true).
- `Doc.composite(self, layers=None)`
- `Doc.copy_region(self, x, y, w, h, dx, dy, flip=None, transparent=True)`
- `Doc.despeckle(self, mask=None, keep=None)` — Replace orphan pixels (no matching 8-neighbour) with the majority of their 4-neighbours. `keep` = mask of intentional accents.
- `Doc.ellipse(self, cx, cy, rx, ry, c, fill=True)`
- `Doc.fill(self, x, y, c, sample='layer')`
- `Doc.flatten(self)`
- `Doc.gradient(self, mask, ramp, direction=(0, 1), levels=None, dither=True, span=None, noise=0.0, seed=0)` — Fill mask with a ramp gradient along `direction` using ordered dithering between neighbouring levels (great for skies, water, light falloff).
- `Doc.layer(self, name)`
- `Doc.line(self, x0, y0, x1, y1, c, mode='even', mask=None)`
- `Doc.mask_of(self, layer=None, color=None)`
- `Doc.mirror(self, axis='x', center=None, direction='lr')` — Copy one half onto the other. axis='x' mirrors left->right.
- `Doc.normals(self, mask, profile='dome', depth=1.0)` — Surface normals for a flat mask treated as a raised shape. profile: 'dome' (hemisphere-like), 'cylinder_x'/'cylinder_y', 'bevel', 'flat'.
- `Doc.outline(self, layer=None, color='auto', inner=False, selective=True, light=(-1, -1), corners=False, pixel_perfect=True)` — Outline a layer's shape. color='auto' gives a modern sel-out: each outline pixel takes the darkest level of the ramp it touches; with selective=True the lit side uses one level lighter. Isolated colour flips along the outline are cleaned up.
- `Doc.paint_regions(self, x0, y0, text, mapping, light=(-1, -1))` — Draw a material map. mapping[char] is either a colour ('ramp:level') or {'ramp':..., 'profile':'dome'|'cylinder_x'|'cylinder_y'|'bevel'|'flat',  'levels':[...], 'shares':[...], 'ao':0.3, 'group': 'name'}. Chars sharing a 'group' are shaded as one form.
- `Doc.patch(self, x0, y0, text)` — Write a text block. Chars from the grid view; '.' clears, ' ' or '_' skips.
- `Doc.pixels(self, pts, c)`
- `Doc.polygon(self, pts, c, fill=True)`
- `Doc.polyline(self, pts, c, closed=False, mode='even')`
- `Doc.px(self, x, y, c)`
- `Doc.ramp_step(self, mask, delta)` — Move every pixel in mask `delta` steps along its own ramp.
- `Doc.rect(self, x, y, w, h, c, fill=True)`
- `Doc.region_masks(self, x0, y0, text)` — Parse a block of letters into {char: mask}. '.' and ' ' are empty.
- `Doc.replace(self, old, new, mask=None)`
- `Doc.restore(self, name)`
- `Doc.scatter(self, mask, c, density=0.05, seed=0, cluster=1, min_gap=1)` — Clustered texture marks (cluster>1 avoids single-pixel noise).
- `Doc.shade(self, mask, ramp, light=(-1, -1), levels=None, profile='dome', depth=1.0, shares=None, ao=0.0, dither=False, lz=2.0, clean=True)` — Form shading from a light direction (avoids pillow shading).
- `Doc.snapshot(self, name)`
- `Doc.to_json(self)`

## pixelforge.materials

- `blocks(doc, mask, ramp, levels=None, light=(-1, -1), block=(9, 6), jitter=2, bond=True, seed=0, mortar=0, chip=0.35, cracks=0.12, form_profile='cylinder_y', moss=None)` — Cut stone: bevelled blocks in a running bond, mortar lines, chipped corners, a few cracks. Block tone follows the overall form + small random variation; each block is lit on its light-facing edges.
- `cast_shadow(doc, mask, light=(-1, -1), length=6, ground=None, squash=0.35, step=1)` — Project a shape's shadow away from the light onto the ground region and darken it one ramp step (the object itself is left alone).
- `clumps(doc, mask, ramp, levels=None, light=(-1, -1), size=(2, 4), spacing=None, seed=0, profile='dome', squash=0.8, gap_level=0, outline_gaps=True, scallop=False)` — Scalloped clump texture (foliage, moss, bushes).
- `light_pass(doc, lit, shadow=-1, boost=0, core=None, feather=2, keep=None)` — Scene value structure: everything outside the lit area drops `shadow` ramp steps, the lit area (optionally its `core`) rises `boost` steps. The edge is feathered with ordered dither so it reads as soft light. `keep` protects emissive pixels (lamps, signs) from being darkened.
- `light_spill(doc, cx, cy, radius, region=None, strength=2, tint=None, dither=True)` — A light source brightens what is near it: step colours up their own ramp (strength near the source, fading out with a dithered edge). With tint=(ramp, levels) the innermost zone is recoloured to the light's colour.
- `rim_light(doc, mask, light=(-1, -1), width=1, step=1, color=None)` — Light-facing silhouette edge of a shape, one or two ramp steps brighter (or a fixed colour): the edge-light a strong source puts on objects.
- `strands(doc, mask, ramp, levels=None, light=(-1, -1), direction='v', length=(3, 7), density=0.25, seed=0, profile='cylinder_y')` — Bark, wood grain, hair, kelp: form shading + directional streak clusters.

## pixelforge.brushes

- `blob(doc, cx, cy, r, n=7, spread=0.8, seed=0, squash=0.8)` — Union of ellipses: a cloud/canopy/bush silhouette.
- `canopy(doc, cx, cy, r, ramp, light=(-1, -1), levels=None, seed=0, n=8, texture=True, outline=None, squash=0.8)`
- `glow(doc, mask, ramp, levels=(0, 1), radius=4, dither=True)` — Coloured halo around an emissive mask (neon, fire, lamps). Only darkens-to- lightens: a pixel is recoloured only if the glow colour is lighter than it.
- `grass(doc, mask, ramp, levels=None, density=0.25, height=(2, 5), seed=0, lean=0)` — Blades growing up from the top edge of `mask`.
- `light_shafts(doc, region, angle=-60, width=(3, 7), gap=(8, 16), strength=1, seed=0, x_range=None, style='dither')` — Diagonal god rays: step colours along their ramp inside slanted bands, edges dithered with a Bayer pattern.
- `pine(doc, x, base, height, width, ramp, light=(-1, -1), levels=None, tiers=4, seed=0, flat=False, trunk_ramp=None)` — Symmetric tiered conifer with serrated tier edges.
- `rain(doc, mask, c, n=120, length=(2, 4), slant=1, seed=0)`
- `reflect(doc, src_y0, src_y1, dst_y0, darken=1, wobble=1, seed=0, mask=None, stripe=True)` — Mirror rows [src_y0, src_y1) downward starting at dst_y0 (wet ground), darkened along each ramp, with horizontal wobble and broken scanlines.
- `rock(doc, cx, cy, rx, ry, ramp, light=(-1, -1), levels=None, seed=0, facets=7)` — Faceted rock: a fan of flat planes around an off-centre peak, each plane one ramp level by its normal vs the light (crisp, not pillowy).
- `stamp_texture(doc, mask, ramp, light=(-1, -1), levels=None, density=0.18, seed=0, profile='dome', lz=2.0)` — Leaf-cluster texture: small stamps coloured by the lit/unlit side. Gives foliage that reads as leaves rather than pixel noise.
- `trunk(doc, x, y0, y1, w, ramp, light=(-1, -1), levels=None, taper=0.6, bend=0.0, seed=0)`

## pixelforge.anim

- `onion(frames: 'list[Doc]', i: 'int', scale=8)` — Frame i over a faded copy of frame i-1 (for checking motion arcs).
- `sheet(frames: 'list[Doc]', gap=0) -> 'Doc'` — Lay frames side by side in one Doc (same palette as frame 0).
- `shift_region(arr, y0, y1, x0, x1, dy=0, dx=0)` — Move a rectangular region (transparent pixels stay transparent).
- `to_gif(frames: 'list[Doc]', path, scale=8, ms=140, bg=(40, 40, 48))`

## pixelforge.palette

- `make_ramp(hue: 'float', n: 'int' = 5, light=(0.22, 0.92), chroma: 'float' = 0.12, shift_dark: 'float' = 25, shift_light: 'float' = 18, dark_target: 'float' = 275, light_target: 'float' = 85)` — Hue-shifted ramp in OKLCH. Darks rotate toward blue/purple, lights toward warm yellow, chroma peaks in the mid tones (how most modern pixel art ramps are built).

### class Palette

- `Palette.add_ramp(self, name, colors)`
- `Palette.c(self, ref)` — Resolve a colour reference to an index. Accepts int index, 'ramp:level', 'ramp' (middle), 'ramp:-1' (lightest).
- `Palette.char(self, idx)`
- `Palette.legend(self)`
- `Palette.step(self, idx, delta)` — Same ramp, `delta` levels lighter (+) or darker (-), clamped.
- `Palette.to_dict(self)`

## pixelforge.views

- `grid_text(doc, x0=0, y0=0, w=None, h=None, layer=None, legend=True)` — Palette-index grid with row numbers and a column ruler every 8 px.
- `render(doc, scale=8, grid=False, checker=True, arr=None)`
- `review_sheet(doc, scale=None, title='')` — One image with: big render, 1x and 2x previews, value map, silhouette.
- `silhouette(doc, layers=None, scale=4)`
- `to_rgba(doc, arr=None, bg=None)`
- `value_map(doc, scale=4)` — Greyscale by perceptual lightness: checks value structure / readability.

## pixelforge.lint

- `lint(doc, ignore=None, arr=None)`
- `summarize(rep)`

## pixelforge.detail

Realism passes. Each works on the active layer and takes colours as `ramp:level`.

- `brick_wall(d, mask, ramp="brick", alt="brick2", mortar=, joint=, deep=, seed=, brick=(7, 3), x0=, y0=, wear=1.0, patch=(x, y, w, h), salt=, salt_from=y, salt_rows=, cracks=2, levels=(1, 2, 3))` returns the brick-face mask.
- `weathering(d, mask, seed, streak_from=mask, soot=, damp_from=y, damp_rows=)`
- `snow_caps(d, solid, color=, shade=, depth=2, seed=, skip=mask)`
- `window(d, x, y, w, h, lit=, frame=, glass_dark=, warm=, curtains=, figure=, blinds=, mullion=, sill=, seed=, arch=)` returns the glass mask.
- `shop_interior(d, x, y, w, h, seed, items)`
- `street_surface(d, y0, y1, seed, lane_y=, ramp="asphalt")`
- `dirty_snowbank(d, x, y, w, seed)`
- `trash_bags(d, x, y, n, seed)`
- `bicycle(d, x, y, color)`
- `newspaper_box(d, x, y, color)`
- `light_on_surface(d, cx, cy, rx, ry, (ramp, [levels]), region=, steps=1)`

## pixelforge.fonts

Faces: `5x7`, `3x5`, `round` (6x8 heavy), `didone` (13-row serif), `deco` (5x9 monoline), `script` (lowercase).

- `text_mask(text, font="5x7", spacing=1, scale=1, bold=False, serif=False)` returns a boolean mask.
- `stack_mask(text, font, gap)` stacks letters vertically, for blade signs.
- Mask helpers: `outline(mask)` (hollow letters), `italic(mask, slope=3)`, `add_serifs(mask)`, `script_word(text, swash=True)`.
- Styles take text or a mask:
  - `neon(d, m, x, y, ramp, clips=)`
  - `channel(d, m, x, y, face, side, edge=, depth=(dy, dx))`
  - `painted(d, m, x, y, color, wear=, seed=, shade=, region=)`
  - `lightbox(d, m, x, y, glow_ramp, frame=, letter=, snow=)`

## pixelforge.cinematic

- `Light(x, y, color, radius, intensity)`
- `Look(scale=4, fog_color, fog_density, fog_ground, ground_y, bloom, bloom_threshold, rays, reflect_from_y, reflect_strength, reflect_smear, wet_depths, focus_depth, dof, near_blur, shadows, highlights, contrast, snow, snow_size, exposure, grain, vignette, seed, lights, camera=(x, y), time, zoom)`
- `render_cinematic(doc, depths, look)` returns a PIL image at `scale` x the native size.
- `render_parallax(doc, depths, look, out_mp4, frames=48, fps=24, amp=(8, 1), zoom=1.05)` writes the camera-drift video.
- `layer_stack(doc, depths, {"group": [layers]}, out_dir, scale=4)` writes one RGBA PNG per group.

## pixelforge.sculpt

- `Model()` with `.capsule(a, b, r1, r2=None, mat, k)`, `.ellipsoid(c, radii, mat, k, R)`, `.sphere(c, r, mat, k)` and `.dist(P, mats=False)`.
- Rotation helpers: `rot(yaw, pitch, roll)` and `frame_from(direction)`. Both return rotation matrices whose columns are the local axes.
- `Material(ramp, gain=1, bias=0, spec=0, shine=16, bump=0, bump_freq=14, emissive=False)`
- `Camera(yaw=32, pitch=26, target, ext, light, fill, fill_strength, contrast, shadow_center, shadow_radius)`
- `render(model, materials, size, ss, cam, rules=None)` returns a `RenderResult` with `hit`, `mat`, `lum`, `shadow` and `mats`.
- `to_doc(res, materials, pal, size, ss, dither=0.45, edge_dark=1)` returns a Doc with `shadow` and `body` layers. Pass `edge_dark=0` for the pre-rendered look with no outline. `doc.shadow_strength` holds the float ground shadow, for a soft composited shadow.
- `vnoise(P, freq)` is 3-D value noise, useful in material rules.

## pixelforge.rig (shared rig helpers for characters)

- Limbs: `limb(root, l1, l2, a1, a2, z)` (FK in the sagittal plane), `ik(S, T, l1, l2, pole)` (two-bone IK), `rotate(v, axis, angle)`.
- Walking: `walk_feet(t, half_stride, height, duty, sides)` returns in-place foot targets `{side: (x, lift, z)}`. Planted feet move back by equal steps.
- Weapons: `weapon_dir(hand, elbow, wrist, normal)` gives a weapon direction driven by a wrist angle in the swing plane. `wrist_angle(...)` inverts it for tests. `fist_frame(d, body_side, sign)` returns the rigid grip's `(out_dir, knuckle_dir)`.
- Hands: `hand(m, c, fa_dir, grip_axis, out_dir, mat, knuckle_dir, scale, nail)` builds a hand (scale 1 = troll, about 0.42 = human).
- Directions: `DIRS`, `screen_heading(yaw, pitch)`, `dir_yaw(d, pitch)` and `direction_camera(cam, d, anchor, height, ext)` give 8 facings 45° apart on screen, orbiting the anchor so a screen-space light stays put.

## pixelforge.directions (eight-direction sprite sets)

- `render_set(frame_fn, pal, anims, cache, workers=2, frames=8)` renders every (animation, frame, direction) once. It caches each frame as `.npz`, so a long job resumes where it stopped, and runs in forked workers. It returns doc-like objects with `layers` and `shadow_strength`.
- `edge_frames(docs)` lists frames whose body touches the cell edge.
- `write_outputs(docs, pals, rgba, out, size, anims, durations, bg)` writes `{variant}_dirs_{anim}.png` (one row per direction) and `{variant}_compass_{anim}.gif`.

## pixelforge.blender_bridge (optional: bpy, OpenEXR)

- Coordinates and frames: `to_bl(v)`, `frame(origin, y_dir, z_ref)` returning `(o, X, Y, Z)`, `to_local(verts, frame)`.
- Meshing: `mesh_from_model(model, lo, hi, voxel)` returns `(verts, faces)`. Then `vertex_bone_weights(model, verts)` gives `(bones, weights)` and `face_materials(model, verts, faces, rules)` gives one material name per face.
- Scene: `reset_scene()`, `make_materials(materials, order)`, `build_armature({name: (head, y, z, length, parent)})`.
- Meshes: `add_skinned_mesh(...)`, `add_rigid_mesh(...)` with `set_matrix(obj, frame)`, and `add_world_mesh(...)`.
- Per frame: `pose_armature(rig, {name: (head, y, z)}, order)`.
- View: `setup_view(cam, size, ss, samples, ambient=0, fill=0, key, sun_angle)`. By default only the key sun is on, which the geometry passes need.
- `render_passes(order, materials, cam)` returns a `sculpt.RenderResult` lit by `sculpt.shade`, ready for `to_doc`.
- `sculpt.shade(n, ao, sh, ks, shine, cam)` is the shared light model.
- `sculpt.Model.at(**tag)` labels the primitives added next, and `Model.subset(pred)` returns a filtered model.

## Batched ops (`apply` in the MCP server, `apply_ops(doc, ops)` in Python)

JSON operation layer: lets a model send a batch of edits in one call.

Example batch:
[
  {"op": "layer", "name": "body"},
  {"op": "ellipse", "cx": 16, "cy": 18, "rx": 9, "ry": 7, "c": "red:2"},
  {"op": "shade", "mask": {"layer": "body"}, "ramp": "red", "light": [-1, -1], "levels": [1, 2, 3, 4]},
  {"op": "outline", "color": "auto"},
  {"op": "patch", "x": 12, "y": 14, "text": "0_0\n_4_"}
]

Masks: {"rect":[x,y,w,h]}, {"ellipse":[cx,cy,rx,ry]}, {"polygon":[[x,y],...]},
{"layer":"name"}, {"color":"ramp:level"}, {"region":"name"}, {"all":true};
combine with {"and":[m1,m2]}, {"or":[...]}, {"minus":[m1,m2]}.

Op names: `blocks`, `cast_shadow`, `clumps`, `copy`, `despeckle`, `ellipse`, `fill`, `flatten`, `gradient`, `hide`, `layer`, `light_pass`, `light_spill`, `line`, `mirror`, `outline`, `paint`, `patch`, `pixels`, `polygon`, `polyline`, `px`, `ramp_step`, `rect`, `region`, `regions`, `replace`, `restore`, `rim_light`, `scatter`, `shade`, `show`, `snapshot`, `strands`

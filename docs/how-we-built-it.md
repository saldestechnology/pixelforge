# How pixelforge was built

pixelforge was built in a single long session between a person and Claude, an
AI model. The person set direction in short prompts (see [prompts.md](prompts.md)),
and Claude wrote the code, drew the pieces and ran the evaluations. This page
records what was built, in what order, and what the measurements showed.

## 1. Design: what a model needs from an image editor

The first question was how to design an image editor that a model can use well
for pixel art. The answer began with the model's limits, not with a GUI:

- **It can't see exact coordinates in an image,** so it needs a text grid of palette characters with row numbers and a column ruler.
- **It judges shape and light better from a picture than from text,** so every change should also come back as an upscaled image.
- **Picking raw colours per pixel goes badly,** so colours should be named ramps (`leaf:3`), where "one step lighter" is a well-defined move.
- **It needs higher-level operations than single pixels,** batched into one call.
- **It grades its own work too kindly,** so it needs critique tools and independent judges.

An existing MCP server for a commercial pixel editor already covered drawing
primitives, palettes and export. Comparing it against this list showed four
gaps: a compact text view, guaranteed image feedback, ramp-aware shading, and
art-quality critique. pixelforge was built as a standalone Python engine that
fills those gaps.

## 2. Phase 0: the engine and the first eval loop

**Engine (`pixelforge/`).**
- An indexed, layered canvas.
- Palettes built from hue-shifted ramps in OKLCH, with darks rotating toward blue and lights toward yellow.
- Pixel-perfect and evenly stepped lines.
- Light-direction `shade`, using normals from dome, cylinder or bevel profiles, with area shares per tone.
- Sel-out `outline`.
- Gradients, glow, reflections and rain.
- Region maps for sprites: a block of letters, one per material.
- A JSON op layer, so a model can send many edits in one call.
- An MCP server that returns images inline.

**Lint (`pixelforge/lint.py`).** Detects:
- orphan pixels
- doubled corners
- jaggies (irregular step runs such as 3-1-3)
- banding
- pillow shading (tone that follows distance to the edge instead of the light)
- ramps without a hue shift
- noise
- low value range

**Eval loop (`evals/`).**
- `run.py` renders a numbered version with a review sheet and a lint report.
- A rubric scores 8 dimensions from 1 to 10: readability, shape, light and value, palette, technique, texture, composition, style fit.
- A separate judge model that never saw the code scores each review sheet.

Six briefs were drawn across settings and styles: a knight sprite, item icons,
a forest shrine, a neon alley, a winter cabin and a coral reef. After four
judging rounds they scored **5.25–6.5**. The judge's complaints kept repeating:
rays that light nothing, mechanical checkerboard dithering, pillow-shaded rocks.

## 3. Plan and calibration

A written plan diagnosed why progress had stalled:

- procedural brushes have a ceiling
- only about one of the judge's three fixes was applied per round
- lint and the judge measured different things
- the judge had no anchor

The plan proposed three workstreams: hand passes, engine upgrades, and eval
upgrades. It set out four gated phases with a goal of 7.0 (good indie-game
quality).

The person then supplied eight reference pieces by working pixel artists. These
stay private: they are never committed, published or used as briefs. A fresh
judge scored them blind, mixed with the six pieces under anonymous names. The
references averaged **7.77** and the pieces **5.90**. The judge separated the two
groups without knowing which was which, and the gap was mostly **texture (3.1
points)**, not readability (0.4).

## 4. Phase 2: materials, light and hand-pass tools

- **Materials:**
  - `clumps`: lit, scalloped clusters with dark gaps, for foliage and moss
  - `blocks`: bevelled cut stone with mortar, chips, cracks and moss
  - `strands`: bark, wood grain, hair
- **Light:**
  - `light_spill` and `rim_light`
  - `cast_shadow`
  - `light_shafts` as soft bands instead of checkerboard
  - later, `light_pass` for a scene's overall value structure
- **Hand-pass tools:** `crop_view` (zoomed region plus grid with absolute coordinates), named regions, and undo.
- **Eval upgrades:**
  - `blind.py` mixes the pieces with the references and checks the judge hasn't drifted
  - `pairwise.py` runs side-by-side A/B for accepting or rejecting a version
  - the judges return fixes as boxes on the image

The forest's texture score went from 5 to 7.

## 5. Phase 3: hand-finishing by pixel

The knight was edited row by row with `patch`, one judge fix at a time:

- the helmet's shadow side, and later a polished-metal treatment with a hotspot, a reflection band and bounce light
- greaves with plate breaks
- a shield ramp shifted toward the armour's blue-grey
- a gauntlet wrapped around the grip, with the pommel visible
- a contact shadow kept inside the canvas

The knight reached **6.81**, averaged over two blind judges. That tied the
weakest reference.

Two lessons came out of this phase:

- **Absolute scores drift about ±0.5 between runs of the same judge.** A version that won its side-by-side could still score lower in its own blind run. From then on, side-by-side picks decided which version to keep, and blind means were used only to read the level.
- **Two judges catch defects one judge misses.** Both caught a shadow that was clipped by the canvas edge.

## 6. Phase 4: rollout, lint refit, animation, tileset

- **Lint refit:** three new checks (light sources that light nothing, uneven outline weight, weak focal contrast). The penalty weights were refit against the judged versions, giving a **0.82** leave-one-out correlation with the judges on 21 versions.
- **Rollout:** the four remaining pieces got materials, light passes and the judges' fixes. Along the way, a bug was found that had drawn every wet-street reflection off the canvas.
- **Animation:** frames, sprite sheets, GIF export and onion skin, used for a 4-frame walk cycle.
- **Tileset:** generated on a torus, so tiles repeat without seams.

**Final round:** two blind judges scored all eight pieces together with the
references, which averaged 7.66, so the round was valid.

- **Kept new versions:** the forest, the reef and the icons each won their side-by-side 2–0.
- **Kept the older version:** the neon brick walls and the cabin's clustered smoke both lost 0–2, because the judges read them as noise.
- **Knight:** tied 1–1, so the older version stayed.
- **Gates 3 and 4 (7.0) were not met.** Every piece reached its stopping rule below that.

## 7. The tileset level, driven by feedback

The person then asked for three things in the tileset level:

- more varied world blocks
- a more detailed background
- trees that didn't look like a repeating pattern

The rebuild added:

- **Tile variants:** 13 in total, with 2–3 per type, picked at random, plus rounded ledge edges.
- **Ground detail:** dirt that darkens with depth, level-scale rocks and roots, and decorations on the grass.
- **Background:** clouds, two mountain ridges, a desaturated tree line and soft rays.
- **Trees:** real sprites instead of a tiled leaf block. Each has a tapered, curved trunk with flared roots and an irregular crown made of several lobes.

Two judges both picked the new level over the old one. Their shared fixes were
applied: soil strata, wet banks and foam on the pond, and a darker middle
distance.

Two follow-ups from the person fixed the leftmost tree. First, the trunk was
reshaped and darkened. Then the real issue came out: **how the trunk met the
floor tile**. The tree had been drawn on top of the ground, so it looked
pasted on. Trees are now drawn behind the ground tiles, planted 2 px below the
grass surface. Only the roots sit on top, grass blades grow in front, and a
contact shadow falls away from the light.

## 8. A cinematic pass

Next, the person supplied four screenshots of a modern cinematic pixel-art game
as a **style reference**: lighting and mood only. Like the earlier references,
they stay private and are never committed, and nothing in them was copied.

That look is crisp pixel art under smooth, film-like lighting, which a
palette-indexed engine can't produce. So a new stage, `pixelforge.cinematic`,
does it. The scene is still drawn as indexed pixel art at 320×180, one layer per
depth plane. The stage then upscales it to 1280×720 and lights it:

- depth fog, plus a fog band at street level
- light scatter around each light, and god rays from the strongest
- wet-street reflections with elongated puddles and ripples
- bloom and depth of field
- a teal/orange grade, snow, grain and a vignette

The test piece is an original winter street at night: a brick building with a
noodle shop and neon signs, a warehouse wall with a fire escape and posters, and
pedestrians on a wet, snowy street. It went through six versions:

| Version | Change | Result |
|---|---|---|
| v1 | First pipeline run | Washed out: fog too bright, the light gap blown to white, blotchy street |
| v2 | Low-key exposure, darker fog, streaky reflections | The mood landed, but the figures read as cones |
| v3 | Hand-drawn 12×28 walker sprites with rim light; denser architecture | Blind against the four style references: **6.75**, tying the lowest reference (6.75–8.38) |
| v5 | Judges' fixes: varied walkers, shadows under the awning and curb, a lamp light pool, a second lit accent, reflection ripples | Beat v3 side by side, **2–0** |
| v6 | Sign moved clear of a utility pole both judges noticed | Final |

Then came a realism pass, asked for as "up the detail in the art for more realism":

| Version | Change | Result |
|---|---|---|
| v9 | A new `pixelforge/detail.py`: framed windows with curtains and figures, a shop interior, weathering, snow caps, a cracked and patched road, snowbanks, props | Beat v6 side by side, **2–0** |
| v12 | Both judges' fixes: snow on every ledge and sign, slush, footprints and tyre ruts, a car with lit head and tail lights, long reflections, umbrellas and breath, images on the billboards | Beat v9 side by side, **2–0**. Final |

The next request asked for more depth, better sign fonts, worn bricks, more detailed characters, better layering and composition, and a parallax background:

| Version | Change | Result |
|---|---|---|
| v13–v16 | `pixelforge/fonts.py` (5x7 and 3x5 fonts, neon, channel letters, lightbox, painted ghost signs). `detail.brick_wall`. Redrawn 14x30 walkers. New layers: clouds, two skylines, an elevated train, a side street in perspective, a foreground figure under an umbrella. Parallax in the renderer | Beat v12 side by side, **2–0** |
| v17 | The judges' fixes: worn brick on the warehouse too, a readable foreground figure, no stray corner blob | Also rendered as a parallax camera drift |
| v20 | The car redrawn in three-quarter view: the profile is offset toward the vanishing point, with lit top surfaces (snowy roof, windshield, hood), a foreshortened nose with two headlights, tyres with tread width, a contact shadow and headlight beams on the road | |
| v22 | Every sign gets its own lettering: a big serif **HOTEL** ghost sign with a dark keyline (scaled 2x, 2-px strokes), bold 3-D **NOODLE BAR** letters, hollow double-tube **OPEN** neon, a bold cut-out **LOTTO** lightbox, a chunky **COLD STORAGE** stencil and a bold **INN** billboard | |
| v23 | The person asked for a walk where he drags the club behind him. The walk now uses foot targets like the smash: a planted foot is carried back at constant ground speed (an in-place cycle, 60% on the ground), and a swinging foot lifts and reaches forward. The club hand hangs back by IK, holding the very end of the haft, with the knuckles leading down the forearm line. The club direction is solved so the stone rests on the ground behind him, bumping a little on the rough ground. A scraped furrow and dust puffs trail behind the stone. The free arm swings against the legs, and the body leans forward into the load. Tests check that the stone stays on the ground behind him and that planted feet move by the same step every frame | |
| v24 | The person asked for walking in other directions too. All three animations now render in 8 directions, 45° apart *on screen* (E, SE, S, SW, W, NW, N, NE). The camera foreshortens the ground, so even screen steps need uneven turns, and each facing's turn is solved numerically. The camera rig orbits the anchor between the feet, which is the same as turning the troll. Because the light is defined in screen terms, it stays at the upper left in every direction. All 8 are rendered instead of mirroring 5, so the club stays in his right hand. Direction cells are 256 px at the same pixel scale and centred on the anchor, so the feet sit on the same pixel in every facing and the smash fits whichever way it points. Frames are cached and the render is resumable (about 45 s a frame, 192 frames) | Final |
| v24 | The person pointed out the signs still shared one typeface. Four new faces with their own construction: a heavy rounded display face (NOODLE BAR), a tall high-contrast serif (HOTEL), a tall narrow monoline neon (OPEN, inside a cyan tube frame) and a lowercase script neon with a swash ("ramen" in the window). LOTTO is a slanted italic and COLD STORAGE has a painted drop shadow | |
| v25 | A walker is back in front of the window (a bit of overlap is fine); the parallax video and layer PNGs are re-rendered | Final: "now it's perfect" |

Atmosphere was the piece's strongest rubric dimension (7.5). The lessons are
recorded in the skill: expose low, draw figures by hand, give light places to
land, and balance the frame with a second accent.

## 9. Pre-rendered isometric creatures

The person shared screenshots of a classic isometric fantasy strategy game as a
style reference, and asked for isometric art in that spirit: a fantasy model
with animation. The references were used privately for judging only.
The creature, an original marsh troll, has nothing taken from them.

Those games made creatures as 3-D models rendered down to sprites, so we built the
same pipeline: `pixelforge/sculpt.py`. It sphere-traces blended primitives and
lights them, then quantizes the render to palette ramps. The troll is a
forward-kinematics rig with idle, walk and attack cycles, plus a frost upgrade
done as a palette swap.

| Version | Change | Result |
|---|---|---|
| v1–v5 | First renders. Then: rich contrast, real hexes, a bigger skull, a face and a fill light | Judges against the references: **about 4/10**. The body was noisy camouflage, the head was lost, the poses were stiff and the shadows hard |
| v6–v7 | Form lighting (contrast curve, high key, weak fill), a selective dark outline, soft two-tone shadows, the head redone, an attack with weight and impact debris, frost as ice | Beat v5 side by side, **2–0** |
| v8–v10 | Lifted darks, a brighter frost variant, a ring of debris or ice shards with the club head visible, a compact shadow, every frame fitting its cell | |
| v11 | The person saw the far wrist's bracer stick out like an extra limb in the smash, blob hands, and too little shape. Fixes: a two-handed smash with IK on the far arm, fitted bracers with rims and studs on tapered forearms, built hands (knuckles, curled fingers, thumb, claws), and anatomy primitives (deltoids, biceps, triceps, traps, pecs, quads, kneecaps, calves, toes). The sprite grew to 192 px | Beat v10 side by side, **2–0** |
| v12 | The judges' follow-ups: bigger gripping fists, the strike arm kept below the jaw, the idle far arm tucked behind the body, less dither speckle | |
| v13–v15 | The person said the grip looked wrong (fingers pointing up) and the body and legs stale, and shared a body-mechanics reference (used privately). Fixes: a real hammer grip (back of the hand outward, a knuckle row on the front of the haft, fingers wrapping round, the thumb over them). Both hands placed by IK from a grip point. A rig with a wide, bent-knee, toes-out stance, torso twist, arch and roll, and a head that tilts to roar. The smash re-keyed: lift over the shoulder, weight back with the club behind the head, rotate and pull over the top with an arc smear, a deep lunge with long arms on impact, recover | v14 beat v12 **2–0**; v15 applies their stance, timing and impact-arm notes |
| v16 | The person saw the front foot glide along the ground into the swing. The attack's legs are now driven by foot targets with leg IK and a moving pelvis. The rear foot stays locked at its idle spot. The front foot moves only while lifted (toes tipped down): it lifts as he loads, plants wide for the wind-up, lifts high as he steps into the swing, stomps on impact, and steps back to idle. A test fails if a grounded foot slides between frames | |
| v17 | The person saw the foot touch down three times instead of making one motion, and the two hands merging into one. The front foot now stays at its idle spot through the wind-up, the knee comes up at the top, and one step lands in the impact lunge. The two fists are keyed by their midpoint, a hand-width of bare haft apart, with the far hand on the upper haft and narrower fists. The impact, swing and recovery poses were found by a search that renders each hand in its own material and maximises the pixels of the less visible fist, while both hands stay on the haft | |
| v18–v20 | The person liked the wind-up grip but saw a completely different grip in the swing and impact. Cause: the fist's roll came from the forearm direction, which flips as the forearms line up with the haft. Locking the roll to the club (v18–v19) was not enough, because the club turns about 200° through the swing. Two judges split on it. The fix: one rule for every frame. The backs of the hands face outward and the knuckles face away from the body (up at the top, up-forward at impact, as in the reference), with a wrist joint so the wrists cock and uncock. A slightly lighter hand material lets the fists read in the body's shadow. The swing and impact poses were re-searched so both fists show as much as in the wind-up | |
| v21 | The person still saw it: overhead he held the club upright, but at impact it looked upside down. The "knuckles away from the body" rule turns each fist half a turn around the haft relative to the club, so at impact the finger side faces the camera. Close-up renders of both options side by side settled it. Now the grip is rigid: each fist keeps exactly the wind-up's roll on the haft (knuckles along haft × swing-normal, backs outward) and is carried round with the club. Both fists stay well visible | |
| v22 | The person still saw the club "teleport" between the overhead frames and the frames in front of him, and shared a second body-mechanics reference (used privately). Measuring the wrist angle (haft against forearm) showed the real fault: −20° at the top, then about 90° in the swing (the haft running straight out of the forearm) and about 175° at impact (the head on the pinky side). No wrist bends that way, so the fist appeared to flip. Now the club is driven by the wrists: each key sets a grip point and a wrist angle, and the club direction follows from the solved forearms. It is cocked square to the forearms through the top, lags upright over the shoulder on the downswing, and releases to about 60° at impact, with the arms reaching down to put the head on the ground. A test fails if any frame leaves −35°…75° | |

## 10. Blender for the model, pixelforge for the pre-render

The troll's remaining problems were all modelling problems: blob primitives, grips
held together by hand-tuned rules, feet that needed a solver. The person asked
whether Blender should make the 3-D model while pixelforge focuses on the
pre-render. We prototyped exactly that (`pixelforge/blender_bridge.py`,
`pieces/marsh_troll_blender.py`):

- Blender runs headless from the `bpy` Python package, renders with Cycles on the
  CPU, and writes a multilayer EXR with Combined, Material Index and Shadow Catcher
  passes.
- The sculpt model is meshed once at rest (marching cubes, 89k vertices). Primitive
  tags give bone weights, and the body is skinned to a 17-bone armature with
  dual-quaternion skinning. The fists and club are rigid meshes in the hand bone's
  frame, so the grip is locked by construction.
- The existing pose solver keeps driving every frame. Blender only moves bones to the
  solved joints.
- pixelforge reads the passes back into the same `RenderResult` the sculpt renderer
  produces, so palettes, outlines, shadows, sheets and the battlefield preview are
  reused unchanged.
- First attempt (v1): Blender lit the troll, and its light was curve-fitted to the sculpt
  renderer's. Two judges picked the sculpt version **2–0**. The Blender version was washed
  out and banded, its skin tone changed between frames, and its shadows were hard.
- Second attempt (v2): Blender supplies only *geometry passes* (normals, ambient
  occlusion, the key light's soft shadow, material IDs, the ground shadow). pixelforge
  lights them with the same `sculpt.shade()` the sculpt renderer uses. Same look, on
  real skinned meshes.
- Result: two fresh judges split **1–1**. One preferred the Blender version for its
  steadier surface and costume from frame to frame. The other preferred the sculpt
  version for its darker edges and better belly deformation. Both named the same
  remaining problems in each: the impact frame merges into one blob, the hands need
  knuckles, and the frost variant needs more contrast.
- Cost: about 19 s per frame on the CPU against a few seconds for the sculpt renderer, and
  `bpy` is an optional dependency (`pip install pixelforge[blender]`).

Conclusion: at this model's detail, the Blender pipeline is level with the sculpt
renderer, not better. Its gain is that the model now lives in a real mesh and rig. A
hand-modelled Blender asset (topology, knuckles, sculpted detail) can replace the
meshed SDF without changing anything downstream. That is where the remaining gap is.

![Blender v2 (top) vs sculpt (bottom)](images/marsh_troll_blender_vs_sculpt.png)

## 11. A human hero for a pre-rendered RPG

The person shared screenshots of a classic pre-rendered isometric RPG party, used privately as a
style reference, and asked for a hero in that style. The hero, Wayfarer, is an original
sellsword: a chain hauberk under a teal surcoat, steel pauldrons, a red cloak, a longsword and a
round shield. The variant is a templar in white and gold. `pieces/wayfarer_hero.py` builds him on
the shared rig helpers that the troll proved out, now moved into `pixelforge/rig.py`:
two-bone IK, built hands, in-place walk foot targets, the wrist-driven weapon with a rigid grip,
and the 8-direction cameras.

| Version | Change | Result |
|---|---|---|
| v1 | Human scale (about 85 px tall in a 144 px cell), a steeper camera (34° pitch) seen from the front three-quarter, earthy ramps. Idle, an in-place walk, and a one-handed slash: guard, chamber over the right shoulder, the blade lagging on the step in, a diagonal cut (the swing plane tilted, so it reads from the front), follow-through, recover. Measuring the slash showed the hand almost at the shoulder in the wind-up (reach 0.25 of a 0.58 arm), which made the blade flop sideways. Raising the hand fixed it | Judges against the references: **4/10 and 5/10**. He was hunched, with no neck; the chainmail was invisible; the pauldrons were white balls; it was too dark and outlined; the shadow was a dithered checker; the walk was timid |
| v2 | An upright stance with a neck. Chainmail as a pixel-scale ring pattern (a 3-D checker in a material rule, because a sub-pixel bump averages out to flat grey). Pauldrons as small lames. A shorter surcoat with a gold hem over brown trousers. A fuller cloak, visible on both sides. No outline (pre-rendered sprites have none). A soft, semi-transparent shadow and a translucent smear composited in RGBA. A brighter, warmer light. A shorter sword, a bigger walk with bob and arm swing, a livelier idle and a painterly ground | Beat v1 side by side, **2–0**. Style match **6/10 and 7/10** |
| v3 | Both judges' remaining notes: the surcoat muted toward slate with cloth texture, smaller and warmer eyes (the eye area had read as a mask), a draped cloak with depth and a smooth hem (stacked panels had made a sawtooth), a tight contact shadow centred under the boots, a faint thin smear, and the idle sword tip raised so the outline stays compact | Beat v2 side by side, **2–0**. Style match **5/10 and 6/10** |
| v4 | Their next notes: about 7-head proportions (longer legs and torso, a smaller head, narrower shoulders), deeper shadows, more grain from stronger dither, finer ramps, a richer cloak, a calmer blade, a saturated ring | **Lost to v3, 0–2.** The darker contrast and heavier dither read as muddy, hand-dithered pixel art. The pre-rendered look wants smooth shading and bright metal highlights, not grain |
| v5 | v3's render settings with v4's proportions, and no swing-arc line (both judges said the style shows motion through the pose alone) | Beat v3 side by side, **2–0**. Style match **6/10** from both |
| v6 | The person: the reference characters have no eyes, and the sword looked held strangely, as if he cut with the flat. Measuring the cut showed two faults. The blade's thin axis lay along the direction it moved, so the flat led. And the swing plane was tilted the wrong way (high left to low right) while the hand travelled high right to low left, so the blade swept partly sideways. Fixes: the eyes removed; the blade turned 90° with the crossguard in line with the edges; the swing plane matched to the hand's path; the fist's roll tied to that plane. A test now checks that through the cut the tip moves edge-first across the blade | |
| v7 | The person saw the arm poke through the shield in the strike. The shield faced a fixed direction per key and sat only 7 cm off a forearm about 5 cm thick, before counting the fist, so the arm cut through it in every frame (a new measurement confirmed it). Now the shield is strapped on: its face is made perpendicular to the forearm, and it stands far enough off to clear the forearm and fist. Strapped, it went edge-on when the forearm pointed forward, so the shield arm's keys now hold a guard: the elbow out to the left and the forearm across the chest, so the shield faces the enemy. A test checks every arm, fist and blade sample against the shield's slab in every frame | Final, approved by the person |

The hero then got the troll's eight directions through a shared module, `pixelforge/directions.py`. It renders, caches and resumes any piece's frames in every facing, and writes the sheets and compass GIFs. The hero's cell is already centred on his feet, so direction cells keep its size, and the solved SE facing (60.8°) is almost exactly the camera he was designed in. The back views showed a fault the front camera had hidden: in the lunge, the surcoat, the lower torso and the rear leg poked through the cloak, which hung straight down from the shoulders. The cloak's hang moved into the pose solver. It now drapes back past every torso and leg sample within its width and height, and once pushed out it keeps flowing from there. A test checks every frame from behind, and fails with the push turned off (v8).

The scores level off at about 6/10. The remaining notes are about the renderer's general look: smoother, more blended gradients and stronger local colour, closer to a filtered 3-D render. Some of them contradict one another, such as a brighter blade versus a duller one. The next step up is likely real meshes through the Blender bridge, rather than more tuning of the sculpt look.

## 12. Packaging

Everything was turned into a Claude skill, `pixel-art-studio`, containing:

- the workflow by asset type
- the eval loop with its stopping rules
- the lessons learned
- an API reference generated from the code
- the full project as worked examples

`skill/build_skill.py` rebuilds the `.skill` file from this repo.

## What worked and what didn't

| Helped | Didn't help |
|---|---|
| Light-direction shading and a scene light pass (won 2–0) | Texture that ignores form (lost 0–2 twice) |
| Form-following materials (forest texture 5 → 7) | Full-width checkerboard dither (flagged every round) |
| Hand passes at the pixel level (knight to 6.81) | Adding procedural parameters after round one |
| Independent judges plus side-by-side acceptance | Absolute scores from a single judge run (±0.5 noise) |
| Blind references to calibrate the scale | Judging your own work |

The honest summary: the pieces land at **5.1–6.8** against references at
7.5–7.8. The tools reliably fix technique. What's left to close is the craft
of whole-scene composition and hand finishing.

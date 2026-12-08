---
name: isometric-prerendered-characters
description: Make pre-rendered isometric pixel-art characters and creatures (a 3D model rendered to indexed sprites) with idle, walk and attack animations, directions and colour variants. Use for any isometric unit, hero, monster or creature sprite.
---

# Pre-rendered isometric characters

The late-90s strategy and RPG look: every unit is a lit 3D model, posed by a rig, rendered
from a fixed three-quarter camera and quantized to a small, richly shaded indexed sprite.
Nothing is hand-pixelled frame by frame. You get consistency across frames, directions
and variants because every image comes from the same model, light and palette.

This skill is the method. It works with any renderer that can give you, per pixel, a
material ID, a surface normal and some shadow or occlusion information. Two pipelines
are proven:

- **SDF sculpt.** Blended primitives (capsules, ellipsoids, spheres) sphere-traced
  directly. This is fast to iterate (seconds per frame), and smooth blends join flesh
  for free. In pixelforge this is `pixelforge.sculpt` (`Model`, `Material`, `Camera`,
  `render`, `to_doc`).
- **Blender for geometry, your code for light.** Use real meshes on an armature with
  dual-quaternion skinning, rendered headless (`pip install bpy OpenEXR`) to *geometry
  passes* only. In pixelforge this is `pixelforge.blender_bridge`. It is about 10x
  slower, but it is the route to hand-modelled production assets.

Whichever you use, keep the lighting, quantizing, outline and shadow code in one place,
so both pipelines and all characters share one look.

## Workflow

1. **Brief and references.** Get the silhouette idea, scale class (small unit, large
   creature), weapon, animations needed and variants. Collect reference images for
   *style* and for *body mechanics* (a pose sheet of the attack is gold). Keep
   references private: they are for judging, never copied, never committed.
2. **Design for the silhouette at game size first.** Sketch proportions in primitives at
   the final pixel size (often 96–192 px cells) before adding any detail.
3. **Model, then rig, then one pose that looks right.** Get idle frame 0 approved before
   animating anything.
4. **Animate with constraints** (feet, hands, weapon), one animation at a time.
5. **Evaluate every change**: close-up renders, measurements and tests, then blind
   side-by-side judging.
6. **Directions and variants last**, because they multiply render time.

## Camera, light and palette

- **Camera:** orthographic, yaw about 30–45 deg, pitch about 25–30 deg. Fix it for the whole
  game and never change it per animation: the sprite anchor (feet on the tile) must stay
  put across all animations.
- **Key light** from the upper left of the *screen*, high enough that shadows stay short.
  Add a weak fill from the front right, so shadow sides stay readable, and a faint rim.
  Map light through a contrast curve (about 1.2–1.3). Form reads from big lit and
  shadow planes, not from texture.
- **Palette as ramps per material:** skin, dark skin, belly, leather, cloth, metal,
  wood, stone, bone, eye, plus fx ramps (dust, smear, sparks). Use 4–8 steps each,
  hue-shifted (warm lights, cool shadows; OKLCH works well). Quantize each pixel to
  *its material's* ramp, which keeps hues clean.
- **Dither** lightly (ordered, low amplitude) only inside ramps, never across materials.
  For the pre-rendered look, keep it low: heavy dither and dark contrast read as hand-dithered
  pixel art. Grain should come from material texture (mail, cloth bump), and form from smooth
  shading with bright metal highlights.
- **Outlines depend on the look.** Strategy-game creatures can take a selective outline: a
  near-black line on the shadow side of the silhouette and on internal creases, none on the lit
  side. Pre-rendered RPG characters have *no* outline: edges come from value contrast and a
  thin rim light. An outline there reads as a 16-bit sprite.
- **Ground shadow:** compact. For the pre-rendered look, composite it as a soft,
  semi-transparent blurred blob in RGBA, never a dithered checker. Composite motion smears
  as translucent too.
- **Scale and camera by genre.** Strategy creatures: about 32 deg pitch, a side three-quarter
  view, big cells. Human-scale RPG heroes: about 34 deg pitch, a *front* three-quarter view,
  so the face and chest read, and about 80–90 px tall. Faces are a handful of pixels: skin planes, a nose, a
  jaw and hair that frames the face without covering it (match the reference on eyes; many
  pre-rendered styles have none).

## Modelling with primitives

- **Form first, texture second.** Large planes per body part, deep creases where parts
  meet, specular on metal, teeth and horns. Keep texture amplitude well below the lighting
  contrast: even camouflage blotches read as noise at sprite size.
- **Shape comes from anatomy, not noise:** deltoids, biceps and triceps, a forearm
  muscle, the elbow, traps, pecs, quads, kneecaps, calves, ankles, separate toes and a
  heel. Smooth-blend flesh (k about 0.05–0.14). Keep gear hard (k = 0).
- **The head must break the silhouette.** Push it forward on the neck, cast a shadow
  with the brow, add one strong feature (tusks, horns, ears, a helm crest), and make the eyes
  bright pixels in dark sockets.
- **Gear hugs the body.** A bracer is just wider than a *tapered* forearm, with rims and
  studs. A wide hard tube reads as an extra limb.
- **Hands are built, never a ball:** a palm, a knuckle row, four curled fingers, a thumb
  and claws or nails. Join them to the forearm with a short wrist capsule so the wrist can
  bend. An open hand hangs half-curled.
- **Fine materials need pixel-scale patterns, not bump.** Detail smaller than a pixel averages
  to a flat tone. Chainmail is a 3-D checker in a material rule, at about one pixel per cell
  (a bright ring / dark gap twin material), so every mail pixel alternates. Use the same
  trick for scale mail, quilting or weave.
- **Separate materials by hue and value.** The surcoat colour on the surcoat only, mail
  showing at the sleeves and hem, warm leather for the belt, boots and gloves, a distinct trouser
  colour, and small gold accents (hem, buckle, boss) that catch the light.
- **Posture first.** A visible neck, the head above the shoulder line, shoulder armour small
  enough not to swallow the head. Keep the head up when the torso leans: counter-rotate it.
- **Material rules:** a hook that repaints hits by position and normal (moss on upward
  skin, mottled patches, wear on edges). Never put a body texture on the hands, or they
  get lost.
- **Tag every primitive** with its bone and part (body, fist_l, fist_r, weapon, fx), so
  the same model can be meshed and skinned for Blender later.

## The rig

Pose by *intent*, not by joint angles. A pose function takes a small dict of intents
and solves the joints.

- **Body:** a pelvis position, torso `lean` (forward and arched back), `twist` (yaw
  toward the action) and `roll`, plus `head_pitch` and `jaw`. A wide, bent-knee, toes-out
  stance reads as weight. At a three-quarter camera, lateral spread is foreshortened, so
  give wide stances a front/back split as well.
- **Legs by foot targets and two-bone IK** (with a knee pole). Never use joint-angle
  legs with "drop the body onto the lower foot": the feet slide.
- **Arms:** FK for free arms, IK for anything holding or touching something.
- **Weapons are attached to the hand rigidly** and posed from the hand, never animated
  as a free object.

### Hands on weapons (the hardest part to get right)

- **Hammer grip:** the back of the hand faces away from the body, the knuckle row on the
  front of the haft, the fingers wrap round with the tips tucked back, and the thumb
  closes over them. Fingers pointing up read as wrong at once.
- **Two hands must read as two.** Key the *midpoint* between the fists. Keep a
  hand-width of bare haft between them and keep the fists narrow along the haft. Then
  check visibility: render each hand in its own colour, count its pixels, and search
  twist, grip point and head angle to maximise the *less* visible fist.
- **Keep the fist's roll rigid.** Each fist keeps the same roll around the haft in every
  frame and is carried round with the weapon (back of the hand along the swing-plane
  normal, knuckles along haft x normal). Rules that look plausible but fail:
  - deriving the roll from the forearm (it flips when the forearm lines up with the haft)
  - "knuckles away from the body" (it turns the fist half a turn: the weapon reads as
    upside down)
- **Drive the weapon from the wrists, not from a free angle.** Key each frame by a grip
  point and a *wrist angle*, solve the arms, then compute the haft direction from the
  forearms: 0 = square to the forearm with the head on the thumb side (cocked), positive =
  uncocked toward the forearm line. Keep it within about -35 to 75 deg. A freely keyed weapon
  angle lets the haft run straight out of the forearm, or flip to the pinky side, between
  keys, and the weapon then looks as if it teleported. Measure the angle on every frame and
  test the range.
- **Check the reach.** A grip point almost at the shoulder (reach well under half the arm)
  makes the forearm direction unstable, and the weapon flops sideways. Put raised grips
  clearly above and away from the shoulder.
- **Tilt the swing plane toward the camera.** A purely overhead swing seen from the front
  three-quarter camera is edge-on: the downswing looks like the guard. A diagonal cut (the
  plane normal tilted, from high right to low left) reads from the front. Pass the plane normal
  to the wrist-driven weapon.
- **Bladed weapons cut with the edge.** Put the blade's edges *in* the swing plane, with the flats
  facing along the plane normal, and the crossguard in line with the edges. Match the swing
  plane to the hand's actual path (a cut from high right to low left lies in the plane spanned by
  forward and up-right). Then test it: across the blade, the tip's motion between cut frames
  must run along the edge direction, not the flat's normal. A flat-leading blade reads as
  "held wrong" even when nobody can say why.
- **Strap shields to the forearm, never to a world direction.** Make the shield's face
  perpendicular to the forearm and stand it off by the forearm's radius plus the fist, so the
  forearm lies flat behind it. Then key the shield arm in a guard (the elbow out and the forearm
  across the chest), so the shield faces the enemy instead of going edge-on. Test every arm, fist
  and blade sample against the shield's slab in every frame; one that pokes through reads at once.
- **Faces at RPG sprite size are often featureless:** skin planes, a nose, hair and a beard.
  Eye dots can read as a mask; leave them out when the reference style does.
- **Exception: dragging or carrying hanging down.** Then the head *is* on the pinky side and
  the knuckles lead down the forearm line. Use a separate mode for it, not the swing rule.

## Animation recipes

Use 8 frames per animation at about 8–10 fps. Each frame is a full re-render of the posed
model.

- **Idle:** breathing on a sine wave. The chest rises, the head bobs a pixel, the arms and
  weapon sway slightly and the knees flex. Keep every amplitude tiny: the idle loops forever.
- **Walk in place (the game moves the sprite):**
  - Use foot targets. A planted foot is carried back at *constant* ground speed (equal
    steps every frame). A swinging foot lifts with a smoothstep arc and reaches forward.
  - Give the ground about 60% of the cycle (heavy creatures) and 50% (light, fast ones).
  - Bob the pelvis low on each contact. Swing the free arm against the legs. Add a
    slight twist and roll with the gait.
  - Heavy or encumbered walks lean the torso forward into the load.
- **Dragging a weapon:** IK the hand to a point behind the hip (the arm almost straight),
  then solve the weapon direction so its head rests on the ground at its own radius. Bump it
  slightly on rough ground. Add a furrow and dust puffs *behind* the head (away from the body),
  kept inside the sprite cell.
- **Overhead two-handed attack** (from a body-mechanics reference), keyed:
  1. anticipation: weight shifts and the weapon lifts
  2. wind-up: the weapon comes up over the shoulder
  3. apex: wrists fully cocked, weapon behind the head, torso arched, jaw open
  4. downswing: the torso rotates and pulls, the weapon upright and *lagging* behind the
     fists
  5. impact: a deep fold and lunge, arms reaching down, wrists released, the head on the
     ground, debris in a ring
  6. follow-through or recoil, then a recover step back to idle
  - Put an **arc smear** (a tapering trail built from in-between poses) on the fastest
    frame only, and make it follow the real path of the weapon head. That suits strategy-game
    creatures. Pre-rendered RPG characters show motion through the pose alone: drop the smear
    there, because even a faint arc reads as a modern effect.
  - Never let two consecutive frames be near-duplicates unless you mean a hold. Give a hold
    some recoil or debris motion.
- **Steps inside an attack are one motion:** the foot stays planted until the knee comes
  up, travels in one arc and lands once. Never plant at in-between spots.
- **Frame every frame:** no body, weapon, fx or shadow pixel touches the cell edge, in any
  animation.

## Directions

- **Space the facings evenly on screen, not in the world.** E, SE, S, SW, W, NW, N and NE
  are 45 deg apart on screen. The three-quarter camera foreshortens the ground, so equal
  world turns give uneven screen headings. Solve each facing's turn numerically from the
  camera's projection of the creature's forward axis, and test that the headings come
  out even.
- **Turn the creature, never the light.** Orbit the camera rig around the anchor (the
  point between the feet), or rotate the posed model about it. Define the key and fill
  lights in screen terms, so the light stays at the upper left in every facing.
- **Render all 8 if you can afford it.** Mirroring 5 renders is the classic shortcut, but
  it moves the weapon to the other hand and flips the light. Mirror only if render time
  forces it, and then only the directions where the weapon hand doesn't show.
- **Direction cells are centred on the anchor**, at the same pixel scale as the hero cell
  but wider (for example 256 px for a 192 px hero cell). A hero framing that leaves room
  for the weapon on one side clips it when the creature turns around. Keep the anchor on
  the same pixel in every facing and check every frame for edge contact.
- **Directions expose hidden faults.** Back views show anything that pokes through a cloak or
  cape, which the hero view never sees. Solve the cloak's hang in the pose: hang it from the
  shoulders, push each segment back past the torso, surcoat and legs within its width, and let
  it keep flowing from the deepest push. Test it from behind in every frame.
- **Budget the time.** 8 directions x 3 animations x 8 frames is 192 renders. Cache each
  frame on disk, so the job can resume, and keep direction sets out of the quick eval run.
  In pixelforge, `pixelforge.directions` does this for any piece that has a
  `frame(anim, t, pal, direction=d)` function.

## Variants

Upgrades and factions are **palette swaps**. Keep the ramp names and structure, and
change the skin, accents and fx ramps (moss to ice, dust to ice shards, red cloth to blue).
Keep gear and metal stable, so the unit still reads as the same unit. A variant must keep
every ramp's *length* (only hues and values change): the base render's palette indices are
reused, so a shorter ramp in the variant overflows. Test that the ramp lengths match. Check every variant
against the background it will stand on: pale variants on pale ground lose their form,
so deepen their shadow steps.

## Blender route specifics

- Convert coordinates with one matrix (y-up model to z-up Blender) in exactly one place.
- Mesh tagged parts with marching cubes and weight vertices to the bones by tag
  distance. Use dual-quaternion skinning (`use_deform_preserve_volume`), so shoulders and
  hips keep volume.
- Build fists and weapons as *rigid* meshes in the hand bone's local frame and place them with
  the bone's world matrix each frame. A hand that switches between open and gripping gets
  two meshes, toggled per frame.
- Drive the armature from the same pose solver (foot locks, IK, grips). Use one bone-frame
  convention at rest and when posed, so the rest pose deforms nothing.
- **Render geometry, not beauty.** Use neutral white materials with only the key sun.
  Output passes for material index (`pass_index` = material position + 1), normals,
  ambient occlusion, the key shadow (recover it as Combined / (albedo x N.L), normalised by a high
  percentile) and a shadow catcher for the ground shadow. Then light every pixel with your own
  shading function. Letting Blender light the model and curve-fitting it to the palette looks
  washed out and banded, and flickers between frames.
- Expect about 15 s of setup and 20 s per 192 px frame on a CPU (Cycles, 24 samples, denoised,
  3x supersampled). Keep `bpy` optional, and skip the Blender pieces in CI.

## Evaluating

- **Look at close-ups of the problem area**, rendered from the game camera, before and after.
  Hands, feet and weapon contact need 3–4x close-ups.
- **Measure, then test.** Most "looks wrong" complaints are a measurable constraint:
  - a grounded foot moving between frames
  - a wrist angle out of range
  - a weapon head off the ground
  - a fist with too few visible pixels
  - a pixel touching the cell edge

  Find the number, fix the cause, and add a unit test so it can't come back.
- **Blind side-by-side judging.** Render old and new as one sheet with a randomised A/B
  order, and store the key in a file the judges must not open. Ask two fresh judges (subagents
  or people) to pick one with a one-line reason and the top three fixes for the winner. A 1–1
  split means no clear win: act on the fixes both named.
- **The person's eye is the final check.** When they say something looks off, ask (or
  work out) *where* and *what kind*: shape, timing, contact or colour. Check that against a
  reference before changing anything.

## Failure table

| Symptom | Cause | Fix |
|---|---|---|
| Body reads as noisy camouflage | texture louder than lighting | cut texture amplitude, strengthen key/fill planes and creases |
| Bracer or wrist looks like an extra limb | wide hard tube on a thin forearm, free far arm | taper the forearm, fit the gear, IK the far arm onto the weapon |
| Hands are blobs | a sphere for a hand | build a palm, knuckles, fingers and thumb, plus a wrist capsule |
| Fingers point up on a grip | the grip built from the forearm direction | hammer grip: knuckles on the front of the haft, fingers wrapping round |
| Two hands merge into one | fists too close or occluded | midpoint keying, a hand-width gap, a visibility search |
| Weapon held upside down at impact | roll rule turning the fist relative to the weapon | rigid fist roll carried with the weapon |
| Weapon teleports between keys | free weapon angle, wrist out of range | drive the weapon from the wrist angle, test the range |
| Foot glides on the ground | joint-angle legs | foot targets with IK, a test for grounded-foot motion |
| Foot taps down several times in one step | in-between plants | one lift, one arc, one landing |
| Smear points the wrong way | trail not following the head's real path | build it from interpolated poses of the actual swing |
| Variant loses its form on the background | values too close | darken the variant's shadow steps, brighten its accents |
| Fx or trail cut off at the cell edge | effect longer than the cell | shorten the effect, never move the camera per animation |
| Body shows through the cloak in back views | cloak hung straight down, ignoring the lunge | solve the hang against torso and leg samples, test from behind |
| Arm pokes through the shield | shield faced a fixed direction, too little standoff | strap it to the forearm with clearance, key a guard, add an intersection test |
| Hunched, headless figure | shoulders and armour above the chin, head pitched down with the lean | raise the neck, shrink the shoulder armour, counter-rotate the head |
| Chainmail invisible | sub-pixel bump averages out | a pixel-scale checker rule |
| Looks like a 16-bit sprite, not pre-rendered | outlines, dithered shadow, flat dark values | no outline, a soft alpha shadow, a brighter warm key with a rim |
| Weapon clipped when the creature faces the other way | hero framing off-centre | centre direction cells on the anchor, widen the cell |
| Directions bunch up on screen | equal world turns under a foreshortening camera | solve each turn for an even screen heading |

## Worked examples in this repo

`pieces/marsh_troll.py` (sculpt) and `pieces/marsh_troll_blender.py` (Blender) are a complete
character built this way, with idle, a club-dragging walk and an overhead smash in 8 directions
(`python pieces/marsh_troll.py directions OUTDIR`), plus a frost variant. `pieces/wayfarer_hero.py` is a human RPG hero (chainmail, surcoat, cloak, sword and shield)
built on the shared helpers in `pixelforge/rig.py` (IK, hands, walk feet, wrist-driven weapons,
directions). `tests/test_marsh_troll.py`, `tests/test_wayfarer_hero.py` and `tests/test_rig.py` hold the constraint tests (planted feet, the wrist range,
the dragged head on the ground, the walk's ground speed).

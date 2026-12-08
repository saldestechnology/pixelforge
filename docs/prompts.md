# How the session was prompted

The whole project came from about a dozen short prompts. They're quoted as
written, typos included, with what each one led to. A message that only
attached files is described instead of quoted.

| # | Prompt | What it led to |
|---|---|---|
| 1 | "How should I design an image editor for you to most be able to use efficiently to create hogh quality pixel art?" | A design built around the model's limits: a text grid with coordinates, image feedback, ramp-based colour, batched high-level ops, critique tools. |
| 2 | "Aseprite already has MCP support https://github.com/diivi/aseprite-mcp" | A comparison against the existing server, which found four gaps to build: a text view, guaranteed images back, ramp shading, art critique. |
| 3 | "Yes lets build the system. Setup an eval loop and begin work. Let me know when you're done. I want high quality modern pixel art, various settings and styles" | The engine, lint, the MCP server, the eval loop with an independent judge, six briefs in different styles, and a gallery. |
| 4 | "Write a plan for the next step to improve it" | A plan doc: diagnosis, three workstreams, four gated phases, a 7.0 goal. |
| 5 | *(attached eight reference images, no text)* | Read as the reference set. A blind calibration test: references 7.77, pieces 5.90, with texture as the largest gap. |
| 6 | "Lets build improvements then" | Phase 2: material brushes, light tools, crop view and undo, blind and side-by-side evals. Phase 3 began. |
| 7 | "Ok lets go" | Hand passes on the knight, pixel by pixel, reaching 6.81. |
| 8 | "Ok keep going and don't stop until all phases are done" | Phase 4 to the end: lint refit, rollout to all pieces, walk cycle, tileset, final two-judge round, gate verdicts. |
| 9 | "Ok add more variations to the blocks that make up the world, more detailed background and better and dix the trees that just looks like repeating pattern" | Tileset v3+: tile variants, ledge edges, decorations, a layered background, tree sprites instead of tiled leaves. |
| 10 | "One of the tree trunks are off. The most left tree." | A reworked trunk: tapered, curved, root flare, darker bark with lit and shaded edges. |
| 11 | "OK that's actually an improvement albeit its the trunk and how it aligns with the floor tile that I was thinking about" | Trees drawn behind the ground tiles and planted below the grass line, with grass in front and a contact shadow. |
| 12 | "Great lets make a skill out of this all now" | The `pixel-art-studio` skill. |
| 13 | "Sweet I made us a repo here https://github.com/saldestechnology/pixelforge" | This repository. |
| 14 | "Add some docs explaining how we built it and how I prompted you. Don't mention any copyrighted art." | These docs. |
| 15 | "Ok push and add CI" | Tests and GitHub Actions CI, merged to `main`. |
| 16 | "Great we can make a welcome card maybe. For on top of the readme? Maybe custom build passed buttons?" | A pixel-art banner made with pixelforge, and styled badges with a pixel helmet logo. |
| 17 | *(attached four screenshots of a cinematic pixel-art game as a style reference)* | The cinematic stage and the winter street piece. |
| 18 | "We need to up the detail in the art for more realism" | `pixelforge/detail.py` and the winter street realism pass. |
| 19 | "We need to add more depth to the images. The fonts for the signs need improvement. The bricks need to be more realistic and worn. The characters need more detail. We need better layering and composition. The background need parallax and improved depth and detail." | `pixelforge/fonts.py`, `detail.brick_wall`, new walkers, the depth layers, parallax rendering. |
| 20 | "Give the car a more 3D look with more depth" | `draw_car()`: a three-quarter view built from a profile offset toward the vanishing point. |
| 21 | "Yes now fix the font for the signs. Its all the same 1px width font on all of them." | `text_mask(bold=, scale=, serif=)` and `outline()`: a different lettering style for each sign. |
| 22 | "The signs do not have distinct styles" | Four new typefaces in `fonts.py` (round, didone, deco, script), plus `italic()` and `script_word()`. |
| 23 | "It's fine if walkers cover it a bit" | The walker went back in front of the shop window. |
| 24 | "Excellent, now it's perfect. Write up skill and push everything and include the new fully touched up exampel image" | The skill's cinematic guide, the API reference, and the README showcase with the parallax GIF and layer breakdown. |
| 25 | *(attached screenshots of a classic isometric fantasy strategy game)* "Now lets work on more isometric art like [that game]. Lets make a fantasy model with animation" | `pixelforge/sculpt.py` and the marsh troll: a 3-D model rendered to sprites, idle/walk/attack, a frost variant, a battlefield preview. |
| 26 | "The leader thing around his wrist looks strange in the smashing motion. Like it's an extra limb sticking out. Would do with some more tringles in general for more shape, hands are just blobs now as well so needs more details." | Two-handed IK grip, fitted bracers, built hands, anatomy primitives, 192 px. |
| 27 | *(attached a body-mechanics reference of a two-handed smash)* "Grip looks unnatural, fingers are upwards. His body and leg positioning looks stale and unnatural." | Hammer grip, IK grip points, a stance/twist/arch rig, the re-keyed smash with an arc smear. |
| 28 | "I feel like he should lift up his foot a bit as he gets into the swing position, now it looks like he is just kind of gliding on the ground with it" | Foot targets with leg IK: planted feet lock, steps happen in the air, plus a no-sliding test. |
| 29 | "Now there's like tree points when his right foot touches the ground instead of one big motion... His grip looks unnatural still. Looks like his hand are merged into one hand instead of two distinct grip positions on the club" | One continuous step; fists keyed by their midpoint a hand-width apart; poses searched for visible fists. |
| 30 | *(screenshot of the two wind-up frames)* "When he is smashing it he has a completely different grip around it from when he is swining it. These two look perfect but the other ones look strange and unnatural." | One grip rule (knuckles away from the body, backs outward), wrists, lighter fists, re-searched poses. |
| 31 | "it still looks strange between him swinging and smashing... When she swings it above his head he is holding it upright in his hand and when he is smashing it against the ground it looks like he is holding it upside down" | A rigid grip: the wind-up grip carried round with the club, picked by comparing close-up renders. |
| 32 | "Would it be better to try using Blender to make the 3d model the focus pixelforge on making the prerender part?" | Discussion: Blender for meshes, rigging and light; pixelforge for the pixel-art conversion. |
| 33 | "Yes lets try that" | `pixelforge/blender_bridge.py` and the Blender edition of the troll. |
| 34 | *(two body-mechanics references)* "it's still the issue with how he is holding his hands from the above head to in front of his body it looks like the club teleported and he is holding it wrong" | The club driven by a wrist angle from the solved forearms: cocked at the top, lagging on the downswing, released at impact. A test keeps every frame in the wrist's range. |
| 35 | "Yes that's better. Can we get a walking animation now where he drags the club behind him" | A heavy in-place walk with foot targets, the club held one-handed by the end of the haft, the stone scraping along the ground with a furrow and dust. |
| 36 | "can he walk in different directions as well or is it always the same direction?" | An explanation of the options: 5 directions plus mirroring, or all 8. |
| 37 | "ok, so can we write up a dedicated skill for isometric prerendered character creation containing what we've learned thus far..." then "yes push it there" | `skill/isometric-prerendered-characters/`, a standalone method skill, built into `dist/` by CI. |
| 38 | "Yes" (to setting up 8 directions) | All three animations in 8 screen-even directions, rendered rather than mirrored, with compass GIFs. |
| 39 | *(two screenshots of a classic pre-rendered RPG party, private)* "Ok, now lets make a hero character in the style of [a classic isometric RPG]" | Wayfarer, an original human hero on new shared rig helpers (`pixelforge/rig.py`), judged against the references over three versions. |
| 40 | "The [reference] characters don't have eyes so I think we can do without eyes. Also the sword is held strangely and it looks like he is attacking with the flat side not the sharp side" | Eyes removed; the blade turned edge-first, the swing plane matched to the hand's path, and a test that the cut leads with the edge. |
| 41 | "Arm is poking through the shield when he is striking" | The shield strapped to the forearm with clearance, a guard pose for the shield arm, and an intersection test. |
| 42 | "Yes, perfect now" then "yeah update git first and then continue with the 8 directions" | Git confirmed in sync; `pixelforge/directions.py` and the hero in eight directions. |

## What made the prompting effective

- **Start with a design question, not a task.** Asking how to build a tool *for the model* produced requirements based on what the model can and can't do, before any code was written.
- **Point at prior art.** One link changed the job from "build an editor" to "fill the gaps in an existing one".
- **Set a direction and a stopping point, then step away.** "Setup an eval loop… let me know when you're done" and "don't stop until all phases are done" gave room for long, self-checking runs.
- **Ask for a plan when progress stalls.** The plan made the problem measurable: a diagnosis, gates and a numeric goal.
- **Supply references instead of describing taste.** Eight images, with no words, calibrated the judge better than any style description could have.
- **Point at a specific defect, then refine it.** "The most left tree" led to one fix. The follow-up, "how it aligns with the floor tile", named the real problem. Short, concrete corrections beat long specifications.
- **Package at the end.** Turning the session into a skill and a repo means the next session starts from the tools and lessons, not from zero.

## Things to keep doing next time

- Keep each prompt about one thing. Combined asks worked when they were all on one theme (blocks, background and trees for one level).
- When something is "off", say where and what kind of off: shape, colour, or how it connects to its surroundings.
- Treat the judge scores as a guide. The person's own eye was the final check, and it caught the trunk-to-floor problem before the judges did.

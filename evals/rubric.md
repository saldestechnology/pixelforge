# Vision rubric (judge scores each 1-10)

Judge from the review sheet (big render + 1x/2x + value map + silhouette) and the brief.
Score what is on screen, not what the brief hoped for. 5 = competent hobbyist, 7 = good
indie-game quality, 9 = top-tier modern pixel art.

1. readability   – reads clearly at 1x/2x; focal subject identifiable in <1s
2. shape         – strong silhouettes, intentional shapes, no blobby or mushy forms
3. light_value   – one consistent light source; value map shows clear grouping (fg/mid/bg)
4. palette       – harmonious, hue-shifted ramps, colour used for mood and focus
5. technique     – clean lines, no stray pixels, controlled dithering, no pillow shading
6. texture       – materials read (stone vs leaf vs metal) with economical clusters
7. composition   – focal point, depth/layers, balanced framing, guides the eye
8. style_fit     – matches the requested setting/style

Output JSON: {"piece":..., "version":..., "scores":{...8 keys...}, "top_fixes":[3 short items]}
Final score = 0.35 * lint_score + 0.65 * (mean rubric * 10)

## Located fixes (from round 5 on)
Each fix carries a box and the dimension it would raise:
{"box":[x,y,w,h], "dim":"light_value", "fix":"rays light nothing on the gate's top beam"}
Box coordinates are in the art's native pixels (art.png), so the hand pass can crop_view them directly.

## Acceptance
A new version replaces the old one only if a pairwise A/B (evals/pairwise.py) prefers it.
Stop a piece after two rounds gaining < 0.2, or after 4 rounds.

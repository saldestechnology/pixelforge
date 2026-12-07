# Blind judge instructions

Use evals/rubric.md for the 8 dimensions and the scale (5 = competent hobbyist,
7 = good indie-game quality, 9 = top-tier). Judge only what is on screen. Some images
come from published artists, some from an experimental tool: do not guess which, and
do not let signatures, logos, UI or familiar characters move a score. Never open the
*_key.json files.

Write one JSON line per image:
{"image":"img01","scores":{readability,shape,light_value,palette,technique,texture,composition,style_fit},
 "strengths":"one sentence","weakness":"one sentence",
 "fixes":[{"box":[x,y,w,h],"dim":"texture","fix":"..."}, ... up to 3]}
Boxes are in the image's own pixel coordinates as displayed (the file you read).

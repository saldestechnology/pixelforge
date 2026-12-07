"""Side-by-side A/B for accept/reject decisions (order randomised, key stored).

  python evals/pairwise.py build NAME piece:vA piece:vB [x y w h]   # optional crop of one fix
  python evals/pairwise.py result NAME A|B                           # record judge's pick
"""
import json, random, sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
PW = ROOT / "pairwise.jsonl"


def img(spec, crop):
    p, v = spec.split(":v")
    im = Image.open(ROOT / "results" / p / f"v{v}" / "art.png").convert("RGB")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    s = max(1, 520 // max(im.size))
    return im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)


def build(name, a, b, crop=None):
    pair = [a, b]
    random.shuffle(pair)
    ia, ib = img(pair[0], crop), img(pair[1], crop)
    out = Image.new("RGB", (ia.size[0] + ib.size[0] + 40, max(ia.size[1], ib.size[1]) + 30), (30, 30, 36))
    out.paste(ia, (10, 26))
    out.paste(ib, (ia.size[0] + 30, 26))
    d = ImageDraw.Draw(out)
    d.text((12, 6), "A", fill=(230, 230, 230))
    d.text((ia.size[0] + 32, 6), "B", fill=(230, 230, 230))
    path = Path(f"/tmp/pair_{name}.png")
    out.save(path)
    (ROOT / f"pair_{name}_key.json").write_text(json.dumps({"A": pair[0], "B": pair[1], "crop": crop}))
    print(path)


def result(name, pick):
    key = json.loads((ROOT / f"pair_{name}_key.json").read_text())
    rec = {"pair": name, "winner": key[pick], "loser": key["B" if pick == "A" else "A"], "crop": key["crop"]}
    with PW.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec)


if __name__ == "__main__":
    if sys.argv[1] == "build":
        crop = tuple(map(int, sys.argv[5:9])) if len(sys.argv) >= 9 else None
        build(sys.argv[2], sys.argv[3], sys.argv[4], crop)
    else:
        result(sys.argv[2], sys.argv[3])

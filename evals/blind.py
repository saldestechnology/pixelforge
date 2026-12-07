"""Blind judging against the reference set.

  python evals/blind.py build ROUND piece[:version] ...   # mixes pieces with all refs, anonymised
  python evals/blind.py score ROUND                       # unblinds evals/blind_ROUND.jsonl

A run is valid only if the reference mean stays within 0.5 of the calibration
mean (CAL_MEAN, set from blind round 1). Judge instructions: evals/judge_blind.md
"""
import json, random, shutil, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
REFS = json.loads((ROOT / "references" / "references.json").read_text())
_CAL = ROOT / "references" / "calibration.json"
CAL_MEAN = json.loads(_CAL.read_text())["reference_mean"] if _CAL.exists() else None


def latest(piece):
    vs = sorted((ROOT / "results" / piece).glob("v*"), key=lambda p: int(p.name[1:]))
    return int(vs[-1].name[1:])


def build(rnd, specs):
    out = Path(f"/tmp/blind_{rnd}")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    items = [(r["id"], ROOT.parent / r["file"]) for r in REFS]
    for s in specs:
        p, _, v = s.partition(":")
        v = int(v.lstrip("v")) if v else latest(p)
        items.append((f"{p}:v{v}", ROOT / "results" / p / f"v{v}" / "art_big.png"))
    random.seed(hash(rnd) % 10000)
    random.shuffle(items)
    key = {}
    for i, (name, src) in enumerate(items, 1):
        code = f"img{i:02d}"
        key[code] = name
        im = Image.open(src).convert("RGB")
        if max(im.size) < 700:
            s_ = max(1, 700 // max(im.size))
            im = im.resize((im.size[0] * s_, im.size[1] * s_), Image.NEAREST)
        im.save(out / f"{code}.png")
    (ROOT / f"blind_{rnd}_key.json").write_text(json.dumps(key, indent=1))
    print(f"{len(items)} images in {out}")


def score(rnd):
    key = json.loads((ROOT / f"blind_{rnd}_key.json").read_text())
    rows = [json.loads(l) for l in (ROOT / f"blind_{rnd}.jsonl").read_text().splitlines() if l.strip()]
    mean = lambda r: sum(r["scores"].values()) / len(r["scores"])
    refs = [mean(r) for r in rows if key[r["image"]].startswith("ref")]
    if not refs:
        rm, ok = None, True
        print("no reference images: scores are uncalibrated (add some, see references/README.md)")
    elif CAL_MEAN is None:
        rm, ok = sum(refs) / len(refs), True
        _CAL.write_text(json.dumps({"reference_mean": round(rm, 2)}))
        print(f"first calibrated run: reference mean {rm:.2f} saved as the calibration target")
    else:
        rm = sum(refs) / len(refs)
        ok = abs(rm - CAL_MEAN) <= 0.5
        print(f"reference mean {rm:.2f} (calibration {CAL_MEAN}) -> {'VALID' if ok else 'INVALID: judge drifted'}")
    for r in sorted(rows, key=mean, reverse=True):
        n = key[r["image"]]
        tag = "" if n.startswith("ref") else "  <-- ours"
        print(f"{n:22} {mean(r):.2f}{tag}")
    with (ROOT / "judgments.jsonl").open("a") as f:
        for r in rows:
            n = key[r["image"]]
            if n.startswith("ref"):
                continue
            p, v = n.split(":v")
            f.write(json.dumps({"piece": p, "version": int(v), "judge": f"blind-{rnd}", "valid": ok,
                                "scores": r["scores"], "top_fixes": r.get("fixes", [])}) + "\n")


if __name__ == "__main__":
    {"build": lambda: build(sys.argv[2], sys.argv[3:]), "score": lambda: score(sys.argv[2])}[sys.argv[1]]()

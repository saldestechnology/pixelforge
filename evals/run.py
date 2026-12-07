"""Eval loop: build pieces -> render -> lint -> (vision judge) -> scoreboard.

  python evals/run.py                 # build + lint all pieces, new version each
  python evals/run.py knight neon     # only these
  python evals/run.py --board         # print scoreboard
Vision judgments are appended to evals/judgments.jsonl (by a judge model reading
results/<piece>/v<N>/sheet.png against rubric.md).
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pixelforge import lint, summarize, review_sheet, render  # noqa: E402

PIECES = ROOT / "pieces"
RES = ROOT / "evals" / "results"
HIST = ROOT / "evals" / "history.jsonl"
JUDG = ROOT / "evals" / "judgments.jsonl"


def load(name):
    spec = importlib.util.spec_from_file_location(name, PIECES / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def next_version(name):
    d = RES / name
    vs = [int(p.name[1:]) for p in d.glob("v*")] if d.exists() else []
    return max(vs, default=0) + 1


def run_piece(name, note="", extra=True):
    mod = load(name)
    t = time.time()
    doc = mod.build()
    v = next_version(name)
    out = RES / name / f"v{v}"
    out.mkdir(parents=True)
    rep = lint(doc, ignore=getattr(mod, "IGNORE", lambda d: None)(doc) if hasattr(mod, "IGNORE") else None)
    render(doc, 1, checker=False).save(out / "art.png")
    render(doc, max(2, 960 // max(doc.w, doc.h)), checker=False).save(out / "art_big.png")
    review_sheet(doc, title=f"{name} v{v} - {mod.BRIEF['title']}").save(out / "sheet.png")
    (out / "lint.json").write_text(json.dumps(rep, indent=1, default=str))
    (out / "doc.json").write_text(doc.to_json())
    if extra and hasattr(mod, "extra"):        # animations, sheets, cinematic renders
        mod.extra(out)
    rec = {"piece": name, "version": v, "lint": rep["score"], "secs": round(time.time() - t, 2),
           "note": note, "ts": time.strftime("%Y-%m-%d %H:%M")}
    with HIST.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"== {name} v{v}  ({doc.w}x{doc.h})\n{summarize(rep)}\n-> {out/'sheet.png'}")
    return rec


def board():
    hist = [json.loads(l) for l in HIST.read_text().splitlines()] if HIST.exists() else []
    judg = [json.loads(l) for l in JUDG.read_text().splitlines()] if JUDG.exists() else []
    jmap = {}
    for j in judg:
        jmap.setdefault((j["piece"], j["version"]), []).append(j)
    rows = []
    for h in hist:
        js = jmap.get((h["piece"], h["version"]), [])
        vis = None
        if js:
            means = [sum(j["scores"].values()) / len(j["scores"]) for j in js]
            vis = sum(means) / len(means)
        final = round(0.35 * h["lint"] + 0.65 * vis * 10, 1) if vis is not None else None
        rows.append((h["piece"], h["version"], h["lint"], None if vis is None else round(vis, 2), final, h.get("note", "")))
    print(f"{'piece':14} {'v':>3} {'lint':>5} {'vision':>7} {'final':>6}  note")
    for r in rows:
        print(f"{r[0]:14} {r[1]:>3} {r[2]:>5} {str(r[3]):>7} {str(r[4]):>6}  {r[5]}")
    return rows


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--board" in args:
        board()
        sys.exit()
    note = ""
    extra = "--no-extra" not in args
    args = [a for a in args if a != "--no-extra"]
    if "--note" in args:
        i = args.index("--note")
        note = args[i + 1]
        args = args[:i] + args[i + 2:]
    names = args or sorted(p.stem for p in PIECES.glob("*.py") if not p.stem.startswith("_"))
    for n in names:
        run_piece(n, note, extra)

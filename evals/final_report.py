"""Combine two blind judges + pairwise picks for a round and check the plan's gates.
  python evals/final_report.py r6 pairwise_final_answers.jsonl
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
rnd, pfile = sys.argv[1], sys.argv[2]
key = json.loads((ROOT / f"blind_{rnd}_key.json").read_text())
mean = lambda r: sum(r["scores"].values()) / len(r["scores"])
per = {}
dims = {}
for f in sorted(ROOT.glob(f"blind_{rnd}?.jsonl")):
    for l in f.read_text().splitlines():
        if not l.strip():
            continue
        r = json.loads(l)
        n = key[r["image"]]
        per.setdefault(n, []).append(mean(r))
        dims.setdefault(n, []).append(r["scores"])
refs = [sum(v) / len(v) for n, v in per.items() if n.startswith("ref")]
cal = ROOT / "references" / "calibration.json"
target = json.loads(cal.read_text())["reference_mean"] if cal.exists() else None
rm = sum(refs) / len(refs) if refs else None
valid = True if (rm is None or target is None) else abs(rm - target) <= 0.5
print(f"judges: {len(next(iter(per.values())))}, reference mean {rm}, target {target} -> {'VALID' if valid else 'INVALID'}\n")
ours = {n: sum(v) / len(v) for n, v in per.items() if not n.startswith("ref")}
for n, v in sorted(per.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
    print(f"{n:22} {sum(v)/len(v):.2f}  ({', '.join(f'{x:.2f}' for x in v)}){'  <-- ours' if n in ours else ''}")
# no-dimension-drop check vs reference? (per piece, dims averaged)
print()
picks = [json.loads(l) for l in (ROOT / pfile).read_text().splitlines() if l.strip()]
for pr in sorted({p["pair"] for p in picks}):
    k = json.loads((ROOT / f"pair_{pr}_key.json").read_text())
    votes = [k[p["pick"]] for p in picks if p["pair"] == pr]
    newer = max(k["A"], k["B"], key=lambda s: int(s.split(":v")[1]))
    wins = sum(v == newer for v in votes)
    print(f"{pr:10} newer {newer:20} wins {wins}/{len(votes)}  -> {'accept' if wins * 2 > len(votes) else ('tie: keep older' if wins * 2 == len(votes) else 'reject')}")
GOAL = float(sys.argv[3]) if len(sys.argv) > 3 else 7.0
at = [n for n in ours if ours[n] >= GOAL]
print(f"\nPieces at or above {GOAL}: {len(at)} of {len(ours)}  {at}")
with (ROOT / "judgments.jsonl").open("a") as f:
    for n, sc in dims.items():
        if n.startswith("ref"):
            continue
        p, v = n.split(":v")
        for i, s in enumerate(sc):
            f.write(json.dumps({"piece": p, "version": int(v), "judge": f"blind-{rnd}-{i}", "valid": valid, "scores": s}) + "\n")

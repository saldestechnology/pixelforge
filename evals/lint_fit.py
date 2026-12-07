"""Refit lint penalty weights so the lint score tracks the judges.

For every judged version: rebuild its lint penalties from doc.json, then fit
non-negative weights (least squares) predicting the judge mean. Writes
pixelforge/lint_weights.json and prints the correlation before and after."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.optimize import nnls

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
WF = ROOT / "pixelforge" / "lint_weights.json"
if WF.exists():
    WF.unlink()                                    # measure with unit weights
from pixelforge.canvas import Doc                  # noqa: E402
import importlib  # noqa: E402
L = importlib.import_module("pixelforge.lint")
L.WEIGHTS = {}

J = [json.loads(l) for l in (ROOT / "evals" / "judgments.jsonl").read_text().splitlines() if l.strip()]
agg = {}
for j in J:
    if j.get("valid") is False:
        continue
    m = sum(j["scores"].values()) / len(j["scores"])
    agg.setdefault((j["piece"], j["version"]), []).append(m)
keys, X, y = [], [], []
for (p, v), ms in agg.items():
    f = ROOT / "evals" / "results" / p / f"v{v}" / "doc.json"
    if not f.exists():
        continue
    rep = L.lint(Doc.from_json(f.read_text()))
    keys.append(f"{p}:v{v}")
    X.append([rep["penalties"][k] for k in sorted(rep["penalties"])])
    y.append(sum(ms) / len(ms))
names = sorted(rep["penalties"])
X, y = np.array(X), np.array(y)
base = 100 - X.sum(1)
r0 = np.corrcoef(base, y)[0, 1]
# predict judge*10 = c - X @ w  ->  (c - y*10) = X @ w ; solve with an intercept by centring
A = np.hstack([X, -np.ones((len(y), 1))])
w, _ = nnls(np.hstack([X, np.ones((len(y), 1))]), np.maximum(0, 100 - y * 10))
weights = {n: round(float(wi), 3) for n, wi in zip(names, w[:-1])}
fit = 100 - X @ w[:-1]
r1 = np.corrcoef(fit, y)[0, 1] if fit.std() > 0 else 0
print(f"{len(y)} judged versions; correlation lint vs judge: before {r0:.2f}, after {r1:.2f}")
print("weights:", weights)
if r1 > r0:
    WF.write_text(json.dumps(weights, indent=1))
    print("saved", WF)
else:
    print("kept unit weights (refit did not improve)")

# honest check: leave-one-out predictions
preds = []
for i in range(len(y)):
    m = np.ones(len(y), bool); m[i] = False
    wi, _ = nnls(np.hstack([X[m], np.ones((m.sum(), 1))]), np.maximum(0, 100 - y[m] * 10))
    preds.append(100 - X[i] @ wi[:-1] - 0)
r_loo = np.corrcoef(preds, y)[0, 1]
print(f"leave-one-out correlation: {r_loo:.2f}")
if r_loo < 0.3 and WF.exists():
    WF.unlink()
    print("leave-one-out too weak: reverted to unit weights")

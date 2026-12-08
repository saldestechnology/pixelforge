"""Build pixel-art-studio.skill from this repo.

The skill bundles a copy of the project (engine, eval scripts, example pieces)
under project/, so a session can copy it into a working folder.
    python skill/build_skill.py            -> dist/pixel-art-studio.skill
"""
import shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "skill" / "pixel-art-studio"
OUT = ROOT / "dist"
STAGE = OUT / "pixel-art-studio"


def ignore(_, names):
    return [n for n in names if n == "__pycache__" or n.endswith((".pyc", ".jpg")) or n in ("results", "calibration.json")]


shutil.rmtree(STAGE, ignore_errors=True)
shutil.copytree(SRC, STAGE, ignore=ignore)
proj = STAGE / "project"
for item in ("pixelforge", "pieces", "evals"):
    shutil.copytree(ROOT / item, proj / item, ignore=ignore)
for item in ("pyproject.toml", "README.md"):
    shutil.copy(ROOT / item, proj / item)
for f in (proj / "evals").glob("*.jsonl"):
    f.unlink()
skill = OUT / "pixel-art-studio.skill"
with zipfile.ZipFile(skill, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(STAGE.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT))
print(skill)

# the standalone method skill: SKILL.md only
iso = OUT / "isometric-prerendered-characters.skill"
with zipfile.ZipFile(iso, "w", zipfile.ZIP_DEFLATED) as z:
    src = ROOT / "skill" / "isometric-prerendered-characters"
    for p in sorted(src.rglob("*")):
        if p.is_file():
            z.write(p, Path("isometric-prerendered-characters") / p.relative_to(src))
print(iso)

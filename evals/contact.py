"""Contact sheet of the latest version of every piece."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
R = Path(__file__).parent / "results"
cells = []
for d in sorted(R.iterdir()):
    v = sorted(d.glob("v*"), key=lambda p: int(p.name[1:]))[-1]
    im = Image.open(v / "art.png").convert("RGBA")
    s = max(1, min(4, 480 // max(im.size)))
    cells.append((f"{d.name} {v.name}", im.resize((im.size[0] * s, im.size[1] * s), Image.NEAREST)))
cw = max(c[1].size[0] for c in cells) + 16
ch = max(c[1].size[1] for c in cells) + 28
cols = 2
sheet = Image.new("RGBA", (cw * cols, ch * ((len(cells) + 1) // cols)), (24, 24, 30, 255))
dr = ImageDraw.Draw(sheet)
for i, (name, im) in enumerate(cells):
    x, y = (i % cols) * cw + 8, (i // cols) * ch + 20
    dr.text((x, y - 16), name, fill=(220, 220, 220, 255))
    sheet.alpha_composite(im, (x, y))
out = sys.argv[1] if len(sys.argv) > 1 else str(R.parent / "contact.png")
sheet.save(out)
print(out)

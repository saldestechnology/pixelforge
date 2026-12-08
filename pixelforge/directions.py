"""Eight-direction sprite sets for any rigged character piece.

`render_set` renders every (animation, frame, direction) once, caches each frame on disk
(so a long job can resume), and runs in plain forked workers. `write_outputs` turns
the cached frames into per-variant sheets (rows = directions) and compass GIFs.

A piece supplies `frame(anim, t, pal, direction=d)` returning a Doc, and an
`rgba(doc, pal)` function; palette variants reuse the base render's indices.
"""
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from .rig import DIRS

RING = {"N": (1, 0), "NE": (2, 0), "E": (2, 1), "SE": (2, 2), "S": (1, 2), "SW": (0, 2), "W": (0, 1), "NW": (0, 0)}


def _cached(frame_fn, pal, anim, i, d, cache):
    path = Path(cache) / f"{anim}_{DIRS[d]}_{i}.npz"
    if not path.exists():
        doc = frame_fn(anim, i / 8, pal, direction=d)
        body = doc.layers["body"]
        sh = doc.layers.get("shadow")
        st = getattr(doc, "shadow_strength", None)
        np.savez_compressed(path, body=body, shadow=sh if sh is not None else np.zeros_like(body),
                            strength=st if st is not None else np.zeros(body.shape, np.float32))
    z = np.load(path)
    return SimpleNamespace(layers={"body": z["body"], "shadow": z["shadow"]}, shadow_strength=z["strength"])


def render_set(frame_fn, pal, anims, cache, workers=2, frames=8):
    """Render (or load from cache) every frame of every animation in all eight directions.
    Returns {(anim, i, d): doc-like} with .layers['body'/'shadow'] and .shadow_strength."""
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    jobs = [(a, i, d) for a in anims for d in range(8) for i in range(frames)]
    todo = [j for j in jobs if not (cache / f"{j[0]}_{DIRS[j[2]]}_{j[1]}.npz").exists()]
    pids = []
    for k in range(min(workers, len(todo))):
        pid = os.fork()
        if pid == 0:                                      # each worker fills its share of the cache
            for (a, i, d) in todo[k::workers]:
                _cached(frame_fn, pal, a, i, d, cache)
            os._exit(0)
        pids.append(pid)
    for pid in pids:
        os.waitpid(pid, 0)
    return {j: _cached(frame_fn, pal, *j, cache) for j in jobs}


def edge_frames(docs):
    """Frames whose body touches the cell edge (should be none)."""
    out = []
    for key, doc in docs.items():
        b = doc.layers["body"] > 0
        if b[0].any() or b[-1].any() or b[:, 0].any() or b[:, -1].any():
            out.append((key[0], key[1], DIRS[key[2]]))
    return out


def write_outputs(docs, pals, rgba, out, size, anims, durations=None, bg=(58, 72, 52, 255), frames=8):
    """Per variant: `{v}_dirs_{anim}.png` (rows = DIRS) and `{v}_compass_{anim}.gif`
    (the eight facings round the centre, as on a compass)."""
    from PIL import Image, ImageDraw
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    durations = durations or {}
    for vname, pal in pals.items():
        for a in anims:
            sheet = Image.new("RGBA", (size * frames, size * 8), (0, 0, 0, 0))
            for d in range(8):
                for i in range(frames):
                    sheet.paste(Image.fromarray(rgba(docs[(a, i, d)], pal), "RGBA"), (i * size, d * size))
            sheet.save(out / f"{vname}_dirs_{a}.png")
            gif = []
            for i in range(frames):
                img = Image.new("RGBA", (size * 3, size * 3), bg)
                for d in range(8):
                    cx, cy = RING[DIRS[d]]
                    img.alpha_composite(Image.fromarray(rgba(docs[(a, i, d)], pal), "RGBA"), (cx * size, cy * size))
                ImageDraw.Draw(img).text((size + size // 2 - 22, size + size // 2 - 6), f"{a} x 8", fill=(220, 220, 200))
                gif.append(img.convert("RGB"))
            gif[0].save(out / f"{vname}_compass_{a}.gif", save_all=True, append_images=gif[1:],
                        duration=durations.get(a, 110), loop=0)

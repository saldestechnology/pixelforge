from types import SimpleNamespace

import numpy as np

from pixelforge.directions import RING, edge_frames, render_set
from pixelforge.rig import DIRS


def test_ring_places_every_direction_once():
    assert set(RING) == set(DIRS)
    assert len(set(RING.values())) == 8 and (1, 1) not in RING.values()


def test_render_set_caches_and_flags_edges(tmp_path):
    calls = []

    def frame(anim, t, pal, direction=None):
        calls.append((anim, t, direction))
        body = np.zeros((8, 8), np.uint8)
        body[3:5, 3:5] = 1
        if direction == 2 and t == 0:
            body[0, 0] = 1                                    # one frame touches the edge
        return SimpleNamespace(layers={"body": body, "shadow": np.zeros_like(body)}, shadow_strength=None)

    docs = render_set(frame, None, ["idle"], tmp_path, workers=1, frames=2)
    assert len(docs) == 16
    assert edge_frames(docs) == [("idle", 0, DIRS[2])]
    n = len(list(tmp_path.glob("*.npz")))
    render_set(frame, None, ["idle"], tmp_path, workers=1, frames=2)   # second run: all from cache
    assert n == 16

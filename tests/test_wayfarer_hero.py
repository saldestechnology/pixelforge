import importlib.util
from pathlib import Path

import numpy as np

from pixelforge.rig import wrist_angle

_path = Path(__file__).resolve().parents[1] / "pieces" / "wayfarer_hero.py"
_spec = importlib.util.spec_from_file_location("wayfarer_hero", _path)
wh = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wh)


def _poses(anim):
    return [wh.pose(wh.ANIMS[anim](i / 8)) for i in range(8)]


def test_rear_foot_stays_planted_through_the_attack():
    J = _poses("attack")
    for j in J:
        assert np.allclose(j["ankle_l"], J[0]["ankle_l"], atol=0.02)


def test_front_foot_only_moves_while_lifted():
    J = _poses("attack")
    for i in range(8):
        a, b = J[i - 1]["ankle_r"], J[i]["ankle_r"]
        if a[1] < wh.ANKLE_Y + 0.02 and b[1] < wh.ANKLE_Y + 0.02:
            assert np.linalg.norm((a - b)[[0, 2]]) < 0.03, (i, a, b)


def test_sword_stays_in_the_wrists_range():
    for anim in wh.ANIMS:
        for i, j in enumerate(_poses(anim)):
            w = wrist_angle(j["hand_r"], j["elbow_r"], j["sword_dir"], j["sword_normal"])
            assert -35 <= w <= 75, (anim, i, w)


def test_walk_planted_feet_move_at_ground_speed():
    J = _poses("walk")
    for side in "lr":
        steps = [J[i][f"ankle_{side}"][0] - J[i - 1][f"ankle_{side}"][0] for i in range(8)
                 if J[i][f"ankle_{side}"][1] < wh.ANKLE_Y + 0.01 and J[i - 1][f"ankle_{side}"][1] < wh.ANKLE_Y + 0.01]
        assert steps and np.allclose(steps, steps[0], atol=0.02) and steps[0] < 0


def test_variant_palette_is_a_true_swap():
    """A palette variant must keep every ramp's length, or the indices of the base render fall
    outside the variant's palette."""
    base, var = wh.palette(wh.RAMPS), wh.palette(wh.TEMPLAR)
    assert set(base.ramps) == set(var.ramps)
    for r in base.ramps:
        assert len(base.ramps[r]) == len(var.ramps[r]), r


def test_the_cut_leads_with_the_edge():
    """Through the cut, the blade tip's motion across the blade (perpendicular to it) runs
    along the edge direction, not along the flat's normal: he cuts with the edge."""
    J = _poses("attack")
    for i in (4, 5, 6):
        a, b = J[i - 1], J[i]
        mv = (b["hand_r"] + b["sword_dir"] * 0.75) - (a["hand_r"] + a["sword_dir"] * 0.75)
        d = b["sword_dir"] / np.linalg.norm(b["sword_dir"])
        across = mv - d * float(mv @ d)
        n = b["sword_normal"] - d * float(b["sword_normal"] @ d)
        n = n / np.linalg.norm(n)                      # the flat's normal
        edge = np.cross(d, n)                          # the edge direction
        assert abs(float(across @ edge)) > 2 * abs(float(across @ n)), (i, across @ edge, across @ n)


def _arm_segments(J):
    out = []
    for s_ in "lr":
        out += [(J[f"shoulder_{s_}"], J[f"elbow_{s_}"], 0.06), (J[f"elbow_{s_}"], J[f"hand_{s_}"], 0.05),
                (J[f"hand_{s_}"], J[f"hand_{s_}"], 0.05)]
    out.append((J["hand_r"], J["hand_r"] + J["sword_dir"] * 0.8, 0.02))
    return out


def test_nothing_pokes_through_the_shield():
    """The shield is strapped on the forearm with clearance: no arm, fist or blade sample
    lies inside the disc's slab within its radius, in any frame."""
    back, front = 0.044, 0.035
    for anim in wh.ANIMS:
        for i, J in enumerate(_poses(anim)):
            c, f = J["shield_center"], J["shield_face"]
            for a, b, r in _arm_segments(J):
                for t in np.linspace(0, 1, 12):
                    p = a + (b - a) * t
                    s = float((p - c) @ f)
                    rad = float(np.linalg.norm(p - c - f * s))
                    assert not (rad < wh.SHIELD_R + r * 0.5 and -(back + r) < s < front + r), (anim, i, s, rad)


def test_legs_never_poke_through_the_cloak():
    """Seen from behind, nothing pokes through the cloak: every leg and surcoat sample that
    lies within the cloak's width and height is in front of its inner surface."""
    for anim in wh.ANIMS:
        for i, J in enumerate(_poses(anim)):
            R = J["R"]
            back = R @ np.array([-1, 0, 0], np.float32)
            back_h = np.array([back[0], 0, back[2]], np.float32)
            back_h /= np.linalg.norm(back_h)
            rgt = R @ np.array([0, 0, 1], np.float32)
            pts = J["cloak_pts"]
            for k in range(len(pts) - 1):
                mid = (pts[k] + pts[k + 1]) / 2
                for q, r in wh._leg_samples(J):
                    if abs(q[1] - mid[1]) < 0.06 and abs(float((q - mid) @ rgt)) < wh.cloak_width(k) * 0.8:
                        gap = float((mid - q) @ back_h) - wh.CLOAK_THICK - r
                        assert gap > -0.01, (anim, i, k, gap)

import importlib.util
from pathlib import Path

import numpy as np

_path = Path(__file__).resolve().parents[1] / "pieces" / "marsh_troll.py"
_spec = importlib.util.spec_from_file_location("marsh_troll", _path)
mt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt)


def _ankles():
    return [mt.pose(mt.anim_attack(i / 8)) for i in range(8)]


def test_rear_foot_stays_planted_through_the_smash():
    J = _ankles()
    ref = J[0]["ankle_l"]
    for j in J:
        assert np.allclose(j["ankle_l"], ref, atol=0.02)


def test_front_foot_only_moves_while_lifted():
    J = _ankles()
    for i in range(8):
        a, b = J[i - 1]["ankle_r"], J[i]["ankle_r"]
        grounded = a[1] < 0.11 and b[1] < 0.11
        if grounded:                                  # two grounded frames in a row: no sliding
            assert np.linalg.norm((a - b)[[0, 2]]) < 0.03, (i, a, b)
    assert sum(j["ankle_r"][1] > 0.2 for j in J) >= 2  # the foot is visibly lifted on the steps


def test_club_stays_in_the_wrists_range():
    """The haft never runs out of the forearm line or flips to the pinky side:
    from cocked (square to the forearms) at the top to at most ~75 deg uncocked at impact."""
    for i, j in enumerate(_ankles()):
        if not j["grip_l"]:
            continue
        d = j["club_dir"] / np.linalg.norm(j["club_dir"])
        F = (j["hand_r"] - j["elbow_r"]) + (j["hand_l"] - j["elbow_l"])
        w = np.arctan2(F[0], -F[1]) + np.pi / 2 - np.arctan2(d[0], -d[1])
        w = np.degrees((w + np.pi) % (2 * np.pi) - np.pi)
        assert -35 <= w <= 75, (i, w)


def test_walk_drags_the_club_on_the_ground():
    """The stone stays on the ground behind him, held one-handed at the end of the haft."""
    for i in range(8):
        j = mt.pose(mt.anim_walk(i / 8))
        head = j["hand_r"] + j["club_dir"] * 1.05
        assert 0.15 <= head[1] <= 0.22, (i, head)
        assert head[0] < j["pelvis"][0] - 0.5, (i, head)          # behind him
        assert not j["grip_l"]


def test_walk_planted_foot_moves_at_ground_speed():
    """In place: a planted foot is carried back by the same step every frame (no skating)."""
    J = [mt.pose(mt.anim_walk(i / 8)) for i in range(8)]
    for side in "lr":
        steps = []
        for i in range(8):
            a, b = J[i - 1][f"ankle_{side}"], J[i][f"ankle_{side}"]
            if a[1] < 0.11 and b[1] < 0.11:
                steps.append(b[0] - a[0])
                assert abs(b[2] - a[2]) < 0.02
        assert steps and np.allclose(steps, steps[0], atol=0.02) and steps[0] < 0, (side, steps)


def test_eight_directions_are_even_on_screen_and_share_the_anchor():
    """Facings are 45 deg apart *on screen*, and every direction camera is centred on the
    anchor, so the feet stay on the same pixel whichever way he faces."""
    for d in range(8):
        h = mt._screen_heading(mt.dir_yaw(d))
        assert abs((h + 45 * d + 180) % 360 - 180) < 0.5, (d, h)
        cam = mt.cam_for(d)
        assert (cam.target[0], cam.target[2]) == mt.ANCHOR
        assert cam.pitch == mt.CAM.pitch and cam.light == mt.CAM.light   # light fixed in screen terms

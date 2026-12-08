import numpy as np

from pixelforge.rig import dir_yaw, ik, screen_heading, walk_feet, weapon_dir, wrist_angle


def test_ik_reaches_target_and_keeps_lengths():
    S, T = np.array([0, 1.5, 0.2]), np.array([0.3, 1.1, 0.35])
    e, h = ik(S, T, 0.3, 0.28, pole=(-0.4, -0.6, 0.6))
    assert np.allclose(h, T, atol=1e-4)
    assert abs(np.linalg.norm(e - S) - 0.3) < 1e-4 and abs(np.linalg.norm(h - e) - 0.28) < 1e-4


def test_weapon_dir_round_trips_the_wrist_angle():
    hand, elbow, n = np.array([0.3, 1.2, 0.2]), np.array([0.1, 1.0, 0.25]), (-0.3, 0.45, 0.85)
    for w in (-0.4, 0.0, 0.6, 1.1):
        d = weapon_dir(hand, elbow, w, n)
        assert abs(np.linalg.norm(d) - 1) < 1e-5
        assert abs(wrist_angle(hand, elbow, d, n) - np.degrees(w)) < 0.1


def test_walk_feet_planted_steps_are_equal():
    for side in "lr":
        xs = [walk_feet(i / 8)[side] for i in range(8)]
        steps = [xs[i][0] - xs[i - 1][0] for i in range(8) if xs[i][1] == 0 and xs[i - 1][1] == 0]
        assert steps and np.allclose(steps, steps[0], atol=1e-6) and steps[0] < 0


def test_directions_are_even_on_screen():
    for pitch in (26, 34):
        for d in range(8):
            h = screen_heading(dir_yaw(d, pitch), pitch)
            assert abs((h + 45 * d + 180) % 360 - 180) < 0.5

"""Rig helpers for pre-rendered characters (shared by every creature and hero piece).

Coordinates: x forward (the way the character faces at rest), y up, z to the
character's right. Units are metres-ish; a human is about 1.8 tall.

- `limb`, `ik`: two-bone forward and inverse kinematics.
- `walk_feet`: in-place walk foot targets (planted feet at constant ground speed).
- `weapon_dir`: a weapon direction driven by the wrist, so a grip never flips.
- `fist_frame`, `hand`: a built hand, gripping (hammer grip, rigid roll) or open.
- `DIRS`, `dir_yaw`, `direction_camera`: eight facings, 45 deg apart on screen.
"""
from dataclasses import replace

import numpy as np

from .sculpt import Camera, frame_from

f32 = np.float32


def _n(v):
    v = np.asarray(v, f32)
    return v / (np.linalg.norm(v) + 1e-9)


# ------------------------------------------------------------------ limbs
def limb(root, l1, l2, a1, a2, z):
    """Two-bone limb in the sagittal plane. Angles from straight down, positive = forward (+x)."""
    r = np.asarray(root, f32)
    j = r + l1 * np.array([np.sin(a1), -np.cos(a1), 0], f32)
    e = j + l2 * np.array([np.sin(a1 + a2), -np.cos(a1 + a2), 0], f32)
    j[2] = e[2] = z
    return j, e


def ik(S, T, l1, l2, pole):
    """Two-bone IK: the middle joint and the end reaching for T, bending toward `pole`."""
    S, T, pole = (np.asarray(v, f32) for v in (S, T, pole))
    d = T - S
    dist = float(np.clip(np.linalg.norm(d), 1e-3, l1 + l2 - 1e-3))
    dn = d / (np.linalg.norm(d) + 1e-9)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = np.sqrt(max(l1 * l1 - a * a, 0.0))
    b = pole - dn * float(pole @ dn)
    b = b / (np.linalg.norm(b) + 1e-9)
    return S + dn * a + b * h, S + dn * dist


def rotate(v, axis, angle):
    """Rodrigues rotation of v about a unit axis."""
    v, k = np.asarray(v, f32), _n(axis)
    c, s = np.cos(angle), np.sin(angle)
    return (v * c + np.cross(k, v) * s + k * float(k @ v) * (1 - c)).astype(f32)


# ------------------------------------------------------------------ walking
def walk_feet(t, half_stride=0.3, height=0.2, duty=0.6, sides=(("l", 0.0, -0.2), ("r", 0.5, 0.2)), x0=0.0):
    """In-place walk: foot targets {side: (x, lift, z)} at cycle time t in [0, 1).

    A planted foot is carried back at constant speed (the ground passing under the
    character: equal steps every frame); a swinging foot lifts on a sine and
    reaches forward on a smoothstep. `duty` is the share of the cycle on the ground."""
    S, H = half_stride, height
    out = {}
    for side, off, z in sides:
        u = (t + off) % 1.0
        if u < duty:
            x, lift = S - 2 * S * u / duty, 0.0
        else:
            v = (u - duty) / (1 - duty)
            x, lift = -S + 2 * S * (3 * v * v - 2 * v ** 3), H * np.sin(np.pi * v)
        out[side] = (x0 + x, float(lift), z)
    return out


# ------------------------------------------------------------------ weapons and hands
def weapon_dir(hand, elbow, wrist, normal=(0, 0, 1)):
    """Weapon direction from the forearm and a wrist angle (radians).

    0 = square to the forearm with the head/point on the thumb side (cocked);
    positive = uncocked toward the forearm line. The weapon turns about `normal`
    (the swing plane's normal), so the haft never runs out of the forearm or flips
    to the pinky side between keys. Keep wrist within about -0.6 .. 1.3."""
    n = _n(normal)
    F = np.asarray(hand, f32) - np.asarray(elbow, f32)
    F = _n(F - n * float(F @ n))
    return rotate(F, n, np.pi / 2 - wrist)


def wrist_angle(hand, elbow, d, normal=(0, 0, 1)):
    """Inverse of weapon_dir (degrees), for tests."""
    n = _n(normal)
    F = np.asarray(hand, f32) - np.asarray(elbow, f32)
    F = _n(F - n * float(F @ n))
    d = _n(np.asarray(d, f32) - n * float(np.asarray(d, f32) @ n))
    ang = np.arctan2(float(np.cross(F, d) @ n), float(F @ d))   # signed angle F -> d about n
    return float(np.degrees(np.pi / 2 - ang + np.pi) % 360 - 180)


def fist_frame(d, body_side, side_sign):
    """Rigid grip: back of the hand along the swing-plane normal (outward), knuckles along
    d x normal. Returns (out_dir, knuckle_dir)."""
    d = _n(d)
    n = np.asarray(body_side, f32)
    n = _n(n - d * float(n @ d))
    return side_sign * n, _n(np.cross(d, n))


def hand(m, c, fa_dir, grip_axis=None, out_dir=None, mat="skin", knuckle_dir=None, scale=1.0, nail="bone"):
    """A built hand: palm, knuckles, four fingers and a thumb (never a ball).

    Gripping (a hammer grip round a haft along `grip_axis` through c): the back of
    the hand faces `out_dir`, the knuckle row sits on the front of the haft and the
    fingers wrap round with the tips tucked back; the thumb closes over them.
    Open: the fingers hang half-curled. `scale` 1.0 is a troll-sized hand (about
    0.45 for a human)."""
    s = scale
    fa = _n(fa_dir)
    if grip_axis is not None:
        ax = _n(grip_axis)
        w = np.asarray(out_dir if out_dir is not None else [0, 0, 1], f32)
        w = w - ax * float(w @ ax)
        if np.linalg.norm(w) < 1e-3:
            w = np.cross(ax, fa)
        w = _n(w)
        u = np.asarray(knuckle_dir if knuckle_dir is not None else fa, f32)
        u = u - ax * float(u @ ax) - w * float(u @ w)
        if np.linalg.norm(u) < 1e-3:
            u = np.cross(w, ax)
        u = _n(u)
        R_ = 0.1 * s
        m.ellipsoid(c + (w * 0.075 - u * 0.03) * s, (0.115 * s, 0.11 * s, 0.065 * s), mat, k=0.04 * s,
                    R=np.stack([ax, u, w], 1).astype(f32))
        for off in (-0.08, -0.027, 0.027, 0.08):
            base = c + ax * off * s
            ring = lambda th: base + R_ * (u * np.cos(th) + w * np.sin(th))
            angs = np.radians([65, 10, -60, -125])
            pts = [ring(t) for t in angs]
            m.sphere(pts[0], 0.052 * s, mat, k=0.015 * s)
            for j, (p0, p1) in enumerate(zip(pts, pts[1:])):
                m.capsule(p0, p1, (0.046 - j * 0.004) * s, (0.042 - j * 0.004) * s, mat, k=0.012 * s)
            if nail:
                m.sphere(pts[-1] - (u * np.cos(angs[-1]) + w * np.sin(angs[-1])) * 0.012 * s, 0.02 * s, nail)
        th0 = c + (ax * 0.11 + w * 0.07 - u * 0.05) * s
        m.capsule(th0, c + (ax * 0.095 + (u * np.cos(np.radians(25)) + w * np.sin(np.radians(25))) * 0.115) * s,
                  0.052 * s, 0.044 * s, mat, k=0.02 * s)
        return
    side = _n(np.cross(fa, [0, 0, 1]))
    m.ellipsoid(c, (0.11 * s, 0.095 * s, 0.08 * s), mat, k=0.04 * s, R=frame_from(fa))
    for off in (-0.06, -0.02, 0.02, 0.06):
        b0 = c + fa * 0.08 * s + side * off * s
        b1 = b0 + (fa * 0.07 + side * 0.0) * s + np.array([0.03, 0, 0], f32) * s
        m.capsule(b0, b1, 0.035 * s, 0.03 * s, mat, k=0.012 * s)
    m.capsule(c + side * 0.08 * s, c + (side * 0.12 + fa * 0.06) * s, 0.035 * s, 0.03 * s, mat, k=0.015 * s)


# ------------------------------------------------------------------ directions
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]


def screen_heading(yaw, pitch):
    """Screen angle (degrees, x right, y up) of the character's forward (+x) seen from `yaw`."""
    y, p = np.radians(yaw), np.radians(pitch)
    to_cam = np.array([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)])
    right = _n(np.cross(-to_cam, [0, 1, 0]))
    up = np.cross(right, -to_cam)
    return float(np.degrees(np.arctan2(up[0], right[0])))


def dir_yaw(d, pitch):
    """Camera yaw that shows the character heading along screen direction DIRS[d]
    (45 deg steps on screen; the camera foreshortens the ground, so the turns are uneven)."""
    want = -45.0 * d
    ys = np.arange(0.0, 360.0, 0.05)
    err = [abs((screen_heading(y, pitch) - want + 180) % 360 - 180) for y in ys]
    return float(ys[int(np.argmin(err))])


def direction_camera(cam: Camera, d, anchor=(0.0, 0.0), height=None, ext=None):
    """Camera for facing DIRS[d]: the rig orbits the anchor (x, z) between the feet, so a
    screen-space light stays put and the anchor stays on the same pixel."""
    yaw = dir_yaw(d, cam.pitch)
    a = np.radians(yaw - cam.yaw)
    c, s = np.cos(a), np.sin(a)
    dx, dz = cam.shadow_center[0] - anchor[0], cam.shadow_center[1] - anchor[1]
    sc = (anchor[0] + dx * c + dz * s, anchor[1] - dx * s + dz * c)
    return replace(cam, yaw=yaw, target=(anchor[0], cam.target[1] if height is None else height, anchor[1]),
                   ext=cam.ext if ext is None else ext, shadow_center=sc)

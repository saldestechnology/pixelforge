"""Marsh troll: an original fantasy creature in the pre-rendered isometric style.

The look follows late-90s fantasy strategy games: a 3-D model lit from the
upper left and rendered down to a richly shaded sprite in three-quarter view,
with a soft ground shadow and an upgraded variant in a new palette.
Everything about the creature is original.

The model is built with pixelforge.sculpt from blended primitives on a small
forward-kinematics skeleton, so every animation frame is a pose of the same model:
idle (breathing), walk and attack (an overhead club smash), 8 frames each.
"""
from pathlib import Path

import numpy as np

from pixelforge import Doc, Palette
from pixelforge.sculpt import Camera, Material, Model, frame_from, render, rot, to_doc, vnoise

BRIEF = {
    "title": "Marsh troll (pre-rendered isometric creature, animated)",
    "size": "192x192 sprite frames",
    "style": "pre-rendered 3-D look: three-quarter view, light from the upper left, soft ground shadow, rich ramps",
    "setting": "fantasy battle creature: a hunched troll with a stone club, mossy back, tusks; plus an upgraded frost variant",
}
SIZE, SS = 192, 3
CAM = Camera(yaw=32, pitch=26, target=(0.6, 1.5, 0.0), ext=2.2, shadow_center=(0.4, 0.0), shadow_radius=1.4)

RAMPS = {
    "skin": dict(hue=105, n=8, light=(0.15, 0.8), chroma=0.09, dark_target=200, shift_dark=60),
    "belly": dict(hue=80, n=6, light=(0.25, 0.8), chroma=0.07),
    "moss": dict(hue=120, n=6, light=(0.2, 0.72), chroma=0.14),
    "bone": dict(hue=85, n=6, light=(0.3, 0.93), chroma=0.04),
    "leather": dict(hue=28, n=6, light=(0.12, 0.56), chroma=0.09, shift_dark=20),
    "wood": dict(hue=55, n=6, light=(0.14, 0.58), chroma=0.06),
    "stone": dict(hue=240, n=6, light=(0.18, 0.72), chroma=0.02),
    "metal": dict(hue=220, n=7, light=(0.16, 0.92), chroma=0.03),
    "eye": dict(hue=85, n=3, light=(0.7, 0.97), chroma=0.16),
    "shadow": dict(hue=260, n=2, light=(0.08, 0.2), chroma=0.02),
    "grass": dict(hue=120, n=6, light=(0.25, 0.68), chroma=0.1, shift_dark=20),
    "dirt": dict(hue=60, n=4, light=(0.3, 0.6), chroma=0.05),
    "dust": dict(hue=55, n=4, light=(0.3, 0.7), chroma=0.05),
}
# the upgrade: same model, new palette (a frost troll with gilded iron)
FROST = {**RAMPS,
         "skin": dict(hue=235, n=8, light=(0.22, 0.86), chroma=0.055, dark_target=280, shift_dark=40),
         "belly": dict(hue=230, n=6, light=(0.3, 0.84), chroma=0.04),
         "moss": dict(hue=200, n=6, light=(0.45, 0.99), chroma=0.07),     # ice crust
         "bone": dict(hue=195, n=6, light=(0.45, 0.99), chroma=0.08),     # ice crystals for spines and horns
         "eye": dict(hue=200, n=3, light=(0.7, 0.98), chroma=0.14),
         "dust": dict(hue=200, n=4, light=(0.55, 0.97), chroma=0.06)}       # ice shards instead of dirt

MATERIALS = {
    "skin": Material("skin", gain=1.0, bias=0.0, spec=0.18, shine=14, bump=0.18, bump_freq=18),
    "skin_dark": Material("skin", gain=1.0, bias=-0.08, spec=0.12, bump=0.6, bump_freq=40),
    "belly": Material("belly", gain=0.95, bias=0.0, spec=0.05, bump=0.25, bump_freq=10),
    "moss": Material("moss", gain=1.05, bias=0.0, spec=0.25, shine=20, bump=0.7, bump_freq=34),
    "bone": Material("bone", gain=0.95, bias=0.08, spec=0.35, shine=18, bump=0.15, bump_freq=20),
    "leather": Material("leather", gain=0.95, bias=0.0, spec=0.1, bump=0.3, bump_freq=22),
    "wood": Material("wood", gain=0.95, spec=0.05, bump=0.5, bump_freq=30),
    "stone": Material("stone", gain=1.0, spec=0.1, bump=0.8, bump_freq=12),
    "metal": Material("metal", gain=0.8, bias=-0.08, spec=1.6, shine=30),
    "eye": Material("eye", emissive=True),
    "mouth": Material("leather", gain=0.3, bias=-0.1),
    "dust": Material("dust", gain=0.95, bias=0.1, spec=0.3),
}


def palette(spec=RAMPS):
    return Palette.generated(spec)


# ------------------------------------------------------------------ skeleton
def _limb(root, l1, l2, a1, a2, z):
    """Two-bone limb in the sagittal plane. Angles from straight down, positive = forward (+x)."""
    r = np.asarray(root, np.float32)
    j = r + l1 * np.array([np.sin(a1), -np.cos(a1), 0], np.float32)
    e = j + l2 * np.array([np.sin(a1 + a2), -np.cos(a1 + a2), 0], np.float32)
    j[2] = e[2] = z
    return j, e


def _ik(S, T, l1, l2, pole):
    """Two-bone IK: elbow and wrist reaching for T, bending toward `pole`."""
    S, T, pole = (np.asarray(v, np.float32) for v in (S, T, pole))
    d = T - S
    dist = float(np.clip(np.linalg.norm(d), 1e-3, l1 + l2 - 1e-3))
    dn = d / (np.linalg.norm(d) + 1e-9)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = np.sqrt(max(l1 * l1 - a * a, 0.0))
    b = pole - dn * float(pole @ dn)
    b = b / (np.linalg.norm(b) + 1e-9)
    return S + dn * a + b * h, S + dn * dist


def pose(p):
    """Joint positions from pose parameters (a dict)."""
    lean = p.get("lean", 0.0)
    hips_y = 1.02
    legs = {}
    for side, z in (("l", -0.24), ("r", 0.24)):
        hip = np.array([0.0, hips_y, z * 0.95], np.float32)
        knee, ankle = _limb(hip, 0.52, 0.5, p[f"thigh_{side}"], p[f"knee_{side}"], z)
        legs[side] = (hip, knee, ankle)
    # keep the lower foot on the ground
    drop = min(legs["l"][2][1], legs["r"][2][1]) - 0.09
    J = {}
    for side in "lr":
        J[f"hip_{side}"], J[f"knee_{side}"], J[f"ankle_{side}"] = (v - [0, drop, 0] for v in legs[side])
    pelvis = np.array([0.02, hips_y - drop + 0.04, 0], np.float32)
    J["pelvis"] = pelvis
    R = rot(pitch=-(0.35 + lean))                        # hunched forward
    J["chest"] = pelvis + R @ np.array([0.0, 0.55, 0], np.float32) + [0, p.get("breath", 0) * 0.02, 0]
    J["hump"] = pelvis + R @ np.array([-0.3, 0.66, 0], np.float32)
    J["neck"] = pelvis + R @ np.array([0.18, 0.82, 0], np.float32)
    J["head"] = J["neck"] + np.array([0.36, 0.1 + p.get("head_bob", 0), 0.07], np.float32) + \
        rot(pitch=p.get("head_tilt", 0)) @ np.array([0.02, 0, 0], np.float32)
    for side, z in (("l", -0.42), ("r", 0.42)):
        sh = pelvis + R @ np.array([0.08, 0.76, 0], np.float32)
        sh[2] = z
        J[f"shoulder_{side}"] = sh
        reach_z = p.get(f"reach_z_{side}", z * 1.3)
        J[f"elbow_{side}"], J[f"hand_{side}"] = _limb(sh, 0.5, 0.48, p[f"arm_{side}"], p[f"elbow_{side}"], reach_z)
    J["club_dir"] = np.array([np.sin(p["club"]), -np.cos(p["club"]), 0.08], np.float32)
    J["grip_l"] = bool(p.get("two_hands", False))
    if J["grip_l"]:                                       # far hand grips the haft below the near hand
        dvec = J["club_dir"] / np.linalg.norm(J["club_dir"])
        target = J["hand_r"] - dvec * 0.33 + [0, 0, -0.05]
        J["elbow_l"], J["hand_l"] = _ik(J["shoulder_l"], target, 0.5, 0.48, pole=[-0.3, -0.6, -0.8])
    J["jaw"] = p.get("jaw", 0.0)
    J["impact"] = p.get("impact", False)
    return J


def hand(m, c, fa_dir, grip_axis=None):
    """A hand: palm, knuckles, four fingers and a thumb. If `grip_axis` is given the
    fingers curl around a haft along that axis through c; otherwise they hang,
    half-curled, with claws."""
    fa = fa_dir / (np.linalg.norm(fa_dir) + 1e-9)
    if grip_axis is not None:
        ax = grip_axis / np.linalg.norm(grip_axis)
        u = fa - ax * float(fa @ ax)                      # back of the hand faces along the forearm
        if np.linalg.norm(u) < 1e-3:
            u = np.cross(ax, [0, 0, 1]).astype(np.float32)
        u = u / np.linalg.norm(u)
        w = np.cross(ax, u)
        m.ellipsoid(c - u * 0.09, (0.13, 0.12, 0.095), "skin", k=0.04, R=frame_from(ax, up=-u))  # big back of the hand
        for i, off in enumerate((-0.1, -0.034, 0.034, 0.1)):
            base = c + ax * off
            pts = [base + 0.11 * (-u * np.cos(t) + w * np.sin(t)) for t in np.linspace(0.2, 3.6, 4)]
            m.sphere(pts[0], 0.05, "skin", k=0.015)       # knuckle
            for p0, p1 in zip(pts, pts[1:]):
                m.capsule(p0, p1, 0.046, 0.04, "skin", k=0.012)
            m.capsule(pts[-1], pts[-1] + (pts[-1] - pts[-2]) * 0.5, 0.022, 0.008, "bone", k=0.0)   # claw
        tb = c + ax * 0.14
        m.capsule(c - u * 0.08 + ax * 0.08, tb + w * 0.09, 0.05, 0.042, "skin", k=0.02)         # thumb over the fingers
        return
    down = fa
    side = np.cross(down, [0, 0, 1]).astype(np.float32)
    side = side / (np.linalg.norm(side) + 1e-9)
    m.ellipsoid(c, (0.11, 0.095, 0.08), "skin", k=0.04, R=frame_from(down))
    for i, off in enumerate((-0.06, -0.02, 0.02, 0.06)):
        k0 = c + down * 0.08 + np.array([0, 0, off], np.float32)
        k1 = k0 + down * 0.07 + side * 0.03
        k2 = k1 + down * 0.04 + side * 0.05
        m.sphere(k0, 0.035, "skin", k=0.015)
        m.capsule(k0, k1, 0.033, 0.029, "skin", k=0.012)
        m.capsule(k1, k2, 0.029, 0.02, "skin", k=0.01)
        m.capsule(k2, k2 + side * 0.035 + down * 0.01, 0.018, 0.006, "bone", k=0.0)
    m.capsule(c + side * 0.06, c + side * 0.1 + down * 0.08, 0.035, 0.026, "skin", k=0.02)


def build_model(J):
    m = Model()
    # legs and feet
    for s in "lr":
        hip, knee, ank = J[f"hip_{s}"], J[f"knee_{s}"], J[f"ankle_{s}"]
        th = (knee - hip) / np.linalg.norm(knee - hip)
        sh_ = (ank - knee) / np.linalg.norm(ank - knee)
        m.capsule(hip, knee, 0.19, 0.13, "skin", k=0.08)
        m.ellipsoid(hip + (knee - hip) * 0.45 + [0.07, 0, 0], (0.24, 0.12, 0.13), "skin", k=0.06,
                    R=frame_from(th))                                                       # quadriceps
        m.sphere(knee + [0.08, 0.0, 0], 0.085, "skin", k=0.04)                             # kneecap
        m.capsule(knee, ank, 0.13, 0.09, "skin", k=0.06)
        m.ellipsoid(knee + (ank - knee) * 0.35 - [0.07, 0, 0], (0.19, 0.11, 0.11), "skin", k=0.05,
                    R=frame_from(sh_))                                                      # calf
        m.sphere(ank, 0.1, "skin", k=0.04)                                                 # ankle
        foot = ank + [0.1, -0.05, 0]
        m.ellipsoid(foot, (0.16, 0.075, 0.14), "skin", k=0.05)
        for dz in (-0.075, 0.0, 0.075):                   # three thick toes with claws
            t0 = foot + [0.1, -0.005, dz]
            t1 = t0 + [0.09, -0.02, dz * 0.25]
            m.capsule(t0, t1, 0.05, 0.04, "skin", k=0.025)
            m.capsule(t1, t1 + [0.06, -0.025, 0], 0.03, 0.01, "bone", k=0.0)
        m.capsule(foot + [-0.08, 0.0, 0.0], foot + [-0.16, -0.03, 0.0], 0.035, 0.012, "bone", k=0.0)   # heel spur
    pel = J["pelvis"]
    m.ellipsoid(pel, (0.36, 0.26, 0.33), "skin", k=0.1)
    m.ellipsoid(pel + [0.02, 0.06, 0], (0.38, 0.07, 0.36), "leather", k=0.0)          # belt
    m.sphere(pel + [0.36, 0.06, 0.06], 0.05, "metal")                                    # buckle
    m.ellipsoid(pel + [0.28, -0.28, 0], (0.05, 0.25, 0.19), "leather", k=0.02,
                R=rot(pitch=0.25))                                                       # loincloth front
    m.ellipsoid(pel + [-0.26, -0.24, 0], (0.05, 0.22, 0.2), "leather", k=0.02, R=rot(pitch=-0.2))
    # torso, belly, hump with spines
    ch = J["chest"]
    m.ellipsoid(ch, (0.4, 0.42, 0.4), "skin", k=0.14, R=rot(pitch=-0.45))
    m.ellipsoid(pel + [0.2, 0.24, 0], (0.34, 0.33, 0.33), "belly", k=0.1)
    Rch = rot(pitch=-0.45)
    for z in (-1, 1):
        m.ellipsoid(ch + Rch @ np.array([0.26, 0.08, 0.17 * z], np.float32), (0.17, 0.15, 0.16), "skin", k=0.07,
                    R=Rch)                                                                    # pectorals
        m.ellipsoid((J["neck"] + J[f"shoulder_{'l' if z < 0 else 'r'}"]) / 2 + [0, 0.06, 0], (0.16, 0.12, 0.2),
                    "skin", k=0.09)                                                           # trapezius
    hump = J["hump"]
    m.ellipsoid(hump, (0.3, 0.21, 0.29), "skin", k=0.1, R=rot(pitch=-0.6))
    for i, (dx, dy) in enumerate([(-0.28, 0.15), (-0.12, 0.27), (0.05, 0.3), (0.2, 0.26)]):
        base = hump + [dx, dy - 0.05, 0]
        m.capsule(base, base + [-0.17, 0.16 - i * 0.02, 0], 0.07, 0.01, "bone", k=0.03)
    # neck, head, jaw, tusks, horns, eyes, ears
    hd = J["head"]
    m.capsule(J["neck"], hd - [0.12, 0.08, 0], 0.17, 0.15, "skin", k=0.08)
    m.ellipsoid(hd, (0.27, 0.25, 0.24), "skin", k=0.06)                               # big skull
    jaw_drop = 0.07 * J.get("jaw", 0.0)
    m.ellipsoid(hd + [0.15, -0.16 - jaw_drop, 0], (0.24, 0.13, 0.21), "skin", k=0.05)   # heavy jaw (opens on attack)
    m.ellipsoid(hd + [0.2, 0.1, 0], (0.12, 0.07, 0.24), "skin", k=0.03)              # heavy brow ridge
    m.ellipsoid(hd + [0.28, -0.02, 0], (0.08, 0.07, 0.08), "skin", k=0.04)            # bulbous nose
    m.ellipsoid(hd + [0.23, -0.09 - jaw_drop / 2, 0], (0.13, 0.02 + jaw_drop / 2, 0.18), "mouth", k=0.0)  # mouth
    for z in (-1, 1):
        m.sphere(hd + [0.235, 0.03, 0.1 * z], 0.07, "mouth", k=0.0)                   # dark socket
        m.sphere(hd + [0.255, 0.03, 0.1 * z], 0.04, "eye")
        m.capsule(hd + [0.25, -0.15, 0.12 * z], hd + [0.33, 0.04, 0.16 * z], 0.05, 0.014, "bone", k=0.0)   # underbite tusks
        m.capsule(hd + [-0.04, 0.17, 0.13 * z], hd + [-0.26, 0.36, 0.26 * z], 0.065, 0.014, "bone", k=0.03)  # horns
        m.capsule(hd + [0.0, 0.02, 0.2 * z], hd + [-0.08, 0.12, 0.42 * z], 0.07, 0.012, "skin", k=0.03)     # long ears
    # arms: deltoid, biceps/triceps, tapered forearm, fitted bracer, hands
    hn_r, dvec = J["hand_r"], J["club_dir"] / np.linalg.norm(J["club_dir"])
    for s_ in "lr":
        sh, el, hn = J[f"shoulder_{s_}"], J[f"elbow_{s_}"], J[f"hand_{s_}"]
        up_dir = (el - sh) / (np.linalg.norm(el - sh) + 1e-9)
        fa_dir = (hn - el) / (np.linalg.norm(hn - el) + 1e-9)
        m.ellipsoid(sh + up_dir * 0.04, (0.22, 0.17, 0.19), "skin", k=0.1, R=frame_from(up_dir))      # deltoid
        m.capsule(sh, el, 0.14, 0.11, "skin", k=0.07)
        side = np.cross(up_dir, [0, 0, 1]).astype(np.float32)
        side /= np.linalg.norm(side) + 1e-9
        m.ellipsoid(sh + (el - sh) * 0.55 + side * 0.05, (0.17, 0.1, 0.1), "skin", k=0.05,
                    R=frame_from(up_dir))                                                           # biceps
        m.ellipsoid(sh + (el - sh) * 0.5 - side * 0.05, (0.19, 0.09, 0.1), "skin", k=0.05,
                    R=frame_from(up_dir))                                                           # triceps
        m.sphere(el - up_dir * 0.01, 0.105, "skin", k=0.05)                                         # elbow
        m.capsule(el, hn - fa_dir * 0.08, 0.125, 0.085, "skin", k=0.06)                              # forearm, tapered
        m.ellipsoid(el + fa_dir * 0.16, (0.15, 0.11, 0.11), "skin", k=0.05, R=frame_from(fa_dir))   # forearm muscle
        a0, a1 = el + fa_dir * 0.24, el + fa_dir * 0.4                                               # fitted leather bracer
        m.capsule(a0, a1, 0.112, 0.098, "leather", k=0.0)
        for ring in (a0, a1):
            m.capsule(ring - fa_dir * 0.012, ring + fa_dir * 0.012, 0.118 if ring is a0 else 0.104,
                      None, "metal", k=0.0)                                                          # metal rims
        F = frame_from(fa_dir)
        for ang in (0.6, 2.2, 3.8, 5.4):                                                             # studs
            o = F @ np.array([0, np.cos(ang), np.sin(ang)], np.float32)
            m.sphere((a0 + a1) / 2 + o * 0.105, 0.02, "metal")
        grips = s_ == "r" or J.get("grip_l")
        hand(m, hn, fa_dir, dvec if grips else None)
    # the club in the right hand: wooden haft, stone head with iron bands and bone spikes
    hn = hn_r
    m.capsule(hn - dvec * 0.42, hn + dvec * 0.75, 0.05, 0.065, "wood", k=0.0)
    m.sphere(hn - dvec * 0.44, 0.065, "metal")                                       # pommel cap
    head = hn + dvec * 0.88
    F = frame_from(dvec)
    m.ellipsoid(head, (0.25, 0.17, 0.17), "stone", k=0.0, R=F)
    m.ellipsoid(head - dvec * 0.08, (0.04, 0.185, 0.185), "metal", k=0.0, R=F)
    for ang in (0.4, 2.5, 4.6):
        out = F @ np.array([0.03, np.cos(ang), np.sin(ang)], np.float32)
        m.capsule(head + out * 0.14, head + out * 0.3 + dvec * 0.05, 0.04, 0.008, "bone", k=0.0)
    if J.get("impact"):                                   # dust and chips thrown up where the club lands
        rng = np.random.default_rng(4)
        g = np.array([head[0], 0.04, head[2]], np.float32)
        for k in range(10):                               # chunks flung outward in a ring, none on the head itself
            ang = k / 10 * 2 * np.pi + rng.uniform(-0.2, 0.2)
            rr = rng.uniform(0.32, 0.55)
            o = np.array([np.cos(ang) * rr, abs(rng.normal(0.1, 0.12)), np.sin(ang) * rr * 0.8], np.float32)
            m.sphere(g + o, float(rng.uniform(0.04, 0.08)), "dust")
    return m


def moss_rule(P, n, names):
    """Moss settles on upward-facing skin of the back, shoulders and head."""
    nz = vnoise(P, 9.0)
    spots = vnoise(P + 3.1, 16.0)
    out = list(names)
    for i, nm in enumerate(names):
        if nm == "skin" and n[i, 1] > 0.55 and P[i, 1] > 1.55 and P[i, 0] < 0.25 and nz[i] > 0.5:
            out[i] = "moss"
        elif nm == "skin" and spots[i] > 0.74:
            out[i] = "skin_dark"                          # mottled, toad-like patches
    return out


# ------------------------------------------------------------------ animation
REST = dict(thigh_l=0.12, knee_l=-0.3, thigh_r=0.18, knee_r=-0.32, arm_l=-0.38, elbow_l=0.3,
            arm_r=0.3, elbow_r=0.55, club=0.85, lean=0.0, breath=0.0, head_bob=0.0)


def anim_idle(t):
    b = np.sin(2 * np.pi * t)
    p = dict(REST)
    p.update(breath=b, head_bob=0.015 * b, arm_l=-0.38 + 0.05 * b, arm_r=0.3 + 0.04 * b, club=0.85 + 0.06 * b,
             lean=0.03 * b)
    return p


def anim_walk(t):
    ph = 2 * np.pi * t
    p = dict(REST)
    for side, off in (("l", 0.0), ("r", np.pi)):
        p[f"thigh_{side}"] = 0.15 + 0.42 * np.sin(ph + off)
        p[f"knee_{side}"] = -0.28 - 0.6 * max(0.0, np.cos(ph + off))
    p["arm_l"] = -0.15 - 0.3 * np.sin(ph)
    p["arm_r"] = 0.3 + 0.25 * np.sin(ph)
    p["club"] = 0.85 + 0.2 * np.sin(ph)
    p["lean"] = 0.08 + 0.03 * np.cos(2 * ph)
    p["head_bob"] = 0.02 * np.cos(2 * ph)
    return p


ATTACK_KEYS = [  # arm_r, elbow_r, club, lean, front thigh, rear thigh, jaw open
    (0.3, 0.55, 0.85, 0.0, 0.18, 0.12, 0.0),
    (1.9, 0.8, 2.9, -0.12, 0.05, 0.3, 0.3),       # rising, weight shifts back
    (3.1, 0.7, 4.0, -0.3, -0.05, 0.42, 0.7),      # wind-up: torso back, club behind the head, jaw open
    (2.4, 0.3, 3.2, -0.05, 0.25, 0.25, 1.0),      # the strike begins
    (1.3, 0.15, 1.45, 0.35, 0.55, -0.1, 1.0),     # strike: lunge forward, arms below the jaw
    (0.85, 0.1, 0.95, 0.62, 0.75, -0.3, 0.8),     # impact: club head slams down in front
    (0.8, 0.15, 0.9, 0.6, 0.75, -0.3, 0.5),       # hold
    (0.45, 0.4, 0.7, 0.25, 0.45, -0.05, 0.1),     # recover
]


def anim_attack(t):
    i = int(round(t * 8)) % 8
    a, e, c, lean, front, rear, jaw = ATTACK_KEYS[i]
    p = dict(REST)
    p.update(arm_r=a, elbow_r=e, club=c, lean=lean, thigh_r=front, knee_r=-0.25 - max(front, 0) * 0.5,
             thigh_l=-rear + 0.12, knee_l=-0.3 - max(rear, 0) * 0.4, arm_l=-0.2 + (a - 0.3) * 0.25 - lean * 0.5,
             elbow_l=0.35 + max(0, a - 1) * 0.3, head_bob=-0.05 * lean, jaw=jaw, impact=(i in (5, 6)),
             two_hands=(1 <= i <= 6), reach_z_r=0.546 if i in (0, 7) else (0.36 if i in (3, 4) else 0.24))
    return p


ANIMS = {"idle": anim_idle, "walk": anim_walk, "attack": anim_attack}


def frame(anim="idle", t=0.0, pal=None):
    pal = pal or palette()
    J = pose(ANIMS[anim](t))
    res = render(build_model(J), MATERIALS, SIZE, SS, CAM, rules=moss_rule)
    return to_doc(res, MATERIALS, pal, SIZE, SS, dither=0.16)


def build():
    return frame("idle", 0.0)


# ------------------------------------------------------------------ outputs
def _rgba(doc, pal, shadow_alpha=110):
    lut = np.array([(0, 0, 0)] + list(pal.colors[1:]), np.uint8)
    body = doc.layers["body"]
    rgba = np.zeros(body.shape + (4,), np.uint8)
    sh = doc.layers.get("shadow")
    if sh is not None:
        rgba[sh > 0] = (12, 10, 18, shadow_alpha)
    rgba[body > 0, :3] = lut[body[body > 0]]
    rgba[body > 0, 3] = 255
    return rgba


def _battlefield(w, h, pal, seed=3):
    """A grass battle patch with a faint hex grid (original, generic)."""
    from pixelforge.materials import clumps
    d = Doc(w, h, pal)
    d.layer("g")
    clumps(d, np.ones((h, w), bool), "grass", [1, 2, 3, 4], (-1, -1), size=(1.5, 3), squash=0.6, seed=seed,
           profile="flat", outline_gaps=False)
    rng = np.random.default_rng(seed)
    for _ in range(60):
        x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
        d.rect(x, y, int(rng.integers(2, 5)), 1, "dirt:1")
    hw, r = 44, 15                                       # pointy-top hexes, squashed for the slanted battlefield
    lines = np.zeros((h, w), bool)
    for row in range(-1, int(h / (1.5 * r)) + 2):
        for col in range(-1, w // hw + 2):
            cx = col * hw + (hw // 2 if row % 2 else 0)
            cy = row * 1.5 * r
            pts = [(cx, cy - r), (cx + hw / 2, cy - r / 2), (cx + hw / 2, cy + r / 2), (cx, cy + r),
                   (cx - hw / 2, cy + r / 2), (cx - hw / 2, cy - r / 2)]
            for a, b in zip(pts, pts[1:] + pts[:1]):
                for (x, y) in zip(np.linspace(a[0], b[0], 40).astype(int), np.linspace(a[1], b[1], 40).astype(int)):
                    if 0 <= x < w and 0 <= y < h:
                        lines[y, x] = True
    d.ramp_step(lines, -1)                               # faint: one step darker than the grass under it
    return d


def extra(outdir):
    from PIL import Image, ImageDraw
    out = Path(outdir)
    pals = {"base": palette(RAMPS), "frost": palette(FROST)}
    docs = {(a, i): frame(a, i / 8, pals["base"]) for a in ANIMS for i in range(8)}
    scale = 2
    for vname, pal in pals.items():
        sheet = Image.new("RGBA", (SIZE * 8, SIZE * 3), (0, 0, 0, 0))
        for r, a in enumerate(ANIMS):
            frames = []
            for i in range(8):
                im = Image.fromarray(_rgba(docs[(a, i)], pal), "RGBA")
                sheet.paste(im, (i * SIZE, r * SIZE))
                bg = Image.new("RGBA", im.size, (58, 72, 52, 255))
                bg.alpha_composite(im)
                frames.append(bg.convert("RGB").resize((SIZE * scale, SIZE * scale), Image.NEAREST))
            frames[0].save(out / f"{vname}_{a}.gif", save_all=True, append_images=frames[1:],
                           duration=110 if a != "attack" else [110, 120, 140, 180, 70, 70, 200, 140], loop=0)
        sheet.save(out / f"{vname}_sheet.png")
    # battlefield preview: both variants facing off on grass, animated idle + attack
    W, H = 400, 240
    bf = _battlefield(W, H, pals["base"])
    lut = np.array([(0, 0, 0)] + list(pals["base"].colors[1:]), np.uint8)
    ground = lut[bf.composite()]
    seq = [("idle", i) for i in range(8)] + [("attack", i) for i in range(8)] + [("idle", i) for i in range(8)]
    frames = []
    for (a, i) in seq:
        img = Image.fromarray(ground.copy())
        for vname, x0, flip, off in (("base", 8, False, 0), ("frost", 200, True, 4)):
            j = (i + off) % 8 if a == "idle" else i
            aa = a if vname == "base" else "idle"
            im = Image.fromarray(_rgba(docs[(aa, j)], pals[vname]), "RGBA")
            if flip:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            img.paste(im, (x0, 30), im)
        frames.append(img.resize((W * 3, H * 3), Image.NEAREST))
    frames[0].save(out / "battle.gif", save_all=True, append_images=frames[1:],
                   duration=[110] * 8 + [110, 120, 140, 180, 70, 70, 220, 140] + [110] * 8, loop=0)
    frames[12].save(out / "battle_still.png")
    # palette-variant card: base and upgrade side by side with their swatches
    card = Image.new("RGB", (SIZE * 2 * 2 + 40, SIZE * 2 + 40), (196, 196, 196))
    dr = ImageDraw.Draw(card)
    for k, (vname, pal) in enumerate(pals.items()):
        im = Image.fromarray(_rgba(docs[("idle", 0)], pal), "RGBA").resize((SIZE * 2, SIZE * 2), Image.NEAREST)
        card.paste(im, (20 + k * SIZE * 2, 20), im)
        for j, rp in enumerate(("skin", "moss", "leather", "metal")):
            c = pal.colors[pal.c(f"{rp}:3")]
            x = 4 + k * (SIZE * 4 + 10)
            dr.rectangle([x if k == 0 else card.width - 16, 30 + j * 16, (x if k == 0 else card.width - 16) + 12,
                          42 + j * 16], fill=tuple(c))
    card.save(out / "variants.png")

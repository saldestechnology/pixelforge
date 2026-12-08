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
from dataclasses import replace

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
    "dirt": Material("dirt", gain=0.9, bias=-0.15, spec=0.05),
    "smear": Material("stone", gain=0.6, bias=0.25),
    "hand": Material("skin", gain=1.05, bias=0.14, spec=0.25, shine=14, bump=0.15, bump_freq=18),   # fists read even in shadow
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
    """Joint positions from pose parameters (a dict).

    Legs: sagittal angles plus a lateral `stance` (feet apart, knees out) and toe-out.
    Torso: `lean` (forward +, arched back -), `twist` (yaw toward the swing), `roll`.
    Arms: forward kinematics from angles, or, when `grip` is given (a point relative
    to the pelvis plus a club angle), both hands are placed on the haft by IK."""
    f32 = np.float32
    lean, twist, roll = p.get("lean", 0.0), p.get("twist", 0.0), p.get("roll", 0.0)
    stance = p.get("stance", 0.12)
    hips_y = 1.02
    Rp = rot(yaw=0.5 * twist)
    J = {}
    if "feet" in p:                                       # foot targets: planted feet stay put, steps happen in the air
        px, py = p["pelvis"]
        pelvis = np.array([px, py, 0], f32)
        for side, z in (("l", -0.24), ("r", 0.24)):
            sg = np.sign(z)
            hip = pelvis + Rp @ np.array([-0.02, -0.04, z * 0.95], f32)
            fx, lift, fz = p["feet"][side]
            target = np.array([fx, 0.09 + lift, fz], f32)
            knee, ankle = _ik(hip, target, 0.52, 0.5, pole=[1.0, 0.0, 0.5 * sg])
            J[f"hip_{side}"], J[f"knee_{side}"], J[f"ankle_{side}"] = hip, knee, ankle
            J[f"toe_{side}"] = p.get("toe_out", 0.35) * (1 if side == "l" else -1)
            J[f"foot_pitch_{side}"] = -1.6 * lift              # a lifted foot points its toes down
        pelvis = pelvis + [0, 0.04, 0]
    else:
        legs = {}
        for side, z in (("l", -0.24), ("r", 0.24)):
            sg = np.sign(z)
            hip = np.array([0.0, hips_y, 0.0], f32) + Rp @ np.array([0, 0, z * 0.95], f32)
            knee, ankle = _limb(hip, 0.52, 0.5, p[f"thigh_{side}"], p[f"knee_{side}"], hip[2])
            knee[2] = hip[2] + sg * (stance * 0.8 + 0.07)   # knees pushed out over the toes
            ankle[2] = hip[2] + sg * stance
            legs[side] = (hip, knee, ankle)
        drop = min(legs["l"][2][1], legs["r"][2][1]) - 0.09 # keep the lower foot on the ground
        for side in "lr":
            J[f"hip_{side}"], J[f"knee_{side}"], J[f"ankle_{side}"] = (v - [0, drop, 0] for v in legs[side])
            J[f"toe_{side}"] = p.get("toe_out", 0.35) * (1 if side == "l" else -1)
            J[f"foot_pitch_{side}"] = 0.0
        pelvis = np.array([0.02, hips_y - drop + 0.04, 0], f32)
    J["pelvis"] = pelvis
    R = rot(yaw=twist) @ rot(pitch=-(0.35 + lean)) @ rot(roll=roll)
    J["R"] = R
    J["chest"] = pelvis + R @ np.array([0.0, 0.55, 0], f32) + [0, p.get("breath", 0) * 0.02, 0]
    J["hump"] = pelvis + R @ np.array([-0.3, 0.66, 0], f32)
    J["neck"] = pelvis + R @ np.array([0.18, 0.82, 0], f32)
    Rh = rot(yaw=0.6 * twist) @ rot(pitch=p.get("head_pitch", 0.0) + 0.35 * max(-lean, 0))
    J["Rh"] = Rh
    J["head"] = J["neck"] + Rh @ np.array([0.36, 0.1 + p.get("head_bob", 0), 0.07], f32)
    for side, z in (("l", -0.42), ("r", 0.42)):
        J[f"shoulder_{side}"] = pelvis + R @ np.array([0.08, 0.76, z], f32)
    J["club_dir"] = np.array([np.sin(p["club"]), -np.cos(p["club"]), p.get("club_z", 0.08)], f32)
    dvec = J["club_dir"] / np.linalg.norm(J["club_dir"])
    grip = p.get("grip")
    drag = p.get("drag")
    if drag is not None:                                  # one hand at the end of the haft, the head scraping behind
        J["elbow_l"], J["hand_l"] = _limb(J["shoulder_l"], 0.5, 0.48, p["arm_l"], p["elbow_l"],
                                          J["shoulder_l"][2] * 1.3)
        J["elbow_r"], J["hand_r"] = _ik(J["shoulder_r"], pelvis + np.asarray(drag["hand"], f32), 0.5, 0.48,
                                        pole=[-1.0, -0.2, 0.6])     # elbow back and a little out
        hn = J["hand_r"]
        hy = drag.get("head_y", 0.17)                     # the stone rests on the ground (its radius)
        run = np.sqrt(max(1.05 ** 2 - (hn[1] - hy) ** 2, 0.0))
        back = np.array([-np.cos(drag.get("yaw", 0.25)), 0.0, np.sin(drag.get("yaw", 0.25))], f32)
        head = np.array([hn[0], hy, hn[2]], f32) + back * run
        J["club_dir"] = (head - hn) / 1.05
        J["grip_l"] = False
        J["drag"] = True
        J["drag_dust"] = drag.get("dust", 0.0)
    elif grip is None:
        for side in "lr":
            sh = J[f"shoulder_{side}"]
            J[f"elbow_{side}"], J[f"hand_{side}"] = _limb(sh, 0.5, 0.48, p[f"arm_{side}"], p[f"elbow_{side}"],
                                                          sh[2] * 1.3)
        J["grip_l"] = False
    else:                                                 # both hands on the haft, placed by IK
        g = pelvis + np.asarray(grip, f32)                # midpoint between the two fists
        wrist = p.get("wrist")
        for _ in range(6 if wrist is not None else 1):
            J["elbow_r"], J["hand_r"] = _ik(J["shoulder_r"], g - dvec * 0.23, 0.5, 0.48,
                                            pole=p.get("elbow_pole_r", [0.0, -0.5, 1.0]))
            g_l = J["hand_r"] + dvec * 0.46               # far hand higher up the haft, a hand-width of bare wood between
            J["elbow_l"], J["hand_l"] = _ik(J["shoulder_l"], g_l, 0.5, 0.48, pole=[0.0, -0.5, -1.0])
            if wrist is None:
                break
            # the club follows the wrists: 0 = haft square to the forearms with the head on the
            # thumb side (cocked, as at the top); positive = uncocked toward the forearm line
            F = (J["hand_r"] - J["elbow_r"]) + (J["hand_l"] - J["elbow_l"])
            c = np.arctan2(F[0], -F[1]) + np.pi / 2 - wrist
            J["club_dir"] = np.array([np.sin(c), -np.cos(c), p.get("club_z", 0.08)], f32)
            dvec = J["club_dir"] / np.linalg.norm(J["club_dir"])
        J["grip_l"] = True
    J["jaw"] = p.get("jaw", 0.0)
    J["impact"] = p.get("impact", False)
    J["smear"] = p.get("smear")
    return J


def hand(m, c, fa_dir, grip_axis=None, out_dir=None, mat="skin", knuckle_dir=None):
    """A hand: palm, knuckles, four fingers and a thumb.

    Gripping (a hammer grip around a haft along `grip_axis` through c): the back
    of the hand faces `out_dir` (away from the body), the knuckle row sits on the
    front of the haft, and the fingers wrap forward and around it with the
    fingertips tucked back toward the palm. The thumb closes over the fingers.
    Open: the fingers hang half-curled, with claws."""
    fa = fa_dir / (np.linalg.norm(fa_dir) + 1e-9)
    if grip_axis is not None:
        ax = grip_axis / np.linalg.norm(grip_axis)
        w = np.asarray(out_dir if out_dir is not None else [0, 0, 1], np.float32)
        w = w - ax * float(w @ ax)
        if np.linalg.norm(w) < 1e-3:
            w = np.cross(ax, fa)
        w = w / np.linalg.norm(w)                         # back of the hand
        u = (np.asarray(knuckle_dir, np.float32) if knuckle_dir is not None else fa)
        u = u - ax * float(u @ ax) - w * float(u @ w)     # toward the knuckles
        if np.linalg.norm(u) < 1e-3:
            u = np.cross(w, ax)
        u = u / np.linalg.norm(u)
        R_ = 0.1
        m.ellipsoid(c + w * 0.075 - u * 0.03, (0.115, 0.11, 0.065), mat, k=0.04,
                    R=np.stack([ax, u, w], 1).astype(np.float32))       # back of the hand, flat
        for i, off in enumerate((-0.08, -0.027, 0.027, 0.08)):
            base = c + ax * off
            ring = lambda th: base + R_ * (u * np.cos(th) + w * np.sin(th))
            angs = np.radians([65, 10, -60, -125])        # knuckle on the front-outside, wrapping round the haft
            pts = [ring(t) for t in angs]
            m.sphere(pts[0], 0.052, mat, k=0.015)      # knuckle
            for j, (p0, p1) in enumerate(zip(pts, pts[1:])):
                m.capsule(p0, p1, 0.046 - j * 0.004, 0.042 - j * 0.004, mat, k=0.012)
            m.sphere(pts[-1] - (u * np.cos(angs[-1]) + w * np.sin(angs[-1])) * 0.012, 0.02, "bone")   # fingernail
        th0 = c + ax * 0.11 + w * 0.07 - u * 0.05         # thumb base at the top of the fist
        m.capsule(th0, c + ax * 0.095 + R_ * (u * np.cos(np.radians(25)) + w * np.sin(np.radians(25))) * 1.15,
                  0.052, 0.044, mat, k=0.02)           # closing over the index finger
        return
    down = fa
    side = np.cross(down, [0, 0, 1]).astype(np.float32)
    side = side / (np.linalg.norm(side) + 1e-9)
    m.ellipsoid(c, (0.11, 0.095, 0.08), mat, k=0.04, R=frame_from(down))
    for i, off in enumerate((-0.06, -0.02, 0.02, 0.06)):
        k0 = c + down * 0.08 + np.array([0, 0, off], np.float32)
        k1 = k0 + down * 0.07 + side * 0.03
        k2 = k1 + down * 0.04 + side * 0.05
        m.sphere(k0, 0.035, mat, k=0.015)
        m.capsule(k0, k1, 0.033, 0.029, mat, k=0.012)
        m.capsule(k1, k2, 0.029, 0.02, mat, k=0.01)
        m.capsule(k2, k2 + side * 0.035 + down * 0.01, 0.018, 0.006, "bone", k=0.0)
    m.capsule(c + side * 0.06, c + side * 0.1 + down * 0.08, 0.035, 0.026, mat, k=0.02)


def build_model(J):
    m = Model()
    # legs and feet
    for s in "lr":
        hip, knee, ank = J[f"hip_{s}"], J[f"knee_{s}"], J[f"ankle_{s}"]
        th = (knee - hip) / np.linalg.norm(knee - hip)
        sh_ = (ank - knee) / np.linalg.norm(ank - knee)
        m.at(bone=f"thigh_{s}", part="body")
        m.capsule(hip, knee, 0.19, 0.13, "skin", k=0.08)
        m.ellipsoid(hip + (knee - hip) * 0.45 + [0.07, 0, 0], (0.24, 0.12, 0.13), "skin", k=0.06,
                    R=frame_from(th))                                                       # quadriceps
        m.at(bone=f"shin_{s}")
        m.sphere(knee + th * 0.02 + np.cross(th, [0, 0, 1]).astype(np.float32) * -0.07, 0.085, "skin", k=0.04)   # kneecap
        m.capsule(knee, ank, 0.13, 0.09, "skin", k=0.06)
        m.ellipsoid(knee + (ank - knee) * 0.35 - [0.07, 0, 0], (0.19, 0.11, 0.11), "skin", k=0.05,
                    R=frame_from(sh_))                                                      # calf
        m.sphere(ank, 0.1, "skin", k=0.04)                                                 # ankle
        Ry = rot(yaw=J[f"toe_{s}"]) @ rot(pitch=J.get(f"foot_pitch_{s}", 0.0))   # toes out; tipped down when lifted
        F_ = lambda v: Ry @ np.asarray(v, np.float32)
        foot = ank + F_([0.1, -0.05, 0])
        m.at(bone=f"foot_{s}")
        m.ellipsoid(foot, (0.17, 0.075, 0.15), "skin", k=0.05, R=Ry)
        for dz in (-0.08, 0.0, 0.08):                     # three thick toes with claws
            t0 = foot + F_([0.11, -0.005, dz])
            t1 = t0 + F_([0.09, -0.02, dz * 0.25])
            m.capsule(t0, t1, 0.052, 0.042, "skin", k=0.025)
            m.capsule(t1, t1 + F_([0.06, -0.025, 0]), 0.03, 0.01, "bone", k=0.0)
        m.capsule(foot + F_([-0.08, 0.0, 0.0]), foot + F_([-0.16, -0.03, 0.0]), 0.035, 0.012, "bone", k=0.0)   # heel spur
    pel = J["pelvis"]
    m.at(bone="pelvis", part="body")
    m.ellipsoid(pel, (0.36, 0.26, 0.33), "skin", k=0.1)
    m.ellipsoid(pel + [0.02, 0.06, 0], (0.38, 0.07, 0.36), "leather", k=0.0)          # belt
    m.sphere(pel + [0.36, 0.06, 0.06], 0.05, "metal")                                    # buckle
    m.ellipsoid(pel + [0.28, -0.28, 0], (0.05, 0.25, 0.19), "leather", k=0.02,
                R=rot(pitch=0.25))                                                       # loincloth front
    m.ellipsoid(pel + [-0.26, -0.24, 0], (0.05, 0.22, 0.2), "leather", k=0.02, R=rot(pitch=-0.2))
    # torso, belly, hump with spines
    ch = J["chest"]
    R = J["R"]
    Rch = R @ rot(pitch=-0.1)
    m.at(bone="spine")
    m.ellipsoid(ch, (0.4, 0.42, 0.4), "skin", k=0.14, R=Rch)
    m.ellipsoid(pel + R @ np.array([0.12, 0.27, 0], np.float32), (0.34, 0.33, 0.33), "belly", k=0.1, R=R)
    for z in (-1, 1):
        m.ellipsoid(ch + Rch @ np.array([0.26, 0.08, 0.17 * z], np.float32), (0.17, 0.15, 0.16), "skin", k=0.07,
                    R=Rch)                                                                    # pectorals
        m.ellipsoid((J["neck"] + J[f"shoulder_{'l' if z < 0 else 'r'}"]) / 2 + [0, 0.06, 0], (0.16, 0.12, 0.2),
                    "skin", k=0.09)                                                           # trapezius
    hump = J["hump"]
    m.ellipsoid(hump, (0.3, 0.21, 0.29), "skin", k=0.1, R=R @ rot(pitch=-0.25))
    Rs = R @ rot(pitch=0.35)                              # spines follow the back
    for i, (dx, dy) in enumerate([(-0.28, 0.15), (-0.12, 0.27), (0.05, 0.3), (0.2, 0.26)]):
        base = hump + Rs @ np.array([dx, dy - 0.05, 0], np.float32)
        m.capsule(base, base + Rs @ np.array([-0.17, 0.16 - i * 0.02, 0], np.float32), 0.07, 0.01, "bone", k=0.03)
    # neck, head, jaw, tusks, horns, eyes, ears
    hd, Rh = J["head"], J["Rh"]
    H = lambda o: hd + Rh @ np.asarray(o, np.float32)
    m.at(bone="neck")
    m.capsule(J["neck"], H([-0.12, -0.08, 0]), 0.17, 0.15, "skin", k=0.08)
    m.at(bone="head")
    m.ellipsoid(hd, (0.27, 0.25, 0.24), "skin", k=0.06)                               # big skull
    jaw_drop = 0.07 * J.get("jaw", 0.0)
    m.at(bone="jaw")
    m.ellipsoid(H([0.15, -0.16 - jaw_drop, 0]), (0.24, 0.13, 0.21), "skin", k=0.05, R=Rh)   # heavy jaw (opens on attack)
    m.at(bone="head")
    m.ellipsoid(H([0.2, 0.1, 0]), (0.12, 0.07, 0.24), "skin", k=0.03, R=Rh)              # heavy brow ridge
    m.ellipsoid(H([0.28, -0.02, 0]), (0.08, 0.07, 0.08), "skin", k=0.04)            # bulbous nose
    m.ellipsoid(H([0.23, -0.09 - jaw_drop / 2, 0]), (0.13, 0.02 + jaw_drop / 2, 0.18), "mouth", k=0.0, R=Rh)  # mouth
    for z in (-1, 1):
        m.sphere(H([0.235, 0.03, 0.1 * z]), 0.07, "mouth", k=0.0)                   # dark socket
        m.sphere(H([0.255, 0.03, 0.1 * z]), 0.04, "eye")
        m.at(bone="jaw")
        m.capsule(H([0.25, -0.15, 0.12 * z]), H([0.33, 0.04, 0.16 * z]), 0.05, 0.014, "bone", k=0.0)   # underbite tusks
        m.at(bone="head")
        m.capsule(H([-0.04, 0.17, 0.13 * z]), H([-0.26, 0.36, 0.26 * z]), 0.065, 0.014, "bone", k=0.03)  # horns
        m.capsule(H([0.0, 0.02, 0.2 * z]), H([-0.08, 0.12, 0.42 * z]), 0.07, 0.012, "skin", k=0.03)     # long ears
    # arms: deltoid, biceps/triceps, tapered forearm, fitted bracer, hands
    hn_r, dvec = J["hand_r"], J["club_dir"] / np.linalg.norm(J["club_dir"])
    for s_ in "lr":
        sh, el, hn = J[f"shoulder_{s_}"], J[f"elbow_{s_}"], J[f"hand_{s_}"]
        up_dir = (el - sh) / (np.linalg.norm(el - sh) + 1e-9)
        fa_dir = (hn - el) / (np.linalg.norm(hn - el) + 1e-9)
        m.at(bone=f"upperarm_{s_}", part="body")
        m.ellipsoid(sh + up_dir * 0.04, (0.22, 0.17, 0.19), "skin", k=0.1, R=frame_from(up_dir))      # deltoid
        m.capsule(sh, el, 0.14, 0.11, "skin", k=0.07)
        side = np.cross(up_dir, [0, 0, 1]).astype(np.float32)
        side /= np.linalg.norm(side) + 1e-9
        m.ellipsoid(sh + (el - sh) * 0.55 + side * 0.05, (0.17, 0.1, 0.1), "skin", k=0.05,
                    R=frame_from(up_dir))                                                           # biceps
        m.ellipsoid(sh + (el - sh) * 0.5 - side * 0.05, (0.19, 0.09, 0.1), "skin", k=0.05,
                    R=frame_from(up_dir))                                                           # triceps
        m.at(bone=f"forearm_{s_}")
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
        mat_ = J.get("hand_mat", {}).get(s_, "hand")
        if grips:
            # one grip in every frame: the backs of the hands face outward and the knuckles
            # face away from the body (up at the top of the wind-up, up-forward at impact),
            # so the wrists cock and uncock instead of the fists changing shape
            n_ = J["R"] @ np.array([0, 0, 1.0], np.float32)
            n_ = n_ - dvec * float(n_ @ dvec)
            n_ = n_ / np.linalg.norm(n_)
            sgn = 1.0 if s_ == "r" else -1.0
            if J.get("grip_rule") == "away":
                away = (J["hand_r"] + J["hand_l"]) / 2 - J["chest"]
                kn = away - dvec * float(away @ dvec) - n_ * float(away @ n_)
                kn = kn / (np.linalg.norm(kn) + 1e-9)
            elif J.get("drag"):                           # hanging arm: knuckles lead down the forearm line
                kn = fa_dir - dvec * float(fa_dir @ dvec) - n_ * float(fa_dir @ n_)
                kn = kn / (np.linalg.norm(kn) + 1e-9)
            else:                                         # rigid: the wind-up grip, carried round with the club
                kn = np.cross(dvec, n_)
                kn = kn / np.linalg.norm(kn)
            m.at(bone=f"hand_{s_}", part=f"fist_{s_}")
            hand(m, hn, fa_dir, dvec, out_dir=sgn * n_, mat=mat_, knuckle_dir=kn)
            heel = hn + sgn * n_ * 0.07 - kn * 0.1        # heel of the hand, where the wrist enters
            m.at(part="body")
            m.capsule(hn - fa_dir * 0.1, heel, 0.085, 0.075, mat_, k=0.04)                         # wrist
        else:
            m.at(bone=f"hand_{s_}", part=f"open_{s_}")
            hand(m, hn, fa_dir, None, mat=mat_)
    # the club in the right hand: wooden haft, stone head with iron bands and bone spikes
    hn = hn_r
    m.at(bone="hand_r", part="club")
    m.capsule(hn - dvec * 0.2, hn + dvec * 0.92, 0.05, 0.065, "wood", k=0.0)
    m.sphere(hn - dvec * 0.22, 0.065, "metal")                                       # pommel cap below the near fist
    head = hn + dvec * 1.05
    F = frame_from(dvec)
    m.ellipsoid(head, (0.25, 0.17, 0.17), "stone", k=0.0, R=F)
    m.ellipsoid(head - dvec * 0.08, (0.04, 0.185, 0.185), "metal", k=0.0, R=F)
    for ang in (0.4, 2.5, 4.6):
        out = F @ np.array([0.03, np.cos(ang), np.sin(ang)], np.float32)
        m.capsule(head + out * 0.14, head + out * 0.3 + dvec * 0.05, 0.04, 0.008, "bone", k=0.0)
    m.at(bone="", part="fx")
    if J.get("smear") is not None:                        # motion smear: a tapering arc behind the club head
        pts = [np.asarray(q, np.float32) for q in J["smear"]][::-1]   # nearest to the head first
        pts = [head] + pts
        n_ = len(pts) - 1
        for k in range(n_):
            r0, r1 = 0.13 * (1 - k / n_) + 0.015, 0.13 * (1 - (k + 1) / n_) + 0.01
            m.capsule(pts[k], pts[k + 1], r0, r1, "smear", k=0.02)
    if J.get("drag"):                                     # a scraped furrow and dust kicked up behind the stone
        back = np.array([dvec[0], 0, dvec[2]], np.float32)   # away from him: where the stone has been
        back /= np.linalg.norm(back) + 1e-9
        g = np.array([head[0], 0.02, head[2]], np.float32)
        m.capsule(g + back * 0.12, g + back * 0.55, 0.05, 0.02, "dirt", k=0.0)
        ph = J["drag_dust"]
        for k in range(4):                                # puffs drifting back and settling
            u = (ph + k / 4) % 1.0
            o = back * (0.2 + 0.32 * u) + np.array([0, 0.06 + 0.16 * np.sin(np.pi * u), 0.05 * np.sin(5 * k)], np.float32)
            m.sphere(g + o, 0.07 * (1 - 0.6 * u) + 0.02, "dust")
    if J.get("impact"):                                   # dust and chips thrown up where the club lands
        rng = np.random.default_rng(4)
        g = np.array([head[0], 0.04, head[2]], np.float32)
        for k in range(10):                               # chunks flung outward in a ring, none on the head itself
            ang = k / 10 * 2 * np.pi + rng.uniform(-0.2, 0.2)
            rr = rng.uniform(0.32, 0.55)
            o = np.array([np.cos(ang) * rr, abs(rng.normal(0.1, 0.12)), np.sin(ang) * rr * 0.8], np.float32)
            m.sphere(g + o, float(rng.uniform(0.04, 0.08)), "dust")
    return m


def moss_rule(P, n, names, J=None):
    """Moss settles on upward-facing skin of the back and head (never on hands or arms)."""
    nz = vnoise(P, 9.0)
    spots = vnoise(P + 3.1, 16.0)
    out = list(names)
    if J is not None:
        near = (np.linalg.norm(P - J["hump"], axis=-1) < 0.5) | (np.linalg.norm(P - J["head"], axis=-1) < 0.3)
        for s_ in "lr":                                   # never on the hands or forearms
            near &= np.linalg.norm(P - J[f"hand_{s_}"], axis=-1) > 0.3
    else:
        near = (P[:, 1] > 1.55) & (P[:, 0] < 0.25)
    for i, nm in enumerate(names):
        if nm == "skin" and n[i, 1] > 0.55 and near[i] and nz[i] > 0.5:
            out[i] = "moss"
        elif nm == "skin" and spots[i] > 0.74:
            out[i] = "skin_dark"                          # mottled, toad-like patches
    return out


# ------------------------------------------------------------------ animation
# A grounded, athletic base: feet apart, toes out, knees bent and pushed out.
REST = dict(thigh_l=0.05, knee_l=-0.5, thigh_r=0.32, knee_r=-0.6, stance=0.14, toe_out=0.4,
            arm_l=-0.3, elbow_l=0.45, arm_r=0.35, elbow_r=0.55, club=0.8, lean=0.05, twist=0.0,
            breath=0.0, head_bob=0.0, head_pitch=0.0)


def anim_idle(t):
    b = np.sin(2 * np.pi * t)
    p = dict(REST)
    p.update(breath=b, head_bob=0.015 * b, arm_l=-0.3 + 0.05 * b, arm_r=0.35 + 0.04 * b, club=0.8 + 0.05 * b,
             lean=0.05 + 0.03 * b, knee_l=-0.5 - 0.04 * b, knee_r=-0.6 - 0.04 * b, twist=0.03 * b)
    return p


def anim_walk(t):
    """A heavy in-place walk, hauling the club behind him by the end of the haft.

    Feet are foot targets: a planted foot slides back at a constant speed (the ground
    passing under him), a swinging foot lifts and reaches forward. The free arm swings
    against the legs; the club arm hangs back and the stone scrapes along the ground."""
    S, H, duty = 0.3, 0.2, 0.6                             # half stride, step height, share of the cycle on the ground
    feet = {}
    for side, off, z in (("l", 0.0, -0.33), ("r", 0.5, 0.35)):
        u = (t + off) % 1.0
        if u < duty:                                      # planted: carried back at constant speed
            x, lift = S - 2 * S * u / duty, 0.0
        else:
            v = (u - duty) / (1 - duty)
            x, lift = -S + 2 * S * (3 * v * v - 2 * v ** 3), H * np.sin(np.pi * v)
        feet[side] = (x + 0.02, lift, z)
    ph = 2 * np.pi * t
    b = np.cos(2 * ph)                                    # body bob: low on each contact
    p = dict(REST)
    p.update(pelvis=(0.0, 1.0 + 0.035 * b), feet=feet, toe_out=0.3, lean=0.28 + 0.03 * b, twist=-0.1 * np.sin(ph),
             roll=0.05 * np.sin(ph), head_bob=0.015 * b, head_pitch=0.08, jaw=0.25,
             arm_l=-0.1 + 0.45 * np.sin(ph), elbow_l=0.5 + 0.15 * np.cos(ph),
             drag=dict(hand=(-0.3 + 0.05 * np.sin(ph), -0.02 + 0.03 * b, 0.5), yaw=0.22,
                       head_y=0.17 + 0.03 * max(0.0, np.sin(4 * ph)), dust=t))
    return p


# The smash, keyed on a reference of body mechanics: lift, arch back with the
# club behind the head (roaring), whip the torso forward and down, a deep lunge
# on impact, recover. Grip = near-hand position relative to the pelvis.
L0 = (-0.19, 0.0, -0.37)                                  # rear foot: locked at its idle spot all through
R0 = (0.03, 0.0, 0.37)                                    # front foot's idle spot: planted until the knee comes up
ATTACK = [
    dict(),                                                                       # 0: rest (matches idle)
    dict(pelvis=(-0.04, 1.06), feet=dict(l=L0, r=R0), lean=-0.15, twist=-0.15,
         head_pitch=0.15, grip=(0.35, 0.95, 0.3), wrist=-0.1, club_z=-0.05, jaw=0.3),        # 1: lift the club, feet planted
    dict(pelvis=(-0.12, 0.98), feet=dict(l=L0, r=R0), lean=-0.6, twist=-0.3,
         head_pitch=0.35, grip=(0.02, 1.4, 0.2), wrist=0.0, club_z=-0.1, jaw=1.0),         # 2: weight back, club behind the head
    dict(pelvis=(-0.12, 0.99), feet=dict(l=L0, r=(0.12, 0.2, 0.42)), lean=-0.66, twist=-0.36,
         head_pitch=0.4, grip=(-0.04, 1.4, 0.1), wrist=-0.15, club_z=-0.12, jaw=1.0),      # 3: top: the front knee comes up
    dict(pelvis=(0.05, 0.97), feet=dict(l=L0, r=(0.42, 0.24, 0.52)), lean=-0.05, twist=0.0,
         head_pitch=0.15, grip=(0.55, 0.65, 0.5), wrist=-0.05, club_z=0.05, jaw=1.0),   # 4: downswing: step in, club upright and lagging behind the fists
    dict(pelvis=(0.2, 0.8), feet=dict(l=L0, r=(0.66, 0.0, 0.58)), lean=0.62, twist=-0.3,
         head_pitch=0.3, grip=(0.92, -0.39, 0.45), wrist=1.0, elbow_pole_r=[-0.7, -1.0, 0.35], club_z=0.05, jaw=0.9, impact=True, smear=True),  # 5: stomp + impact lunge
    dict(pelvis=(0.2, 0.8), feet=dict(l=L0, r=(0.66, 0.0, 0.58)), lean=0.6, twist=-0.28,
         head_pitch=0.25, grip=(0.94, -0.42, 0.45), wrist=1.0, elbow_pole_r=[-0.7, -1.0, 0.35], club_z=0.05, jaw=0.6, impact=True),   # 6: hold
    dict(pelvis=(0.06, 1.0), feet=dict(l=L0, r=(0.3, 0.16, 0.44)), lean=0.35, twist=0.12,
         head_pitch=0.0, grip=(0.75, 0.0, 0.25), wrist=0.8, club_z=0.06, jaw=0.15),         # 7: lift and step back to idle
]


def anim_attack(t):
    i = int(round(t * 8)) % 8
    p = dict(REST)
    p.update(ATTACK[i])
    if p.pop("smear", False):                             # arc of club-head positions between the last frame and this one
        a_, b_ = {**REST, **ATTACK[i - 1]}, {**REST, **ATTACK[i]}
        trail = []
        for tb in (0.45, 0.6, 0.72, 0.82, 0.9):
            q = {k: (a_[k] * (1 - tb) + b_[k] * tb if isinstance(a_.get(k), (int, float)) and not isinstance(a_.get(k), bool)
                     else b_[k]) for k in b_}
            q["grip"] = tuple(np.array(a_["grip"]) * (1 - tb) + np.array(b_["grip"]) * tb)
            q.pop("smear", None)
            J = pose(q)
            d = J["club_dir"] / np.linalg.norm(J["club_dir"])
            trail.append(J["hand_r"] + d * 1.05)
        p["smear"] = trail
    return p


ANIMS = {"idle": anim_idle, "walk": anim_walk, "attack": anim_attack}


# ------------------------------------------------------------------ directions
# Eight facings, 45 degrees apart on screen. The camera rig orbits the creature's anchor (between
# the feet), which is the same as turning the creature: the light is defined in screen
# terms, so it stays at the upper left in every direction, and the anchor stays on the
# same pixel. All eight are rendered (no mirroring), so the club stays in the right hand.
ANCHOR = (-0.05, 0.0)                                     # x, z of the point between the feet
DIRS = ["E", "SE", "S", "SW", "W", "NW", "N", "NE"]      # screen headings, 45 degrees apart on screen


def _screen_heading(yaw):
    """Screen angle (degrees, x right, y up) of the creature's forward (+x) seen from `yaw`."""
    y, p_ = np.radians(yaw), np.radians(CAM.pitch)
    to_cam = np.array([np.sin(y) * np.cos(p_), np.sin(p_), np.cos(y) * np.cos(p_)])
    right = np.cross(-to_cam, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, -to_cam)
    return np.degrees(np.arctan2(up[0], right[0]))


def dir_yaw(d):
    """Camera yaw that shows the creature heading along screen direction DIRS[d].
    The camera foreshortens the ground, so even screen steps need uneven turns."""
    want = -45.0 * d
    ys = np.arange(0.0, 360.0, 0.05)
    err = [abs((_screen_heading(y) - want + 180) % 360 - 180) for y in ys]
    return float(ys[int(np.argmin(err))])


DSIZE = 256                                               # direction cells: same pixel scale, centred on the feet


def cam_for(d=None):
    """The camera for facing DIRS[d]; None = the default three-quarter hero view.

    Direction cells are centred on the anchor (so the anchor sits on the same pixel in
    every facing and the weapon fits whichever way it points) and are wider than the hero
    cell at the same pixel scale."""
    if d is None:
        return CAM
    yaw = dir_yaw(d)
    a = np.radians(yaw - CAM.yaw)
    c, s_ = np.cos(a), np.sin(a)
    dx, dz = CAM.shadow_center[0] - ANCHOR[0], CAM.shadow_center[1] - ANCHOR[1]
    sx, sz = ANCHOR[0] + dx * c + dz * s_, ANCHOR[1] - dx * s_ + dz * c   # the shadow's window turns with him
    return replace(CAM, yaw=yaw, target=(ANCHOR[0], 1.3, ANCHOR[1]), ext=CAM.ext * DSIZE / SIZE,
                   shadow_center=(sx, sz), shadow_radius=CAM.shadow_radius + 0.4)


def frame(anim="idle", t=0.0, pal=None, direction=None):
    pal = pal or palette()
    J = pose(ANIMS[anim](t))
    size = SIZE if direction is None else DSIZE
    res = render(build_model(J), MATERIALS, size, SS, cam_for(direction),
                 rules=lambda P, n, nm: moss_rule(P, n, nm, J))
    return to_doc(res, MATERIALS, pal, size, SS, dither=0.16)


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


# ------------------------------------------------------------------ eight-direction sets
def _render_dir_frame(anim, i, d, cache):
    path = cache / f"{anim}_{DIRS[d]}_{i}.npz"
    if not path.exists():                                 # resumable: each frame is cached once rendered
        doc = frame(anim, i / 8, palette(RAMPS), direction=d)
        sh = doc.layers.get("shadow")
        np.savez_compressed(path, body=doc.layers["body"], shadow=sh if sh is not None else np.zeros_like(doc.layers["body"]))
    z = np.load(path)
    return z["body"], z["shadow"]


def _rgba_layers(body, shadow, pal, shadow_alpha=110):
    lut = np.array([(0, 0, 0)] + list(pal.colors[1:]), np.uint8)
    rgba = np.zeros(body.shape + (4,), np.uint8)
    rgba[shadow > 0] = (12, 10, 18, shadow_alpha)
    rgba[body > 0, :3] = lut[body[body > 0]]
    rgba[body > 0, 3] = 255
    return rgba


def directions(outdir, workers=2, cache=None):
    """Render idle, walk and attack in all eight directions (256 px cells) and write
    per-variant sheets (rows = directions) and compass GIFs. Slow: about 45 s a frame."""
    import os
    from PIL import Image, ImageDraw
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(cache or Path(__file__).resolve().parents[1] / "evals" / "cache" / "marsh_troll_dirs")
    cache.mkdir(parents=True, exist_ok=True)
    jobs = [(a, i, d) for a in ANIMS for d in range(8) for i in range(8)]
    pids = []
    for k in range(workers):                              # plain fork: each worker fills the cache
        pid = os.fork()
        if pid == 0:
            for (a, i, d) in jobs[k::workers]:
                _render_dir_frame(a, i, d, cache)
            os._exit(0)
        pids.append(pid)
    for pid in pids:
        os.waitpid(pid, 0)
    layers = {(a, i, d): _render_dir_frame(a, i, d, cache) for (a, i, d) in jobs}
    edge = [(a, i, DIRS[d]) for (a, i, d), (b, s_) in layers.items()
            if (b[0] | b[-1]).any() or (b[:, 0] | b[:, -1]).any()]
    if edge:
        print("frames touching the cell edge:", edge)
    pals = {"base": palette(RAMPS), "frost": palette(FROST)}
    S = DSIZE
    durations = {"idle": 110, "walk": 110, "attack": [110, 120, 140, 180, 70, 70, 200, 140]}
    ring = {"N": (1, 0), "NE": (2, 0), "E": (2, 1), "SE": (2, 2), "S": (1, 2), "SW": (0, 2), "W": (0, 1), "NW": (0, 0)}
    for vname, pal in pals.items():
        for a in ANIMS:
            sheet = Image.new("RGBA", (S * 8, S * 8), (0, 0, 0, 0))
            for d in range(8):
                for i in range(8):
                    sheet.paste(Image.fromarray(_rgba_layers(*layers[(a, i, d)], pal), "RGBA"), (i * S, d * S))
            sheet.save(out / f"{vname}_dirs_{a}.png")
            frames = []                                   # compass: the eight facings around the centre
            for i in range(8):
                img = Image.new("RGBA", (S * 3, S * 3), (58, 72, 52, 255))
                for d in range(8):
                    cx, cy = ring[DIRS[d]]
                    im = Image.fromarray(_rgba_layers(*layers[(a, i, d)], pal), "RGBA")
                    img.alpha_composite(im, (cx * S, cy * S))
                ImageDraw.Draw(img).text((S + S // 2 - 30, S + S // 2 - 6), f"{a} x 8", fill=(220, 220, 200))
                frames.append(img.convert("RGB"))
            frames[0].save(out / f"{vname}_compass_{a}.gif", save_all=True, append_images=frames[1:],
                           duration=durations[a], loop=0)
    print("directions ->", out)


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "directions":
        directions(sys.argv[2])

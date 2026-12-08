"""Wayfarer: an original human hero in the pre-rendered isometric RPG style.

Human scale (about 1.8 tall, some 85 px on screen), realistic proportions, a
painted pre-rendered look: a steep three-quarter camera, light from the upper
left, a soft round shadow and earthy, desaturated ramps. The hero is a
sellsword in a chain hauberk under a teal surcoat, with steel pauldrons, a red
cloak, a longsword and a round shield. Everything about him is original.

Animations (8 frames each): idle, walk (in place, foot targets) and attack (a
one-handed overhead slash with the shield held in guard). The sword is driven by
the wrist and held in a rigid grip (`pixelforge.rig`), and planted feet never slide.
"""
from pathlib import Path

import numpy as np

from pixelforge import Doc, Palette
from pixelforge.rig import DIRS, direction_camera, fist_frame, hand, ik, rotate, walk_feet, weapon_dir
from pixelforge.sculpt import Camera, Material, Model, frame_from, render, rot, to_doc, vnoise

BRIEF = {
    "title": "Wayfarer (pre-rendered isometric RPG hero, animated)",
    "size": "144x144 sprite frames",
    "style": "pre-rendered painted look at human scale: steep three-quarter view, light from the upper left, "
             "soft round shadow, earthy desaturated ramps",
    "setting": "an original human sellsword: chain hauberk, teal surcoat, steel pauldrons, red cloak, "
               "longsword and round shield; plus a palette variant",
}
SIZE, SS = 144, 4
CAM = Camera(yaw=60, pitch=34, target=(0.0, 1.14, 0.0), ext=1.5, shadow_center=(0.0, 0.0), shadow_radius=0.42,
             contrast=1.12, fill_strength=0.32)
ANCHOR = (0.0, 0.0)

RAMPS = {
    "skin": dict(hue=55, n=7, light=(0.38, 0.88), chroma=0.07, shift_dark=25),
    "hair": dict(hue=45, n=5, light=(0.2, 0.62), chroma=0.1, shift_dark=15),
    "mail": dict(hue=235, n=6, light=(0.24, 0.86), chroma=0.02),
    "steel": dict(hue=230, n=7, light=(0.18, 0.95), chroma=0.025),
    "leather": dict(hue=40, n=7, light=(0.2, 0.68), chroma=0.09, shift_dark=15),
    "cloth": dict(hue=190, n=8, light=(0.26, 0.72), chroma=0.05, shift_dark=30),     # surcoat: a muted slate teal
    "cloak": dict(hue=30, n=8, light=(0.2, 0.62), chroma=0.11, shift_dark=20),
    "trouser": dict(hue=45, n=6, light=(0.22, 0.56), chroma=0.05),
    "gold": dict(hue=85, n=5, light=(0.35, 0.9), chroma=0.11),
    "wood": dict(hue=60, n=5, light=(0.3, 0.7), chroma=0.07),
    "eye": dict(hue=40, n=2, light=(0.2, 0.36), chroma=0.04),
    "shadow": dict(hue=260, n=2, light=(0.08, 0.2), chroma=0.02),
    "grass": dict(hue=125, n=6, light=(0.22, 0.6), chroma=0.08, shift_dark=20),
    "dirt": dict(hue=60, n=5, light=(0.22, 0.58), chroma=0.05),
    "smear": dict(hue=220, n=3, light=(0.7, 0.97), chroma=0.03),
    "ring": dict(hue=145, n=2, light=(0.55, 0.72), chroma=0.2),
}
# a palette variant: a templar in white and gold with a deep blue cloak
TEMPLAR = {**RAMPS,
           "cloth": dict(hue=240, n=8, light=(0.5, 0.98), chroma=0.02),     # near-white, cool shadows
           "cloak": dict(hue=255, n=8, light=(0.15, 0.55), chroma=0.1, shift_dark=20),
           "hair": dict(hue=70, n=5, light=(0.4, 0.88), chroma=0.07),
           "leather": dict(hue=35, n=7, light=(0.14, 0.52), chroma=0.07)}

MATERIALS = {
    "skin": Material("skin", gain=1.0, bias=0.04, spec=0.2, shine=12, bump=0.05, bump_freq=30),
    "lips": Material("skin", gain=0.8, bias=-0.1),
    "hair": Material("hair", gain=1.0, spec=0.35, shine=16, bump=0.6, bump_freq=60),
    "mail": Material("mail", gain=0.9, bias=-0.02, spec=0.9, shine=22, bump=0.9, bump_freq=110),
    "mail_dark": Material("mail", gain=0.7, bias=-0.18, spec=0.4, shine=18),
    "steel": Material("steel", gain=0.9, bias=0.0, spec=1.4, shine=30),
    "leather": Material("leather", gain=0.95, spec=0.15, shine=10, bump=0.25, bump_freq=40),
    "glove": Material("leather", gain=1.05, bias=0.1, spec=0.2, shine=10),
    "cloth": Material("cloth", gain=1.0, spec=0.05, bump=0.55, bump_freq=34),
    "cloak": Material("cloak", gain=1.0, spec=0.05, bump=0.35, bump_freq=26),
    "trouser": Material("trouser", gain=1.0, spec=0.05, bump=0.2, bump_freq=40),
    "blade": Material("steel", gain=0.72, bias=0.16, spec=1.6, shine=26),
    "gold": Material("gold", gain=0.95, bias=0.0, spec=1.2, shine=24),
    "wood": Material("wood", gain=0.95, spec=0.05, bump=0.5, bump_freq=30),
    "eye": Material("eye", gain=0.6, bias=-0.2),
    "smear": Material("smear", gain=0.5, bias=0.35),
}


def palette(spec=RAMPS):
    return Palette.generated(spec)


# ------------------------------------------------------------------ pose
REST = dict(pelvis=(0.0, 0.96), feet=dict(l=(-0.06, 0.0, -0.13), r=(0.05, 0.0, 0.14)), lean=0.02, twist=0.0,
            roll=0.0, head_yaw=0.0, head_pitch=0.0, breath=0.0,
            sword=dict(grip=(0.2, -0.1, 0.27), wrist=0.78, normal=(0.0, 0.25, 1.0), pole=(-0.4, -0.6, 0.6)),
            shield=dict(hand=(0.06, -0.08, -0.3), pole=(-0.5, -0.5, -0.6), face=(1.0, 0.0, -0.55)),
            cloak=0.0)

SHIELD_R, SHIELD_STANDOFF = 0.29, 0.115                   # disc radius; forearm + fist clearance behind it
THIGH, SHIN, ANKLE_Y = 0.49, 0.48, 0.075
LEG_EXTRA = 0.06                                          # pelvis keys were set for shorter legs
UPPER, FORE = 0.3, 0.28


def pose(p):
    """Joints from intents: pelvis and foot targets (legs by IK), lean/twist/roll, head,
    a sword grip point + wrist angle (right arm by IK), a shield hand point (left arm by IK)."""
    J = {}
    px, py = p["pelvis"]
    pelvis = np.array([px, py + LEG_EXTRA, 0.0], np.float32)
    lean, twist, roll = p.get("lean", 0.0), p.get("twist", 0.0), p.get("roll", 0.0)
    Rp = rot(yaw=0.5 * twist)
    for side, z in (("l", -0.1), ("r", 0.1)):
        hip = pelvis + Rp @ np.array([0.0, -0.04, z], np.float32)
        fx, lift, fz = p["feet"][side]
        target = np.array([fx, ANKLE_Y + lift, fz], np.float32)
        knee, ankle = ik(hip, target, THIGH, SHIN, pole=[1.0, 0.0, 0.25 * np.sign(z)])
        J[f"hip_{side}"], J[f"knee_{side}"], J[f"ankle_{side}"] = hip, knee, ankle
        J[f"foot_pitch_{side}"] = -1.4 * lift
        J[f"toe_{side}"] = 0.18 * (1 if side == "l" else -1)
    J["pelvis"] = pelvis
    R = rot(yaw=twist) @ rot(pitch=-lean) @ rot(roll=roll)
    J["R"] = R
    b = p.get("breath", 0.0)
    J["chest"] = pelvis + R @ np.array([0.0, 0.39 + 0.006 * b, 0], np.float32)
    J["neck"] = pelvis + R @ np.array([0.01, 0.62, 0], np.float32)
    Rh = R @ rot(yaw=p.get("head_yaw", 0.0)) @ rot(pitch=-p.get("head_pitch", 0.0) + 0.6 * p.get("lean", 0.0))   # head stays up when he leans
    J["Rh"] = Rh
    J["head"] = J["neck"] + Rh @ np.array([0.02, 0.15, 0], np.float32)
    for side, z in (("l", -0.185), ("r", 0.185)):
        J[f"shoulder_{side}"] = pelvis + R @ np.array([-0.01, 0.545 + 0.004 * b, z], np.float32)
    # sword arm: grip point by IK, blade from the wrist
    sw = p["sword"]
    g = pelvis + np.asarray(sw["grip"], np.float32)
    J["elbow_r"], J["hand_r"] = ik(J["shoulder_r"], g, UPPER, FORE, pole=sw.get("pole", (-0.4, -0.6, 0.6)))
    n_sw = np.asarray(sw.get("normal", (0, 0, 1)), np.float32)
    J["sword_normal"] = n_sw / np.linalg.norm(n_sw)
    J["sword_dir"] = weapon_dir(J["hand_r"], J["elbow_r"], sw["wrist"], J["sword_normal"])
    # shield arm
    sh = p["shield"]
    J["elbow_l"], J["hand_l"] = ik(J["shoulder_l"], pelvis + np.asarray(sh["hand"], np.float32), UPPER, FORE,
                                   pole=sh.get("pole", (-0.5, -0.5, -0.6)))
    face = np.asarray(sh.get("face", (0.5, 0, -1)), np.float32)
    fa_l = J["hand_l"] - J["elbow_l"]
    fa_l = fa_l / np.linalg.norm(fa_l)
    face = face - fa_l * float(face @ fa_l)               # strapped on: the forearm lies flat behind the disc
    J["shield_face"] = face / np.linalg.norm(face)
    J["shield_center"] = (J["elbow_l"] + J["hand_l"]) / 2 + J["shield_face"] * SHIELD_STANDOFF
    J["cloak"] = p.get("cloak", 0.0)
    J["cloak_pts"] = _cloak_hang(J)
    J["smear"] = p.get("smear")
    return J


CLOAK_THICK, CLOAK_N = 0.06, 9


def _leg_samples(J):
    """(point, radius) samples of what the cloak must clear: the torso, the thighs with the
    surcoat flaps, the shins and the boots."""
    out = []
    for s in "lr":
        hip, knee, ank = J[f"hip_{s}"], J[f"knee_{s}"], J[f"ankle_{s}"]
        for t in np.linspace(0, 1, 6):
            out.append((hip + (knee - hip) * t, 0.12 if t < 0.6 else 0.085))   # thigh + surcoat flap
            out.append((knee + (ank - knee) * t, 0.065))
    lo = J["pelvis"] + J["R"] @ np.array([0, 0.1, 0], np.float32)  # the torso: hauberk, surcoat and belt
    for t in np.linspace(0, 1, 6):
        out.append((lo + (J["chest"] - lo) * t, 0.15))
    return out


def cloak_width(i):
    return 0.21 + 0.01 * i


def _cloak_hang(J):
    """The cloak's spine from the shoulders down. It hangs straight down behind the back,
    swinging back with motion, and is pushed back wherever a leg or the surcoat would poke
    through it. Below the deepest push it keeps flowing out (it drapes over the leg)."""
    R = J["R"]
    back = R @ np.array([-1, 0, 0], np.float32)
    back_h = np.array([back[0], 0, back[2]], np.float32)
    back_h /= np.linalg.norm(back_h) + 1e-9
    rgt = R @ np.array([0, 0, 1], np.float32)
    top = (J["shoulder_l"] + J["shoulder_r"]) / 2 + back * 0.1 + np.array([0, 0.02, 0], np.float32)
    sway = J.get("cloak", 0.0)
    legs = _leg_samples(J)
    pts, reach = [], 0.0
    for i, f in enumerate(np.linspace(0, 1, CLOAK_N)):
        p_ = top + np.array([0, -1.05 * f, 0], np.float32) + back_h * (0.06 * f + sway * 0.25 * f * f)
        d = float((p_ - top) @ back_h)
        for q, r in legs:
            if abs(q[1] - p_[1]) < 0.14 and abs(float((q - p_) @ rgt)) < cloak_width(min(i, CLOAK_N - 2)):
                d = max(d, float((q - top) @ back_h) + r + CLOAK_THICK + 0.03)
        reach = max(reach * 0.97, d)                      # once pushed out, the hem flows from there
        pts.append(p_ + back_h * (reach - float((p_ - top) @ back_h)))
    return pts


# ------------------------------------------------------------------ model
def _seg(m, a, b, r1, r2, mat, k=0.03):
    m.capsule(a, b, r1, r2, mat, k=k)


def build_model(J):
    m = Model()
    R, pel = J["R"], J["pelvis"]
    fwd = R @ np.array([1, 0, 0], np.float32)
    back = -fwd
    rgt = R @ np.array([0, 0, 1], np.float32)
    # ---- legs: trousers, steel knee cops, tall boots
    for s in "lr":
        hip, knee, ank = J[f"hip_{s}"], J[f"knee_{s}"], J[f"ankle_{s}"]
        th = (knee - hip) / np.linalg.norm(knee - hip)
        sn = (ank - knee) / np.linalg.norm(ank - knee)
        m.at(bone=f"thigh_{s}", part="body")
        _seg(m, hip, knee, 0.085, 0.062, "trouser", k=0.04)
        m.at(bone=f"shin_{s}")
        m.ellipsoid(knee + np.cross(th, [0, 0, 1]).astype(np.float32) * -0.035 + th * 0.01, (0.05, 0.055, 0.05),
                    "steel", k=0.0)                                                          # knee cop
        _seg(m, knee + sn * 0.06, ank, 0.058, 0.05, "leather", k=0.02)                    # boot shaft
        m.capsule(knee + sn * 0.06, knee + sn * 0.08, 0.066, None, "leather", k=0.0)     # turned-down cuff
        Ry = rot(yaw=J[f"toe_{s}"]) @ rot(pitch=J.get(f"foot_pitch_{s}", 0.0))
        m.at(bone=f"foot_{s}")
        m.ellipsoid(ank + Ry @ np.array([0.06, -0.035, 0], np.float32), (0.13, 0.045, 0.055), "leather", k=0.02, R=Ry)
    # ---- surcoat skirt: two flaps that follow the thighs, split front and back
    m.at(bone="pelvis", part="body")
    for s in "lr":
        hip, knee = J[f"hip_{s}"], J[f"knee_{s}"]
        th = (knee - hip) / np.linalg.norm(knee - hip)
        mid = hip + (knee - hip) * 0.55
        Fr = frame_from(th)
        m.ellipsoid(hip + (knee - hip) * 0.35 + fwd * 0.01, (0.2, 0.1, 0.11), "cloth", k=0.02, R=Fr)
        m.ellipsoid(hip + (knee - hip) * 0.55 + fwd * 0.01, (0.025, 0.098, 0.108), "gold", k=0.0, R=Fr)   # gold hem
        m.ellipsoid(hip + (knee - hip) * 0.45, (0.2, 0.09, 0.1), "mail", k=0.02, R=Fr)      # mail skirt showing below it
    # ---- torso: hauberk, surcoat, belt
    ch = J["chest"]
    m.at(bone="spine")
    m.ellipsoid(pel + R @ np.array([0, 0.12, 0], np.float32), (0.13, 0.14, 0.17), "mail", k=0.06, R=R)
    m.ellipsoid(ch, (0.125, 0.22, 0.165), "mail", k=0.07, R=R)
    m.ellipsoid(ch + fwd * 0.03 + R @ np.array([0, -0.04, 0], np.float32), (0.115, 0.25, 0.152), "cloth", k=0.03, R=R)
    m.ellipsoid(ch + back * 0.035 + R @ np.array([0, -0.04, 0], np.float32), (0.105, 0.24, 0.148), "cloth", k=0.03, R=R)
    m.ellipsoid(pel + R @ np.array([0, 0.1, 0], np.float32), (0.135, 0.03, 0.18), "leather", k=0.0, R=R)   # belt
    m.ellipsoid(pel + R @ np.array([0.13, 0.1, 0.0], np.float32), (0.015, 0.025, 0.03), "gold", k=0.0, R=R)  # buckle
    m.ellipsoid(pel + R @ np.array([0.02, 0.04, 0.17], np.float32), (0.05, 0.05, 0.03), "leather", k=0.01, R=R)  # pouch
    # emblem on the chest: a pale star (two crossed bars)
    for a in (0.0, np.pi / 2):
        Re = R @ rot(roll=a)
        m.ellipsoid(ch + fwd * 0.125 + R @ np.array([0, 0.02, 0], np.float32), (0.012, 0.05, 0.012), "gold", k=0.0,
                    R=Re)
    # ---- cloak: hangs from the shoulders down the back, swaying with motion
    m.at(bone="spine", part="body")
    top = (J["shoulder_l"] + J["shoulder_r"]) / 2 + back * 0.1 + np.array([0, 0.02, 0], np.float32)
    pts = J["cloak_pts"]
    for i in range(CLOAK_N - 1):
        a, b_ = pts[i], pts[i + 1]
        mid = (a + b_) / 2
        dv = (b_ - a) / np.linalg.norm(b_ - a)
        Fr = np.stack([dv, np.cross(rgt, dv), rgt], 1).astype(np.float32)
        Fr[:, 1] /= np.linalg.norm(Fr[:, 1]) + 1e-9
        m.ellipsoid(mid, (0.1, CLOAK_THICK, cloak_width(i)), "cloak", k=0.07, R=Fr)   # draped: depth as well as width
    m.ellipsoid(top + fwd * 0.02 - np.array([0, 0.02, 0], np.float32), (0.08, 0.035, 0.22), "cloak", k=0.04, R=R)  # collar of the cloak
    # ---- neck and head
    hd, Rh = J["head"], J["Rh"]
    H = lambda o: hd + Rh @ np.asarray(o, np.float32)
    m.at(bone="neck")
    _seg(m, J["neck"] - R @ np.array([0, 0.03, 0], np.float32), H([-0.01, -0.07, 0]), 0.045, 0.042, "skin", k=0.02)
    m.capsule(J["neck"] - R @ np.array([0, 0.02, 0], np.float32), J["neck"] + R @ np.array([0, 0.01, 0], np.float32),
              0.07, None, "mail", k=0.02)                                                     # mail collar
    m.at(bone="head")
    m.ellipsoid(hd, (0.097, 0.116, 0.086), "skin", k=0.02, R=Rh)
    m.ellipsoid(H([0.045, -0.06, 0]), (0.055, 0.045, 0.06), "skin", k=0.03, R=Rh)          # jaw
    m.ellipsoid(H([0.105, -0.005, 0]), (0.02, 0.03, 0.018), "skin", k=0.01, R=Rh)           # nose
    m.ellipsoid(H([0.075, -0.095, 0]), (0.036, 0.03, 0.058), "hair", k=0.02, R=Rh)          # short beard on the chin
    for z in (-1, 1):
        m.ellipsoid(H([0.03, -0.06, 0.075 * z]), (0.04, 0.045, 0.02), "hair", k=0.02, R=Rh)   # beard along the jaw
    m.ellipsoid(H([0.08, -0.035, 0]), (0.012, 0.008, 0.03), "hair", k=0.0, R=Rh)            # moustache
    for z in (-1, 1):
        m.ellipsoid(H([0.0, 0.0, 0.088 * z]), (0.02, 0.03, 0.012), "skin", k=0.01, R=Rh)    # ears
    m.ellipsoid(H([-0.02, 0.065, 0]), (0.1, 0.08, 0.104), "hair", k=0.02, R=Rh)             # hair cap, swept back off the brow
    m.ellipsoid(H([-0.075, -0.01, 0]), (0.05, 0.09, 0.085), "hair", k=0.02, R=Rh)           # back of the head
    _seg(m, H([-0.09, -0.02, 0]), H([-0.14, -0.16, 0]), 0.03, 0.018, "hair", k=0.02)         # tied tail
    # ---- arms: steel pauldrons, mail sleeves, leather bracers, gloves
    for s_ in "lr":
        shd, el, hn = J[f"shoulder_{s_}"], J[f"elbow_{s_}"], J[f"hand_{s_}"]
        up_dir = (el - shd) / (np.linalg.norm(el - shd) + 1e-9)
        fa = (hn - el) / (np.linalg.norm(hn - el) + 1e-9)
        sg = 1 if s_ == "r" else -1
        m.at(bone=f"upperarm_{s_}", part="body")
        _seg(m, shd, el, 0.058, 0.048, "mail", k=0.03)
        for li, (o, rr) in enumerate(((0.0, (0.064, 0.03, 0.055)), (0.04, (0.058, 0.026, 0.051)), (0.075, (0.052, 0.022, 0.047)))):
            m.ellipsoid(shd + up_dir * o + np.array([0, 0.012, 0], np.float32), rr,
                        "steel", k=0.0, R=R @ rot(roll=-0.35 * sg))                          # pauldron lames
        m.at(bone=f"forearm_{s_}")
        _seg(m, el, hn - fa * 0.05, 0.046, 0.036, "leather", k=0.03)                          # bracer
        m.capsule(el + fa * 0.05, el + fa * 0.07, 0.05, None, "gold", k=0.0)                    # bracer rim
        if s_ == "r":
            d = J["sword_dir"]
            out, kn = fist_frame(d, J["sword_normal"], 1.0)      # rigid: knuckles toward the leading edge
            m.at(bone="hand_r", part="fist_r")
            hand(m, hn, fa, d, out_dir=out, mat="glove", knuckle_dir=kn, scale=0.42, nail=None)
        else:
            m.at(bone="hand_l", part="fist_l")
            hand(m, hn, fa, J["shield_face"] * 0 + np.cross(fa, J["shield_face"]), out_dir=-J["shield_face"],
                 mat="glove", scale=0.42, nail=None)
    # ---- longsword: grip, pommel, crossguard, fuller-less blade
    hn, d = J["hand_r"], J["sword_dir"]
    nrm = np.cross(d, J["sword_normal"])
    nrm = nrm / (np.linalg.norm(nrm) + 1e-9)                 # the direction the blade moves in the swing: the edge leads
    m.at(bone="hand_r", part="weapon")
    _seg(m, hn - d * 0.06, hn + d * 0.07, 0.018, 0.018, "leather", k=0.0)
    m.sphere(hn - d * 0.08, 0.026, "gold")
    cg = hn + d * 0.085
    m.capsule(cg + nrm * 0.1, cg - nrm * 0.1, 0.016, None, "gold", k=0.0)                    # crossguard, in line with the edges
    Fb = np.stack([d, nrm, np.cross(d, nrm)], 1).astype(np.float32)
    m.ellipsoid(cg + d * 0.36, (0.37, 0.04, 0.012), "blade", k=0.0, R=Fb)                   # blade: edges in the swing
    # plane, flats facing along the swing normal, so the cut leads with the edge
    # ---- shield on the left forearm: wooden disc, steel rim and boss, painted band
    el, hn = J["elbow_l"], J["hand_l"]
    face = J["shield_face"]
    c = J["shield_center"]
    Fs = frame_from(face)
    m.at(bone="forearm_l", part="shield")
    m.ellipsoid(c - face * 0.01, (0.018, SHIELD_R, SHIELD_R), "steel", k=0.0, R=Fs)                 # rim (shows round the edge)
    m.ellipsoid(c, (0.026, 0.27, 0.27), "wood", k=0.0, R=Fs)
    m.sphere(c + face * 0.02, 0.055, "gold")                                                  # boss
    for a in (np.pi / 4, -np.pi / 4):
        m.ellipsoid(c + face * 0.022, (0.006, 0.26, 0.035), "cloth", k=0.0, R=Fs @ rot(roll=a))   # painted saltire
    # ---- slash smear
    if J.get("smear") is not None:
        m.at(bone="", part="fx")
        pts = J["smear"]
        for k_ in range(len(pts) - 1):
            r0 = 0.022 * (k_ + 1) / len(pts) + 0.006
            m.capsule(pts[k_], pts[k_ + 1], r0, r0 + 0.004, "smear", k=0.01)
    return m


# ------------------------------------------------------------------ animation
def anim_idle(t):
    b = np.sin(2 * np.pi * t)
    p = dict(REST)
    p.update(breath=2.5 * b, lean=0.02 + 0.015 * b, cloak=0.06 * b, roll=0.02 * np.sin(2 * np.pi * t + 1.0),
             pelvis=(0.0, 0.96 + 0.006 * b), head_yaw=0.06 * np.sin(2 * np.pi * t + 2.0),
             sword=dict(REST["sword"], grip=(0.2, -0.1 + 0.006 * b, 0.27), wrist=0.78 + 0.03 * b),
             shield=dict(REST["shield"], hand=(0.06, -0.08 + 0.006 * b, -0.3)))
    return p


def anim_walk(t):
    ph = 2 * np.pi * t
    c2 = np.cos(2 * ph)
    p = dict(REST)
    p.update(pelvis=(0.0, 0.93 + 0.035 * c2), feet=walk_feet(t, 0.33, 0.17, 0.58, (("l", 0.0, -0.11), ("r", 0.5, 0.12))),
             lean=0.08, twist=-0.18 * np.sin(ph), roll=0.04 * np.sin(ph), breath=0.0, cloak=0.45 + 0.12 * np.cos(2 * ph - 0.8),
             sword=dict(REST["sword"], grip=(0.1 + 0.22 * np.sin(ph), -0.1 + 0.04 * max(0.0, np.sin(ph)), 0.27), wrist=1.0),
             shield=dict(REST["shield"], hand=(0.06 - 0.1 * np.sin(ph), -0.05, -0.29)))
    return p


# An overhead slash keyed from body mechanics: guard, chamber the sword over the right
# shoulder (wrist cocked), step in as the torso turns and the blade lags, release
# through the target, follow through low across the body, recover to guard.
L0 = (-0.06, 0.0, -0.13)
R0 = (0.05, 0.0, 0.14)
N_UP = (0.0, -0.5, 0.87)                                   # the cut's plane: high right to low left, edge leading
ATTACK = [
    dict(),                                                                                  # 0: rest
    dict(pelvis=(-0.02, 0.92), feet=dict(l=L0, r=R0), lean=0.05, twist=0.25,
         sword=dict(grip=(0.3, 0.55, 0.3), wrist=0.25, normal=N_UP, pole=(0.2, -0.8, 0.6)),
         shield=dict(hand=(0.3, 0.3, -0.06), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.1, -0.2))),                    # 1: guard up
    dict(pelvis=(-0.06, 0.91), feet=dict(l=L0, r=R0), lean=-0.08, twist=0.45, head_yaw=-0.3,
         sword=dict(grip=(-0.02, 0.84, 0.27), wrist=0.85, normal=N_UP, pole=(0.0, -0.2, 1.0)),
         shield=dict(hand=(0.32, 0.32, -0.06), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.1, -0.2))),                      # 2: chamber over the shoulder
    dict(pelvis=(-0.04, 0.9), feet=dict(l=L0, r=(0.14, 0.12, 0.16)), lean=-0.05, twist=0.35, head_yaw=-0.25,
         sword=dict(grip=(-0.07, 0.88, 0.25), wrist=0.6, normal=N_UP, pole=(0.0, -0.2, 1.0)),
         shield=dict(hand=(0.32, 0.3, -0.06), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.1, -0.2))),                     # 3: apex, front knee up
    dict(pelvis=(0.06, 0.88), feet=dict(l=L0, r=(0.3, 0.06, 0.18)), lean=0.12, twist=0.0, head_yaw=0.0,
         sword=dict(grip=(0.26, 0.76, 0.2), wrist=0.15, normal=N_UP, pole=(-0.2, -0.4, 0.9)),
         shield=dict(hand=(0.32, 0.26, -0.08), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.0, -0.25))),        # 4: step in, blade lagging
    dict(pelvis=(0.12, 0.83), feet=dict(l=L0, r=(0.36, 0.0, 0.2)), lean=0.26, twist=-0.3, head_pitch=0.0,
         sword=dict(grip=(0.42, 0.05, 0.02), wrist=0.9, normal=N_UP, pole=(-0.6, -0.4, 0.8)),
         shield=dict(hand=(0.28, 0.24, -0.1), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.0, -0.3)), smear=True),         # 5: release through
    dict(pelvis=(0.12, 0.83), feet=dict(l=L0, r=(0.36, 0.0, 0.2)), lean=0.26, twist=-0.4, head_pitch=0.0,
         sword=dict(grip=(0.34, -0.12, -0.12), wrist=1.1, normal=N_UP, pole=(-0.6, -0.3, 0.9)),
         shield=dict(hand=(0.24, 0.26, -0.14), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.0, -0.35))),                    # 6: follow through low left
    dict(pelvis=(0.04, 0.92), feet=dict(l=L0, r=(0.16, 0.1, 0.16)), lean=0.12, twist=-0.1,
         sword=dict(grip=(0.28, 0.12, 0.25), wrist=0.7, normal=N_UP, pole=(-0.4, -0.6, 0.6)),
         shield=dict(hand=(0.18, 0.12, -0.22), pole=(-0.3, -0.45, -1.0), face=(1.0, 0.0, -0.45))),                       # 7: recover, step back
]


def _attack_params(i):
    p = dict(REST)
    p.update(ATTACK[i])
    return p


def anim_attack(t):
    i = int(round(t * 8)) % 8
    p = _attack_params(i)
    if p.pop("smear", False) and SMEAR:                       # arc of blade-tip positions from the last key
        a_, b_ = _attack_params(i - 1), _attack_params(i)
        trail = []
        for tb in (0.35, 0.5, 0.64, 0.76, 0.86, 0.94, 1.0):
            q = dict(b_)
            q["pelvis"] = tuple(np.array(a_["pelvis"]) * (1 - tb) + np.array(b_["pelvis"]) * tb)
            for k in ("lean", "twist", "head_yaw", "head_pitch"):
                q[k] = a_.get(k, 0.0) * (1 - tb) + b_.get(k, 0.0) * tb
            q["sword"] = dict(b_["sword"], grip=tuple(np.array(a_["sword"]["grip"]) * (1 - tb)
                                                      + np.array(b_["sword"]["grip"]) * tb),
                              wrist=a_["sword"]["wrist"] * (1 - tb) + b_["sword"]["wrist"] * tb)
            q.pop("smear", None)
            J = pose(q)
            trail.append(J["hand_r"] + J["sword_dir"] * 0.75)
        p["smear"] = trail
    return p


SMEAR = False                                             # this style shows motion through the pose alone


ANIMS = {"idle": anim_idle, "walk": anim_walk, "attack": anim_attack}


def frame(anim="idle", t=0.0, pal=None, direction=None):
    pal = pal or palette()
    J = pose(ANIMS[anim](t))
    cam = CAM if direction is None else direction_camera(CAM, direction, ANCHOR)
    res = render(build_model(J), MATERIALS, SIZE, SS, cam, rules=mail_rule)
    return to_doc(res, MATERIALS, pal, SIZE, SS, dither=0.1, edge_dark=0)   # pre-rendered: no outline


PX = 2 * 1.5 / 144                                        # one screen pixel in model units


def mail_rule(P, n, names):
    """Chainmail reads at sprite size as a fine ring pattern: a 3-D checker at about a
    pixel per cell, so every mail pixel alternates bright ring / dark gap."""
    q = np.floor(P / (PX * 1.1)).astype(np.int64).sum(-1) % 2
    return [("mail_dark" if nm == "mail" and q[i] else nm) for i, nm in enumerate(names)]


def build():
    return frame("idle", 0.0)


# ------------------------------------------------------------------ outputs
def _rgba(doc, pal, shadow_alpha=165):
    """Sprite RGBA: a soft, semi-transparent ground shadow (no dithered checker) and a
    translucent motion smear, as pre-rendered games composite them."""
    from PIL import Image, ImageFilter
    lut = np.array([(0, 0, 0)] + list(pal.colors[1:]), np.uint8)
    body = doc.layers["body"]
    rgba = np.zeros(body.shape + (4,), np.uint8)
    st = getattr(doc, "shadow_strength", None)
    if st is not None:
        a = np.clip((st - 0.15) / 0.4, 0, 1) * 255
        a = np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255
        rgba[..., :3] = (14, 12, 20)
        rgba[..., 3] = (a * shadow_alpha).astype(np.uint8)
    rgba[body > 0, :3] = lut[body[body > 0]]
    rgba[body > 0, 3] = 255
    smear = np.isin(body, [pal.c(f"smear:{k}") for k in range(len(pal.ramps["smear"]))]) & (body > 0)
    rgba[smear, 3] = 95
    return rgba


def _ground(w, h, pal, seed=5):
    """A trodden dirt clearing with grass at the edges (original, generic): soft,
    painterly value variation at two scales instead of per-pixel speckle."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    P = lambda sx, sy, z: np.stack([xx * sx, yy * sy, np.full_like(xx, z)], -1).reshape(-1, 3)
    big = (vnoise(P(0.02, 0.03, 0.0), 1.0) * 0.65 + vnoise(P(0.06, 0.09, 3.0), 1.0) * 0.35).reshape(h, w)
    mid = (vnoise(P(0.12, 0.18, 7.0), 1.0) * 0.6 + vnoise(P(0.35, 0.5, 11.0), 1.0) * 0.4).reshape(h, w)
    edge = np.abs(xx - w / 2) / w + np.abs(yy - h * 0.55) / h * 0.6
    gv = big + 0.55 * edge - 0.45
    rng = np.random.default_rng(seed)
    jitter = rng.random((h, w)) * 0.12
    grass = gv + jitter * 0.5 > 0.3
    lut = np.array([(0, 0, 0)] + list(pal.colors[1:]), np.uint8)
    img = np.zeros((h, w, 3), np.uint8)
    for mask, ramp, lo, hi in ((~grass, "dirt", 0, 4), (grass, "grass", 1, 5)):
        lev = np.clip(np.floor(lo + (mid * 0.85 + jitter) * (hi - lo)), lo, hi - 1).astype(int)
        for L in range(lo, hi):
            img[mask & (lev == L)] = lut[pal.c(f"{ramp}:{L}")]
    for _ in range(70):                                   # pebbles: a lit top and a dark underside
        x, y = int(rng.integers(1, w - 2)), int(rng.integers(1, h - 2))
        if not grass[y, x]:
            img[y, x] = lut[pal.c("dirt:4")]
            img[y + 1, x] = lut[pal.c("dirt:0")]
    return img


def _ring(img, cx, cy, rx, ry, color):
    from PIL import ImageDraw, Image
    im = Image.fromarray(img)
    ImageDraw.Draw(im).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=color, width=2)
    return np.array(im)


def extra(outdir):
    from PIL import Image
    out = Path(outdir)
    pals = {"base": palette(RAMPS), "templar": palette(TEMPLAR)}
    docs = {(a, i): frame(a, i / 8, pals["base"]) for a in ANIMS for i in range(8)}
    scale = 3
    for vname, pal in pals.items():
        sheet = Image.new("RGBA", (SIZE * 8, SIZE * 3), (0, 0, 0, 0))
        for r, a in enumerate(ANIMS):
            frames = []
            for i in range(8):
                im = Image.fromarray(_rgba(docs[(a, i)], pal), "RGBA")
                sheet.paste(im, (i * SIZE, r * SIZE))
                bg = Image.new("RGBA", im.size, (84, 74, 58, 255))
                bg.alpha_composite(im)
                frames.append(bg.convert("RGB").resize((SIZE * scale, SIZE * scale), Image.NEAREST))
            frames[0].save(out / f"{vname}_{a}.gif", save_all=True, append_images=frames[1:],
                           duration=110 if a != "attack" else [110, 120, 150, 140, 70, 70, 180, 130], loop=0)
        sheet.save(out / f"{vname}_sheet.png")
    # party preview: both variants on a dirt clearing with selection rings
    W, H = 320, 200
    pal = pals["base"]
    ground = _ground(W, H, pal)
    ring_c = tuple(int(v) for v in pal.colors[pal.c("ring:1")])
    seq = [("idle", i) for i in range(8)] + [("attack", i) for i in range(8)] + [("walk", i) for i in range(8)]
    frames = []
    for (a, i) in seq:
        img = ground.copy()
        for x0, y0 in ((40, 40), (170, 60)):
            img = _ring(img, x0 + SIZE // 2, y0 + 114, 22, 9, ring_c)
        im0 = Image.fromarray(img)
        for vname, x0, y0, off in (("base", 40, 40, 0), ("templar", 170, 60, 3)):
            j = (i + off) % 8 if a != "attack" or vname == "templar" else i
            aa = a if vname == "base" else "idle"
            spr = Image.fromarray(_rgba(docs[(aa, j)], pals[vname]), "RGBA")
            im0.paste(spr, (x0, y0), spr)
        frames.append(im0.resize((W * 3, H * 3), Image.NEAREST))
    frames[0].save(out / "party.gif", save_all=True, append_images=frames[1:], duration=110, loop=0)
    frames[12].save(out / "party_still.png")


# ------------------------------------------------------------------ eight directions
def directions(outdir, workers=2, cache=None):
    """Idle, walk and attack in all eight directions (cached, resumable; ~25 s a frame).
    The cell is already centred on the anchor, so direction cells keep the hero cell's size."""
    from pixelforge.directions import edge_frames, render_set, write_outputs
    cache = cache or Path(__file__).resolve().parents[1] / "evals" / "cache" / "wayfarer_dirs"
    docs = render_set(frame, palette(RAMPS), list(ANIMS), cache, workers=workers)
    bad = edge_frames(docs)
    if bad:
        print("frames touching the cell edge:", bad)
    write_outputs(docs, {"base": palette(RAMPS), "templar": palette(TEMPLAR)}, _rgba, outdir, SIZE, list(ANIMS),
                  durations={"attack": [110, 120, 150, 140, 70, 70, 180, 130]}, bg=(84, 74, 58, 255))
    print("directions ->", outdir)


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "directions":
        directions(sys.argv[2])

"""Marsh troll, Blender edition: the same creature and animation, modelled and
rendered in Blender, pre-rendered into pixel art by pixelforge.

The sculpt version (pieces/marsh_troll.py) supplies three things:
  - the model, meshed once at rest with marching cubes;
  - the animation: pose() still solves feet, IK and grips for every frame;
  - materials, palettes, camera and outputs.
Blender supplies the mesh, an armature with dual-quaternion skinning, fists
and club rigidly attached to the hand bones (so the grip can never drift),
and path-traced light: soft sun shadows, ambient occlusion and a shadow
catcher for the ground shadow.

Run: python3 evals/run.py marsh_troll_blender (needs `pip install bpy scikit-image OpenEXR`)."""
import importlib.util
from pathlib import Path

import numpy as np

_spec = importlib.util.spec_from_file_location("marsh_troll", Path(__file__).with_name("marsh_troll.py"))
mt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt)

from pixelforge import blender_bridge as bb
from pixelforge.sculpt import rot, to_doc

BRIEF = dict(mt.BRIEF, title="Marsh troll (Blender model + pixelforge pre-render)")
SIZE, SS = mt.SIZE, mt.SS

PARENT = {"pelvis": None, "spine": "pelvis", "neck": "spine", "head": "neck", "jaw": "head",
          "upperarm_l": "spine", "forearm_l": "upperarm_l", "hand_l": "forearm_l",
          "upperarm_r": "spine", "forearm_r": "upperarm_r", "hand_r": "forearm_r",
          "thigh_l": "pelvis", "shin_l": "thigh_l", "foot_l": "shin_l",
          "thigh_r": "pelvis", "shin_r": "thigh_r", "foot_r": "shin_r"}
ORDER = list(PARENT)


def _n(v):
    v = np.asarray(v, np.float32)
    return v / (np.linalg.norm(v) + 1e-9)


def hand_frame(J, s):
    """The hand bone: for a gripping hand, Y along the haft and Z along the
    swing-plane normal (the grip frame used by mt.hand); otherwise along the forearm."""
    dvec = _n(J["club_dir"])
    lat = J["R"] @ np.array([0, 0, 1.0], np.float32)
    if s == "r" or J.get("grip_l"):
        return J[f"hand_{s}"], dvec, lat
    return J[f"hand_{s}"], J[f"hand_{s}"] - J[f"elbow_{s}"], lat


def bone_frames(J):
    """name -> (head, y_dir, z_ref) in pixelforge coordinates."""
    lat = J["R"] @ np.array([0, 0, 1.0], np.float32)
    lat_p = _n(J["hip_r"] - J["hip_l"])
    Rh = J["Rh"]
    up_h, fwd_h, lat_h = Rh @ np.array([0, 1, 0.0], np.float32), Rh @ np.array([1, 0, 0.0], np.float32), Rh @ np.array([0, 0, 1.0], np.float32)
    jaw_o = J["head"] + Rh @ np.array([0.05, -0.1, 0], np.float32) - up_h * 0.07 * J.get("jaw", 0.0)
    F = {"pelvis": (J["pelvis"], [0, 1, 0], lat_p), "spine": (J["pelvis"], J["chest"] - J["pelvis"], lat),
         "neck": (J["neck"], J["head"] - J["neck"], lat_h), "head": (J["head"], fwd_h, lat_h), "jaw": (jaw_o, fwd_h, lat_h)}
    for s in "lr":
        F[f"upperarm_{s}"] = (J[f"shoulder_{s}"], J[f"elbow_{s}"] - J[f"shoulder_{s}"], lat)
        F[f"forearm_{s}"] = (J[f"elbow_{s}"], J[f"hand_{s}"] - J[f"elbow_{s}"], lat)
        F[f"hand_{s}"] = hand_frame(J, s)
        F[f"thigh_{s}"] = (J[f"hip_{s}"], J[f"knee_{s}"] - J[f"hip_{s}"], lat_p)
        F[f"shin_{s}"] = (J[f"knee_{s}"], J[f"ankle_{s}"] - J[f"knee_{s}"], lat_p)
        Ry = rot(yaw=J[f"toe_{s}"]) @ rot(pitch=J.get(f"foot_pitch_{s}", 0.0))
        F[f"foot_{s}"] = (J[f"ankle_{s}"], Ry @ np.array([1, 0, 0.0], np.float32), Ry @ np.array([0, 1, 0.0], np.float32))
    return F


def _bounds(model, pad=0.35):
    c = np.array([p.a for p in model.prims] + [p.b for p in model.prims if p.b is not None])
    return c.min(0) - pad, c.max(0) + pad


def _mesh_part(model, part, rules=None, voxel=0.012):
    sub = model.subset(lambda p: p.tag.get("part") == part)
    if not sub.prims:
        return None
    lo, hi = _bounds(sub)
    v, f = bb.mesh_from_model(sub, lo, hi, voxel)
    names = bb.face_materials(sub, v, f, rules)
    return sub, v, f, names


class Scene:
    """Builds the Blender scene once; render(J) poses it and returns a RenderResult."""

    def __init__(self, cam=None, samples=24, voxel=0.012):
        import bpy
        self.bpy = bpy
        bb.reset_scene()
        self.order = sorted(set(mt.MATERIALS))
        self.mats = bb.make_materials(mt.MATERIALS, self.order)
        Jr = mt.pose(dict(mt.REST))
        mr = mt.build_model(Jr)
        rules = lambda P, n, nm: mt.moss_rule(P, n, nm, Jr)
        # armature at rest
        fr = bone_frames(Jr)
        bones = {}
        for b in ORDER:
            head, y, z = fr[b]
            child = [c for c, p in PARENT.items() if p == b]
            length = 0.15 if not child else max(0.08, float(np.linalg.norm(fr[child[0]][0] - head)))
            bones[b] = (head, y, z, length, PARENT[b])
        self.rig = bb.build_armature(bones)
        # skinned body
        sub, v, f, names = _mesh_part(mr, "body", rules, voxel)
        bone_names, w = bb.vertex_bone_weights(sub, v)
        self.body = bb.add_skinned_mesh("body", v, f, names, self.mats, self.rig, bone_names, w)
        # rigid parts in hand-bone space
        self.rigid = {}
        Jg = mt.pose(mt.anim_attack(3 / 8))
        mg = mt.build_model(Jg)
        for part, J_, m_, side in (("fist_r", Jr, mr, "r"), ("club", Jr, mr, "r"), ("open_l", Jr, mr, "l"), ("fist_l", Jg, mg, "l")):
            res = _mesh_part(m_, part, None, voxel * 0.8)
            if res is None:
                continue
            _, pv, pf, pn = res
            fr_ = bb.frame(*hand_frame(J_, side))
            self.rigid[part] = (bb.add_rigid_mesh(part, bb.to_local(pv, fr_), pf, pn, self.mats), side)
        self.cam = cam or mt.CAM
        bb.setup_view(self.cam, SIZE, SS, samples=samples)
        self.fx = None

    def render(self, J):
        bpy = self.bpy
        bb.pose_armature(self.rig, bone_frames(J), ORDER)
        for part, (obj, side) in self.rigid.items():
            show = part in ("fist_r", "club") or (part == "fist_l") == bool(J.get("grip_l"))
            obj.hide_render = not show
            bb.set_matrix(obj, bb.frame(*hand_frame(J, side)))
        if self.fx is not None:
            bpy.data.objects.remove(self.fx, do_unlink=True)
            self.fx = None
        res = _mesh_part(mt.build_model(J), "fx")
        if res is not None:
            _, v, f, n = res
            self.fx = bb.add_world_mesh("fx", v, f, n, self.mats)
        bpy.context.view_layer.update()
        return bb.render_passes(self.order, mt.MATERIALS, self.cam)


_SCENE = None


def frame(anim="idle", t=0.0, pal=None):
    global _SCENE
    _SCENE = _SCENE or Scene()
    J = mt.pose(mt.ANIMS[anim](t))
    res = _SCENE.render(J)
    return to_doc(res, mt.MATERIALS, pal or mt.palette(), SIZE, SS, dither=0.16)


def build():
    return frame("idle", 0.0)


def extra(outdir):
    """Same outputs as the sculpt version, rendered through Blender."""
    mt_frame = mt.frame
    try:
        mt.frame = frame
        mt.extra(outdir)
    finally:
        mt.frame = mt_frame

"""Blender bridge: model and render in Blender, pre-render into pixel art with pixelforge.

The split:
  Blender  - real meshes, an armature with smooth (volume-preserving) skinning,
             rigid attachments (fists and weapon parented to hand bones), and
             path-traced lighting: soft sun shadows, ambient occlusion, a shadow
             catcher for the ground shadow.
  pixelforge - the look: camera and light conventions, material IDs → palette
             ramps, ordered dither, selective outline, two-tone dithered
             shadows, palette swaps, sheets, GIFs and the eval loop.

Workflow (see pieces/marsh_troll.py for a complete example):
  1. mesh_from_model(): turn a sculpt Model (or a subset of it) into a triangle
     mesh with marching cubes. Primitive tags give per-vertex bone weights and
     per-face materials. A hand-made .blend/.glb could replace this step.
  2. Scene: build_armature(), add_skinned_mesh(), add_rigid_mesh(), setup_view().
  3. Per frame: pose_armature() and set rigid objects' matrices, then
     render_passes(), which returns a sculpt.RenderResult.
  4. sculpt.to_doc() turns it into an indexed Doc, exactly like the sculpt path.

Coordinates: pixelforge models are y-up (x forward, z toward the camera side);
Blender is z-up. to_bl() maps between them.

Needs the `bpy` module (pip install bpy) plus `scikit-image` and `OpenEXR`. They
are imported lazily, so the rest of pixelforge works without Blender.
"""
from __future__ import annotations

import math
import tempfile
from pathlib import Path

import numpy as np

from .sculpt import Camera, RenderResult, _camera_basis, _fill_dir, shade

M_BL = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float32)   # pixelforge (x, y-up, z) -> Blender (x, y, z-up)


def to_bl(v):
    return np.asarray(v, np.float32) @ M_BL.T


def _bl_matrix(X, Y, Z, origin):
    """4x4 (row-major nested list) from pixelforge-space axes and origin."""
    cols = [to_bl(X), to_bl(Y), to_bl(Z), to_bl(origin)]
    m = [[float(cols[c][r]) for c in range(4)] for r in range(3)] + [[0.0, 0.0, 0.0, 1.0]]
    return m


def frame(origin, y_dir, z_ref):
    """Orthonormal frame with Y along y_dir and Z as close as possible to z_ref."""
    Y = np.asarray(y_dir, np.float32)
    Y = Y / (np.linalg.norm(Y) + 1e-9)
    Z = np.asarray(z_ref, np.float32) - Y * float(np.dot(z_ref, Y))
    if np.linalg.norm(Z) < 1e-4:
        Z = np.cross(Y, [1, 0, 0]).astype(np.float32)
    Z = Z / np.linalg.norm(Z)
    X = np.cross(Y, Z)
    return np.asarray(origin, np.float32), X, Y, Z


# ------------------------------------------------------------------ meshing
def mesh_from_model(model, lo, hi, voxel=0.012):
    """Marching-cubes mesh of a sculpt Model inside the box lo..hi (pixelforge coords).
    Returns (verts, faces)."""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, np.float32), np.asarray(hi, np.float32)
    n = np.ceil((hi - lo) / voxel).astype(int) + 1
    xs, ys, zs = (lo[i] + np.arange(n[i], dtype=np.float32) * voxel for i in range(3))
    vol = np.empty(tuple(n), np.float32)
    Y, Z = np.meshgrid(ys, zs, indexing="ij")
    for i, x in enumerate(xs):                           # one slab at a time keeps memory small
        P = np.stack([np.full_like(Y, x), Y, Z], -1).reshape(-1, 3)
        vol[i] = model.dist(P).reshape(Y.shape)
    if vol.min() > 0:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    verts, faces, _, _ = marching_cubes(vol, 0.0, spacing=(voxel, voxel, voxel))
    return (verts + lo).astype(np.float32), faces.astype(np.int32)


def prim_distances(model, P):
    """Raw distance of points P to every primitive: (len(P), n_prims)."""
    return np.stack([model._prim_d(p, P) for p in model.prims], -1).astype(np.float32)


def vertex_bone_weights(model, verts, sigma=0.035, top=3):
    """Weights per bone from the primitive tags: a vertex follows the bones of
    the primitives it is closest to, blending smoothly where primitives meet."""
    D = prim_distances(model, verts)
    bones = sorted({p.tag.get("bone", "") for p in model.prims} - {""})
    Db = np.stack([D[:, [i for i, p in enumerate(model.prims) if p.tag.get("bone") == b]].min(-1) for b in bones], -1)
    w = np.exp(-(Db - Db.min(-1, keepdims=True)) / sigma)
    if top < len(bones):
        cut = np.sort(w, -1)[:, -top][:, None]
        w = np.where(w >= cut, w, 0)
    w /= w.sum(-1, keepdims=True)
    return bones, w


def face_materials(model, verts, faces, rules=None):
    """Material name per face: the nearest primitive's material at the face centre
    (optionally repainted by a rules(P, n, names) hook, like sculpt.render)."""
    C = verts[faces].mean(1)
    e1, e2 = verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]
    nrm = np.cross(e1, e2)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-9
    D = prim_distances(model, C)
    names = [model.prims[i].mat for i in D.argmin(-1)]
    # orient normals outward (away from the surface interior)
    probe = model.dist(C + nrm * 0.01) - model.dist(C - nrm * 0.01)
    nrm = np.where(probe[:, None] < 0, -nrm, nrm)
    if rules:
        names = rules(C, nrm, names)
    return names


# ------------------------------------------------------------------ Blender scene
def reset_scene():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def make_materials(materials: dict, order: list):
    """One Blender material per pixelforge material name; pass_index = position + 1
    so the Material Index pass identifies it. Albedo is neutral: colour comes from
    the palette ramps later, Blender only supplies the light."""
    import bpy
    out = {}
    for i, name in enumerate(order):
        mat = bpy.data.materials.new(name)
        mat.pass_index = i + 1
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        m = materials.get(name)
        spec = getattr(m, "spec", 0.0) if m else 0.0
        bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1)
        bsdf.inputs["Roughness"].default_value = float(np.clip(0.85 - 0.45 * min(spec, 1.2), 0.2, 0.9))
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = float(np.clip(0.2 + 0.4 * spec, 0, 1))
        bump = getattr(m, "bump", 0.0) if m else 0.0
        if bump > 0:                                      # surface texture that sticks to the skin as it deforms
            nt = mat.node_tree
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = float(getattr(m, "bump_freq", 14.0)) * 0.55
            nz.inputs["Detail"].default_value = 3.0
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = float(min(1.0, bump * 0.55))
            bp.inputs["Distance"].default_value = 0.02
            nt.links.new(tc.outputs["Generated"], nz.inputs["Vector"])
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        if m is not None and getattr(m, "emissive", False):
            bsdf.inputs["Emission Color"].default_value = (1, 1, 1, 1)
            bsdf.inputs["Emission Strength"].default_value = 3.0
        out[name] = mat
    return out


def _new_mesh_object(name, verts, faces, face_mat_names, mats_by_name, world=True):
    """world=True: verts are pixelforge world coords (converted to Blender's);
    world=False: verts are already in the object's local frame (placed by set_matrix)."""
    import bmesh
    import bpy
    me = bpy.data.meshes.new(name)
    vv = to_bl(verts) if world else np.asarray(verts, np.float32)
    me.from_pydata([tuple(map(float, v)) for v in vv], [], [tuple(map(int, f)) for f in faces])
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    used = sorted(set(face_mat_names))
    for nm in used:
        obj.data.materials.append(mats_by_name[nm])
    idx = np.array([used.index(nm) for nm in face_mat_names], np.int32)
    me.polygons.foreach_set("material_index", idx)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    return obj


def build_armature(bones: dict, name="rig"):
    """bones: name -> (head, y_dir, z_ref, length, parent) in pixelforge coords (rest pose)."""
    import bpy
    from mathutils import Vector
    arm = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, (head, y, z, length, parent) in bones.items():
        eb = arm.edit_bones.new(bname)
        o, X, Y, Z = frame(head, y, z)
        eb.head = Vector(to_bl(o).tolist())
        eb.tail = Vector(to_bl(o + Y * length).tolist())
        eb.align_roll(Vector(to_bl(Z).tolist()))
    for bname, (_, _, _, _, parent) in bones.items():
        if parent:
            arm.edit_bones[bname].parent = arm.edit_bones[parent]
            arm.edit_bones[bname].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    return obj


def add_skinned_mesh(name, verts, faces, face_mats, mats_by_name, rig, bone_names, weights):
    """A mesh deformed by the armature (dual-quaternion skinning keeps volume at joints)."""
    obj = _new_mesh_object(name, verts, faces, face_mats, mats_by_name)
    for j, b in enumerate(bone_names):
        vg = obj.vertex_groups.new(name=b)
        for k in np.nonzero(weights[:, j] > 1e-3)[0]:
            vg.add([int(k)], float(weights[k, j]), "REPLACE")
    mod = obj.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True
    return obj


def add_rigid_mesh(name, verts_local, faces, face_mats, mats_by_name):
    """A mesh defined in a local frame (see to_local) and placed each frame by set_matrix()."""
    return _new_mesh_object(name, verts_local, faces, face_mats, mats_by_name, world=False)


def add_world_mesh(name, verts, faces, face_mats, mats_by_name):
    """A static mesh in pixelforge world coordinates (e.g. per-frame effects)."""
    return _new_mesh_object(name, verts, faces, face_mats, mats_by_name)


def to_local(verts, fr):
    o, X, Y, Z = fr
    B = np.stack([X, Y, Z], 1)
    return (verts - o) @ B


def set_matrix(obj, fr):
    from mathutils import Matrix
    o, X, Y, Z = fr
    obj.matrix_world = Matrix(_bl_matrix(X, Y, Z, o))


def pose_armature(rig, frames: dict, order: list):
    """Place every bone at its target frame (name -> (head, y_dir, z_ref)), parents first."""
    import bpy
    from mathutils import Matrix
    for bname in order:
        if bname not in frames:
            continue
        head, y, z = frames[bname]
        o, X, Y, Z = frame(head, y, z)
        rig.pose.bones[bname].matrix = Matrix(_bl_matrix(X, Y, Z, o))
        bpy.context.view_layer.update()


def setup_view(cam: Camera, size: int, ss: int, samples=24, ground=True, ambient=0.0, fill=0.0, key=3.0, sun_angle=14):
    """Orthographic camera, key + fill sun lights and a dim world matching the
    sculpt renderer's conventions, a shadow-catcher ground and the render passes."""
    import bpy
    from mathutils import Matrix
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = size * ss
    sc.render.film_transparent = True
    to_cam, fwd, right, up, L = _camera_basis(cam)
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2 * cam.ext
    co = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(co)
    co.matrix_world = Matrix(_bl_matrix(right, up, to_cam, np.asarray(cam.target, np.float32) + to_cam * 12))
    sc.camera = co
    lights = [("key", L, key, sun_angle)] + ([("fill", _fill_dir(cam), key * cam.fill_strength * fill, 30)] if fill > 0 else [])
    for nm, d, strength, angle in lights:
        ld = bpy.data.lights.new(nm, "SUN")
        ld.energy = strength
        ld.angle = math.radians(angle)
        lo = bpy.data.objects.new(nm, ld)
        sc.collection.objects.link(lo)
        _, X, Y, Z = frame([0, 0, 0], np.cross(d, [0, 0, 1]) + 1e-6, d)      # sun shines along its local -Z
        lo.matrix_world = Matrix(_bl_matrix(X, Y, Z, [0, 0, 0]))
        if nm == "fill":
            ld.use_shadow = False
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = ambient
    sc.world = world
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
        bpy.context.object.is_shadow_catcher = True
    vl = sc.view_layers[0]
    vl.use_pass_material_index = True
    vl.cycles.use_pass_shadow_catcher = True
    vl.use_pass_normal = True
    vl.use_pass_ambient_occlusion = True
    world.light_settings.distance = 0.45                  # AO reach, in metres (model units)
    sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"


def render_passes(mats_order: list, materials: dict, cam: Camera, path=None) -> RenderResult:
    """Render the current frame and read back *geometry* passes: material index,
    normals, ambient occlusion, the key light's shadow and the ground shadow.
    The light itself is computed by pixelforge (sculpt.shade), so a Blender model
    gets exactly the same look as a sculpted one.

    The scene is lit by the key sun only, on neutral white materials, so
    Combined / (albedo * N.L) recovers the key light's (soft) shadow term."""
    import bpy
    import OpenEXR
    path = path or str(Path(tempfile.mkdtemp()) / "frame.exr")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    f = OpenEXR.File(path)
    ch = {}
    for part in f.parts:
        for k, v in part.channels.items():
            ch[k] = v.pixels
    comb = ch["ViewLayer.Combined"].astype(np.float32)
    rgb, a = comb[..., :3], comb[..., 3]
    mid = np.rint(ch["ViewLayer.Material Index.X"]).astype(np.int32)
    hit = (mid > 0) & (a > 0.5)
    nk = [k for k in ch if k.startswith("ViewLayer.Normal")]
    nb = ch[nk[0]].astype(np.float32) if len(nk) == 1 else np.stack([ch[k] for k in sorted(nk)], -1)
    n = nb[..., :3] @ M_BL                                # Blender world normals -> pixelforge
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    aok = [k for k in ch if k.startswith("ViewLayer.Ambient Occlusion") or k.startswith("ViewLayer.AO")]
    ao = ch[aok[0]].astype(np.float32) if len(aok) == 1 else np.stack([ch[k] for k in sorted(aok)], -1)
    ao = ao[..., :3].mean(-1) if ao.ndim == 3 else ao
    ao = np.clip(ao, 0.15, 1)
    to_cam, fwd, right, up, L = _camera_basis(cam)
    ndl = (n * L).sum(-1)
    Y = rgb.mean(-1) / np.maximum(a, 1e-3)
    lit = hit & (ndl > 0.25)
    ratio = Y[lit] / ndl[lit]
    c = np.percentile(ratio, 92) if lit.sum() > 50 else 1.0      # unshadowed key response
    sh = np.clip(Y / np.maximum(c * ndl, 1e-3), 0, 1)
    sh = np.where(ndl > 0.05, sh, 0.0)
    order = list(mats_order)
    idx = np.clip(mid - 1, 0, len(order) - 1)
    ks = np.array([getattr(materials.get(m), "spec", 0.0) for m in order], np.float32)[idx]
    shine = np.array([getattr(materials.get(m), "shine", 16.0) for m in order], np.float32)[idx]
    lum = np.zeros(hit.shape, np.float32)
    lum[hit] = shade(n[hit], ao[hit], sh[hit], ks[hit], shine[hit], cam)
    sc_ = ch["ViewLayer.Shadow Catcher"].astype(np.float32)
    sc_ = sc_[..., :3].mean(-1) if sc_.ndim == 3 else sc_
    shadow = np.clip(1 - sc_, 0, 1) * ~hit
    return RenderResult(hit, np.where(hit, mid - 1, -1), lum, shadow, order)

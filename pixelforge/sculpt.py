"""Sculpt: a tiny 3-D modeller and renderer for pre-rendered pixel sprites.

Late-90s isometric strategy games made their creatures as 3-D models and
rendered them down to small, richly shaded sprites. This module does the same
for pixel art:

  1. Model: build a creature from primitives (tapered capsules, ellipsoids,
     spheres) blended with smooth unions, each with a material name.
  2. Render: sphere-trace it with an orthographic three-quarter camera, light it
     (wrapped diffuse, soft self-shadow, ambient occlusion, specular, rim, bump
     noise per material) and cast its shadow on the ground plane.
  3. Quantize: downsample the supersampled render, take the majority material
     per pixel and map light to that material's palette ramp, with a little
     ordered dither, darkened silhouette edges and emissive materials.

The result is an indexed Doc, so palette swaps (upgrades, team colours) are free.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .canvas import BAYER4


def _n(v):
    v = np.asarray(v, np.float32)
    return v / np.linalg.norm(v)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    """Rotation matrix (columns = local axes in world). yaw about y, pitch about z, roll about x (radians)."""
    cy, sy = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cr, sr = np.cos(roll), np.sin(roll)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], np.float32)
    Rz = np.array([[cp, -sp, 0], [sp, cp, 0], [0, 0, 1]], np.float32)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]], np.float32)
    return Ry @ Rz @ Rx


def frame_from(direction, up=(0, 1, 0)):
    """Rotation whose local x axis points along `direction`."""
    x = _n(direction)
    u = np.asarray(up, np.float32)
    if abs(float(np.dot(x, u))) > 0.95:
        u = np.array([1, 0, 0], np.float32)
    z = _n(np.cross(x, u))
    y = np.cross(z, x)
    return np.stack([x, y, z], 1).astype(np.float32)


@dataclass
class Prim:
    kind: str
    a: np.ndarray
    b: np.ndarray | None
    r: tuple
    mat: str
    k: float
    R: np.ndarray | None = None
    tag: dict = field(default_factory=dict)   # e.g. {"bone": "thigh_l", "part": "body"} for rigging/export


class Model:
    """A list of primitives combined with smooth unions (k = blend radius; 0 = hard)."""

    def __init__(self):
        self.prims: list[Prim] = []
        self.tag: dict = {}                       # copied onto every primitive added (bone / part labels)

    def at(self, **tag):
        """Label the primitives added next (e.g. m.at(bone="shin_l", part="body"))."""
        self.tag = {**self.tag, **tag}
        return self

    def subset(self, pred):
        """A new Model with only the primitives for which pred(prim) is true."""
        out = Model()
        out.prims = [p for p in self.prims if pred(p)]
        return out

    def capsule(self, a, b, r1, r2=None, mat="skin", k=0.05):
        self.prims.append(Prim("cap", np.asarray(a, np.float32), np.asarray(b, np.float32),
                               (float(r1), float(r1 if r2 is None else r2)), mat, k, tag=dict(self.tag)))
        return self

    def ellipsoid(self, c, radii, mat="skin", k=0.05, R=None):
        self.prims.append(Prim("ell", np.asarray(c, np.float32), None, tuple(float(x) for x in radii), mat, k,
                               np.eye(3, dtype=np.float32) if R is None else np.asarray(R, np.float32),
                               tag=dict(self.tag)))
        return self

    def sphere(self, c, r, mat="skin", k=0.0):
        self.prims.append(Prim("sph", np.asarray(c, np.float32), None, (float(r),), mat, k, tag=dict(self.tag)))
        return self

    # ---- distance evaluation
    @staticmethod
    def _prim_d(p, P):
        if p.kind == "sph":
            return np.linalg.norm(P - p.a, axis=-1) - p.r[0]
        if p.kind == "cap":
            pa = P - p.a
            ba = p.b - p.a
            h = np.clip((pa @ ba) / max(float(ba @ ba), 1e-9), 0, 1)
            r = p.r[0] + (p.r[1] - p.r[0]) * h
            return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r
        q = (P - p.a) @ p.R
        r = np.asarray(p.r, np.float32)
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

    def dist(self, P, mats=False):
        d = None
        best = None
        mid = None
        for i, p in enumerate(self.prims):
            di = self._prim_d(p, P).astype(np.float32)
            if d is None:
                d = di
            elif p.k > 0:
                h = np.clip(0.5 + 0.5 * (d - di) / p.k, 0, 1)
                d = d * (1 - h) + di * h - p.k * h * (1 - h)
            else:
                d = np.minimum(d, di)
            if mats:
                if best is None:
                    best, mid = di, np.zeros(di.shape, np.int32)
                else:
                    closer = di < best
                    best = np.where(closer, di, best)
                    mid = np.where(closer, i, mid)
        return (d, mid) if mats else d


# ---------------------------------------------------------------- noise
def _hash(i):
    return np.modf(np.sin(i @ np.array([127.1, 311.7, 74.7], np.float32)) * 43758.5453)[0]


def vnoise(P, freq):
    p = P * freq
    i = np.floor(p)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * \
                    (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * np.abs(_hash(i + np.array([dx, dy, dz], np.float32)))
    return out


@dataclass
class Material:
    ramp: str
    gain: float = 1.0          # light -> ramp level scale
    bias: float = 0.0          # shift toward lighter (+) or darker (-)
    spec: float = 0.0          # specular strength
    shine: float = 16.0
    bump: float = 0.0          # bump-noise amplitude
    bump_freq: float = 14.0
    emissive: bool = False


@dataclass
class Camera:
    yaw: float = 32.0          # degrees: camera swung toward the creature's front (+x)
    pitch: float = 26.0        # degrees above the horizon
    target: tuple = (0.3, 1.6, 0.0)
    ext: float = 1.85          # half the view width in model units
    light: tuple = (-0.6, 1.6, 0.35)     # toward the light, in screen terms: left, up, toward viewer
    fill: tuple = (0.75, 0.05, 0.6)      # soft fill from the right-front, so shadow sides keep their form
    fill_strength: float = 0.2
    shadow_center: tuple = (0.3, 0.0)    # ground shadow fades out beyond shadow_radius of this (x, z)
    shadow_radius: float = 1.5
    contrast: float = 1.25              # >1 deepens shadows and brightens highlights (lum ** contrast)


@dataclass
class RenderResult:
    hit: np.ndarray
    mat: np.ndarray            # material index per sample (into mats list)
    lum: np.ndarray
    shadow: np.ndarray         # ground shadow strength 0..1 where no hit
    mats: list = field(default_factory=list)


def _camera_basis(cam: Camera):
    y, p = np.radians(cam.yaw), np.radians(cam.pitch)
    to_cam = _n([np.sin(y) * np.cos(p), np.sin(p), np.cos(y) * np.cos(p)])
    fwd = -to_cam
    right = _n(np.cross(fwd, [0, 1, 0]))
    up = np.cross(right, fwd)
    L = _n(right * cam.light[0] + up * cam.light[1] + to_cam * cam.light[2])
    return to_cam, fwd, right, up, L


def _fill_dir(cam):
    to_cam, fwd, right, up, _ = _camera_basis(cam)
    return _n(right * cam.fill[0] + up * cam.fill[1] + to_cam * cam.fill[2])


def shade(n, ao, sh, ks, shine, cam: Camera):
    """pixelforge's light model, shared by the sculpt renderer and the Blender bridge:
    wrapped key light with soft self-shadow (sh), ambient occlusion (ao), a weak fill,
    a contrast curve, specular and a thin rim. n are unit normals in pixelforge coords."""
    to_cam, fwd, right, up, L = _camera_basis(cam)
    ndl = (n * L).sum(-1)
    wrap = np.clip((ndl + 0.22) / 1.22, 0, 1)
    refl = 2 * ndl[:, None] * n - L
    sp = np.clip((refl * to_cam).sum(-1), 0, 1)
    rim = np.clip(1 - (n * to_cam).sum(-1), 0, 1) ** 3
    fill = np.clip((n * _fill_dir(cam)).sum(-1), 0, 1) * cam.fill_strength * ao
    lum = fill + 0.08 * ao + 0.98 * wrap * (0.15 + 0.85 * sh) * ao ** 0.7
    return np.clip(lum, 0, None) ** cam.contrast * 1.08 + ks * sp ** shine * sh + 0.14 * rim * ao


def render(model: Model, materials: dict, size=128, ss=3, cam: Camera = None, rules=None) -> RenderResult:
    """Sphere-trace the model. `materials` maps material name -> Material.
    `rules(P, n, mat_names) -> mat_names` can repaint hits (e.g. moss on upward skin)."""
    cam = cam or Camera()
    to_cam, fwd, right, up, L = _camera_basis(cam)
    N = size * ss
    s = (np.arange(N, dtype=np.float32) + 0.5) / N * 2 - 1
    U, V = np.meshgrid(s, -s)
    O = (np.asarray(cam.target, np.float32) + U[..., None] * right * cam.ext + V[..., None] * up * cam.ext
         + to_cam * 8.0).reshape(-1, 3)
    D = np.broadcast_to(fwd, O.shape)
    t = np.zeros(len(O), np.float32)
    hit = np.zeros(len(O), bool)
    alive = np.arange(len(O))
    eps = cam.ext / N * 0.6
    for step in range(140):
        P = O[alive] + D[alive] * t[alive, None]
        d = model.dist(P)
        t[alive] += d * 0.9
        done = d < eps
        hit[alive[done]] = True
        gone = t[alive] > 16
        alive = alive[~done & ~gone]
        if not len(alive):
            break
    H = np.nonzero(hit)[0]
    P = O[H] + D[H] * t[H, None]
    _, mid = model.dist(P, mats=True)
    names = [model.prims[i].mat for i in mid]
    # normal by central differences
    e = eps * 1.5
    n = np.stack([model.dist(P + np.array(v, np.float32) * e) - model.dist(P - np.array(v, np.float32) * e)
                  for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1)
    n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)
    if rules:
        names = rules(P, n, names)
    mat_list = sorted(set(names) | set(materials))
    midx = np.array([mat_list.index(m) for m in names], np.int32)
    # bump noise per material
    amp = np.array([materials[m].bump for m in names], np.float32)
    freq = np.array([materials[m].bump_freq for m in names], np.float32)[:, None]
    if amp.any():
        g = np.stack([vnoise(P + np.array(v, np.float32) * 0.01, freq) - vnoise(P, freq)
                      for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], -1) / 0.01
        g = g - (g * n).sum(-1, keepdims=True) * n
        n = n - amp[:, None] * g / freq
        n = n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)
    # ambient occlusion
    ao = np.ones(len(P), np.float32)
    for i in range(1, 5):
        h = 0.045 * i
        ao -= (h - model.dist(P + n * h)) * (0.9 / i)
    ao = np.clip(ao, 0.15, 1)
    # soft self-shadow toward the light
    sh = np.ones(len(P), np.float32)
    tt = np.full(len(P), 0.04, np.float32)
    for _ in range(36):
        dd = model.dist(P + n * 0.01 + L * tt[:, None])
        sh = np.minimum(sh, np.clip(9 * dd / tt, 0, 1))
        tt += np.clip(dd, 0.02, 0.25)
    ks = np.array([materials[m].spec for m in names], np.float32)
    shine = np.array([materials[m].shine for m in names], np.float32)
    lum = shade(n, ao, sh, ks, shine, cam)
    # ground shadow on the plane y = 0 (projected toward the light, plus contact occlusion)
    gshadow = np.zeros(len(O), np.float32)
    miss = np.nonzero(~hit)[0]
    tg = (O[miss, 1]) / np.maximum(-D[miss, 1], 1e-6)
    G = O[miss] + D[miss] * tg[:, None]
    near = np.linalg.norm(G[:, [0, 2]] - np.asarray(cam.target, np.float32)[[0, 2]], axis=-1) < cam.ext * 1.6
    G2 = G[near]
    occ = np.zeros(len(G2), np.float32)
    tt = np.full(len(G2), 0.02, np.float32)
    for _ in range(40):
        dd = model.dist(G2 + L * tt[:, None])
        occ = np.maximum(occ, np.clip(1 - 6 * dd / tt, 0, 1))
        tt += np.clip(dd, 0.03, 0.3)
    contact = np.clip(1 - model.dist(G2) / 0.16, 0, 1)
    rad = np.linalg.norm(G2[:, [0, 2]] - np.asarray(cam.shadow_center, np.float32), axis=-1)
    g = np.maximum(occ * 0.85, contact * 0.75) * np.clip((cam.shadow_radius - rad) / 0.5, 0, 1)
    tmp = np.zeros(len(miss), np.float32)
    tmp[near] = g
    gshadow[miss] = tmp
    full_m = np.full(N * N, -1, np.int32)
    full_m[H] = midx
    full_l = np.zeros(N * N, np.float32)
    full_l[H] = lum
    return RenderResult(hit.reshape(N, N), full_m.reshape(N, N), full_l.reshape(N, N), gshadow.reshape(N, N), mat_list)


def to_doc(res: RenderResult, materials: dict, pal, size, ss, doc=None, layer="body", shadow_layer="shadow",
           dither=0.45, edge_dark=1, coverage=0.4):
    """Downsample a render into an indexed Doc: majority material per pixel, light
    mapped to that material's ramp, ordered dither, darker silhouette edge, and a
    ground-shadow layer (1 = shadow) drawn in 'shadow' colour if the palette has it."""
    from .canvas import Doc
    d = doc or Doc(size, size, pal)
    N = size * ss
    hit = res.hit.reshape(size, ss, size, ss).transpose(0, 2, 1, 3).reshape(size, size, ss * ss)
    mat = res.mat.reshape(size, ss, size, ss).transpose(0, 2, 1, 3).reshape(size, size, ss * ss)
    lum = res.lum.reshape(size, ss, size, ss).transpose(0, 2, 1, 3).reshape(size, size, ss * ss)
    cov = hit.mean(-1)
    out = np.zeros((size, size), np.uint8)
    YY, XX = np.mgrid[0:size, 0:size]
    th = (BAYER4[YY % 4, XX % 4] - 0.5) * dither
    body = cov >= coverage
    nm = len(res.mats)
    counts = np.stack([(mat == i).sum(-1) for i in range(nm)], -1)
    best = counts.argmax(-1)
    for i, name in enumerate(res.mats):
        sel = body & (best == i)
        if not sel.any() or name not in materials:
            continue
        m = materials[name]
        ramp = pal.ramps[m.ramp]
        n = len(ramp)
        l = (lum * (mat == i)).sum(-1) / np.maximum((mat == i).sum(-1), 1)
        if m.emissive:
            lev = np.full(l.shape, n - 1)
        else:
            lev = np.clip(np.floor(np.clip(l * m.gain + m.bias, 0, 0.999) * n + th), 0, n - 1)
        for k in range(n):
            out[sel & (lev == k)] = pal.c(f"{m.ramp}:{k}")
    if edge_dark:                      # selective outline: near-black on the shadow side, one step darker on the lit side
        edge = body & ~(np.roll(body, 1, 0) & np.roll(body, -1, 0) & np.roll(body, 1, 1) & np.roll(body, -1, 1))
        lpix = lum.mean(-1)
        for name in res.mats:
            if name not in materials or materials[name].emissive:
                continue
            ramp = materials[name].ramp
            for k in range(1, len(pal.ramps[ramp])):
                sel = edge & (out == pal.c(f"{ramp}:{k}"))
                dark = sel & (lpix < 0.45)
                out[sel] = pal.c(f"{ramp}:{max(0, k - edge_dark)}")
                out[dark] = pal.c(f"{ramp}:0")
    d.layer(layer)
    d.L[:] = out
    sh = res.shadow.reshape(size, ss, size, ss).mean((1, 3))
    d.layer(shadow_layer)
    if "shadow" in pal.ramps:
        d.L[:] = 0
        soft = (sh > 0.3) & (BAYER4[YY % 4, XX % 4] < (sh - 0.3) * 2.6)     # tight dithered falloff
        d.L[(soft | (sh > 0.5)) & ~body] = pal.c("shadow:1")
        d.L[(sh > 0.62) & ~body] = pal.c("shadow:0")                         # dark contact core
    d.shadow_strength = sh
    # keep body above shadow
    order = [k for k in d.layers if k != layer] + [layer]
    d.layers = type(d.layers)((k, d.layers[k]) for k in order)
    return d

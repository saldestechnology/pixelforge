"""Cinematic post-processing for pixel art ("HD-2D"-style lighting).

The art stays crisp, palette-indexed pixel art at its native size. This stage
upscales it with nearest-neighbour and then lights it at the output resolution,
the way modern cinematic pixel-art games do:

  depth fog -> light scatter -> god rays -> wet-street reflections -> bloom
  -> depth of field -> colour grade -> snow -> grain -> vignette

Depth comes from the Doc's layers: give each layer a depth from 0 (camera) to
1 (horizon). Everything is RGB float in [0, 1] from here on, so the result is
no longer palette-indexed: keep the indexed Doc as the editable source.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from PIL import Image
from scipy import ndimage


@dataclass
class Light:
    x: float                      # native-pixel coordinates
    y: float
    color: tuple                  # RGB 0..1
    radius: float = 40.0          # native pixels
    intensity: float = 0.6


@dataclass
class Look:
    scale: int = 4
    fog_color: tuple = (0.62, 0.68, 0.74)
    fog_density: float = 0.55     # at depth 1
    fog_ground: float = 0.25      # extra fog hugging the street level
    ground_y: float | None = None # native y of the street line (for ground fog / reflections)
    bloom: float = 0.55
    bloom_threshold: float = 0.62
    rays: float = 0.35            # god-ray strength from the brightest light
    reflect_from_y: float | None = None   # wet street: rows below this mirror the scene above
    reflect_strength: float = 0.75
    reflect_smear: float = 2.5     # vertical streak length of reflections (output px per scale)
    focus_depth: float = 0.35     # depth in focus
    dof: float = 3.0              # max blur radius (output px) per unit depth away from focus
    near_blur: float = 7.0        # extra blur for depth < 0.12 (foreground)
    shadows: tuple = (0.06, 0.13, 0.17)   # colour grade: lift (teal shadows)
    highlights: tuple = (1.06, 0.98, 0.88)  # gain (warm highlights)
    contrast: float = 1.12
    snow: int = 260
    snow_size: float = 1.0
    exposure: float = 1.0
    grain: float = 0.025
    vignette: float = 0.35
    seed: int = 0
    lights: list = field(default_factory=list)
    camera: tuple = (0.0, 0.0)    # parallax camera offset in native px: layers shift by camera * (1 - depth)
    time: float = 0.0             # seconds, for falling snow in animations
    zoom: float = 1.0             # >1 crops in a little (hides clamped edges while panning)
    wet_depths: tuple = ()        # if set, only pixels at these layer depths get reflections (keeps cars, people dry)


def _rgb(doc, arr=None):
    arr = doc.composite() if arr is None else arr
    lut = np.array([(0, 0, 0)] + [c for c in doc.pal.colors[1:]], np.float32) / 255.0
    return lut[arr]


def depth_map(doc, depths: dict, default=0.5):
    """Per-pixel depth from the topmost opaque layer (later layers are nearer)."""
    d = np.ones((doc.h, doc.w), np.float32)
    for name, arr in doc.layers.items():
        if name in doc.hidden:
            continue
        dv = depths.get(name, default)
        d = np.where(arr > 0, dv, d)
    return d


def _up(a, s):
    return np.repeat(np.repeat(a, s, axis=0), s, axis=1)


def _shift_clamp(a, dx, dy):
    """Shift a 2-D array by integer (dx, dy), repeating edge values into the gap."""
    if dx == 0 and dy == 0:
        return a
    h, w = a.shape
    p = max(abs(dx), abs(dy))
    b = np.pad(a, p, mode="edge")
    return b[p - dy:p - dy + h, p - dx:p - dx + w]


def _composite_parallax(doc, depths, s, camera, default=0.5):
    """Upscale each layer, shift it by -camera * (1 - depth) output pixels and
    stack them. Returns (index image, depth map) at output resolution."""
    H, W = doc.h * s, doc.w * s
    idx = np.zeros((H, W), np.uint8)
    dep = np.ones((H, W), np.float32)
    for name, arr in doc.layers.items():
        if name in doc.hidden:
            continue
        dv = depths.get(name, default)
        a = _up(arr, s)
        dx = int(round(-camera[0] * (1 - dv) * s))
        dy = int(round(-camera[1] * (1 - dv) * s))
        if dx or dy:
            # transparent pixels must stay transparent where the layer slides off
            a = _shift_clamp(a, dx, dy)
        on = a > 0
        idx[on] = a[on]
        dep[on] = dv
    return idx, dep


def layer_stack(doc, depths, groups: dict, out_dir, scale=4):
    """Export parallax layers: one transparent PNG per group of layers
    (e.g. {"0_sky": ["sky"], "1_far": ["skyline_far", "skyline_mid"], ...})."""
    from pathlib import Path
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lut = np.array([(0, 0, 0)] + [c for c in doc.pal.colors[1:]], np.uint8)
    paths = []
    for gname, names in groups.items():
        c = doc.composite(names)
        rgba = np.concatenate([lut[c], ((c > 0) * 255).astype(np.uint8)[..., None]], -1)
        im = Image.fromarray(rgba, "RGBA").resize((doc.w * scale, doc.h * scale), Image.NEAREST)
        pth = out / f"{gname}.png"
        im.save(pth)
        paths.append(pth)
    return paths


def _blur(img, sigma):
    if sigma <= 0:
        return img
    if img.ndim == 3:
        return np.stack([ndimage.gaussian_filter(img[..., c], sigma) for c in range(img.shape[2])], -1)
    return ndimage.gaussian_filter(img, sigma)


def _lum(img):
    return img[..., 0] * 0.2126 + img[..., 1] * 0.7152 + img[..., 2] * 0.0722


def render_cinematic(doc, depths: dict, look: Look = None) -> Image.Image:
    look = look or Look()
    s = look.scale
    rng = np.random.default_rng(look.seed)
    cam = tuple(look.camera)
    if cam != (0.0, 0.0):
        idx, dep = _composite_parallax(doc, depths, s, cam)
        base = _rgb(doc, idx)
        dmap = depth_map(doc, depths)
        lights = []
        for L in look.lights:
            ld = float(dmap[int(np.clip(L.y, 0, doc.h - 1)), int(np.clip(L.x, 0, doc.w - 1))])
            lights.append(Light(L.x - cam[0] * (1 - ld), L.y - cam[1] * (1 - ld), L.color, L.radius, L.intensity))
        look = Look(**{**look.__dict__, "lights": lights})
    else:
        base = _up(_rgb(doc), s)
        dep = _up(depth_map(doc, depths), s)
    H, W = dep.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = base.copy()

    # 1 depth fog (+ ground fog band at street level)
    fog = look.fog_density * (1 - np.exp(-3.0 * dep)) / (1 - np.exp(-3.0))
    if look.ground_y is not None:
        gy = look.ground_y * s
        band = np.exp(-((yy - gy) / (14 * s)) ** 2) * look.fog_ground * (0.4 + 0.6 * dep)
        fog = np.clip(fog + band, 0, 1)
    fc = np.array(look.fog_color, np.float32)
    img = img * (1 - fog[..., None]) + fc * fog[..., None]

    # 2 light scatter: each light glows through the fog around it
    for L in look.lights:
        d2 = ((xx - L.x * s) ** 2 + (yy - L.y * s) ** 2) / (L.radius * s) ** 2
        glow = np.exp(-d2 * 2.2) * L.intensity * (0.35 + fog)
        img = img + glow[..., None] * np.array(L.color, np.float32)

    # 3 god rays from the strongest light (radial blur of the bright parts)
    if look.rays and look.lights:
        L = max(look.lights, key=lambda l: l.intensity)
        bright = np.clip(_lum(img) - 0.7, 0, 1)
        acc = np.zeros_like(bright)
        cx, cy = L.x * s, L.y * s
        n = 20
        for i in range(n):
            t = 1 - i / n * 0.6
            sx = cx + (xx - cx) * t
            sy = cy + (yy - cy) * t
            acc += ndimage.map_coordinates(bright, [sy, sx], order=1, mode="constant")
        rays = acc / n * look.rays
        img = img + rays[..., None] * np.array(L.color, np.float32)

    # 4 wet street: mirror the scene above the street line, rippled and smeared
    if look.reflect_from_y is not None:
        ry = look.reflect_from_y * s
        wet = yy >= ry
        src_y = 2 * ry - yy
        ripple = (np.sin(yy * 0.35) * 1.5 + rng.normal(0, 1.2, size=(H, 1))) * s * 0.5
        sx = np.clip(xx + ripple, 0, W - 1)
        sy = np.clip(src_y, 0, H - 1)
        refl = np.stack([ndimage.map_coordinates(img[..., c], [sy, sx], order=1) for c in range(3)], -1)
        refl = np.stack([ndimage.gaussian_filter1d(ndimage.gaussian_filter1d(refl[..., c], look.reflect_smear * s, axis=0), 0.6 * s, axis=1) for c in range(3)], -1)
        dist = np.clip((yy - ry) / (H - ry + 1e-6), 0, 1)
        fres = look.reflect_strength * (1 - dist) ** 1.5           # stronger near the horizon line
        # wet asphalt: everything reflects a little, elongated puddles reflect strongly
        pud = ndimage.gaussian_filter(rng.random((H // s + 1, W // s + 1)), (0.8, 4.0))
        pud = (pud - pud.min()) / (np.ptp(pud) + 1e-6)
        pud = _up(np.clip((pud - 0.35) * 2.5, 0, 1).astype(np.float32), s)[:H, :W]
        pud = 0.35 + 0.65 * ndimage.gaussian_filter(pud, s * 0.5)
        # ripples: thin horizontal streaks, coherent across x, denser near the camera
        phase = ndimage.gaussian_filter1d(rng.normal(0, 1, W), 30 * s)[None, :] * 6
        rip = 0.75 + 0.25 * np.sin(yy / (1.2 * s + (yy - ry) * 0.02) + phase)
        if look.wet_depths:
            wet = wet & np.isin(np.round(dep, 4), np.round(np.array(look.wet_depths, np.float32), 4))
        k = (fres * pud * wet)[..., None]
        img = img * (1 - k * 0.6) + refl * k * 0.75 * rip[..., None]
        # specular glints of the lights on the wet ground
        for L in look.lights:
            gx = L.x * s
            gl = np.exp(-((xx - gx) / (L.radius * s * 0.45)) ** 2) * np.exp(-((yy - ry) / (H * 0.22)) ** 2)
            img = img + (gl * wet * pud * L.intensity * 0.5)[..., None] * np.array(L.color, np.float32)

    img = img * look.exposure

    # 5 bloom
    if look.bloom:
        hi = np.clip(img - look.bloom_threshold, 0, None)
        bl = sum(w * _blur(hi, sg * s / 4) for sg, w in ((6, 0.5), (18, 0.35), (48, 0.25)))
        img = img + bl * look.bloom

    # 6 depth of field (blend toward blurred copies by circle of confusion)
    if look.dof or look.near_blur:
        coc = np.abs(dep - look.focus_depth) * look.dof
        coc = coc + np.where(dep < 0.12, look.near_blur * (0.12 - dep) / 0.12, 0)
        levels = [0, 1.5, 3.5, 7.0]
        blurred = [img] + [_blur(img, sg) for sg in levels[1:]]
        out = np.zeros_like(img)
        wsum = np.zeros(coc.shape, np.float32)
        for lv, b in zip(levels, blurred):
            w = np.exp(-((coc - lv) ** 2) / 2.0)
            out += b * w[..., None]
            wsum += w
        img = out / wsum[..., None]

    # 7 colour grade: lift / gain split toning + contrast
    lum = np.clip(_lum(img), 0, 1)[..., None]
    lift = np.array(look.shadows, np.float32)
    gain = np.array(look.highlights, np.float32)
    img = img * (gain * lum + (1 - lum)) + lift * (1 - lum) ** 2
    img = (img - 0.5) * look.contrast + 0.5

    # 8 snow: soft flakes, bigger and blurrier when near
    if look.snow:
        flake = np.zeros((H, W), np.float32)
        for _ in range(look.snow):
            x, y = rng.uniform(0, W), rng.uniform(0, H)
            near = rng.random() ** 3
            fall = (0.25 + near * 1.2) * H * 0.18          # px per second at output size
            y = (y + look.time * fall) % H
            x = (x + np.sin(look.time * 1.3 + y * 0.01) * s * (1 + 3 * near) - look.camera[0] * s * (0.3 + 0.7 * near)) % W
            r = (0.6 + near * 2.5) * s / 2 * look.snow_size
            x0, x1 = int(max(0, x - 3 * r)), int(min(W, x + 3 * r + 1))
            y0, y1 = int(max(0, y - 3 * r)), int(min(H, y + 3 * r + 1))
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
            flake[y0:y1, x0:x1] += np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / (2 * r * r)) * (0.45 - near * 0.2)
        img = img + np.clip(flake, 0, 0.9)[..., None] * np.array([0.95, 0.97, 1.0], np.float32)

    # 9 grain + vignette
    if look.grain:
        img = img + rng.normal(0, look.grain, size=(H, W, 1)).astype(np.float32)
    if look.vignette:
        v = ((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 2
        img = img * (1 - look.vignette * v[..., None] ** 1.2)

    img = np.clip(img, 0, 1)
    out = Image.fromarray((img * 255).astype(np.uint8), "RGB")
    if look.zoom and look.zoom > 1:
        cw, ch = int(W / look.zoom), int(H / look.zoom)
        x0, y0 = (W - cw) // 2, (H - ch) // 2
        out = out.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    return out


def render_parallax(doc, depths, look: Look, out_path, frames=48, fps=24, amp=(8.0, 1.0), zoom=1.05):
    """Animated camera drift: the camera eases left-right by `amp` native px (and a
    little vertically), so near layers slide more than far ones; snow falls.
    Writes an MP4 (H.264) to `out_path`."""
    import subprocess, tempfile
    from pathlib import Path
    tmp = Path(tempfile.mkdtemp())
    for i in range(frames):
        t = i / frames
        cam = (amp[0] * np.sin(2 * np.pi * t), amp[1] * np.sin(4 * np.pi * t))
        lk = Look(**{**look.__dict__, "camera": cam, "time": i / fps, "zoom": zoom})
        render_cinematic(doc, depths, lk).save(tmp / f"f{i:04d}.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "f%04d.png"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(out_path)], check=True)
    return out_path

"""Palettes built from named ramps (dark -> light).

Index 0 is always transparent. Every other index belongs to exactly one ramp,
so tools can reason about "one step lighter/darker" instead of raw colours.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Characters used for the text-grid view. '.' is transparent (index 0).
CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ#$%&*+=?@<>^~ÄÖÅäöåÆØæøÉéÈèÊêÜüÑñÇçßÞþ"


# ---------------------------------------------------------------- colour math
def _srgb_to_lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _lin_to_srgb(c):
    c = max(0.0, min(1.0, c))
    v = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return int(round(max(0, min(1, v)) * 255))


def rgb_to_oklab(rgb):
    r, g, b = (_srgb_to_lin(v) for v in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def oklab_to_rgb(L, a, b):
    l = L + 0.3963377774 * a + 0.2158037573 * b
    m = L - 0.1055613458 * a - 0.0638541728 * b
    s = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l ** 3, m ** 3, s ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return (_lin_to_srgb(r), _lin_to_srgb(g), _lin_to_srgb(bb))


def oklch_to_rgb(L, C, h_deg):
    h = math.radians(h_deg)
    # reduce chroma until in gamut
    for _ in range(40):
        a, b = C * math.cos(h), C * math.sin(h)
        l = L + 0.3963377774 * a + 0.2158037573 * b
        m = L - 0.1055613458 * a - 0.0638541728 * b
        s = L - 0.0894841775 * a - 1.2914855480 * b
        l, m, s = l ** 3, m ** 3, s ** 3
        r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
        g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
        bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
        if min(r, g, bb) >= -0.001 and max(r, g, bb) <= 1.001:
            break
        C *= 0.92
    return oklab_to_rgb(L, C * math.cos(h), C * math.sin(h))


def luminance(rgb):
    return rgb_to_oklab(rgb)[0]


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def _toward(h, target, amount):
    d = (target - h + 540) % 360 - 180
    step = max(-abs(amount), min(abs(amount), d))
    return (h + step) % 360


def make_ramp(hue: float, n: int = 5, light=(0.22, 0.92), chroma: float = 0.12,
              shift_dark: float = 25, shift_light: float = 18,
              dark_target: float = 275, light_target: float = 85):
    """Hue-shifted ramp in OKLCH. Darks rotate toward blue/purple, lights toward
    warm yellow, chroma peaks in the mid tones (how most modern pixel art ramps
    are built)."""
    out = []
    for i in range(n):
        t = i / (n - 1) if n > 1 else 0.5
        L = light[0] + (light[1] - light[0]) * t
        if t < 0.5:
            h = _toward(hue, dark_target, shift_dark * (1 - t * 2))
        else:
            h = _toward(hue, light_target, shift_light * (t * 2 - 1))
        C = chroma * (0.55 + 0.45 * math.sin(math.pi * (0.15 + 0.7 * t)))
        if t > 0.85:
            C *= 0.8
        out.append(oklch_to_rgb(L, C, h))
    return out


# ------------------------------------------------------------------- palette
@dataclass
class Palette:
    ramps: dict = field(default_factory=dict)  # name -> list[(r,g,b)] dark->light

    def __post_init__(self):
        self._rebuild()

    def _rebuild(self):
        self.colors = [(0, 0, 0)]          # index 0 = transparent
        self.info = [(None, None)]         # index -> (ramp, level)
        self.index = {}                    # (ramp, level) -> index
        for name, cols in self.ramps.items():
            for lvl, c in enumerate(cols):
                self.index[(name, lvl)] = len(self.colors)
                self.colors.append(tuple(int(v) for v in c))
                self.info.append((name, lvl))
        if len(self.colors) > len(CHARS) + 1:
            raise ValueError("palette too large for single-char grid view")

    def add_ramp(self, name, colors):
        self.ramps[name] = [hex_to_rgb(c) if isinstance(c, str) else tuple(c) for c in colors]
        self._rebuild()

    def c(self, ref):
        """Resolve a colour reference to an index.
        Accepts int index, 'ramp:level', 'ramp' (middle), 'ramp:-1' (lightest)."""
        if isinstance(ref, (int,)) and not isinstance(ref, bool):
            return ref
        if ref in (None, "clear", "."):
            return 0
        if isinstance(ref, str) and len(ref) == 1 and ref in CHARS:
            return CHARS.index(ref) + 1
        name, _, lvl = str(ref).partition(":")
        ramp = self.ramps[name]
        lvl = int(lvl) if lvl else len(ramp) // 2
        if lvl < 0:
            lvl += len(ramp)
        lvl = max(0, min(len(ramp) - 1, lvl))
        return self.index[(name, lvl)]

    def step(self, idx, delta):
        """Same ramp, `delta` levels lighter (+) or darker (-), clamped."""
        if idx == 0:
            return 0
        name, lvl = self.info[idx]
        n = len(self.ramps[name])
        return self.index[(name, max(0, min(n - 1, lvl + delta)))]

    def char(self, idx):
        return "." if idx == 0 else CHARS[idx - 1]

    def legend(self):
        lines = [". = transparent"]
        for name, cols in self.ramps.items():
            parts = []
            for lvl, c in enumerate(cols):
                i = self.index[(name, lvl)]
                parts.append(f"{self.char(i)}={rgb_to_hex(c)}")
            lines.append(f"{name} (dark->light): " + " ".join(parts))
        return "\n".join(lines)

    def to_dict(self):
        return {k: [rgb_to_hex(c) for c in v] for k, v in self.ramps.items()}

    @classmethod
    def from_dict(cls, d):
        return cls({k: [hex_to_rgb(c) if isinstance(c, str) else tuple(c) for c in v] for k, v in d.items()})

    @classmethod
    def generated(cls, spec: dict):
        """spec: name -> dict(hue=, n=, light=, chroma=, ...) for make_ramp."""
        return cls({k: make_ramp(**v) for k, v in spec.items()})

"""Original palette presets built from hue-shifted OKLCH ramps."""
from .palette import Palette, make_ramp


def _p(spec):
    return lambda: Palette({k: (make_ramp(**v) if isinstance(v, dict) else v) for k, v in spec.items()})


PRESETS = {
    # general purpose, warm light / cool shadow
    "dusk": _p({
        "ink": dict(hue=285, n=4, light=(0.16, 0.55), chroma=0.05),
        "skin": dict(hue=45, n=5, light=(0.32, 0.9), chroma=0.09),
        "red": dict(hue=25, n=5, light=(0.28, 0.85), chroma=0.17),
        "gold": dict(hue=80, n=5, light=(0.35, 0.95), chroma=0.14),
        "leaf": dict(hue=140, n=5, light=(0.25, 0.88), chroma=0.13),
        "sky": dict(hue=235, n=5, light=(0.3, 0.92), chroma=0.1),
        "stone": dict(hue=260, n=5, light=(0.25, 0.86), chroma=0.025, shift_dark=10, shift_light=30),
        "wood": dict(hue=55, n=4, light=(0.25, 0.65), chroma=0.08),
    }),
    "forest": _p({
        "night": dict(hue=270, n=4, light=(0.15, 0.45), chroma=0.05),
        "leaf": dict(hue=145, n=6, light=(0.2, 0.9), chroma=0.14, shift_dark=40, shift_light=35),
        "moss": dict(hue=115, n=4, light=(0.35, 0.85), chroma=0.12),
        "bark": dict(hue=50, n=4, light=(0.22, 0.6), chroma=0.06),
        "stone": dict(hue=220, n=5, light=(0.25, 0.85), chroma=0.03, shift_light=40),
        "water": dict(hue=210, n=5, light=(0.3, 0.9), chroma=0.1),
        "light": dict(hue=95, n=3, light=(0.82, 0.98), chroma=0.1),
        "flower": dict(hue=350, n=3, light=(0.5, 0.85), chroma=0.15),
    }),
    "neon": _p({
        "void": dict(hue=280, n=5, light=(0.12, 0.45), chroma=0.07),
        "steel": dict(hue=250, n=4, light=(0.3, 0.7), chroma=0.04),
        "pink": dict(hue=355, n=4, light=(0.45, 0.92), chroma=0.22, dark_target=300, shift_dark=20),
        "cyan": dict(hue=200, n=4, light=(0.45, 0.95), chroma=0.14, light_target=170, shift_light=15),
        "amber": dict(hue=70, n=4, light=(0.5, 0.95), chroma=0.16),
        "rain": dict(hue=240, n=3, light=(0.35, 0.65), chroma=0.06),
        "skin": dict(hue=40, n=4, light=(0.35, 0.82), chroma=0.08),
    }),
    "desert": _p({
        "shadow": dict(hue=290, n=4, light=(0.2, 0.5), chroma=0.08),
        "sand": dict(hue=65, n=6, light=(0.4, 0.95), chroma=0.1, dark_target=20, shift_dark=40),
        "rock": dict(hue=35, n=5, light=(0.3, 0.8), chroma=0.1, dark_target=300),
        "sky": dict(hue=240, n=5, light=(0.45, 0.95), chroma=0.12, light_target=60, shift_light=60),
        "sun": dict(hue=85, n=3, light=(0.85, 0.99), chroma=0.12),
        "cloth": dict(hue=180, n=4, light=(0.35, 0.8), chroma=0.09),
        "skin": dict(hue=45, n=4, light=(0.35, 0.82), chroma=0.08),
    }),
    "ocean": _p({
        "deep": dict(hue=255, n=5, light=(0.15, 0.45), chroma=0.09),
        "sea": dict(hue=215, n=6, light=(0.3, 0.92), chroma=0.12, light_target=170, shift_light=30),
        "coral": dict(hue=15, n=5, light=(0.35, 0.88), chroma=0.15),
        "kelp": dict(hue=125, n=4, light=(0.3, 0.75), chroma=0.11),
        "sand": dict(hue=75, n=4, light=(0.5, 0.92), chroma=0.08),
        "glow": dict(hue=180, n=3, light=(0.75, 0.97), chroma=0.12),
    }),
    "snow": _p({
        "night": dict(hue=265, n=5, light=(0.15, 0.6), chroma=0.06),
        "snow": dict(hue=235, n=5, light=(0.55, 0.98), chroma=0.04, light_target=230),
        "pine": dict(hue=165, n=4, light=(0.2, 0.55), chroma=0.07),
        "fire": dict(hue=50, n=5, light=(0.45, 0.97), chroma=0.17, dark_target=20, shift_dark=30),
        "wood": dict(hue=45, n=4, light=(0.22, 0.6), chroma=0.07),
        "wool": dict(hue=10, n=4, light=(0.3, 0.75), chroma=0.13),
    }),
}

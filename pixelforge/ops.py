"""JSON operation layer: lets a model send a batch of edits in one call.

Example batch:
[
  {"op": "layer", "name": "body"},
  {"op": "ellipse", "cx": 16, "cy": 18, "rx": 9, "ry": 7, "c": "red:2"},
  {"op": "shade", "mask": {"layer": "body"}, "ramp": "red", "light": [-1, -1], "levels": [1, 2, 3, 4]},
  {"op": "outline", "color": "auto"},
  {"op": "patch", "x": 12, "y": 14, "text": "0_0\\n_4_"}
]

Masks: {"rect":[x,y,w,h]}, {"ellipse":[cx,cy,rx,ry]}, {"polygon":[[x,y],...]},
{"layer":"name"}, {"color":"ramp:level"}, {"region":"name"}, {"all":true};
combine with {"and":[m1,m2]}, {"or":[...]}, {"minus":[m1,m2]}.
"""
from __future__ import annotations

import numpy as np

from .canvas import ellipse_mask, polygon_mask


def build_mask(doc, spec):
    if spec is None:
        return doc.L > 0
    if "rect" in spec:
        x, y, w, h = spec["rect"]
        m = np.zeros((doc.h, doc.w), bool)
        m[max(0, y):y + h, max(0, x):x + w] = True
        return m
    if "ellipse" in spec:
        return ellipse_mask(doc.h, doc.w, *spec["ellipse"])
    if "polygon" in spec:
        return polygon_mask(doc.h, doc.w, spec["polygon"])
    if "layer" in spec:
        return doc.layers[spec["layer"]] > 0
    if "color" in spec:
        cs = spec["color"] if isinstance(spec["color"], list) else [spec["color"]]
        src = doc.layers[spec["on"]] if "on" in spec else doc.composite()
        return np.isin(src, [doc.pal.c(c) for c in cs])
    if "ramp" in spec:
        idx = [i for i, (r, _) in enumerate(doc.pal.info) if r == spec["ramp"]]
        src = doc.layers[spec["on"]] if "on" in spec else doc.composite()
        return np.isin(src, idx)
    if "region" in spec:
        return doc.regions[spec["region"]].copy()
    if spec.get("all"):
        return np.ones((doc.h, doc.w), bool)
    if "and" in spec:
        ms = [build_mask(doc, s) for s in spec["and"]]
        return np.logical_and.reduce(ms)
    if "or" in spec:
        ms = [build_mask(doc, s) for s in spec["or"]]
        return np.logical_or.reduce(ms)
    if "minus" in spec:
        a, b = (build_mask(doc, s) for s in spec["minus"])
        return a & ~b
    raise ValueError(f"unknown mask {spec}")


def apply_ops(doc, ops):
    """Run a list of ops. Returns a list of short results (errors don't stop the batch)."""
    log = []
    for i, o in enumerate(ops):
        o = dict(o)
        name = o.pop("op")
        try:
            if name == "layer":
                doc.layer(o["name"])
            elif name == "hide":
                doc.hidden.add(o["name"])
            elif name == "show":
                doc.hidden.discard(o["name"])
            elif name == "px":
                doc.px(o["x"], o["y"], o["c"])
            elif name == "pixels":
                doc.pixels([tuple(p) for p in o["pts"]], o["c"])
            elif name == "line":
                doc.line(o["x0"], o["y0"], o["x1"], o["y1"], o["c"], mode=o.get("mode", "even"))
            elif name == "polyline":
                doc.polyline([tuple(p) for p in o["pts"]], o["c"], closed=o.get("closed", False))
            elif name == "rect":
                doc.rect(o["x"], o["y"], o["w"], o["h"], o["c"], fill=o.get("fill", True))
            elif name == "ellipse":
                doc.ellipse(o["cx"], o["cy"], o["rx"], o["ry"], o["c"], fill=o.get("fill", True))
            elif name == "polygon":
                doc.polygon([tuple(p) for p in o["pts"]], o["c"], fill=o.get("fill", True))
            elif name == "fill":
                doc.fill(o["x"], o["y"], o["c"], sample=o.get("sample", "layer"))
            elif name == "paint":
                doc.apply_mask(build_mask(doc, o["mask"]), o["c"])
            elif name == "replace":
                doc.replace(o["old"], o["new"], build_mask(doc, o["mask"]) if "mask" in o else None)
            elif name == "regions":
                doc.paint_regions(o.get("x", 0), o.get("y", 0), o["text"], o["map"], tuple(o.get("light", (-1, -1))))
            elif name == "patch":
                doc.patch(o["x"], o["y"], o["text"])
            elif name == "mirror":
                doc.mirror(o.get("axis", "x"), o.get("center"), o.get("direction", "lr"))
            elif name == "copy":
                doc.copy_region(o["x"], o["y"], o["w"], o["h"], o["dx"], o["dy"], o.get("flip"))
            elif name == "ramp_step":
                doc.ramp_step(build_mask(doc, o.get("mask")), o["delta"])
            elif name == "gradient":
                doc.gradient(build_mask(doc, o.get("mask")), o["ramp"], tuple(o.get("direction", (0, 1))),
                             o.get("levels"), o.get("dither", True), o.get("span"), o.get("noise", 0.0), o.get("seed", 0))
            elif name == "shade":
                doc.shade(build_mask(doc, o.get("mask")), o["ramp"], tuple(o.get("light", (-1, -1))),
                          o.get("levels"), o.get("profile", "dome"), o.get("depth", 1.0), o.get("shares"),
                          o.get("ao", 0.0), o.get("dither", False))
            elif name == "outline":
                doc.outline(o.get("layer"), o.get("color", "auto"), o.get("inner", False),
                            o.get("selective", True), tuple(o.get("light", (-1, -1))), o.get("corners", False))
            elif name == "scatter":
                doc.scatter(build_mask(doc, o.get("mask")), o["c"], o.get("density", 0.05), o.get("seed", 0), o.get("cluster", 2))
            elif name == "despeckle":
                log.append(f"despeckled {doc.despeckle(build_mask(doc, o['mask']) if 'mask' in o else None)}")
            elif name == "region":
                doc.regions[o["name"]] = build_mask(doc, o["mask"])
            elif name == "clumps":
                from .materials import clumps
                clumps(doc, build_mask(doc, o.get("mask")), o["ramp"], o.get("levels"), tuple(o.get("light", (-1, -1))),
                       tuple(o.get("size", (2, 4))), o.get("spacing"), o.get("seed", 0), o.get("profile", "dome"))
            elif name == "blocks":
                from .materials import blocks
                moss = (o["moss"]["ramp"], o["moss"].get("levels")) if o.get("moss") else None
                blocks(doc, build_mask(doc, o.get("mask")), o["ramp"], o.get("levels"), tuple(o.get("light", (-1, -1))),
                       tuple(o.get("block", (9, 6))), o.get("jitter", 2), o.get("bond", True), o.get("seed", 0), moss=moss)
            elif name == "strands":
                from .materials import strands
                strands(doc, build_mask(doc, o.get("mask")), o["ramp"], o.get("levels"), tuple(o.get("light", (-1, -1))),
                        o.get("direction", "v"), tuple(o.get("length", (3, 7))), o.get("density", 0.25), o.get("seed", 0))
            elif name == "light_spill":
                from .materials import light_spill
                tint = (o["tint"]["ramp"], o["tint"]["levels"]) if o.get("tint") else None
                light_spill(doc, o["x"], o["y"], o["radius"], build_mask(doc, o["mask"]) if "mask" in o else None,
                            o.get("strength", 2), tint, o.get("dither", True))
            elif name == "rim_light":
                from .materials import rim_light
                rim_light(doc, build_mask(doc, o.get("mask")), tuple(o.get("light", (-1, -1))), o.get("width", 1),
                          o.get("step", 1), o.get("color"))
            elif name == "cast_shadow":
                from .materials import cast_shadow
                cast_shadow(doc, build_mask(doc, o["mask"]), tuple(o.get("light", (-1, -1))), o.get("length", 6),
                            build_mask(doc, o["ground"]) if "ground" in o else None)
            elif name == "light_pass":
                from .materials import light_pass
                light_pass(doc, build_mask(doc, o["lit"]), o.get("shadow", -1), o.get("boost", 0),
                           build_mask(doc, o["core"]) if "core" in o else None, o.get("feather", 2),
                           build_mask(doc, o["keep"]) if "keep" in o else None)
            elif name == "snapshot":
                doc.snapshot(o["name"])
            elif name == "restore":
                doc.restore(o["name"])
            elif name == "flatten":
                doc.flatten()
            else:
                raise ValueError(f"unknown op '{name}'")
            log.append(f"{i}:{name} ok")
        except Exception as e:  # keep going, report
            log.append(f"{i}:{name} ERROR {type(e).__name__}: {e}")
    return log

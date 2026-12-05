"""The harbor buildings' materials, shared by texture_harbor.py (one building) and dress_layout.py (a whole layout), so
the two can never drift apart: the palettes (each house's own paint and character), the slot -> matlib recipe table,
and the plinth finder. Moved here unchanged from texture_harbor.py on 3 Dec.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import matlib as ML

# v2 character (3 Dec): each house also gets its own stone tint, slate shade, timber wear, curtain colour and foundation
# damp, so a row of houses built from one library does not read as one house repeated
PALETTES = {
    "blue": dict(shutter="#3d5e7a", door="#2f4a3a", frame="#d9d3c4", wash=None,
                 tint=None, roof="#4b5159", timber=0.3, curtain="#6e5c4a", damp=0.8),
    "green": dict(shutter="#3e5e44", door="#6a2a22", frame="#d9d3c4", wash=None,
                  tint="#f1f2fa", roof="#454b54", timber=0.38, curtain="#7a6a52", damp=0.85),       # cooler granite
    "red": dict(shutter="#7a2e26", door="#33465e", frame="#e0dacb", wash="#d8cfbd",
                tint="#fff6ea", roof="#55524f", timber=0.3, curtain="#8c5e4c", damp=0.75),         # older, warmer slate
    "cream": dict(shutter="#c9bfa6", door="#4a3524", frame="#e2dccd", wash="#e0d6c2",
                  tint="#fff0de", roof="#514f4c", timber=0.45, curtain="#5f6b70", damp=1.0),        # by the shore
}
# the palette each approved building is reviewed in (tools/jobs_phase2.ps1, $bpal)
BUILDING_PALETTE = {"harbor-house": "blue", "townhouse-narrow": "green", "townhouse-wide": "red",
                    "fisherman-cottage": "cream", "lighthouse": "blue"}
# the four landmarks (final geometry approved 4 Dec): the palettes they wore in every layout B review
# (dress_layout.LANDMARK_PALETTE, chosen so no two neighbours share one)
LANDMARK_PALETTE = {"tavern-v2": "red", "chandler-shop-v2": "green", "warehouse-v2": "blue",
                    "merchant-house-v2": "cream"}


def glass(name):
    g = ML.N(name)
    p = g.coords("Object")
    wob = g.noise(p, 3.0, 2.0, 0.5)
    g.set(color=ML.srgb("#141a1e"), rough=g.add(0.04, g.mul(wob, 0.06)), metal=0.0, spec=0.6)
    return g.mat


def plants(name):
    g = ML.N(name)
    p = g.coords("Object")
    v = g.voronoi(p, 40.0, out="Distance")
    flower = g.ss(0.25, 0.1, v)
    col = g.cmix(ML.srgb("#3c5a2a"), ML.srgb("#5e7a34"), g.noise(p, 12.0, 3.0, 0.5))
    col = g.cmix(col, ML.srgb("#b8486a"), g.mul(flower, g.ss(0.5, 0.6, g.noise(p, 5.0, 2.0, 0.5))))
    col = g.cmix(col, ML.srgb("#e8e0c8"), g.mul(flower, g.ss(0.6, 0.5, g.noise(p, 5.0, 2.0, 0.5))))
    g.set(color=col, rough=0.8, normal=g.bump(g.noise(p, 30.0, 3.0, 0.5), 0.6, 0.02))
    return g.mat


def recipes(palette, recipe="v1", footing=None, tag=""):
    """Slot name -> a function that makes that slot's material. tag is added to every material name (one set per
    building in a layout)."""
    P = PALETTES[palette]
    V2 = recipe == "v2"
    n = lambda s: "H_" + s + tag
    return {
        "Stone": lambda: ML.rubble_wall(n("Stone"), wash=P["wash"], tint=P["tint"]) if V2 else ML.stone_wall(n("Stone"), "coastal", wash=P["wash"]),
        "Dressed": lambda: ML.dressed_stone(n("Dressed"), style="v2", footing=footing, damp=P["damp"]) if V2 else ML.dressed_stone(n("Dressed")),
        "Roof": lambda: ML.slate(n("Roof"), P["roof"]) if V2 else ML.slate(n("Roof")),
        "Timber": lambda: ML.timber(n("Timber"), "dark_structural", coords="UV", weather=P["timber"] if V2 else 0.3, style=recipe),
        "Shutter": lambda: ML.painted_wood(n("Shutter"), P["shutter"], "door_oak", wear=0.3, style=recipe),
        "Door": lambda: ML.painted_wood(n("Door"), P["door"], "door_oak", wear=0.4, style=recipe),
        "WinFrame": lambda: ML.painted_wood(n("WinFrame"), P["frame"], "door_oak", wear=0.22, style=recipe),
        "Iron": lambda: ML.metal(n("Iron"), "worn_iron"),
        "Brass": lambda: ML.metal(n("Brass"), "aged_brass"),
        "Glass": lambda: ML.window_glass(n("Glass"), curtain=P["curtain"]) if V2 else glass(n("Glass")),
        "Clay": lambda: ML.plaster(n("Clay"), "#9a5a3c"),
        "Plaster": lambda: ML.plaster(n("Plaster")),
        "Cloth": lambda: ML.canvas(n("Cloth")),
        "Ground": lambda: ML.cobbles(n("Ground"), space="Object", style=recipe),
        "Plant": lambda: plants(n("Plant")),
    }


def find_footing(objs):
    """The plinth: the height level under 1.6 m with the most upward Dressed area (mesh space, the building's foot at
    z = 0). Returns (top, cx, cy, hx, hy)."""
    found = []
    area = {}                                     # the level with the most upward area is the plinth (not the steps)
    for o in objs:
        me = o.data
        for poly in me.polygons:
            m = me.materials[poly.material_index] if poly.material_index < len(me.materials) else None
            if m is None or m.name.split(".")[0] != "Dressed" or poly.normal.z < 0.95 or poly.center.z >= 1.6:
                continue
            k = round(poly.center.z, 2)
            area[k] = area.get(k, 0.0) + poly.area
            if poly.area >= 1.0:
                found.append((poly.center.z, [me.vertices[v].co for v in poly.vertices]))
    if not found:
        return None
    top = max(area, key=area.get)
    vs = [v for z, vv in found if abs(z - top) < 0.006 for v in vv]
    if not vs:
        return None
    x0, x1 = min(v.x for v in vs), max(v.x for v in vs)
    y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
    return (top, (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2)

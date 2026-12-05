"""Look-dev materials for the island kit v4 (Cycles previews, not game textures). The approved board v3 materials
(board_materials.py: grass, rock, sand, shelf, stone, walls, roofs, needles) are reused unchanged; new here:
- sea: the review found the v3 board water "a little too turquoise and bright": deeper, greyer blue-green, the
  shallows a muted green instead of turquoise, and foam only as broken lace where water meets rock, not a ring;
- masonry: coursed stone for forts, towers and retaining walls (review: "convincing fort masonry"): courses about a
  third of a stud high, block-to-block tone changes, darker joints, weathering darker toward the ground;
- wet rock for the foreshore, a paved path, dark slate and brown tile roofs, ochre walls, lantern glass, iron, hulls.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "harbor"))
import matlib as ML
import board_materials as BM
from nature_materials import ao_all


def sea(name):
    g = ML.N(name)
    p = g.coords("Object")
    near = g.sub(1.0, ao_all(g, 1.2, 8))
    shallow = g.ss(0.02, 0.55, g.sub(1.0, ao_all(g, 9.0, 8)))
    lace = g.ss(0.55, 0.72, g.noise(p, 0.7, 5.0, 0.65))
    foam = g.clamp(g.mul(g.ss(0.1, 0.45, near), lace))
    deep = g.cmix(ML.srgb("#14333a"), ML.srgb("#1b3e41"), g.ss(0.35, 0.7, g.noise(p, 0.012, 3.0, 0.5)))
    col = g.cmix(deep, ML.srgb("#2d5552"), g.mul(shallow, 0.85))
    col = g.cmix(col, ML.srgb("#d9ddd8"), g.mul(foam, 0.7))
    swell = g.add(g.mul(g.noise(g.coords("Object", (0.3, 1.0, 1.0)), 0.25, 3.0, 0.5), 0.6), g.mul(g.noise(p, 1.3, 3.0, 0.5), 0.25))
    g.set(color=col, rough=g.clamp(g.add(0.1, g.mul(foam, 0.6))), spec=0.4, normal=g.bump(swell, 0.25, 0.4))
    return g.mat


def masonry(name):
    g = ML.N(name)
    p = g.coords("Object")
    bq = g.coords("Object", (2.2, 2.2, 4.4))                    # blocks about 0.45 x 0.23 studs
    cells = g.voronoi(bq, 1.0, out="Color")
    col = g.cmix(ML.srgb("#958e81"), ML.srgb("#a9a193"), cells)
    col = g.cmul(col, g.add(0.85, g.mul(g.noise(p, 0.6, 3.0, 0.5), 0.25)))
    en = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.put(en.inputs["Vector"], bq)
    en.inputs["Scale"].default_value = 1.0
    joint = g.ss(0.07, 0.015, en.outputs["Distance"])           # mortar between the blocks
    course = g.ss(0.9, 0.97, g.wave(p, 4.4, 0.0, 0.0, "Z", "SAW"))   # level courses: coursed rubble, as forts were built
    joint = g.m("MAXIMUM", joint, course)
    col = g.cmix(col, ML.srgb("#5a554d"), g.mul(joint, 0.7))
    col = g.cmul(col, g.add(0.58, g.mul(g.ao(0.6, 6), 0.42)))
    g.set(color=col, rough=0.86, normal=g.bump(g.add(g.mul(joint, -1.0), g.mul(g.noise(p, 3.0, 3.0, 0.6), 0.3)), 0.35, 0.06))
    return g.mat


def wet_rock(name):
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmul(ML.srgb("#4d4943"), g.add(0.8, g.mul(g.noise(p, 0.5, 4.0, 0.55), 0.35)))
    col = g.cmix(col, ML.srgb("#3b3f33"), g.mul(g.ss(0.55, 0.75, g.noise(p, 0.25, 3.0, 0.5)), 0.5))
    col = g.cmul(col, g.add(0.6, g.mul(g.ao(1.0, 6), 0.4)))
    g.set(color=col, rough=0.5, normal=g.bump(g.noise(p, 1.4, 4.0, 0.6), 0.6, 0.25))
    return g.mat


def path(name):
    g = ML.N(name)
    p = g.coords("Object")
    cells = g.voronoi(p, 2.2, out="Color")
    col = g.cmix(ML.srgb("#837b6d"), ML.srgb("#9b9384"), cells)
    col = g.cmul(col, g.add(0.62, g.mul(g.ao(0.4, 6), 0.38)))
    g.set(color=col, rough=0.9)
    return g.mat


def glass(name):
    g = ML.N(name)
    g.set(color=ML.srgb("#1e2224"), rough=0.15, emit=ML.srgb("#f0c27a"), emit_strength=0.12)   # daytime: glass, not paint
    return g.mat


def table():
    t = BM.table()
    t.update({
        "WetRock": wet_rock, "Masonry": masonry, "Path": path, "Glass": glass, "Sea": sea,
        "RoofDark": lambda n: BM.flat_tex(n, "#393d44", 0.12, 2.0, 0.7),
        "RoofBrown": lambda n: BM.flat_tex(n, "#6d4f3e", 0.15, 2.0, 0.75),
        "WallOchre": lambda n: BM.flat_tex(n, "#c09a60", 0.1, 1.2, 0.85),
        "Iron": lambda n: BM.flat_tex(n, "#2a2a29", 0.1, 2.0, 0.55),
        "Hull": lambda n: BM.flat_tex(n, "#4b3a2d", 0.15, 2.0, 0.8),
    })
    return t


def apply_all():
    """Replace every placeholder material (made by name in the kit) with the look-dev one."""
    import bpy
    t = table()
    done = {}
    for name in list(t):
        m = bpy.data.materials.get(name)
        if m is None:
            continue
        new = t[name](name + "_v4")
        done[name] = new
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        for i, m in enumerate(ob.data.materials):
            if m is not None and m.name in done:
                ob.data.materials[i] = done[m.name]
    return sorted(done)

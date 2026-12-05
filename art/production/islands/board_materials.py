"""Look-dev materials for the strategy board in colour (Q14). Studs (object coordinates = board coordinates).

Not game textures: Cycles previews of the colour direction, so the island kit and the terrain can be judged in colour
instead of clay. Each material is something a Roblox board could show with one tiling texture set per material
class (grass, rock, sand, stone, roof, wall, timber, needles), which is the plan in PERFORMANCE.md; the sea's
shallows and foam come from ambient occlusion here and would be the painted sea (prototypes/board-look) in Roblox.
"""
import os, sys
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "harbor"))
import matlib as ML
from nature_materials import ao_all


def grass(name):
    """Coastal turf: green and dry drifts, darker heath, brighter on the sunny tops, a little darker on slopes."""
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmix(ML.srgb("#55652f"), ML.srgb("#80794a"), g.ss(0.38, 0.66, g.noise(p, 0.05, 3.0, 0.55)))
    col = g.cmix(col, ML.srgb("#5a4b3d"), g.mul(g.ss(0.6, 0.72, g.noise(p, 0.11, 3.0, 0.6)), 0.6))
    col = g.cmul(col, g.add(0.8, g.mul(g.noise(p, 0.9, 3.0, 0.6), 0.3)))
    col = g.cmul(col, g.add(0.72, g.mul(g.ss(0.8, 1.0, g.up()), 0.28)))
    g.set(color=col, rough=0.95, normal=g.bump(g.noise(p, 1.6, 3.0, 0.6), 0.4, 0.2))
    return g.mat


def rock(name):
    """Cliff rock: grey-brown with rain streaks running down the faces (they follow the facets) and a few weak,
    broken bedding ledges in patches, dark joints, lichen where it faces the sky. The first try (Q14 preview) had strong
    even bands every two studs: on a 15-stud cliff they read as contour lines, the harbor hill's lesson again."""
    g = ML.N(name)
    p = g.coords("Object")
    base = g.cmul(ML.srgb("#7d776c"), g.add(0.8, g.mul(g.noise(p, 0.35, 4.0, 0.55), 0.36)))
    streak = g.noise(g.coords("Object", (1.0, 1.0, 0.12)), 1.6, 3.0, 0.5)
    base = g.cmix(base, ML.srgb("#5f5a52"), g.mul(g.ss(0.5, 0.75, streak), 0.45))
    band = g.wave(p, 0.3, 9.0, 2.0, "Z", "SIN")
    patch = g.ss(0.5, 0.7, g.noise(p, 0.07, 2.0, 0.5))
    base = g.cmix(base, ML.srgb("#5d5850"), g.mul(g.mul(g.ss(0.6, 0.9, band), patch), 0.3))
    base = g.cmix(base, ML.srgb("#7f7d5c"), g.mul(g.ss(0.6, 0.88, g.up()), 0.5))
    base = g.cmul(base, g.add(0.55, g.mul(g.ao(1.2, 6), 0.45)))
    g.set(color=base, rough=0.88, normal=g.bump(g.add(g.noise(p, 1.4, 4.0, 0.6), g.mul(streak, 0.5)), 0.7, 0.3))
    return g.mat


def sand(name):
    """Beach sand: pale and warm, a darker wet band at the waterline, faint ripples."""
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmix(ML.srgb("#d8c89d"), ML.srgb("#c7b388"), g.noise(p, 0.3, 3.0, 0.5))
    col = g.cmix(col, ML.srgb("#a2927a"), g.ss(0.55, 0.15, g.zpos("Object")))
    rip = g.wave(g.coords("Object", (1.0, 0.3, 1.0)), 1.2, 3.0, 1.0, "X", "SIN")
    g.set(color=col, rough=0.9, normal=g.bump(rip, 0.15, 0.05))
    return g.mat


def shelf(name):
    g = ML.N(name)
    p = g.coords("Object")
    g.set(color=g.cmix(ML.srgb("#748f7c"), ML.srgb("#5e746b"), g.noise(p, 0.2, 3.0, 0.5)), rough=0.9)
    return g.mat


def stone(name):
    """Paths, foundations, quays and forts: pale grey dressed stone with soft variation."""
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmul(ML.srgb("#a39d91"), g.add(0.82, g.mul(g.noise(p, 1.1, 3.0, 0.55), 0.3)))
    col = g.cmul(col, g.add(0.6, g.mul(g.ao(0.6, 6), 0.4)))
    g.set(color=col, rough=0.85, normal=g.bump(g.noise(p, 3.0, 3.0, 0.6), 0.3, 0.1))
    return g.mat


def flat_tex(name, hexcol, var=0.18, scale=1.5, rough=0.8, ao=True):
    """A colour with a little noise and contact shading (walls, roofs, timber at board distance)."""
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmul(ML.srgb(hexcol), g.add(1.0 - var, g.mul(g.noise(p, scale, 3.0, 0.55), 2 * var)))
    if ao:
        col = g.cmul(col, g.add(0.62, g.mul(g.ao(0.5, 6), 0.38)))
    g.set(color=col, rough=rough)
    return g.mat


def needles(name):
    """Board pine crowns: dark green, lighter where they face the sky."""
    g = ML.N(name)
    col = g.cmix(ML.srgb("#1f2b19"), ML.srgb("#3f4f2b"), g.ss(0.2, 0.95, g.up()))
    col = g.cmul(col, g.add(0.75, g.mul(g.ao(1.0, 6), 0.25)))
    g.set(color=col, rough=0.85)
    return g.mat


def sea(name):
    """The board's water: deep teal with slow lighter and darker patches, darker towards the board's edge, turquoise
    shallows round the islands and broken white foam where the water meets the shore (the painted sea's palette)."""
    g = ML.N(name)
    p = g.coords("Object")
    near = g.sub(1.0, ao_all(g, 1.6, 8))
    shallow = g.ss(0.02, 0.5, g.sub(1.0, ao_all(g, 11.0, 8)))
    lace = g.ss(0.45, 0.66, g.noise(p, 0.6, 5.0, 0.65))
    foam = g.clamp(g.mul(g.ss(0.04, 0.35, near), g.add(0.3, g.mul(lace, 0.9))))
    deep = g.cmix(ML.srgb("#1c4a51"), ML.srgb("#25585c"), g.ss(0.35, 0.7, g.noise(p, 0.012, 3.0, 0.5)))
    col = g.cmix(deep, ML.srgb("#3c8a86"), g.mul(shallow, 0.9))
    col = g.cmix(col, ML.srgb("#e6e8e2"), g.mul(foam, 0.95))
    swell = g.add(g.mul(g.noise(g.coords("Object", (0.3, 1.0, 1.0)), 0.25, 3.0, 0.5), 0.6), g.mul(g.noise(p, 1.3, 3.0, 0.5), 0.25))
    g.set(color=col, rough=g.clamp(g.add(0.12, g.mul(foam, 0.6))), spec=0.4, normal=g.bump(swell, 0.25, 0.4))
    return g.mat


def colour(name, hexcol, rough=0.6):
    """Rings, lanes and pennants: the flat game colours, kept exactly (readability first)."""
    return ML.flat(name, hexcol, rough)


def table():
    """Material slot name -> maker, for the island kit's slots (islandkit + kit_v3)."""
    return {
        "Grass": lambda n: grass(n), "Rock": lambda n: rock(n), "Sand": lambda n: sand(n), "Shelf": lambda n: shelf(n),
        "Stone": lambda n: stone(n), "Roof": lambda n: flat_tex(n, "#4c5159", 0.14, 2.0, 0.7),
        "RoofTile": lambda n: flat_tex(n, "#8f5039", 0.16, 2.0, 0.75), "Plaster": lambda n: flat_tex(n, "#e3dccb", 0.08, 1.2, 0.85),
        "WallCream": lambda n: flat_tex(n, "#d6c59c", 0.1, 1.2, 0.85), "WallStone": lambda n: flat_tex(n, "#958e81", 0.16, 2.5, 0.85),
        "Timber": lambda n: flat_tex(n, "#6b5341", 0.18, 3.0, 0.8), "Window": lambda n: flat_tex(n, "#1d2023", 0.05, 1.0, 0.4, ao=False),
        "Trunk": lambda n: flat_tex(n, "#5e4535", 0.15, 2.0, 0.9), "Pine": lambda n: needles(n),
        "Sail": lambda n: flat_tex(n, "#d9d2bf", 0.06, 1.0, 0.8), "Flag": lambda n: colour(n, "#b8463a"),
    }

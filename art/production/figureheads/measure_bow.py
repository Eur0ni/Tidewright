"""Measures the approved ship's bow for the figurehead builders, with rays at the real surfaces (read only: never
saves the ship).

Writes bow.json (Blender metres, ship frame: bow toward -Y, up +Z):
  mount        ATT_Figurehead world matrix (the figurehead's origin and turn: 25 deg about X)
  stem_front   [z, y of the stem's front edge on the centre line, half width 0.25 m behind that edge]
  sprit_under  [y, z of the bowsprit's underside on the centre line]
  bobstay      [z, y of the first rope straight ahead of the stem on the centre line]

  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python measure_bow.py
"""
import bpy, json, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
mount = bpy.data.objects["ATT_Figurehead"].matrix_world


def cast(names, origin, direction, far=60.0):
    best = None
    for n in names:
        ob = bpy.data.objects[n]
        inv = ob.matrix_world.inverted()
        hit, loc, _, _ = ob.ray_cast(inv @ origin, (inv.to_3x3() @ direction).normalized(), distance=far)
        if hit:
            w = ob.matrix_world @ loc
            dist = (w - origin).length
            if best is None or dist < best[0]:
                best = (dist, w)
    return best[1] if best else None


HULL = ("Hull_Trim_LOD0", "Hull_LOD0")
stem = []
for i in range(0, 61):
    z = -0.5 + i * 0.1
    hit = cast(HULL, Vector((0, -40, z)), Vector((0, 1, 0)))
    if hit is None:
        continue
    side = cast(HULL, Vector((5, hit.y + 0.25, z)), Vector((-1, 0, 0)))
    stem.append([round(z, 3), round(hit.y, 4), round(side.x, 4) if side else 0.0])

sprit = []
for i in range(0, 48):
    y = -14.6 - i * 0.25
    hit = cast(("Spars_LOD0",), Vector((0, y, 1.0)), Vector((0, 0, 1)))
    if hit is not None:
        sprit.append([round(y, 3), round(hit.z, 4)])

bobstay = []
for s in stem:
    z, y = s[0], s[1]
    if z < 0.2:
        continue
    hit = cast(("Rigging_LOD0",), Vector((0, y - 0.02, z)), Vector((0, -1, 0)), far=15)
    if hit is not None:
        bobstay.append([z, round(hit.y, 4)])

data = {"mount": [list(r) for r in mount], "stem_front": stem, "sprit_under": sprit, "bobstay": bobstay}
with open(os.path.join(HERE, "bow.json"), "w") as f:
    json.dump(data, f, indent=0)
print("STEM", [s for s in stem if abs(s[0] * 2 - round(s[0] * 2)) < 1e-6])
print("SPRIT", sprit[::4])
print("BOBSTAY", bobstay[::3])

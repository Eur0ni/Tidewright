"""Figurehead 2: The Gull. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/gull_four_views.png:
a carved gull sitting on a scroll, wings folded with their long primaries crossing over the tail, head up, with a
strong hooked beak. Pass 3.

- The scroll is built like the Plain Bow's: a throat band that coils on a solid volute under the chest, and a neck
  let into the stem.
- The body (head, neck, chest, back, tail) is sculpted from blended volumes and fused with a voxel remesh.
- The wings are layered feather plates fused in a second pass with light smoothing, so their cuts stay crisp.
- The beak and eyes are added after fusing, so they keep their shape.

  blender -b --factory-startup --python build_gull_fig.py        (writes gull/gull_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "gull")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.30, 3.98), 12)
B = K.blob_el

# ---------------------------------------------------------------- body: one fused sculpt
body_els = [
    B(F, 0.42, 0.22, 0, (0.16, 0.57, 0.17), pitch=2),     # body, long, slim and level-backed
    B(F, 0.88, 0.23, 0, (0.155, 0.21, 0.20), pitch=28),   # chest
    B(F, 1.03, 0.43, 0, (0.11, 0.12, 0.20), pitch=65),    # neck, rising
    B(F, 1.11, 0.63, 0, (0.11, 0.19, 0.105), pitch=-16), # head, flat-crowned with a sloping brow
    B(F, -0.12, 0.20, 0, (0.11, 0.24, 0.035), pitch=-6),  # tail
    B(F, 1.15, 0.68, 0.11, (0.028, 0.028, 0.028), neg=True),   # eye sockets
    B(F, 1.15, 0.68, -0.11, (0.028, 0.028, 0.028), neg=True),
]
body = K.sculpt("GullBody", body_els, resolution=0.014)
body_high, body_low = K.finish(body, voxel=0.012, smooth_iters=4, target_tris=1900)
__import__("bpy").data.objects.remove(body_high)

# ---------------------------------------------------------------- wings: layered feather plates, crisp
wing_els = []
for side in (1, -1):
    s = side
    wing_els.append(B(F, 0.52, 0.30, s * 0.15, (0.045, 0.40, 0.15), pitch=-4, yaw=-s * 3, roll=s * 12))   # coverts
    for k in range(4):  # primaries: long plates stepping down and back, the last ones crossing over the tail
        wing_els.append(B(F, 0.08 - 0.09 * k, 0.30 - 0.012 * k, s * (0.165 - 0.025 * k), (0.032, 0.46, 0.062 - 0.006 * k),
                          pitch=-5, yaw=-s * (4 + 3 * k), roll=s * 10))
wings = K.sculpt("GullWings", wing_els, resolution=0.012)
wing_high, wing_low = K.finish(wings, voxel=0.010, smooth_iters=1, target_tris=1300)
__import__("bpy").data.objects.remove(wing_high)

# ---------------------------------------------------------------- the scroll under the chest (as on the Plain Bow)
E = 0.06
VC, R0, PITCH, TURNS = (-15.72, 3.66), 0.25, 0.10, 1.4
path, rad = [(-15.08, 3.32), (-15.22, 3.34), (-15.40, 3.37), (-15.58, 3.40)], [None] * 4
for i in range(int(TURNS * 360 / 9) + 1):
    ph = 180 - 9 * i
    r = R0 - PITCH * (180 - ph) / 360
    a = math.radians(ph)
    path.append((VC[0] - r * math.sin(a), VC[1] + r * math.cos(a)))
    rad.append(r)
inward, hw, th = [], [], []
for i, p in enumerate(path):
    a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
    ty, tz = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(ty, tz) or 1.0
    ny, nz = -tz / ln, ty / ln
    if rad[i] is not None:
        if (VC[0] - p[0]) * ny + (VC[1] - p[1]) * nz < 0:
            ny, nz = -ny, -nz
        hw.append(0.135 - 0.02 * (1 - rad[i] / R0))
        th.append(0.86 * PITCH * (rad[i] / R0) ** 0.15)
    else:
        if nz < 0:
            ny, nz = -ny, -nz
        hw.append(0.13)
        th.append(0.09)
    inward.append((ny, nz))
parts = [body_low, wing_low, K.band("ScrollBand", path, inward, hw, th, corner=0.02)]
parts.append(K.tube("ScrollDisc", [(-0.11, VC[0], VC[1]), (0.11, VC[0], VC[1])], [R0 - 0.02, R0 - 0.02],
                    resolution=1, bevel_res=5))
parts.append(K.profile_solid("ScrollNeck", [
    (K.stem_y(3.28) + E, 3.28), (K.stem_y(3.7) + E, 3.70), (K.stem_y(4.0) + E, 4.05), (-15.30, 4.12),
    (-15.62, 3.98), (-15.80, 3.86), (-15.66, 3.50), (-15.30, 3.36), (-15.08, 3.30)], 0.085, bevel=0.02, resolution=3))

# ---------------------------------------------------------------- crisp details, added after fusing
parts.append(K.tube("BeakUp", [F.P(1.20, 0.665), F.P(1.32, 0.655), F.P(1.42, 0.635), F.P(1.47, 0.61), F.P(1.465, 0.585)],
                    [0.058, 0.044, 0.030, 0.018, 0.008], resolution=4, bevel_res=3))
parts.append(K.tube("BeakLow", [F.P(1.20, 0.625), F.P(1.31, 0.605), F.P(1.38, 0.60), F.P(1.42, 0.605)],
                    [0.040, 0.030, 0.022, 0.008], resolution=3, bevel_res=2))   # with the gull's gonys bump
for c in (1, -1):
    parts.append(K.tube("Eye", [F.P(1.15, 0.68, c * 0.095), F.P(1.15, 0.68, c * 0.125)], [0.024, 0.019],
                        resolution=1, bevel_res=2))

ob = K.join("Figurehead_Gull_LOD0", parts)
# the rigging cut on the final mesh too (the scroll and details were added after the sculpt's cut)
for c in K.rigging_cutters():
    m = ob.modifiers.new("Cut" + c.name, "BOOLEAN")
    m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
ob = K.bake_to_mesh(ob, "Figurehead_Gull_LOD0")
for o in [o for o in __import__("bpy").data.objects if o.name.startswith("Cut")]:
    __import__("bpy").data.objects.remove(o)
ob.name = ob.data.name = "Figurehead_Gull_LOD0"  # the old object held the name until it was removed
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Gull", "pass": 3, "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)",
         "build": "body sculpt (fused, smoothed) + layered wing plates (fused, light smoothing) + scroll band/disc/neck + beak and eyes after fusing; rigging cut"}
print("FACT", facts)
K.save(os.path.join(OUT, "gull_figurehead.blend"), [ob], facts, "Figurehead_Gull")

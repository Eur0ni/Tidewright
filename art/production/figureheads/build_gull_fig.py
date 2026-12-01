"""Figurehead 2: The Gull. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/gull_four_views.png:
a carved gull sitting tall on a scroll, wings folded and crossing over the tail, head up, with a strong hooked
beak; the scroll curls under its chest and the backing is let into the stem.

Sculpted from blended volumes in the bird's own axes (looking forward and 15 deg up), fused with a voxel remesh,
cut clear of the rigging, reduced to the game budget.

  blender -b --factory-startup --python build_gull_fig.py        (writes gull/gull_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "gull")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.30, 3.95), 24)
B = K.blob_el
els = [
    B(F, 0.50, 0.24, 0, (0.20, 0.46, 0.21), pitch=4),            # body
    B(F, 0.84, 0.28, 0, (0.18, 0.22, 0.24), pitch=30),           # full chest
    B(F, 0.98, 0.50, 0, (0.12, 0.13, 0.21), pitch=62),           # neck
    B(F, 1.07, 0.71, 0, (0.125, 0.17, 0.13), pitch=-12),         # head
    B(F, 0.42, 0.31, 0.19, (0.055, 0.60, 0.19), pitch=-6, yaw=-4, roll=10),    # folded wing, left
    B(F, 0.42, 0.31, -0.19, (0.055, 0.60, 0.19), pitch=-6, yaw=4, roll=-10),   # folded wing, right
    B(F, -0.18, 0.34, 0.07, (0.045, 0.30, 0.05), pitch=-4, yaw=-6),  # wing tips crossing over the tail
    B(F, -0.18, 0.36, -0.07, (0.045, 0.30, 0.05), pitch=-4, yaw=6),
    B(F, -0.05, 0.24, 0, (0.12, 0.24, 0.035), pitch=-8),         # tail
    B(F, 1.12, 0.75, 0.11, (0.03, 0.03, 0.03), neg=True),        # eye sockets
    B(F, 1.12, 0.75, -0.11, (0.03, 0.03, 0.03), neg=True),
]
parts = [K.sculpt("GullBody", els, resolution=0.015)]

# the beak: upper mandible with a hooked tip, a smaller lower one, slightly parted
parts.append(K.tube("BeakUp", [F.P(1.18, 0.735), F.P(1.30, 0.715), F.P(1.41, 0.69), F.P(1.46, 0.655)],
                    [0.055, 0.042, 0.026, 0.012], resolution=4, bevel_res=3))
parts.append(K.tube("BeakLow", [F.P(1.18, 0.69), F.P(1.30, 0.67), F.P(1.39, 0.655)],
                    [0.040, 0.028, 0.011], resolution=3, bevel_res=2))
for c in (0.098, -0.098):
    parts.append(K.tube("Eye", [F.P(1.12, 0.75, c * 0.85), F.P(1.12, 0.75, c * 1.2)], [0.022, 0.018],
                        resolution=1, bevel_res=2))

# carved feather ridges on each folded wing (three primaries, fused into the wing so they read as cut lines)
for side in (1, -1):
    for k in range(3):
        y0 = 0.38 - 0.06 * k
        parts.append(K.tube("Feather", [F.P(0.78 - 0.08 * k, y0 + 0.02, side * (0.215 + 0.012 * k)), F.P(0.35, y0 - 0.02, side * (0.235 + 0.01 * k)),
                                         F.P(-0.25 - 0.06 * k, y0 + 0.06, side * (0.10 - 0.02 * k))], [0.035, 0.03, 0.012],
                            resolution=4, bevel_res=2))

# the scroll under the chest: a tapering tube curling forward and up
curl = []
for i in range(25):
    t = i / 24
    ang = math.radians(200 - 330 * t)
    r = 0.22 * (1 - 0.62 * t)
    centre = F.P(0.62, -0.13, 0)
    curl.append(centre + F.fwd * (r * math.cos(ang)) + F.up * (r * math.sin(ang)))
parts.append(K.tube("Scroll", curl, [0.065 * (1 - 0.5 * t) + 0.025 for t in (i / 24 for i in range(25))],
                    resolution=3, bevel_res=4))
# the bracket that carries the scroll back to the stem
E = 0.06
parts.append(K.profile_solid("Back", [(K.stem_y(3.25) + E, 3.25), (K.stem_y(3.7) + E, 3.7), (K.stem_y(4.0) + E, 4.05),
                                      (-15.18, 4.18), (-15.40, 4.05), (-15.52, 3.80), (-15.45, 3.50),
                                      (-15.30, 3.27)], 0.12, bevel=0.03, resolution=3))

raw = K.join("Gull_raw", parts)
high, low = K.finish(raw, voxel=0.013, smooth_iters=4, target_tris=3600)
low.name = "Figurehead_Gull_LOD0"
tris, high_tris = K.triangles(low), K.triangles(high)
lo = Vector([min(v.co[i] for v in low.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in low.data.vertices) for i in range(3)])
__import__("bpy").data.objects.remove(high)
K.to_mount_space(low)
facts = {"name": "The Gull", "triangles": tris, "sculpt_triangles_before_reduction": high_tris,
         "size_m (x, y, z)": [round(v, 2) for v in hi - lo], "world_bbox_min": [round(v, 3) for v in lo],
         "world_bbox_max": [round(v, 3) for v in hi], "origin": "ATT_Figurehead (25 deg about X)",
         "build": "metaball volumes + beak + curled scroll + backing -> voxel remesh 1.3 cm -> smooth -> rigging cut -> decimate"}
print("FACT", facts)
K.save(os.path.join(OUT, "gull_figurehead.blend"), [low], facts, "Figurehead_Gull")


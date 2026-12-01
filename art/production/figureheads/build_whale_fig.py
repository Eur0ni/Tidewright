"""Figurehead 4: The Whale (carved oak; the living whale in the bay is a separate asset). After
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/whale_four_views.png and Ship_Previews/whale_ship.png:
a sperm whale's head bursts forward under the bowsprit, mouth open on a row of teeth, fins at its sides, and its
body sweeps back and curls under into a scroll on the stem.

Sculpted from blended volumes (metaballs) in the whale's own axes, fused into one carved surface with a voxel
remesh, softened like sanded wood, then reduced to the game budget. The back is let into the stem.

  blender -b --factory-startup --python build_whale_fig.py        (writes whale/whale_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "whale")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.22, 3.92), 20)   # looks forward and 20 deg up, along the free wedge under the bowsprit
B = K.blob_el
els = [
    # the head: a tall rounded block (the sperm whale's case), its front blunt and a touch higher at the brow
    B(F, 0.95, 0.12, 0, (0.28, 0.82, 0.40), kind="CUBE", round_=0.14),
    B(F, 1.62, 0.20, 0, (0.27, 0.26, 0.33)),
    # behind the head the body narrows and drops towards the stem
    B(F, 0.20, -0.10, 0, (0.29, 0.42, 0.40)),
    B(F, -0.05, -0.42, 0, (0.24, 0.30, 0.36), pitch=-35),
    # the lower jaw, hanging open
    B(F, 1.00, -0.46, 0, (0.14, 0.50, 0.09), pitch=-9),
    # the mouth: carved out between the head and the jaw
    B(F, 1.10, -0.31, 0, (0.21, 0.52, 0.07), pitch=-5, neg=True),
    # fins, splayed out and back
    B(F, 0.30, -0.40, 0.30, (0.05, 0.25, 0.11), pitch=-28, yaw=45, roll=-35),
    B(F, 0.30, -0.40, -0.30, (0.05, 0.25, 0.11), pitch=-28, yaw=-45, roll=35),
    # eye sockets
    B(F, 0.58, -0.10, 0.27, (0.06, 0.07, 0.05), neg=True),
    B(F, 0.58, -0.10, -0.27, (0.06, 0.07, 0.05), neg=True),
]
body = K.sculpt("WhaleBody", els, resolution=0.02)

# the eyes: small carved balls in the sockets
parts = [body]
for c in (0.25, -0.25):
    p = F.P(0.58, -0.10, c)
    parts.append(K.tube("Eye", [p - F.side * 0.03 * (1 if c > 0 else -1), p + F.side * 0.02 * (1 if c > 0 else -1)],
                        [0.035, 0.03], resolution=1, bevel_res=3))

# teeth: a row of blunt cones along each side of the lower jaw, pointing up
for side in (1, -1):
    for i in range(8):
        a = 0.60 + i * 0.105
        base = F.P(a, -0.40 - 0.016 * i * 0.2, side * (0.075 - 0.003 * i))
        tip = base + F.up * 0.075 + F.fwd * 0.012
        parts.append(K.tube("Tooth", [base, tip], [0.024, 0.006], resolution=1, bevel_res=2))

# the tail sweeping down and curling under into a scroll (a tapering tube along a spiral)
curl = []
for i in range(23):
    t = i / 22
    ang = math.radians(-60 - 300 * t)
    r = 0.26 * (1 - 0.62 * t)
    centre = F.P(-0.18, -0.46, 0)
    curl.append(centre + F.fwd * (r * math.cos(ang)) + F.up * (r * math.sin(ang)))
parts.append(K.tube("Tail", curl, [0.14 * (1 - 0.7 * t) + 0.03 for t in (i / 22 for i in range(23))], resolution=3,
                    bevel_res=4))

# the backing let into the stem, so the carving is seated on the timber
E = 0.06
back = K.profile_solid("Back", [(K.stem_y(3.05) + E, 3.05), (K.stem_y(3.6) + E, 3.6), (K.stem_y(4.0) + E, 4.05),
                                (-15.10, 4.30), (-15.40, 4.30), (-15.45, 3.70), (-15.38, 3.20), (-15.25, 3.05)],
                       0.16, bevel=0.03, resolution=3)
parts.append(back)

raw = K.join("Whale_raw", parts)
high, low = K.finish(raw, voxel=0.016, smooth_iters=4, target_tris=3800)
low.name = "Figurehead_Whale_LOD0"
tris = K.triangles(low)
lo = Vector([min(v.co[i] for v in low.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in low.data.vertices) for i in range(3)])
high_tris = K.triangles(high)
bpy_data = __import__("bpy").data
bpy_data.objects.remove(high)
K.to_mount_space(low)
facts = {"name": "The Whale (figurehead)", "triangles": tris, "sculpt_triangles_before_reduction": high_tris,
         "size_m (x, y, z)": [round(v, 2) for v in hi - lo], "world_bbox_min": [round(v, 3) for v in lo],
         "world_bbox_max": [round(v, 3) for v in hi], "origin": "ATT_Figurehead (25 deg about X)",
         "build": "metaball volumes + teeth + curled tail + backing -> voxel remesh 1.6 cm -> smooth -> decimate"}
print("FACT", facts)
K.save(os.path.join(OUT, "whale_figurehead.blend"), [low], facts, "Figurehead_Whale")




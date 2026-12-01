"""Figurehead 3: Sea Serpent. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/sea_serpent_four_views.png:
a carved serpent whose body coils in a loop on its bracket and rises in an S to a crested, dragon-like head facing
forward, with frill fins behind the jaw and small spines down the neck.

- The body is one tapering tube along a 3D path (the loop passes from one side to the other, so it reads as a coil).
- The head is sculpted from blended volumes and fused with the neck.
- The frills, spines and eyes are crisp parts; the corbel with a wave scroll carries it on the stem.

  blender -b --factory-startup --python build_serpent_fig.py        (writes sea-serpent/sea_serpent_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "sea-serpent")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.24, 3.92), 12)
B = K.blob_el

# ---- the body: tail tucked at the stem, one loop that crosses from side to side, then an S up to the head
path, radii = [], []
for i in range(15):                     # the loop (seen from the side), drifting across the centre line
    t = i / 14
    ang = math.radians(-100 + 360 * t)
    path.append(F.P(0.40 + 0.27 * math.cos(ang), -0.45 + 0.25 * math.sin(ang), 0.12 * math.cos(math.pi * t)))
    radii.append(0.07 + 0.12 * t)
s_curve = [(0.64, -0.10, -0.05), (0.50, 0.14, -0.02), (0.58, 0.38, 0.0), (0.74, 0.54, 0.0), (0.86, 0.60, 0.0)]
for (a, b, c), r in zip(s_curve, (0.19, 0.175, 0.16, 0.145, 0.13)):
    path.append(F.P(a, b, c))
    radii.append(r)
body = K.tube("Body", path, radii, resolution=4, bevel_res=4)

# ---- the head: a dragon-like skull with a long snout and a closed mouth
head_els = [
    B(F, 0.98, 0.64, 0, (0.13, 0.19, 0.12), pitch=-6),       # skull
    B(F, 1.22, 0.61, 0, (0.09, 0.16, 0.075), pitch=-8),      # snout
    B(F, 1.12, 0.53, 0, (0.08, 0.17, 0.045), pitch=-10),     # lower jaw line
]
head = K.sculpt("Head", head_els, resolution=0.012)
raw = K.join("SerpentRaw", [body, head])
high, low = K.finish(raw, voxel=0.011, smooth_iters=2, target_tris=2600)
__import__("bpy").data.objects.remove(high)
parts = [low]

# ---- crisp details: eyes, frill fins behind the jaw, spines down the neck
for s in (1, -1):
    parts.append(K.tube("Eye", [F.P(0.99, 0.69, s * 0.10), F.P(0.99, 0.69, s * 0.13)], [0.028, 0.022],
                        resolution=1, bevel_res=2))
    for k in range(3):                  # frills: three fin plates fanning back from behind the jaw
        ang = math.radians(25 - 32 * k)
        root = F.P(0.86, 0.64, s * 0.10)
        tip = root + (F.fwd * (-math.cos(ang)) + F.up * math.sin(ang)) * (0.32 - 0.05 * k) + F.side * s * 0.06
        mid = (root + tip) / 2 + F.side * s * 0.03
        parts.append(K.plate("Frill", [root, mid, tip], (tip - root).cross(F.side).normalized(), F.side, [0.06, 0.05, 0.008],
                             0.012, sides=6))
for k in range(5):                      # spines along the top of the neck
    a, b = (0.80 - 0.07 * k, 0.70 - 0.10 * k)
    base = F.P(a, b, 0)
    parts.append(K.plate("Spine", [base, base + F.up * 0.07 + F.fwd * -0.04], F.fwd, F.side,
                         [0.03, 0.004], 0.012, sides=6))

# ---- the corbel on the stem, with a wave scroll on each side
E = 0.06


def corbel_w(z):
    return 0.09 + 0.08 * max(0.0, min(1.0, (z - 3.10) / 0.5))


corbel = K.profile_solid("Corbel", [
    (K.stem_y(3.10) + E, 3.10), (K.stem_y(3.45) + E, 3.45), (K.stem_y(3.75) + E, 3.75), (-15.45, 3.72),
    (-15.70, 3.62), (-15.55, 3.38), (-15.35, 3.20), (-15.25, 3.10)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)
parts.append(K.cut_clear(corbel))
for s in (1, -1):
    x = s * (corbel_w(3.45) + 0.012)
    sp = K.spiral_points((-15.48, 3.45), x, 0.13, 0.02, math.radians(70), 1.25, n=18, clockwise=(s > 0))
    parts.append(K.cut_clear(K.tube("Wave", sp, [0.034 - 0.02 * i / 18 for i in range(19)], resolution=1, bevel_res=1)))

ob = K.join("Figurehead_SeaSerpent_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "Sea Serpent", "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)",
         "build": "coiled tube body + sculpted head (fused) + frills, spines, eyes + corbel with wave scrolls"}
print("FACT", facts)
K.save(os.path.join(OUT, "sea_serpent_figurehead.blend"), [ob], facts, "Figurehead_SeaSerpent")

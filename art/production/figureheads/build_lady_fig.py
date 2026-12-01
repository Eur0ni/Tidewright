"""Figurehead 5: Lady of the Lantern (a harbor figure, not a saint). After
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/lady_of_the_lantern_four_views.png and Ship_Previews: a robed
woman on a scroll, leaning forward with the stem, her right arm raised forward holding a lantern, her left hand
gathering the robe, a cloak falling behind her to the stem.

- The figure (robe, torso, head, hair, cloak, arms, carved drapery folds) is sculpted from blended volumes and
  fused with a voxel remesh.
- The lantern is a crisp modelled piece: a hexagonal glass body in a brass frame, a cap and a loop.
- The corbel carries her on the stem. Rigging cut per part.

  blender -b --factory-startup --python build_lady_fig.py        (writes lady-of-the-lantern/lady_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
import bmesh
from mathutils import Vector, Matrix

K.clear_scene()
OUT = os.path.join(K.HERE, "lady-of-the-lantern")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.30, 3.22), -20)   # her feet on the corbel; she leans forward 20 deg with the stem
B = K.blob_el
# The body is a loft of measured sections up her height (b): flared hem, waist, bust, shoulders wider than the
# waist, a slim neck, so the human proportions survive the fusing. (b, half width, half depth, forward shift)
SECTIONS = [(0.00, 0.22, 0.19, 0.02), (0.12, 0.205, 0.17, 0.02), (0.35, 0.18, 0.15, 0.01), (0.60, 0.155, 0.13, 0.0),
            (0.80, 0.125, 0.105, 0.0), (0.95, 0.15, 0.115, 0.015), (1.06, 0.19, 0.105, 0.0), (1.13, 0.17, 0.09, 0.0),
            (1.18, 0.08, 0.065, 0.0), (1.22, 0.045, 0.045, 0.01), (1.26, 0.045, 0.045, 0.015)]
bm = bmesh.new()
rings = []
for b, hw, hd, fwd_shift in SECTIONS:
    ring = []
    for k in range(20):
        t = 2 * math.pi * k / 20
        ring.append(bm.verts.new(F.P(fwd_shift + hd * math.cos(t), b, hw * math.sin(t))))
    rings.append(ring)
for r0, r1 in zip(rings, rings[1:]):
    for k in range(20):
        bm.faces.new((r0[k], r0[(k + 1) % 20], r1[(k + 1) % 20], r1[k]))
bm.faces.new(list(reversed(rings[0])))
bm.faces.new(rings[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
torso = K.mesh_object("Torso", bm)
head = K.sculpt("Head", [
    B(F, 0.03, 1.36, 0, (0.078, 0.092, 0.105)),         # head
    B(F, 0.115, 1.345, 0, (0.016, 0.022, 0.028)),       # nose
    B(F, -0.05, 1.40, 0, (0.062, 0.06, 0.06)),          # hair gathered at the back
], resolution=0.010)
cloak = K.plate("Cloak", [F.P(-0.09, 1.14), F.P(-0.15, 0.80), F.P(-0.18, 0.40), F.P(-0.17, 0.06)],
                F.side, F.fwd, [0.20, 0.22, 0.24, 0.24], 0.05, sides=8)
fig = K.join("Lady", [torso, head, cloak])
# the arms: right raised forward to the lantern, left down gathering the robe
r_sh, r_el, r_ha = F.P(0.00, 1.12, -0.16), F.P(0.17, 1.20, -0.22), F.P(0.34, 1.36, -0.20)
l_sh, l_el, l_ha = F.P(0.00, 1.12, 0.16), F.P(0.06, 0.92, 0.20), F.P(0.10, 0.74, 0.17)
arms = [K.tube("ArmR", [r_sh, r_el, r_ha], [0.050, 0.040, 0.032], resolution=3, bevel_res=3),
        K.tube("ArmL", [l_sh, l_el, l_ha], [0.050, 0.042, 0.035], resolution=3, bevel_res=3)]
# carved drapery: soft folds running down the robe (they fuse into grooves and ridges)
folds = []
for k, c in enumerate((-0.12, -0.05, 0.03, 0.10)):
    folds.append(K.tube("Fold", [F.P(0.13, 0.95, c * 0.7), F.P(0.17, 0.55, c), F.P(0.20, 0.08, c * 1.3)],
                        [0.022, 0.03, 0.034], resolution=3, bevel_res=2))
raw = K.join("LadyRaw", [fig] + arms + folds)
high, low = K.finish(raw, voxel=0.009, smooth_iters=1, target_tris=3300)
__import__("bpy").data.objects.remove(high)
parts = [low]

# the lantern hanging from her raised hand: hexagonal glass body, brass frame posts, cap, loop
lan = r_ha - F.up * 0.15
bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.055, radius2=0.055, depth=0.14,
                      matrix=Matrix.Translation(lan) @ F.quat().to_matrix().to_4x4() @ Matrix.Rotation(math.pi / 2, 4, "X"))
parts.append(K.mesh_object("LanternGlass", bm))
for k in range(6):
    a = math.pi / 3 * k
    off = F.fwd * (0.058 * math.cos(a)) + F.side * (0.058 * math.sin(a))
    parts.append(K.tube("Post", [lan + off - F.up * 0.075, lan + off + F.up * 0.075], [0.008, 0.008], resolution=1, bevel_res=1))
parts.append(K.tube("Cap", [lan + F.up * 0.07, lan + F.up * 0.11], [0.068, 0.02], resolution=1, bevel_res=2))
parts.append(K.tube("Base", [lan - F.up * 0.085, lan - F.up * 0.065], [0.066, 0.066], resolution=1, bevel_res=2))
loop = [r_ha + F.up * 0.0 + F.fwd * (0.025 * math.cos(t)) + F.up * (0.025 * math.sin(t)) - F.up * 0.035
        for t in (2 * math.pi * k / 10 for k in range(11))]
parts.append(K.tube("Loop", loop, [0.007] * 11, resolution=2, bevel_res=1, caps=False))

E = 0.06


def corbel_w(z):
    return 0.10 + 0.08 * max(0.0, min(1.0, (z - 2.95) / 0.35))


parts.append(K.cut_clear(K.profile_solid("Corbel", [
    (K.stem_y(2.95) + E, 2.95), (K.stem_y(3.15) + E, 3.15), (K.stem_y(3.35) + E, 3.35), (-15.32, 3.32),
    (-15.55, 3.24), (-15.42, 3.06), (-15.20, 2.95)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)))
for s in (1, -1):
    sp = K.spiral_points((-15.38, 3.16), s * (corbel_w(3.16) + 0.012), 0.09, 0.015, math.radians(70), 1.2, n=16,
                         clockwise=(s > 0))
    parts.append(K.cut_clear(K.tube("Wave", sp, [0.028 - 0.016 * i / 16 for i in range(17)], resolution=1, bevel_res=1)))

ob = K.join("Figurehead_LadyOfTheLantern_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "Lady of the Lantern", "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)",
         "build": "robed figure sculpt with drapery folds and arms (fused) + modelled lantern + corbel with wave scrolls"}
print("FACT", facts)
K.save(os.path.join(OUT, "lady_figurehead.blend"), [ob], facts, "Figurehead_LadyOfTheLantern")

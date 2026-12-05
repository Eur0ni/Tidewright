"""Figurehead 5: Lady of the Lantern (a harbor figure, not a saint). After
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/lady_of_the_lantern_four_views.png and Ship_Previews.

Pass 2 (5 Dec, consolidated review: "pose approved; develop into a full sculpture: face, hair, hands, layered
clothing, cloak, drapery, a detailed lantern raised slightly; final geometry approval before materials").
Kept from pass 1: the approved pose (she leans forward with the stem, right arm raised forward with the lantern,
left hand at her hip gathering the robe), her height and proportions, the corbel with its wave scrolls, the mount.
New, each its own carved piece so Stage B can paint it (part tags):
- Robe: the gown lofted from measured sections, deep folds from the waist to the hem and folds radiating from the
  left hand that gathers the cloth; a loose right sleeve that opens and droops at the elbow; a full left sleeve;
  a wrap overdress (two lapels crossing on the bodice), a collar band and cuffs.
- Sash: a band at the waist with a knot and two hanging ends.
- Cloak: a mantle over both shoulders (it covers the left shoulder and slips behind the raised right arm) falling
  down her back in folds that deepen towards the hem; a brooch pins it at the left shoulder.
- Skin: the head (brow, eye sockets, eyes with carved lids, nose, cheeks, lips, chin) and neck; the bare right
  forearm and the fist that holds the lantern's ring; the left fist gripping the gathered robe.
- Hair: parted in the middle, waves swept back over the ears into a coiled bun.
- Lantern (brass and glass): hexagonal glass body, six posts, bands and a middle bar, a roof with a rim, chimney
  and cap, a base with a drop finial, the ring held in her fist. It hangs plumb (world vertical), raised 5 cm.
Pass 3 (6 Dec, sculpture pass before final geometry approval; pose, mount and lantern approved and kept):
- face: a shorter lower face (the chin sat low: eye-to-nose was 4 cm, nose-to-chin 6) and fuller cheeks; eyeballs set
  in deeper sockets under heavier upper lids (pass 2's thin slits read as closed eyes); a nose with a bridge, a round
  tip and nostril wings; fuller lips with a cupid's bow and a lower lip that catches the light;
- hair: six waved strands a side with a stronger wave, volume over the temples and ears, a bigger, lower bun;
- the lantern hand: four separate fingers curled round the lantern's ring and the thumb over them (pass 2: a blob);
  the left hand's fingers curl round the gathered gown the same way;
- gown: deeper folds, six from the waist to the hem and four pulled to the left hand;
- cloak: bigger, softer folds that deepen to the hem, a flare out on her left side as on the sheet, a curved hem
  (longest at the back) and rolled front edges.
Pass 4 (6 Dec, Q22 conditional approval: a small local correction, no redesign; pose, mount, lantern, cloak, gown kept):
- the face read as a mask: the face block stood 9 mm proud of the skull like a plate, with a tall flat forehead.
  Now the face sits back into the skull, a domed forehead runs into the brow, temples, the apples of the cheeks and
  the jaw line round the sides into the head, and the hairline comes down a little;
- the lantern hand: the back of the hand was one thick dome. Now it is flatter and tapers from the knuckles to the
  wrist, with four knuckles where the fingers start;
- the eye line sat 62% down the head (under a tall skull and a blank forehead): the eyes, lids, brows and the top of
  the nose are 8 mm higher and the skull and hair mass 1.5 cm lower, so the eyes sit near the middle as on the sheet;
- the head with its hair was big for the shoulders (shoulders 2.2 head widths): head, lids and hair scaled 94% about
  the neck's base and lifted 10 mm, so the neck reads longer, as on the sheet.
Big masses are fused per piece (voxel remesh); lids, lapels, sash, brooch and the lantern are crisp parts placed on
the fused surfaces (ray cast). Rigging cut per piece.

  blender -b --factory-startup --python build_lady_fig.py        (writes lady-of-the-lantern/lady_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

K.clear_scene()
OUT = os.path.join(K.HERE, "lady-of-the-lantern")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.30, 3.22), -20)   # her feet on the corbel; she leans forward 20 deg with the stem
B = K.blob_el
MB = K.MB_SHRINK
VZ, VX, VY = Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))

# The gown: measured sections up her height (b, half width, half depth, forward shift): flared hem, hips, waist,
# bust, shoulders, sloping up to a high neckline.
SECTIONS = [(0.00, 0.235, 0.205, 0.03), (0.05, 0.222, 0.192, 0.028), (0.18, 0.200, 0.170, 0.02),
            (0.40, 0.178, 0.148, 0.01), (0.62, 0.168, 0.132, 0.0), (0.76, 0.152, 0.116, 0.0),
            (0.88, 0.124, 0.098, 0.0), (0.97, 0.140, 0.112, 0.016), (1.04, 0.162, 0.108, 0.01),
            (1.10, 0.182, 0.098, 0.0), (1.15, 0.155, 0.086, 0.0), (1.18, 0.090, 0.064, 0.0),
            (1.205, 0.052, 0.050, 0.004)]


def section(b):
    if b <= SECTIONS[0][0]:
        return SECTIONS[0][1:]
    for s0, s1 in zip(SECTIONS, SECTIONS[1:]):
        if s0[0] <= b <= s1[0]:
            t = (b - s0[0]) / (s1[0] - s0[0])
            return tuple(x + (y - x) * t for x, y in zip(s0[1:], s1[1:]))
    return SECTIONS[-1][1:]


def gown_pt(b, th, extra=0.0):
    """A point on the gown at height b and angle th (degrees: 0 front, 90 her left, -90 her right), lifted by extra."""
    hw, hd, sh = section(b)
    t = math.radians(th)
    return F.P(sh + (hd + extra) * math.cos(t), b, (hw + extra) * math.sin(t))


def loft(name, rows, n=24):
    bm = bmesh.new()
    rings = []
    for b, hw, hd, sh in rows:
        rings.append([bm.verts.new(F.P(sh + hd * math.cos(2 * math.pi * k / n), b, hw * math.sin(2 * math.pi * k / n)))
                      for k in range(n)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return K.mesh_object(name, bm)


def run(b0, b1, th0, th1, n=6, bend=0.0):
    return [(b0 + (b1 - b0) * i / (n - 1), th0 + (th1 - th0) * i / (n - 1) + bend * math.sin(math.pi * i / (n - 1)))
            for i in range(n)]


def fold(name, pts_bt, r0, r1, sink=0.45):
    """A drapery fold: a tube lying in the gown's surface (sunk by `sink` of its radius), growing from r0 to r1."""
    n = len(pts_bt)
    radii = [r0 + (r1 - r0) * i / (n - 1) for i in range(n)]
    return K.tube(name, [gown_pt(b, th, -sink * r) for (b, th), r in zip(pts_bt, radii)], radii,
                  resolution=3, bevel_res=2)


def ring(name, centre, normal, radius, r, n=10):
    u = normal.orthogonal().normalized()
    v = normal.normalized().cross(u)
    pts = [centre + (u * math.cos(t) + v * math.sin(t)) * radius for t in (2 * math.pi * k / n for k in range(n + 1))]
    return K.tube(name, pts, [r] * (n + 1), resolution=1, bevel_res=1, caps=False)


def drop(ob):
    bpy.data.objects.remove(ob)


# ---------------------------------------------------------------- the arms (the approved pose; the lantern hand 5 cm higher)
R_SH, R_EL, R_WR = F.P(0.0, 1.11, -0.155), F.P(0.17, 1.22, -0.22), F.P(0.315, 1.385, -0.21)
L_SH, L_EL, L_WR = F.P(0.0, 1.11, 0.155), F.P(0.06, 0.92, 0.20), F.P(0.095, 0.77, 0.182)

# ---------------------------------------------------------------- Robe (fused)
gown = [loft("GownBody", SECTIONS)]
for th0, th1, r1 in ((-86, -92, 0.042), (-64, -68, 0.048), (-42, -45, 0.052), (-20, -22, 0.048), (2, 2, 0.052),
                     (23, 27, 0.044)):                                            # waist to hem (pass 3: deeper)
    gown.append(fold("GownFold", run(0.84, 0.02, th0, th1), 0.014, r1, sink=0.3))
for th1, b1, r1 in ((40, 0.02, 0.042), (62, 0.02, 0.048), (86, 0.03, 0.042), (108, 0.05, 0.036)):
    gown.append(fold("GownFold", run(0.71, b1, 60, th1, bend=5), 0.024, r1, sink=0.3))   # pulled into her left hand
for th1 in (34, 84):
    gown.append(fold("GownFold", run(0.73, 0.86, 60, th1), 0.02, 0.01))
gown.append(K.sculpt("GownBunch", [B(F, 0.085, 0.71, 0.15, (0.03, 0.035, 0.05))], resolution=0.006))   # cloth in the fist
arm_r = (R_EL - R_SH).normalized()
gown.append(K.tube("GownSleeveR", [R_SH, R_SH.lerp(R_EL, 0.5), R_EL + arm_r * 0.02], [0.05, 0.045, 0.056],
                   resolution=4, bevel_res=3))
gown.append(K.blobs("GownDrapeR", [(R_SH.lerp(R_EL, 0.68) - VZ * 0.042, 1.0, (0.034 / MB, 0.06 / MB, 0.034 / MB),
                                    arm_r.to_track_quat("Y", "Z"), False)], resolution=0.006))   # the loose sleeve hangs
gown.append(K.tube("GownSleeveL", [L_SH, L_EL, L_WR], [0.05, 0.043, 0.038], resolution=4, bevel_res=3))
raw = K.join("GownRaw", gown)
high, robe = K.finish(raw, voxel=0.008, smooth_iters=2, target_tris=3100)
drop(high)
parts = [robe]

# crisp robe parts: the wrap overdress lapels crossing on the bodice, collar band, cuffs
for s in (1, -1):
    bt = ((1.175, 50), (1.11, 36), (1.04, 20), (0.97, 9), (0.90, 3))
    pts = [gown_pt(b, s * th, 0.005) for b, th in bt]
    nd = [(F.fwd * math.cos(math.radians(s * th)) + F.side * math.sin(math.radians(s * th))) for b, th in bt]
    wd = [(q - p).cross(n).normalized() for p, q, n in zip(pts, pts[1:] + [pts[-1] + (pts[-1] - pts[-2])], nd)]
    parts.append(K.plate("GownLapel", pts, wd, nd, [0.02, 0.022, 0.02, 0.016, 0.01], 0.009, sides=6))
parts.append(ring("GownCollar", F.P(0.004, 1.2, 0), F.up, 0.054, 0.011))   # (pass 3: covers the gown's top rim)
parts.append(ring("GownCuff", R_EL + arm_r * 0.02, arm_r, 0.054, 0.008))
arm_l = (L_WR - L_EL).normalized()
parts.append(ring("GownCuff", L_WR - arm_l * 0.004, arm_l, 0.038, 0.007))

# ---------------------------------------------------------------- Sash
parts.append(K.tube("SashBand", [gown_pt(0.88, th, 0.009) for th in range(0, 361, 30)], [0.014] * 13,
                    resolution=1, bevel_res=1, caps=False))
kt = math.radians(32)                                     # the knot: a short fat roll across the band
kd = F.side * math.cos(kt) - F.fwd * math.sin(kt)
kp = gown_pt(0.88, 32, 0.018)
parts.append(K.tube("SashKnot", [kp - kd * 0.016, kp, kp + kd * 0.016], [0.015, 0.02, 0.015], resolution=2, bevel_res=2))
for ths, b_end in (((28, 27, 25, 24), 0.64), ((36, 39, 42, 44), 0.60)):
    bs = [0.86, 0.80, 0.72, b_end]
    pth = [gown_pt(b, th, 0.014) for b, th in zip(bs, ths)]
    wd = [F.side * math.cos(math.radians(th)) - F.fwd * math.sin(math.radians(th)) for th in ths]
    td = [F.fwd * math.cos(math.radians(th)) + F.side * math.sin(math.radians(th)) for th in ths]
    parts.append(K.plate("SashEnd", pth, wd, td, [0.016, 0.02, 0.022, 0.02], 0.008, sides=6))

# ---------------------------------------------------------------- Cloak (one shell, fused)
# rows: (b, half width, half depth, forward shift, left end, right end) - angles as gown_pt; it goes from the left
# end round her back to the right end. Wide over the shoulders and arm roots, close to the back lower down.
CLOAK = [(1.20, 0.095, 0.078, -0.005, 25, -125), (1.175, 0.150, 0.094, -0.005, 33, -120),   # (rounder and closer
         (1.145, 0.196, 0.106, -0.005, 40, -117), (1.105, 0.213, 0.113, -0.006, 47, -115),  # over the shoulders: the
         (1.05, 0.207, 0.116, -0.01, 66, -114),                                             # first ones looked boxy)
         (0.99, 0.190, 0.122, -0.012, 100, -112), (0.88, 0.160, 0.122, -0.015, 104, -110),
         (0.70, 0.188, 0.142, -0.015, 104, -108), (0.48, 0.205, 0.165, -0.005, 106, -106),
         (0.26, 0.222, 0.185, 0.005, 108, -106), (0.06, 0.245, 0.215, 0.015, 110, -106)]


UP_T = [0.022, 0.016, 0.008]     # the shell's top rows also get thickness upwards (seen from above they were 7 mm)


EDGES = ([], [])                 # the cloak's two front edges (outer surface), for the rolled edge tubes


def cloak_shell(n=34, T=0.022):
    bm = bmesh.new()
    inner, outer = [], []
    R = len(CLOAK)
    for i_row, (b, rs, rd, sh, aL, aR) in enumerate(CLOAK):
        up_t = UP_T[i_row] if i_row < len(UP_T) else 0.0
        low = max(0.0, min(1.0, (1.0 - b) / 0.95))
        A = 0.006 + 0.05 * low ** 1.2                    # the folds deepen towards the hem (pass 3: bigger, softer)
        hem = (1.0 if i_row == R - 1 else 0.5 if i_row == R - 2 else 0.0)
        ri, ro = [], []
        for k in range(n):
            t = math.radians(aL + (360 + aR - aL) * k / (n - 1))
            m = A * (0.5 + 0.5 * math.sin(7 * t + 2.0 * b))
            flare = 0.055 * max(0.0, (0.8 - b) / 0.8) * max(0.0, math.sin(t)) ** 2     # out on her left, as on the sheet
            bh = b + hem * 0.10 * (1.0 + math.cos(t))    # a curved hem: longest at the back, rising to the front edges
            for lst, off, bu in ((ri, 0.0, 0.0), (ro, T, up_t)):
                g = m + off + flare
                lst.append(bm.verts.new(F.P(sh + (rd + g) * math.cos(t), bh + bu, (rs + g) * math.sin(t))))
        inner.append(ri)
        outer.append(ro)
        EDGES[0].append(ro[0].co.copy())
        EDGES[1].append(ro[-1].co.copy())
    for i in range(R - 1):
        for k in range(n - 1):
            bm.faces.new((inner[i][k], inner[i + 1][k], inner[i + 1][k + 1], inner[i][k + 1]))
            bm.faces.new((outer[i][k], outer[i][k + 1], outer[i + 1][k + 1], outer[i + 1][k]))
        bm.faces.new((inner[i][0], outer[i][0], outer[i + 1][0], inner[i + 1][0]))
        bm.faces.new((inner[i][-1], inner[i + 1][-1], outer[i + 1][-1], outer[i][-1]))
    for i in (0, R - 1):
        for k in range(n - 1):
            bm.faces.new((inner[i][k], inner[i][k + 1], outer[i][k + 1], outer[i][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return K.mesh_object("CloakRaw", bm)


high, cloak = K.finish(cloak_shell(), voxel=0.008, smooth_iters=2, target_tris=2000)
drop(high)
parts.append(cloak)
for edge in EDGES:                                       # rolled front edges (pass 3): the cloth has a carved thickness
    pts = edge[2:]
    parts.append(K.tube("CloakEdge", pts, [0.009 + 0.006 * i / (len(pts) - 1) for i in range(len(pts))],
                        resolution=1, bevel_res=2))
b, rs, rd, sh = 1.105, 0.213, 0.113, -0.006                                  # the brooch at the left shoulder
t = math.radians(49)
bp = F.P(sh + (rd + 0.024) * math.cos(t), b, (rs + 0.024) * math.sin(t))
bn = (F.fwd * math.cos(t) * rs + F.side * math.sin(t) * rd).normalized()
parts.append(K.tube("BrassBrooch", [bp - bn * 0.006, bp + bn * 0.008], [0.021, 0.016], resolution=1, bevel_res=2))
parts.append(ring("BrassBroochRing", bp + bn * 0.004, bn, 0.022, 0.004))

# ---------------------------------------------------------------- Skin: head and neck
# (first try: nose, lips, brow and chin were small metaballs blended into the head; the blend swelled the head past
# them and the face came out a blank egg. Now the head mass is built first, its real surface is measured, and the
# features are placed on it as their own pieces, united by the remesh.)
mass_els = [
    B(F, 0.0, 1.378, 0, (0.068, 0.082, 0.078)),                  # cranium (pass 4: 1.5 cm lower at the top, fuller in front)
    B(F, 0.019, 1.336, 0, (0.046, 0.054, 0.054), pitch=-8),      # face, narrowing to the chin (pass 4: set back, not a plate)
    B(F, 0.036, 1.41, 0, (0.050, 0.040, 0.032)),                 # pass 4: a domed forehead running into the brow
    B(F, 0.022, 1.31, 0, (0.045, 0.047, 0.027)),                 # jaw (pass 3: higher; the chin sat too low)
    B(F, -0.005, 1.215, 0, (0.038, 0.04, 0.075)),                # neck
    B(F, 0.018, 1.235, 0, (0.028, 0.028, 0.04)),                 # throat
]
for s in (1, -1):
    mass_els.append(B(F, 0.05, 1.346, s * 0.037, (0.024, 0.022, 0.019)))           # cheekbone (pass 4: with the eyes)
    mass_els.append(B(F, 0.028, 1.39, s * 0.047, (0.022, 0.032, 0.03)))            # pass 4: temple (rounds the face's side)
    mass_els.append(B(F, 0.046, 1.322, s * 0.03, (0.024, 0.024, 0.024)))           # pass 4: the apple of the cheek
    mass_els.append(B(F, 0.008, 1.312, s * 0.038, (0.020, 0.036, 0.030)))          # pass 4: the jaw line towards the ear
    mass_els.append(B(F, 0.026, 1.346, s * 0.05, (0.018, 0.034, 0.028)))           # pass 4: the cheek arch (no crease at the side)


def bvh_of(ob):
    mw = ob.matrix_world
    return BVHTree.FromPolygons([mw @ v.co for v in ob.data.vertices], [p.vertices[:] for p in ob.data.polygons])


def front_hit(tree, b, c):
    loc, nrm, _, _ = tree.ray_cast(F.P(0.5, b, c), -F.fwd, 1.0)
    return loc, nrm


EYE_B = 1.366                                            # pass 4: the eye line (pass 3: 1.358)
probe = K.sculpt("SkinProbe", mass_els, resolution=0.004)
PT = bvh_of(probe)
for s in (1, -1):                                        # eye sockets pressed into the measured face
    loc, _ = front_hit(PT, EYE_B, s * 0.028)
    a_eye = (loc - F.o).dot(F.fwd)
    mass_els.append(B(F, a_eye + 0.004, EYE_B, s * 0.028, (0.017, 0.014, 0.012), neg=True))   # (pass 3: deeper)
drop(probe)
mass = K.sculpt("SkinHead", mass_els, resolution=0.004)
MT = bvh_of(mass)


def on_face(b, c, out=0.0):
    loc, nrm = front_hit(MT, b, c)
    return loc + F.fwd * out


feats = [mass]
for s in (1, -1):
    feats.append(K.tube("SkinBrow", [on_face(b, s * c, -0.003) for b, c in ((1.381, 0.008), (1.389, 0.026), (1.385, 0.044))],
                        [0.0065, 0.0095, 0.006], resolution=3, bevel_res=2))                # brow ridge (pass 3: shades the eye)
    feats.append(K.tube("SkinEye", [on_face(EYE_B, s * c, 0.001) for c in (0.017, 0.022, 0.028, 0.034, 0.039)],
                        [0.003, 0.0075, 0.0088, 0.0075, 0.003], resolution=3, bevel_res=2))   # the eyeball (pass 3: round)
    feats.append(K.tube("SkinNostril", [on_face(1.321, s * 0.0105, -0.004), on_face(1.321, s * 0.0105, 0.004)],
                        [0.0064, 0.006], resolution=2, bevel_res=2))                         # the nostril wings
feats.append(K.tube("SkinNose", [on_face(1.379, 0, -0.007), on_face(1.354, 0, 0.002), on_face(1.332, 0, 0.0105),
                                 on_face(1.323, 0, 0.0125)],
                    [0.005, 0.0062, 0.0082, 0.0092], resolution=3, bevel_res=2))             # bridge to a round tip
feats.append(K.tube("SkinLip", [on_face(b, c, -0.004) for b, c in ((1.3045, -0.017), (1.307, -0.006), (1.3055, 0.0),
                                                                    (1.307, 0.006), (1.3045, 0.017))],
                    [0.0022, 0.0048, 0.0044, 0.0048, 0.0022], resolution=2, bevel_res=2))   # upper lip, cupid's bow
feats.append(K.tube("SkinLip", [on_face(b, c, -0.004) for b, c in ((1.2955, -0.014), (1.2935, 0.0), (1.2955, 0.014))],
                    [0.0028, 0.0062, 0.0028], resolution=2, bevel_res=2))                    # a fuller lower lip (not a pout)
feats.append(K.tube("SkinChin", [on_face(1.277, c, -0.008) for c in (-0.01, 0.0, 0.01)], [0.011, 0.013, 0.011],
                    resolution=2, bevel_res=2))
high, head = K.finish(K.join("SkinHeadRaw", feats), voxel=0.003, smooth_iters=2, target_tris=1700)
drop(high)
parts.append(head)
HEAD_GROUP = [head]                                       # pass 4: scaled together after the hair
HEAD = bvh_of(head)
for s in (1, -1):                                         # carved lids over each eye (ray cast onto the face)
    for nm, amp, lift, r0 in (("SkinLidUp", 0.0078, 0.0028, 0.0026), ("SkinLidLow", -0.005, -0.0016, 0.0008)):
        arc = []
        for k in range(8):
            tt = math.pi * k / 7
            o = F.P(0.4, EYE_B + amp * math.sin(tt) + lift, s * 0.028 + 0.0165 * math.cos(tt))
            loc, nrm, _, _ = HEAD.ray_cast(o, -F.fwd, 1.0)
            if loc:
                arc.append(loc + nrm * 0.0015)
        if len(arc) > 3:
            parts.append(K.tube(nm, arc, [r0 + r0 * 0.8 * math.sin(math.pi * k / (len(arc) - 1)) for k in range(len(arc))],
                                resolution=1, bevel_res=1))
            HEAD_GROUP.append(parts[-1])

# ---------------------------------------------------------------- Hair: mass + waves + coiled bun (fused)
HC = F.P(-0.005, 1.378, 0)


def hdir(az, el):
    az, el = math.radians(az), math.radians(el)
    return F.fwd * math.cos(el) * math.cos(az) + F.side * math.cos(el) * math.sin(az) + F.up * math.sin(el)


def on_head(az, el, lift):
    loc, nrm, _, _ = HEAD.ray_cast(HC, hdir(az, el), 1.0)
    return (loc + nrm * lift) if loc else HC + hdir(az, el) * 0.09


hair = [K.sculpt("HairMass", [B(F, -0.026, 1.393, 0, (0.074, 0.084, 0.078)),     # (pass 4: lower with the skull)
                              B(F, -0.02, 1.362, 0.058, (0.026, 0.055, 0.042)),     # pass 3: volume over the ears
                              B(F, -0.02, 1.362, -0.058, (0.026, 0.055, 0.042)),
                              B(F, -0.105, 1.356, 0, (0.056, 0.038, 0.046))], resolution=0.005)]   # + a bigger, lower bun
for s in (1, -1):                       # (front strand starts higher than the first try: it hid the forehead)
    for path, r in ((((5, 47), (45, 28), (95, 4), (150, -12), (172, -14)), 0.015),   # (pass 4: from 52 and 60)
                    (((8, 56), (55, 36), (105, 12), (152, -8)), 0.014),
                    (((10, 67), (62, 46), (112, 20), (157, -2)), 0.015),
                    (((15, 73), (72, 53), (122, 27), (160, 4)), 0.014),
                    (((22, 79), (85, 58), (135, 33), (165, 9)), 0.015),
                    (((60, 86), (120, 64), (160, 36), (174, 14)), 0.014)):
        pts = []
        for i in range(len(path) - 1):                       # a gentle wave along each strand
            for j in range(3):
                u = j / 3
                az = path[i][0] + (path[i + 1][0] - path[i][0]) * u
                el = path[i][1] + (path[i + 1][1] - path[i][1]) * u + 4.5 * math.sin(math.pi * (i + u) * 1.5)
                pts.append((s * az, el))
        pts.append((s * path[-1][0], path[-1][1]))
        hair.append(K.tube("HairWave", [on_head(az, el, 0.004 + 0.5 * r) for az, el in pts], [r] * len(pts),
                           resolution=2, bevel_res=2))
coil = []
for k in range(31):
    tt = k / 30
    ang = math.radians(90 + 360 * 2.0 * tt)
    rr = 0.048 * (1 - 0.8 * tt)
    coil.append(F.P(-0.142 - 0.008 * tt, 1.356 + rr * math.sin(ang), rr * math.cos(ang)))
hair.append(K.tube("HairCoil", coil, [0.0135 - 0.0055 * k / 30 for k in range(31)], resolution=2, bevel_res=2))
high, hair_ob = K.finish(K.join("HairRaw", hair), voxel=0.005, smooth_iters=1, target_tris=1400)
drop(high)
parts.append(hair_ob)
HEAD_GROUP.append(hair_ob)
HEAD_PIVOT = F.P(0.0, 1.19, 0.0)                          # pass 4: the head 94% about the neck's base, lifted 10 mm
HEAD_M = Matrix.Translation(HEAD_PIVOT + F.up * 0.010) @ Matrix.Scale(0.94, 4) @ Matrix.Translation(-HEAD_PIVOT)
for hob in HEAD_GROUP:
    hob.data.transform(hob.matrix_world.inverted() @ HEAD_M @ hob.matrix_world)
    hob.data.update()


# ---------------------------------------------------------------- Skin: the hands (fused per hand)
def fist(name, wrist, elbow, knuckles, back_hint, thumb_hint):
    """A closed hand at the end of the forearm (elbow -> wrist): the knuckle row along `knuckles`, the back of the
    hand towards back_hint, the thumb towards thumb_hint. Returns the metaball mesh and the grip point."""
    Y = (wrist - elbow).normalized()
    X = (knuckles - Y * knuckles.dot(Y)).normalized()
    Z = X.cross(Y)
    if Z.dot(back_hint) < 0:
        X = -X
        Z = X.cross(Y)
    q = Matrix((X, Y, Z)).transposed().to_quaternion()
    ts = 1.0 if X.dot(thumb_hint) > 0 else -1.0

    def el(u, v, w, hu, hv, hw):
        return (wrist + X * u + Y * v + Z * w, 1.0, (hu / MB, hv / MB, hw / MB), q, False)
    els = [el(0, -0.01, 0, 0.016, 0.025, 0.012),                 # wrist (pass 4: narrower)
           el(0, 0.016, -0.001, 0.021, 0.018, 0.0115),           # pass 4: the back of the hand, narrow at the wrist...
           el(0, 0.035, -0.001, 0.025, 0.016, 0.010),            # ...wide and flat at the knuckles (pass 3: one dome)
           el(0, 0.045, 0.0, 0.024, 0.011, 0.009)]               # the knuckle row (pass 3: the fingers are their own)
    for u in (-0.0195, -0.0065, 0.0065, 0.0195):                 # pass 4: a knuckle where each finger starts
        els.append(el(u, 0.046, 0.011, 0.0074, 0.008, 0.0065))
    els.append(el(ts * 0.024, 0.024, -0.006, 0.012, 0.02, 0.012))                  # the ball of the thumb
    return K.blobs(name, els, resolution=0.004), wrist + Y * 0.045 - Z * 0.012, (X, Y, Z, ts)


def fingers(prefix, wrist, grip, axes, held_r, br=2):
    """Pass 3: four fingers curled round what the hand holds (an axis along the knuckle row X through grip, of radius
    held_r: the lantern's ring wire, or the gathered gown) and the thumb closing over them from the other side. Crisp
    pieces on the fused palm, so the gaps between the fingers stay carved."""
    X, Y, Z, ts = axes
    out = []
    for u, reach in ((-0.0195, -125), (-0.0065, -150), (0.0065, -145), (0.0195, -115)):
        c = grip + X * u
        rr = held_r + 0.0066
        pts = [c + Z * (rr + 0.009) - Y * 0.016, c + Z * (rr + 0.004) - Y * 0.004]      # (pass 4: from the knuckle)
        for th in (70, 30, -15, -60, reach):
            t = math.radians(th)
            pts.append(c + (Y * math.cos(t) + Z * math.sin(t)) * rr)
        rad = [0.0072, 0.0072, 0.007, 0.0068, 0.0065, 0.006, 0.0056]
        if abs(u) > 0.019:
            rad = [r * 0.88 for r in rad]                  # the little and index fingers a touch slimmer
        out.append(K.tube(prefix, pts, rad, resolution=1, bevel_res=br))
    rr = held_r + 0.008
    root = wrist + Y * 0.02 + X * ts * 0.026 - Z * 0.006
    thumb = [root, grip + X * ts * 0.03 - Z * (rr + 0.002) - Y * 0.008, grip + X * ts * 0.024 + Y * rr * 0.75 - Z * rr * 0.55,
             grip + X * ts * 0.012 + Y * (rr + 0.004) + Z * 0.002]
    out.append(K.tube(prefix, thumb, [0.0092, 0.0084, 0.0074, 0.0066], resolution=2, bevel_res=br))
    return out


fr, grip, axes_r = fist("SkinFistR", R_WR, R_EL, F.side, F.up, F.side)
fore = K.tube("SkinForearmR", [R_EL - arm_r * 0.03, R_EL.lerp(R_WR, 0.5), R_WR], [0.03, 0.026, 0.021],
              resolution=3, bevel_res=2)
high, hand_r = K.finish(K.join("SkinArmR", [fr, fore]), voxel=0.0035, smooth_iters=1, target_tris=700)
drop(high)
fl, grip_l, axes_l = fist("SkinFistL", L_WR, L_EL, F.fwd, F.side, F.fwd)
wl = K.tube("SkinWristL", [L_WR - arm_l * 0.03, L_WR], [0.024, 0.021], resolution=2, bevel_res=2)
high, hand_l = K.finish(K.join("SkinHandL", [fl, wl]), voxel=0.0035, smooth_iters=1, target_tris=450)
drop(high)
parts += [hand_r, hand_l]
parts += fingers("SkinFingerR", R_WR, grip, axes_r, 0.0045)      # round the lantern's ring wire
parts += fingers("SkinFingerL", L_WR, grip_l, axes_l, 0.011, br=1)   # round the gathered gown (less seen: lighter)

# ---------------------------------------------------------------- Lantern (hangs plumb from the ring in her fist)
bail_c = grip - VZ * 0.026
parts.append(ring("LanBail", bail_c, VY, 0.026, 0.0045, n=16))
LC = grip - VZ * (0.052 + 0.158)                     # centre of the glass body


def hexpts(z, r, rot=30):
    return [LC + VZ * z + (VX * math.cos(math.radians(rot + 60 * k)) + VY * math.sin(math.radians(rot + 60 * k))) * r
            for k in range(7)]


def cone(name, z, r1, r2, depth, seg):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth,
                          matrix=Matrix.Translation(LC + VZ * z))
    return K.mesh_object(name, bm, smooth=False)


parts.append(cone("LanGlass", 0.0, 0.05, 0.05, 0.12, 6))
for p in hexpts(0.0, 0.056)[:6]:
    parts.append(K.tube("LanPost", [p - VZ * 0.066, p + VZ * 0.066], [0.0055, 0.0055], resolution=1, bevel_res=1))
for z, r, rad in ((0.062, 0.058, 0.0065), (-0.062, 0.058, 0.0065), (0.0, 0.052, 0.003), (0.07, 0.07, 0.005)):
    pts = hexpts(z, r)
    parts.append(K.tube("LanBand", pts, [rad] * 7, resolution=1, bevel_res=1, caps=False))
parts.append(cone("LanRoof", 0.094, 0.07, 0.024, 0.05, 6))
parts.append(cone("LanChimney", 0.132, 0.018, 0.018, 0.028, 8))
parts.append(cone("LanCap", 0.152, 0.028, 0.01, 0.012, 8))
parts.append(cone("LanBase", -0.075, 0.068, 0.06, 0.016, 6))
parts.append(K.tube("LanFinial", [LC - VZ * 0.083, LC - VZ * 0.097, LC - VZ * 0.115], [0.018, 0.01, 0.003],
                    resolution=2, bevel_res=2))

# ---------------------------------------------------------------- the corbel with wave scrolls (pass 1)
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

from collections import Counter
_cost = Counter()
for p in parts:
    _cost[p.name.split("_")[0].rstrip(".0123456789")] += K.triangles(p)
print("PIECES", dict(_cost.most_common()))
SLOTS = ["Wood", "Robe", "Cloak", "Skin", "Hair", "Sash", "Brass", "Glass"]
K.tag_parts(parts, [("Gown", 1), ("Cloak", 2), ("Skin", 3), ("Hair", 4), ("Sash", 5), ("LanGlass", 7), ("Lan", 6),
                    ("Brass", 6)])
ob = K.join("Figurehead_LadyOfTheLantern_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "Lady of the Lantern", "pass": 4, "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)", "slots": SLOTS,
         "build": "robe (gown loft, folds, sleeves; fused) + lapels, collar, cuffs + sash + cloak shell (fused) + brooch + "
                  "head (fused) with lids + hair (fused) + two hands (fused) + modelled lantern + corbel; rigging cut per piece"}
print("FACT", facts)
K.save(os.path.join(OUT, "lady_figurehead.blend"), [ob], facts, "Figurehead_LadyOfTheLantern")

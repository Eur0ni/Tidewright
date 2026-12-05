"""Figurehead 6: The Kraken. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/kraken_four_views.png.

Pass 2 (5 Dec, consolidated review: "geometry revision required"; pass 1 read as a friendly toy octopus). Kept: the
mount, the corbel and the rigging clearance (the arms stay inside pass 1's envelope). New:
- a taller, narrower mantle with a pointed crown, fluted by five carved ridges running down from the crown;
- a carved face: a heavy angled brow over each eye (the inner ends lower, so it scowls), a ridge down the middle of
  the face, cheek bulges, almond eyes set deep in sockets with upper and lower lids;
- eight slim arms, strongly tapered, in a deliberate symmetric arrangement as on the sheet: two rise beside the
  mantle and curl outwards over the top, two reach out under the eyes and curl down, two curl in at the lower
  sides, and the middle two run down together to a point;
- a row of modelled suckers on the inside of the six curls (the rest of the suckers belong in the normal map);
- carved wave scrolls on both sides of the corbel; two arms wrap back along its sides and the body sits on it.
Pass 3 (6 Dec, conditional approval, one focused correction). Kept: the mantle, the mount, the corbel, the rigging
clearance. New:
- the brow is carved mass now, not a line: a heavy ridge over each eye, angled down to the nose (a scowl), deeper and
  larger sockets, bigger eyes slanted inwards under heavier upper lids, a stronger ridge down the face;
- substantial arms: roots about 50% thicker, joined under the face by a root mass, and they stay thick for longer;
- the sheet's ornamental curls: big, tight fiddleheads with more turns (1.4-1.6) ending in a round tip;
- a coherent arrangement after the sheet: the upper pair rise beside the mantle and curl outwards over the top, the
  middle pair sweep out and roll down and in, the lower pair curl inwards near the base, the middle two run down
  together, the back pair wrap the corbel.
Mantle and arms are fused (voxel remesh); brow, ridges, eyes, suckers and scrolls are crisp parts placed on the fused
surface (ray cast). Parts are tagged for Stage B (Body, Sucker, Eye). Rigging cut per part near the ropes.

  blender -b --factory-startup --python build_kraken_fig.py        (writes kraken/kraken_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

K.clear_scene()
OUT = os.path.join(K.HERE, "kraken")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.24, 3.95), 10)
B = K.blob_el

mantle = K.sculpt("Mantle", [
    B(F, 0.66, 0.46, 0, (0.20, 0.22, 0.32), pitch=24),    # the dome, leaning back a little
    B(F, 0.56, 0.72, 0, (0.11, 0.12, 0.12), pitch=24),    # the pointed crown
    B(F, 0.84, 0.12, 0, (0.22, 0.19, 0.17)),               # the head, where the face is
    B(F, 0.40, 0.0, 0, (0.15, 0.24, 0.17), pitch=10),      # the body behind, seated on the corbel (the first pass-2
                                                           # build floated free of it)
    B(F, 0.95, 0.05, 0.12, (0.07, 0.07, 0.06)),            # cheeks under the eyes
    B(F, 0.95, 0.05, -0.12, (0.07, 0.07, 0.06)),
    B(F, 1.0, 0.232, 0.125, (0.10, 0.065, 0.042), roll=22),    # pass 3: heavy brow ridges, the inner ends low (a scowl)
    B(F, 1.0, 0.232, -0.125, (0.10, 0.065, 0.042), roll=-22),
    B(F, 1.0, 0.255, 0.0, (0.05, 0.05, 0.045)),                # the frown between them
    B(F, 0.83, -0.12, 0, (0.21, 0.14, 0.11)),                  # the root mass under the face, where the arms join
    B(F, 0.99, 0.15, 0.135, (0.048, 0.045, 0.034), neg=True),  # eye sockets (the eyes sit forward in them)
    B(F, 0.99, 0.15, -0.135, (0.048, 0.045, 0.034), neg=True),
], resolution=0.014)


def arm(name, s, lead, curl=None, r0=0.07, r_tip=0.014):    # (pass 3: thicker roots)
    """A slim tapering arm, given for the left side in (a, b, u) with u = outwards (mirrored by s). curl =
    (centre (a, b, u), plane 'front' (u, b) or 'side' (a, b), turns, direction +1/-1): the spiral starts at the
    lead's last point and winds inwards to about a quarter of that radius. Returns the tube and the curl's
    (point, inward, radius) stations for the suckers."""
    abc = [tuple(p) for p in lead]
    stations = []
    if curl:
        (ca, cb, cu), plane, turns, d = curl
        la, lb, lu = abc[-1]
        x0, y0 = (lu - cu, lb - cb) if plane == "front" else (la - ca, lb - cb)
        R, a0 = math.hypot(x0, y0), math.atan2(y0, x0)
        n = 24
        for i in range(1, n + 1):
            t = i / n
            ang = a0 + d * 2 * math.pi * turns * t
            r = R * (1 - 0.8 * t)                       # a tight fiddlehead
            x, y = r * math.cos(ang), r * math.sin(ang)
            abc.append((ca, cb + y, cu + x) if plane == "front" else (ca + x, cb + y, cu))
    # radius from the cumulative length: thick at the root, a fine tip
    L = [0.0]
    for p, q in zip(abc, abc[1:]):
        L.append(L[-1] + math.dist(p, q))
    radii = [r_tip + (r0 - r_tip) * (1 - l / L[-1]) ** 1.35 for l in L]  # (pass 3: a thick root, an open curl; 0.8 made rings)
    pts = [F.P(a, b, s * u) for (a, b, u) in abc]
    if curl:
        (ca, cb, cu), plane = curl[0], curl[1]
        cen = F.P(ca, cb, s * cu)
        for i in range(len(lead) + 1, len(abc) - 3, 2):
            inward = (cen - pts[i])
            if plane == "front":
                inward -= F.fwd * inward.dot(F.fwd)
            else:
                inward -= F.side * inward.dot(F.side)
            if inward.length > 1e-4:
                face = F.fwd if plane == "front" else F.side * s      # the curl's face towards the viewer
                stations.append((pts[i], inward.normalized(), radii[i], face))
    return K.tube(name, pts, radii, resolution=3, bevel_res=3), stations


arms, curls = [], []
for s in (1, -1):
    for nm, lead, curl, r0 in (
            # pass 3 (after the sheet): up beside the mantle, then over the top and outwards into a tight curl
            ("ArmUp", [(0.86, -0.02, 0.14), (0.83, 0.14, 0.25), (0.78, 0.34, 0.27), (0.74, 0.50, 0.27)], ((0.72, 0.50, 0.42), "front", 1.45, -1), 0.125),
            # out under the eyes, then rolling down and back in
            ("ArmMid", [(0.86, -0.06, 0.12), (0.82, 0.0, 0.26), (0.77, 0.02, 0.36)], ((0.73, -0.15, 0.38), "front", 1.55, -1), 0.125),
            # down and out, curling inwards near the base
            ("ArmLow", [(0.84, -0.12, 0.10), (0.75, -0.30, 0.20), (0.67, -0.44, 0.29)], ((0.63, -0.50, 0.155), "front", 1.45, -1), 0.115),
            ("ArmMain", [(0.86, -0.12, 0.05), (0.74, -0.38, 0.06), (0.60, -0.60, 0.045), (0.49, -0.76, 0.025)], None, 0.115),
            # two arms wrapping back along the corbel's sides into a curl (pass 1's back arms, slimmer): they and the
            # body hold the carving on its bracket
            ("ArmBack", [(0.80, -0.04, 0.15), (0.55, -0.10, 0.24), (0.36, -0.16, 0.26)], ((0.22, -0.30, 0.24), "side", 1.3, 1), 0.10)):
        tb, st = arm(nm, s, lead, curl, r0=r0)
        arms.append(tb)
        curls += st
raw = K.join("KrakenRaw", [mantle] + arms)
high, low = K.finish(raw, voxel=0.010, smooth_iters=2, target_tris=5200)
bpy.data.objects.remove(high)
parts = [low]
_mw = low.matrix_world
BVH = BVHTree.FromPolygons([_mw @ v.co for v in low.data.vertices], [p.vertices[:] for p in low.data.polygons])


def surface(origin, d):
    loc, nrm, i, dist = BVH.ray_cast(origin, d.normalized(), 3.0)
    return (loc, nrm) if loc else (None, None)


def on_face(a, b, c, lift=0.0):
    """The point of the face/mantle in front of (a, b, c), seen from straight ahead, lifted off the surface."""
    p, n = surface(F.P(a + 1.0, b, c), -F.fwd)
    return (p + n * lift if p else F.P(a, b, c)), n


# ---- the mantle's carved flutes: five ridges from the crown down over the dome (ray cast from inside)
C0 = F.P(0.64, 0.46)
for phi, e_lo in ((0, 30), (38, 12), (-38, 12), (76, 0), (-76, 0)):
    ridge = []
    for k in range(9):
        e = math.radians(78 - (78 - e_lo) * k / 8)
        d = F.up * math.sin(e) + math.cos(e) * (F.fwd * math.cos(math.radians(phi)) + F.side * math.sin(math.radians(phi)))
        p, n = surface(C0, d)
        if p:
            ridge.append(p + n * 0.004)
    if len(ridge) > 3:
        parts.append(K.tube("Ridge", ridge, [0.008] + [0.014] * (len(ridge) - 2) + [0.006], resolution=2, bevel_res=1))

# ---- the carved face: scowling brows, a ridge down the middle
for s in (1, -1):
    brow = [on_face(0.95, b, s * c, 0.006)[0] for (b, c) in ((0.19, 0.035), (0.215, 0.09), (0.235, 0.15), (0.225, 0.21), (0.195, 0.25))]
    parts.append(K.tube("Brow", brow, [0.018, 0.03, 0.033, 0.026, 0.012], resolution=2, bevel_res=2))   # (pass 3: the carved edge)
mid = [on_face(0.95, b, 0.0, 0.004)[0] for b in (0.27, 0.19, 0.11, 0.03, -0.05)]
parts.append(K.tube("FaceRidge", mid, [0.014, 0.026, 0.026, 0.022, 0.012], resolution=2, bevel_res=2))

# ---- almond eyes set deep in the sockets, with lids (axes from the face's own normal)
for s in (1, -1):
    h, n = on_face(0.99, 0.15, s * 0.135)
    if n is None:
        n = F.fwd
    c = h + n * 0.004                                  # (pass 3: forward in the socket; deeper read as empty holes)
    long_ = n.cross(F.up).normalized()
    up_ = long_.cross(n).normalized()
    if up_.dot(F.up) < 0:
        up_ = -up_
    # pass 3: slanted, the inner corner low (with the brow, an angry look); bigger, heavier upper lid
    tilt = math.radians(13)
    inner = -F.side * s
    if long_.dot(inner) < 0:
        long_ = -long_
    long_, up_ = (long_ * math.cos(tilt) - up_ * math.sin(tilt)).normalized(), (up_ * math.cos(tilt) + long_ * math.sin(tilt)).normalized()
    parts.append(K.tube("Eye", [c + long_ * (0.044 * t) for t in (-1.0, -0.6, 0.0, 0.6, 1.0)],
                        [0.006, 0.022, 0.028, 0.022, 0.006], resolution=2, bevel_res=2))
    for lid, (amp, lift, rad) in (("LidUp", (0.031, 0.006, 0.014), ), ("LidLow", (-0.022, -0.003, 0.008), )):
        arc = [c + n * 0.01 + long_ * (0.055 * math.cos(t)) + up_ * (amp * math.sin(t) + lift)
               for t in (math.pi * k / 7 for k in range(8))]
        parts.append(K.tube(lid, arc, [rad * (0.45 + 0.55 * math.sin(math.pi * k / 7)) for k in range(8)],
                            resolution=2, bevel_res=1))

# ---- suckers: a row of round cups along the inner edge of each curl, on the face towards the viewer (pass 3: as on
# the sheet; standing off into the curl's centre they read as jagged teeth)
for (p, inward, r, face) in curls:
    if r < 0.018:
        continue
    a0 = p + inward * (r * 0.42) + face * (r * 0.62)
    ax = (face * 0.85 + inward * 0.15).normalized()
    parts.append(K.tube("Sucker", [a0, a0 + ax * (r * 0.34)], [r * 0.42, r * 0.36], resolution=1, bevel_res=1))

# ---- the corbel (pass 1) with a carved wave scroll on each side
E = 0.06


def corbel_w(z):
    return 0.10 + 0.08 * max(0.0, min(1.0, (z - 3.10) / 0.6))


parts.append(K.cut_clear(K.profile_solid("Corbel", [
    (K.stem_y(3.10) + E, 3.10), (K.stem_y(3.5) + E, 3.5), (K.stem_y(3.85) + E, 3.88), (-15.45, 3.86),
    (-15.62, 3.62), (-15.48, 3.36), (-15.34, 3.20), (-15.25, 3.10)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)))
for s in (1, -1):
    x = s * (corbel_w(3.5) + 0.012)
    sp = K.spiral_points((-15.44, 3.50), x, 0.14, 0.022, math.radians(70), 1.3, n=20, clockwise=(s > 0))
    parts.append(K.cut_clear(K.tube("Scroll", sp, [0.036 - 0.022 * i / 20 for i in range(21)], resolution=1, bevel_res=1)))

SLOTS = ["Body", "Sucker", "Eye"]                     # Stage B part slots (brows, ridges and lids are carved body)
K.tag_parts(parts, [("Sucker", 1), ("Eye", 2)])
ob = K.join("Figurehead_Kraken_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Kraken", "pass": 3, "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)", "slots": SLOTS,
         "build": "fluted mantle + eight tapered arms in a symmetric arrangement (fused) + brows, face ridge, lidded eyes, suckers (ray cast) + corbel with wave scrolls; rigging cut per part"}
print("FACT", facts)
K.save(os.path.join(OUT, "kraken_figurehead.blend"), [ob], facts, "Figurehead_Kraken")

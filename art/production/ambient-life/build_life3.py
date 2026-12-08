# Q28 living world, third batch (Tidewright). Built like build_life2.py (lofts, tubes, lens fins, weights, colours
# painted into the UVs), animated by code in the game. Original designs; nothing taken from any game or film.
#   blender -b --factory-startup --python ambient-life/build_life3.py -- [render]      (from art/production)
# Writes ambient-life/life3.blend, tex/*.png, life3-facts.json, renders/, and
#   roblox_export/life/myths_v2.glb  the Kraken and the Sea Serpent, redesigned (the Q27 ones were not approved)
#   roblox_export/life/folk_v1.glb   boats v2 (dinghy with a rower and two oars, skiff with rigging and a helmsman),
#                                    harbor folk (carrier and his crate, fisherman and his rod, net mender), cormorants
#
# The Kraken: a giant cephalopod of northern sea tales, grounded in real squid anatomy. A long horizontal mantle with
# rhombic fins at the rear (it lies in the water, never stands up), a heavy head with deep-set eyes, eight muscular
# arms and two longer feeding tentacles growing from a crown in front of the head. Arms are thick at the root (0.9
# studs), taper unevenly, differ in length and carry two rows of suckers on their inner side. Dark muted reddish-brown
# with slate mottling, a paler underside. In the game only a few arms arch out of the water (Ambient/Myths).
# The Sea Serpent: a long marine animal, not a dragon: a heavy blunt head with a defined jaw line and brow, gill frills,
# a stout neck flowing into a thick body, a few separate rounded dorsal fins of different heights (no row of spikes),
# small pectoral fins, a fin fold round the tail. Deep blue-green with a muted bronze belly and fine scale rows.
#
# Scales: legends in studs (a playable ship is ~6 studs long; the Kraken's arms are ~12, its mantle ~11; the serpent
# 30). Harbor things at the close-up towns' scale: 0.226 studs a metre (the warehouse is 3.3 studs tall), so a person
# is ~0.40 studs, the dinghy 1.0, the skiff 1.35 (boats and people slightly generous so they read on screen).
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lifekit as K  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "render" in argv
TEX = os.path.join(HERE, "tex")
OUT = os.path.join(HERE, "..", "roblox_export", "life")
os.makedirs(TEX, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
K.clear()
facts = {}
np = K.np


def tube(m, pts, radii, n, weight_at, v0, v1, u0=0.0, u1=1.0, normal0=None, tip=True, flat=None):
    """A tube along a polyline (parallel-transport frames), as build_life2.tube. flat: optional per-point
    (squash of the normal0 axis) for oval sections."""
    pts = [Vector(p) for p in pts]
    N = len(pts)
    tans = [(pts[min(N - 1, i + 1)] - pts[max(0, i - 1)]).normalized() for i in range(N)]
    nrm = Vector(normal0) if normal0 is not None else Vector((0, 0, 1))
    nrm = (nrm - tans[0] * nrm.dot(tans[0])).normalized()
    frames = []
    for i in range(N):
        if i > 0:
            axis = tans[i - 1].cross(tans[i])
            if axis.length > 1e-6:
                nrm = (Matrix.Rotation(tans[i - 1].angle(tans[i]), 3, axis.normalized()) @ nrm).normalized()
        frames.append((nrm.copy(), tans[i].cross(nrm).normalized()))
    rings = []
    for i in range(N):
        nn, bb = frames[i]
        sq = flat[i] if flat else 1.0
        ring = []
        for k in range(n + 1):
            th = 2 * math.pi * k / n
            p = pts[i] + (nn * math.cos(th) * sq + bb * math.sin(th)) * radii[i]
            ring.append(m.vert(p, weight_at(i)))
        rings.append(ring)
    for i in range(N - 1):
        va, vb = v0 + (v1 - v0) * i / (N - 1), v0 + (v1 - v0) * (i + 1) / (N - 1)
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]],
                   [(ua, va), (ua, vb), (ub, vb), (ub, va)])
    if tip:
        tv = m.vert(pts[-1] + tans[-1] * radii[-1] * 1.2, weight_at(N - 1))
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([rings[-1][k], tv, rings[-1][k + 1]], [(ua, v1), ((ua + ub) / 2, v1), (ub, v1)])
    return rings


def sphere(m, c, rx, ry, rz, n, w, uvr, rot=None):
    """A UV sphere (ellipsoid) with its UVs inside the rectangle uvr = (u0, v0, u1, v1)."""
    c = Vector(c)
    rows = []
    for i in range(n + 1):
        ph = math.pi * i / n
        row = []
        for k in range(n * 2 + 1):
            th = 2 * math.pi * k / (n * 2)
            p = Vector((math.sin(ph) * math.cos(th) * rx, math.sin(ph) * math.sin(th) * ry, math.cos(ph) * rz))
            if rot is not None:
                p = rot @ p
            row.append(m.vert(c + p, w))
        rows.append(row)
    u0, v0, u1, v1 = uvr
    for i in range(n):
        for k in range(n * 2):
            a, b = u0 + (u1 - u0) * k / (n * 2), u0 + (u1 - u0) * (k + 1) / (n * 2)
            c0, c1 = v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n
            m.face([rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]], [(a, c0), (a, c1), (b, c1), (b, c0)])


def box(m, c, hx, hy, hz, w, uvr, rot=None):
    c = Vector(c)
    R = rot or Matrix.Identity(3)
    cs = [c + R @ Vector((sx * hx, sy * hy, sz * hz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    vi = [m.vert(p, w) for p in cs]
    u0, v0, u1, v1 = uvr
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        m.face([vi[i] for i in f], uv)


# ================================================================== the Kraken (v2)
# body frame: front +Y (the arm crown), up +Z. The crown is at y = 0; the mantle runs back to y = -12.6.
KSEC = [  # (y, w, ht, hb, zc)  front to back
    (0.45, 0.95, 0.85, 0.80, 0.0), (0.0, 1.30, 1.15, 1.05, 0.0), (-0.7, 1.62, 1.32, 1.22, 0.05),
    (-1.5, 1.72, 1.40, 1.28, 0.08), (-2.3, 1.52, 1.30, 1.22, 0.06), (-3.0, 1.62, 1.42, 1.30, 0.12),
    (-3.6, 2.02, 1.78, 1.52, 0.2), (-5.0, 2.32, 2.10, 1.70, 0.25), (-6.8, 2.30, 2.06, 1.66, 0.22),
    (-8.4, 2.02, 1.80, 1.44, 0.18), (-9.8, 1.50, 1.36, 1.10, 0.12), (-11.0, 0.90, 0.85, 0.70, 0.08),
    (-12.0, 0.38, 0.38, 0.32, 0.05),
]
KY0, KY1 = KSEC[0][0], KSEC[-1][0]
ARM_N = 10


def krk_wt(y):
    """head (front) to mantle (back)."""
    k = min(1.0, max(0.0, (-y - 1.0) / 4.0))
    k = k * k * (3 - 2 * k)
    return {"Krk_Head": 1 - k, "Krk_Mantle": k}


def kraken():
    m = K.Mesh()
    st = []
    for (y, w, ht, hb, zc) in KSEC:
        t = (y - KY0) / (KY1 - KY0)
        st.append((t, y, w, ht, hb, zc))
    K.loft(m, st, 24, 0.0, 0.42, lambda t: krk_wt(KY0 + (KY1 - KY0) * t), tip_back=(KY1 - 0.55, 0.05))
    # the mantle collar's lip (a slight overhang where the head goes in) is in the sections; the rhombic rear fins:
    fin_o = [(0, 0), (0.9, 0.9), (2.0, 1.75), (3.0, 2.15), (3.9, 1.5), (4.5, 0.6), (4.7, 0.0)]
    for side in (1, -1):
        K.fin(m, fin_o, (side * 0.55, -7.9, 0.35), (0, -1, 0), (side, 0, 0.12), 0.16, {"Krk_Mantle": 1.0},
              (0.0, 0.43, 0.24, 0.47), (0.24, 0.43, 0.48, 0.47))
    # a funnel (siphon) under the collar, half hidden
    tube(m, [Vector((0, -2.6, -1.0)), Vector((0, -2.1, -1.15)), Vector((0, -1.55, -1.12))], [0.42, 0.34, 0.24], 10,
         lambda i: {"Krk_Head": 1.0}, 0.43, 0.47, 0.5, 0.74, normal0=(0, 0, -1), tip=False)
    bones = []
    arms_meta = []
    for a in range(ARM_N):
        tent = a >= 8
        # roots round the crown, bilaterally: 0..3 the right side top to bottom, 4..7 the left, 8/9 the ventral tentacles
        if not tent:
            side = 1 if a < 4 else -1
            j = a % 4
            ang = math.radians(28 + j * 38)        # from the top (0) round to the underside (180)
            rad = Vector((side * math.sin(ang), 0, math.cos(ang)))
        else:
            side = 1 if a == 8 else -1
            j = -1
            rad = Vector((side * 0.35, 0, -0.94)).normalized()
        root = Vector((0, 0.15, 0.0)) + rad * 0.78
        # rest direction: forward and out, flattened toward the horizontal (a fan in front of the head, not a star)
        out = Vector((rad.x, 0, rad.z * 0.45))
        if out.length < 1e-3:
            out = Vector((0, 0, 0))
        d0 = (Vector((0, 1, 0)) * 0.62 + out * 0.78).normalized()
        L = 17.0 if tent else 11.4 + 1.6 * math.sin(a * 2.17 + 0.6) + (0.6 if j in (1, 2) else 0.0)
        r0 = 0.52 if tent else (1.10 if j in (1, 2) else 0.98)
        N = 22
        pts, radii, flat = [], [], []
        p = root.copy()
        dirn = d0.copy()
        latax = Vector((0, 0, 1)).cross(d0).normalized() if abs(d0.z) < 0.95 else Vector((1, 0, 0))
        for i in range(N):
            s = i / (N - 1)
            pts.append(p.copy())
            if tent:
                r = r0 * (1 - 0.82 * s ** 0.7)
                if s > 0.78:                                       # the club: a broad pad near the end
                    r = r0 * (0.3 + 0.55 * math.sin((s - 0.78) / 0.22 * math.pi))
            else:
                r = r0 * (1.0 - s) ** 1.05 + 0.04 * (1 - s) + 0.035
                r *= 1.0 + 0.14 * math.exp(-((s - 0.09) / 0.08) ** 2)  # a muscular swelling just past the root
            radii.append(max(0.035, r))
            flat.append(0.86)                                      # a little flattened: the sucker face is broad
            # irregular curvature: a slow lateral wander and a gentle sag, different for every arm
            wob = math.sin(s * 5.3 + a * 1.9) * 0.10 + math.sin(s * 11.0 + a * 0.7) * 0.04
            curl = (0.07 + 0.07 * ((a * 0.618) % 1.0)) * (1 if (a * 3) % 5 < 3 else -1) * (0.4 if tent else 1.0)
            arch = (0.045 + 0.025 * ((a * 7) % 3) / 2) * (0.35 if tent else 1.0)
            sag = arch * math.cos(s * math.pi) - 0.02 * s
            dirn = (dirn + latax * (wob * 0.22 + curl * s ** 1.6) + Vector((0, 0, sag))).normalized()
            p = p + dirn * (L / (N - 1))
        names = ["Krk_A%02d_%d" % (a + 1, k) for k in range(1, 5)]
        q = [0, 5, 10, 15, N - 1]
        for k in range(4):
            bones.append((names[k], pts[q[k]], pts[q[k + 1]], "Krk_Head" if k == 0 else names[k - 1]))

        def w_at(i, names=names, q=q):
            for k in range(4):
                if i <= q[k + 1]:
                    f = (i - q[k]) / (q[k + 1] - q[k])
                    if k < 3 and f > 0.6:
                        b = (f - 0.6) / 0.4
                        return {names[k]: 1 - b * 0.5, names[k + 1]: b * 0.5}
                    if k > 0 and f < 0.4:
                        b = (0.4 - f) / 0.4
                        return {names[k]: 1 - b * 0.5, names[k - 1]: b * 0.5}
                    return {names[k]: 1.0}
            return {names[3]: 1.0}

        aboral = (rad - d0 * rad.dot(d0)).normalized() if rad.length > 0 else Vector((0, 0, 1))
        u0 = a / ARM_N
        tube(m, pts, radii, 10, w_at, 0.5, 1.0, u0, u0 + 1.0 / ARM_N, normal0=aboral, flat=flat)
        arms_meta.append(dict(arm=a + 1, length=round(L, 2), root_r=r0, tentacle=tent))
    facts["kraken_arms"] = arms_meta
    return m, bones


def kraken_rig(arm_bones):
    bones = [("Krk_Head", (0, 0.4, 0.0), (0, -1.6, 0.0), None),
             ("Krk_Mantle", (0, -3.0, 0.1), (0, -9.0, 0.1), "Krk_Head")]
    return K.armature("Kraken_Rig", bones + arm_bones)


def kraken_skin(u, v):
    n1 = K.noise(u, v, 26, 61)
    n2 = K.noise(u, v, 96, 62)
    n3 = K.noise(u, v, 240, 63)
    base, dark, slate = K.hexc("#4b2f29"), K.hexc("#2a1b18"), K.hexc("#3d3b3e")
    pale, rim = K.hexc("#5e4740"), K.hexc("#6f5d52")   # Q28: duller than v2 (the warm sun lifted them to pink)
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi                 # 0 = back (dorsal), 1 = belly
    # ---- mantle and head (v < 0.42)
    t = v / 0.42
    col = K.mix(base, slate, K.ss(0.45, 0.75, n1) * 0.55)          # slate mottling
    col = K.mix(col, dark, K.ss(0.55, 0.15, d) * 0.45)             # darker along the back
    col = K.mix(col, pale, K.ss(0.55, 0.95, d) * 0.6)              # paler underneath
    col = K.mix(col, dark, (n3 > 0.78) * 0.35)                     # fine chromatophore speckles
    col = K.mix(col, K.hexc("#6b4a40"), (n2 > 0.74) * 0.25)        # soft lighter blotches (wet skin catching light)
    ridge = np.exp(-((d / 0.06) ** 2)) * K.ss(0.25, 0.4, t)        # a faint dorsal line on the mantle
    col = K.mix(col, dark, ridge * 0.4)
    for c in (0.5, 1.5):                                           # the eyes: deep-set, low on the head's sides
        dx = (th / math.pi - c) * math.pi * 1.65
        dy = (t - 0.135) * 12.6
        e = np.hypot(dx, dy * 0.85)
        col = K.mix(col, K.hexc("#24160f"), K.ss(0.62, 0.5, e) * 0.9)          # the heavy socket
        col = K.mix(col, K.hexc("#5e4a2a"), K.ss(0.42, 0.36, e))               # a muted brown-amber iris
        col = K.mix(col, K.hexc("#0a0807"), K.ss(1.0, 0.85, np.hypot(dx / 0.3, dy / 0.12)))  # slot pupil
        col = K.mix(col, K.hexc("#8a7a64"), K.ss(0.12, 0.04, np.hypot(dx + 0.12, dy - 0.1)) * 0.35)  # wet glint
    mantle = col
    # ---- fins and funnel strip (0.42..0.5)
    fins = K.mix(K.mix(base, slate, n1 * 0.5), pale, K.ss(0.3, 0.9, (u % 0.24) / 0.24) * 0.3)
    # ---- arms (v >= 0.5): each a u strip; th = 0 the outer (aboral) side, the suckers on the inner side
    la = (u * ARM_N) % 1.0
    s = (v - 0.5) / 0.5
    inner = K.ss(0.3, 0.18, np.abs(la - 0.5))
    arm = K.mix(K.mix(base, slate, K.ss(0.5, 0.8, n1) * 0.5), dark, K.ss(0.25, 0.0, np.abs(la - 0.5) - 0.25) * 0.0)
    arm = K.mix(arm, dark, K.ss(0.35, 0.5, np.abs(la - 0.5)) * 0.3)      # darker on top
    arm = K.mix(arm, pale, inner * 0.55)                                 # the paler oral face
    arm = K.mix(arm, slate, 0.22)                                        # Q28: a little slate through the arms
    arm = K.mix(arm, dark, (n3 > 0.8) * 0.3)
    # two staggered rows of suckers, bigger near the root, smaller toward the tip
    row = np.where(la < 0.5, 0.0, 0.5)
    freq = 34 + 30 * s
    q = (s * freq + row) % 1.0
    size = 0.36 - 0.18 * s
    dot = np.hypot((q - 0.5) / size, (np.abs(la - 0.5) - 0.07) / (0.055 - 0.02 * s))
    arm = K.mix(arm, rim, K.ss(1.0, 0.75, dot) * 0.85 * (s < 0.96))      # the sucker rim
    arm = K.mix(arm, K.hexc("#3a2622"), K.ss(0.5, 0.3, dot) * 0.8 * (s < 0.96))  # its dark cup
    out = [np.where(v < 0.42, mantle[i], np.where(v < 0.5, fins[i], arm[i])) * (0.93 + 0.1 * n2) for i in range(3)]
    return tuple(out)


# ================================================================== the Sea Serpent (v2)
RL = 30.0
RB = 18  # body bones after the head


def rsec(t):
    """(w, ht, hb, zc) in studs. t = 0 the snout, 1 the tail tip."""
    # Q28 review: the v2 head was narrower than the body and the body a tube. Now the skull is ~1.6x the neck, the
    # neck narrows behind it, the body swells to its widest a third of the way along and tapers from there.
    head = [  # (t, w, ht, hb, zc): blunt snout, a brow over the eye, the jaw hinge widest, then the back of the skull
        (0.000, 0.14, 0.10, 0.10, 0.00), (0.006, 0.48, 0.30, 0.24, 0.00), (0.016, 0.74, 0.45, 0.36, 0.01),
        (0.028, 0.88, 0.58, 0.43, 0.04), (0.040, 0.98, 0.76, 0.50, 0.08),  # the brow rises
        (0.052, 1.12, 0.70, 0.60, 0.05), (0.064, 1.26, 0.72, 0.72, 0.02),  # the jaw hinge, widest
        (0.078, 1.05, 0.70, 0.70, 0.0), (0.095, 0.80, 0.66, 0.64, 0.0),   # the skull closes into the neck
    ]
    if t <= 0.095:
        out = []
        for i in range(1, 5):
            for (ta, *a), (tb, *b) in zip(head, head[1:]):
                if ta <= t <= tb:
                    k = (t - ta) / (tb - ta)
                    out.append(a[i - 1] + (b[i - 1] - a[i - 1]) * k)
                    break
        return tuple(out)
    if t <= 0.14:
        r = 0.80 - 0.08 * K.ss(0.095, 0.14, t)                    # the neck
    elif t <= 0.34:
        r = 0.72 + (1.24 - 0.72) * K.ss(0.14, 0.34, t)            # swells into the body
    elif t <= 0.42:
        r = 1.24
    else:
        r = 1.24 * (1 - 0.92 * ((t - 0.42) / 0.58) ** 1.2)        # a long natural taper to the tail
    if t > 0.14:
        r *= 1 + 0.025 * math.sin(t * 2 * math.pi * 22)          # faint muscle bands along the body
    return (r * 0.86, r * 1.06, r * 1.0, 0.0)                    # deeper than wide, like a swimming eel


RBONES = ["Srp_Head"] + ["Srp_%02d" % k for k in range(1, RB + 1)]
RBT = [0.04] + [0.10 + (0.96 - 0.10) * k / (RB - 1) for k in range(RB)]


def serpent():
    m = K.Mesh()
    w_at = K.blend_along(list(zip(RBT, RBONES)))
    ts = [0.006, 0.016, 0.028, 0.040, 0.052, 0.064, 0.078, 0.095] + [0.095 + 0.0168 * k for k in range(1, 54)]
    ts = [t for t in ts if t < 0.985] + [0.985]
    st = []
    for t in ts:
        w, ht, hb, zc = rsec(t)
        st.append((t, RL * (0.5 - t), w, ht, hb, zc))
    K.loft(m, st, 14, 0.0, 0.7, w_at, tip_front=(RL * 0.5 + 0.03, -0.01), tip_back=(RL * (0.5 - 0.995), 0.0))
    # separate rounded dorsal fins of different heights (soft rays painted), not a row of spikes
    sail = [(0, 0), (0.22, 0.72), (0.5, 1.0), (0.82, 0.92), (1.2, 0.62), (1.5, 0.3), (1.75, 0.0)]
    for t0, hgt, ln in ((0.16, 1.05, 3.6), (0.30, 0.78, 3.1), (0.44, 0.92, 3.4), (0.58, 0.6, 2.7), (0.70, 0.42, 2.2)):
        w, ht, hb, zc = rsec(t0)
        out = [(u * ln / 1.75, vv * hgt) for u, vv in sail]
        K.fin(m, out, (0, RL * (0.5 - t0), zc + ht - 0.06), (0, -1, 0), (0, 0, 1), 0.07, w_at(t0 + 0.03),
              (0.0, 0.72, 0.5, 0.86), (0.5, 0.72, 1.0, 0.86))
    # the lower jaw: its own short loft under the skull, the front hanging a little lower (a closed but heavy jaw)
    jst = []
    for t in (0.004, 0.012, 0.024, 0.036, 0.048, 0.058, 0.066):
        w, ht, hb, zc = rsec(t)
        drop = 0.07 * (1 - t / 0.066)
        jst.append((t, RL * (0.5 - t), w * 0.86, 0.12, 0.17, zc - hb * 0.78 - drop))
    K.loft(m, jst, 10, 0.0, 0.7, lambda t: {"Srp_Head": 1.0}, tip_front=(RL * 0.5 - 0.02, jst[0][5]),
           tip_back=(RL * (0.5 - 0.072), jst[-1][5] + 0.05))
    # the fin fold round the tail (top and bottom), eel-like
    fold = [(0, 0), (1.0, 0.32), (2.6, 0.55), (4.2, 0.62), (5.6, 0.45), (6.4, 0.15), (6.6, 0.0)]
    for up in (1, -1):
        w, ht, hb, zc = rsec(0.79)
        K.fin(m, [(u, vv * up) for u, vv in fold], (0, RL * (0.5 - 0.79), zc + (ht if up > 0 else -hb) * 0.85),
              (0, -1, 0), (0, 0, 1), 0.05, lambda u, vv: w_at(0.79 + u / RL), (0.0, 0.86, 0.5, 1.0),
              (0.5, 0.86, 1.0, 1.0))
    # gill frills behind the jaw and small pectoral fins (restrained, marine)
    frill = [(0, 0), (0.12, 0.28), (0.3, 0.42), (0.5, 0.38), (0.62, 0.18), (0.6, 0.0)]
    pec = [(0, 0), (0.2, 0.3), (0.5, 0.55), (0.75, 0.6), (0.9, 0.4), (0.85, 0.0)]
    for side in (1, -1):
        w, ht, hb, zc = rsec(0.085)
        K.fin(m, frill, (side * w * 0.92, RL * (0.5 - 0.082), zc + 0.1), (0, -1, 0.2), (side, -0.4, 0.15), 0.05,
              {"Srp_Head": 0.5, "Srp_01": 0.5}, (0.0, 0.86, 0.5, 1.0), (0.5, 0.86, 1.0, 1.0))
        w, ht, hb, zc = rsec(0.15)
        K.fin(m, [(u * 1.3, vv * 1.3) for u, vv in pec], (side * w * 0.9, RL * (0.5 - 0.15), zc - hb * 0.35),
              (0, -1, 0), (side, -0.5, -0.45), 0.06, w_at(0.15), (0.0, 0.86, 0.5, 1.0), (0.5, 0.86, 1.0, 1.0))
    return m


def serpent_rig():
    bones = []
    for k, (bn, t) in enumerate(zip(RBONES, RBT)):
        w, ht, hb, zc = rsec(t)
        h = Vector((0, RL * (0.5 - t), zc))
        nxt = RBT[k + 1] if k + 1 < len(RBT) else 0.995
        tl = Vector((0, RL * (0.5 - nxt), zc))
        bones.append((bn, h, tl, None if k == 0 else RBONES[k - 1]))
    return K.armature("Serpent_Rig", bones)


def serpent_skin(u, v):
    t = v / 0.7
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    n1 = K.noise(u, v, 30, 71)
    n2 = K.noise(u, v, 110, 72)
    back, flank, bronze, belly = K.hexc("#17302e"), K.hexc("#24433e"), K.hexc("#4c4229"), K.hexc("#665839")
    col = K.mix(back, flank, K.ss(0.2, 0.5, d))
    col = K.mix(col, bronze, K.ss(0.5, 0.68, d) * 0.7)
    col = K.mix(col, belly, K.ss(0.7, 0.85, d))
    col = K.mix(col, K.hexc("#0f2220"), (n1 > 0.66) * (d < 0.55) * 0.35)        # irregular darker blotches on the back
    # fine overlapping scale rows: a diamond lattice, darker edges (fades to belly plates underneath)
    a1 = np.sin((t * 420 + th * 9.0)) * np.sin((t * 420 - th * 9.0))
    col = K.mix(col, K.hexc("#0c1c1a"), (a1 > 0.55) * (d < 0.8) * 0.28)
    plates = (np.sin(t * 2 * math.pi * 150) > 0.7) * (d > 0.86)
    col = K.mix(col, K.hexc("#5d4d30"), plates * 0.45)
    # the head: a dark jaw line from the snout to the hinge, the eye under the brow (small, dark amber, no glow)
    head = t < 0.1
    jaw = np.exp(-(((d - 0.6) / 0.035) ** 2)) * (t < 0.066) * (t > 0.004)
    col = K.mix(col, K.hexc("#0a1514"), jaw * 0.85)
    lip = np.exp(-(((d - 0.66) / 0.04) ** 2)) * (t < 0.06)
    col = K.mix(col, K.hexc("#6b5c3c"), lip * 0.5)
    for c in (0.62, 1.38):
        e = np.hypot((th / math.pi - c) * 3.0, (t - 0.037) * 46.0)
        col = K.mix(col, K.hexc("#0d1a18"), K.ss(0.75, 0.55, e) * head)          # the socket under the brow
        col = K.mix(col, K.hexc("#6e5420"), K.ss(0.42, 0.34, e) * head)          # dark amber iris
        col = K.mix(col, K.hexc("#050505"), K.ss(0.22, 0.14, e) * head)          # round pupil
    for c in (0.92, 1.08):                                                      # nostrils
        e = np.hypot((th / math.pi - c) * 6.0, (t - 0.01) * 80.0)
        col = K.mix(col, K.hexc("#050a09"), K.ss(0.5, 0.3, e))
    body = v < 0.705
    # fins: bronze-green membranes with darker soft rays
    fu = (u % 0.5) * 2
    fv = np.clip((v - 0.72) / 0.14, 0, 1)
    rays = (np.sin(fu * 2 * math.pi * 9) > 0.6) * 0.35
    finc = K.mix(K.mix(K.hexc("#2c463c"), K.hexc("#6a5c3a"), fv * 0.6), K.hexc("#14241f"), rays)
    out = [np.where(body, col[i], finc[i]) * (0.92 + 0.1 * n2) for i in range(3)]
    return tuple(out)


# ================================================================== boats v2 and harbor folk (0.226 studs a metre)
# One shared 512 texture, regions by v: hull 0..0.45, wood bits 0.45..0.55, sail 0.55..0.7, folk 0.7..1.0.
FOLK = "Folk"


def plank_hull(m, L, beam, depth, sheer, v0, v1, u0=0.0, u1=1.0):
    """A carvel-looking hull (planks painted, strakes in the texture), open on top: an outer skin and an inner skin
    joined at the gunwale, so the inside reads as a boat and not a solid lump."""
    secs = []
    for k in range(15):
        t = 0.03 + 0.94 * k / 14
        w = beam * (math.sin(math.pi * min(1.0, t * 1.06)) ** 0.55) * (0.6 + 0.4 * (1 - abs(t - 0.55)))
        rise = sheer * (abs(t - 0.5) * 2) ** 2.2
        secs.append((t, L * (0.5 - t), max(0.008, w / 2), rise, depth))
    outer, inner = [], []
    n = 8
    for (t, y, w, rise, dp) in secs:
        ro, ri = [], []
        for k in range(n + 1):                         # half section from gunwale (k=0, starboard) under to port
            a = math.pi * k / n
            x = w * math.cos(a)
            z = rise - dp * math.sin(a) ** 0.85
            ro.append(m.vert((x, y, z), {}))
            ri.append(m.vert((x * 0.86, y, rise - (dp - 0.012) * math.sin(a) ** 0.85 + 0.004), {}))
        outer.append((t, ro))
        inner.append((t, ri))
    for (ta, ra), (tb, rb) in zip(outer, outer[1:]):
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([ra[k], ra[k + 1], rb[k + 1], rb[k]], [(ua, v0 + (v1 - v0) * ta), (ub, v0 + (v1 - v0) * ta),
                                                          (ub, v0 + (v1 - v0) * tb), (ua, v0 + (v1 - v0) * tb)])
    for (ta, ra), (tb, rb) in zip(inner, inner[1:]):     # the inside: same strip, darker by v offset in the texture
        for k in range(n):
            ua, ub = 0.5 + 0.5 * k / n, 0.5 + 0.5 * (k + 1) / n
            m.face([rb[k], rb[k + 1], ra[k + 1], ra[k]], [(ua, v0 + (v1 - v0) * tb), (ub, v0 + (v1 - v0) * tb),
                                                          (ub, v0 + (v1 - v0) * ta), (ua, v0 + (v1 - v0) * ta)])
    for (t, ro), (_, ri) in zip(outer, inner):           # gunwale caps join the skins at the top edge
        pass
    for side in (0, n):
        for (ta, ra), (tb, rb), (_, ia), (_, ib) in zip(outer, outer[1:], inner, inner[1:]):
            m.face([ra[side], rb[side], ib[side], ia[side]], [(0.02, 0.46), (0.98, 0.46), (0.98, 0.48), (0.02, 0.48)])
    # transom and stem: close the ends
    for (t, ro), (_, ri) in ((outer[0], inner[0]), (outer[-1], inner[-1])):
        for k in range(n):
            m.face([ro[k], ro[k + 1], ri[k + 1], ri[k]], [(0.1, 0.47), (0.2, 0.47), (0.2, 0.5), (0.1, 0.5)])
    return secs


def rail(m, pts, r, uvr=(0.0, 0.46, 0.5, 0.5)):
    tube(m, pts, [r] * len(pts), 5, lambda i: {}, uvr[1], uvr[3], uvr[0], uvr[2], tip=False)


def gunwales(m, secs, r):
    for sgn in (1, -1):
        pts = [Vector((sgn * w, y, rise + r * 0.6)) for (t, y, w, rise, dp) in secs]
        rail(m, pts, r)


def person(m, at, facing, pose, palette, scale=1.0):
    """A small harbor figure (~0.40 studs): boots, trousers, a shirt with a waistcoat or an oilskin smock, a
    neckerchief, a head and a cap or a brimmed hat. pose: stand, sit, row, carry, mend, helm.
    palette: a v band in the folk strip (0.70-1.0 is split in 3 colourways: 0, 1, 2). Returns hand positions."""
    S = 0.226 * scale                        # studs a metre
    o = Vector(at)
    fwd = Vector((facing[0], facing[1], 0)).normalized()
    rt = Vector((fwd.y, -fwd.x, 0))
    up = Vector((0, 0, 1))
    band = 0.70 + 0.10 * palette

    def P(x, y, z):                          # x right, y forward, z up, in metres
        return o + (rt * x + fwd * y + up * z) * S

    def uvr(col):                            # col: 0 boots, 1 trousers, 2 coat, 3 shirt/arms, 4 skin, 5 cap, 6 scarf
        return (col / 8, band + 0.005, (col + 1) / 8 - 0.005, band + 0.095)

    def tub(a, b, ra, rb, col, n=6):
        tube(m, [a, b], [ra * S, rb * S], n, lambda i: {}, uvr(col)[1], uvr(col)[3], uvr(col)[0], uvr(col)[2],
             tip=False)

    sit = pose in ("sit", "row", "helm")
    hip = P(0, 0, 0.48 if sit else 0.92)
    lean = {"row": 0.18, "mend": 0.12, "carry": 0.05, "helm": 0.05}.get(pose, 0.0)
    neck = hip + (fwd * lean * 1.1 + up * 0.55) * S
    # legs
    for sx in (-1, 1):
        h = hip + rt * (sx * 0.1 * S)
        if sit:
            knee = h + (fwd * 0.42 + up * 0.04) * S
            foot = knee + (fwd * 0.05 - up * 0.42) * S if pose != "sit" else knee + (fwd * 0.12 - up * 0.45) * S
        else:
            knee = h - up * 0.45 * S + fwd * 0.02 * S
            foot = knee - up * 0.43 * S
        tub(h, knee, 0.085, 0.07, 1)
        tub(knee, foot + up * 0.08 * S, 0.07, 0.06, 1)
        tub(foot + up * 0.1 * S, foot - up * 0.02 * S + fwd * 0.08 * S, 0.06, 0.055, 0)
    # body: coat/smock over the hips, shirt above
    tub(hip - up * 0.12 * S, hip + up * 0.08 * S, 0.16, 0.17, 2, 8)
    tub(hip + up * 0.08 * S, neck - up * 0.05 * S, 0.17, 0.15, 2, 8)
    tub(neck - up * 0.06 * S, neck + up * 0.02 * S, 0.1, 0.07, 6)                 # the neckerchief
    head = neck + up * 0.14 * S + fwd * 0.02 * S
    sphere(m, head, 0.1 * S, 0.1 * S, 0.12 * S, 5, {}, uvr(4))
    if palette == 2:                                                            # a brimmed oilskin hat
        tub(head + up * 0.05 * S, head + up * 0.08 * S, 0.19, 0.19, 5, 10)
        tub(head + up * 0.07 * S, head + up * 0.17 * S, 0.11, 0.08, 5, 8)
    else:                                                                       # a knitted cap
        tub(head + up * 0.04 * S, head + up * 0.15 * S, 0.105, 0.05, 5, 8)
    # arms
    sh = neck - up * 0.06 * S
    hands = []
    for sx in (-1, 1):
        s0 = sh + rt * (sx * 0.19 * S)
        if pose == "row":
            el = s0 + (fwd * 0.22 - up * 0.12 + rt * sx * 0.08) * S
            hd = el + (fwd * 0.26 + up * 0.02 - rt * sx * 0.06) * S
        elif pose == "carry":
            el = s0 + (fwd * 0.18 - up * 0.2) * S
            hd = el + (fwd * 0.2 + up * 0.12 - rt * sx * 0.08) * S
        elif pose == "mend":
            el = s0 + (fwd * 0.2 - up * 0.18) * S
            hd = el + (fwd * 0.22 + up * 0.16 - rt * sx * 0.04) * S
        elif pose in ("sit", "helm"):
            el = s0 + (fwd * 0.16 - up * 0.24) * S
            hd = el + (fwd * 0.24 + up * 0.04 - rt * sx * 0.05) * S
        else:
            el = s0 - up * 0.28 * S + rt * sx * 0.03 * S
            hd = el - up * 0.27 * S
        tub(s0, el, 0.06, 0.05, 2)
        tub(el, hd, 0.05, 0.042, 3)
        sphere(m, hd, 0.045 * S, 0.045 * S, 0.05 * S, 3, {}, uvr(4))
        hands.append(hd)
    return hands


def dinghy():
    """A clinker-painted rowing boat with thwarts, oarlocks, a rower, and two separate oars (the game rows them)."""
    hull_m = K.Mesh()
    L, beam, depth = 1.0, 0.36, 0.11
    secs = plank_hull(hull_m, L, beam, depth, 0.03, 0.0, 0.45)
    gunwales(hull_m, secs, 0.009)
    for y, wdt in ((0.12, 0.13), (-0.16, 0.12)):                                # two thwarts (seats)
        box(hull_m, (0, y, -0.012), wdt, 0.035, 0.006, {}, (0.5, 0.46, 1.0, 0.5))
    box(hull_m, (0, -0.44, 0.0), 0.07, 0.03, 0.006, {}, (0.5, 0.46, 1.0, 0.5))   # stern sheets
    locks = []
    for sx in (1, -1):                                                          # oarlocks on the gunwale
        p = Vector((sx * 0.165, 0.02, 0.03))
        tube(hull_m, [p, p + Vector((0, 0, 0.03))], [0.006, 0.005], 4, lambda i: {}, 0.5, 0.55, 0.9, 1.0, tip=False)
        locks.append(p + Vector((0, 0, 0.032)))
    rower = K.Mesh()
    hands = person(rower, (0, 0.09, -0.06), (0, -1), "row", 0)                # faces the stern, as rowers do
    oars = []
    for sx, lock in zip((1, -1), locks):
        om = K.Mesh()
        inb = Vector((-sx * 0.13, -0.05, 0.05))                                   # handle end, in the rower's hands
        out_dir = Vector((sx * 1.0, 0.1, -0.32)).normalized()
        tip = lock + out_dir * 0.62
        loom = lock + out_dir * 0.4
        tube(om, [lock + inb, lock, loom], [0.007, 0.008, 0.007], 5, lambda i: {}, 0.45, 0.5, 0.0, 0.5, tip=False)
        # the blade: flat, along the shaft
        bl = [(0, 0.0), (0.03, 0.022), (0.2, 0.028), (0.24, 0.02), (0.25, 0.0), (0.24, -0.02), (0.2, -0.028), (0.03, -0.022)]
        K.fin(om, bl, loom, out_dir, Vector((0, 0, 1)).cross(out_dir).normalized(), 0.006, {}, (0.0, 0.5, 0.5, 0.55),
              (0.0, 0.5, 0.5, 0.55))
        oars.append((om, lock))
    return hull_m, rower, oars, locks


def skiff():
    """A small sailing skiff: hull, gunwales, thwarts, mast in its step, a lug sail on a yard, shrouds and sheet, a
    rudder with its tiller, and a helmsman at the stern (all one part: the game only rocks it)."""
    m = K.Mesh()
    L, beam, depth = 1.35, 0.42, 0.13
    secs = plank_hull(m, L, beam, depth, 0.04, 0.0, 0.45)
    gunwales(m, secs, 0.01)
    for y in (0.22, -0.05, -0.32):
        box(m, (0, y, -0.01), 0.17 if y > -0.3 else 0.15, 0.035, 0.006, {}, (0.5, 0.46, 1.0, 0.5))
    mast0, mast1 = Vector((0, 0.24, -0.08)), Vector((0, 0.25, 0.88))
    tube(m, [mast0, mast1], [0.014, 0.009], 6, lambda i: {}, 0.5, 0.55, 0.5, 0.9, tip=False)
    # the lug sail: a yard slung across the mast near the top, the sail hanging to a boom near the gunwale
    yard0, yard1 = Vector((0, 0.42, 0.74)), Vector((0, -0.18, 0.86))
    boom0, boom1 = Vector((0, 0.36, 0.1)), Vector((0, -0.34, 0.12))
    tube(m, [yard0, yard1], [0.007, 0.006], 5, lambda i: {}, 0.5, 0.55, 0.5, 0.9, tip=False)
    tube(m, [boom0, boom1], [0.007, 0.006], 5, lambda i: {}, 0.5, 0.55, 0.5, 0.9, tip=False)
    # sail panel: slightly bellied (two strips), cloth texture with seams painted
    cols = 6
    belly = 0.035
    grid = []
    for i in range(cols + 1):
        f = i / cols
        top = yard0.lerp(yard1, f)
        bot = boom0.lerp(boom1, f)
        col = []
        for j in range(5):
            g = j / 4
            p = bot.lerp(top, g)
            p = p + Vector((belly * math.sin(math.pi * g) * math.sin(math.pi * f), 0, 0))
            col.append(m.vert(p, {}))
        grid.append(col)
    for i in range(cols):
        for j in range(4):
            uv = [(i / cols, 0.55 + 0.15 * j / 4), ((i + 1) / cols, 0.55 + 0.15 * j / 4),
                  ((i + 1) / cols, 0.55 + 0.15 * (j + 1) / 4), (i / cols, 0.55 + 0.15 * (j + 1) / 4)]
            a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
            m.face([a, b, c, d], uv)
            m.face([d, c, b, a], uv)                                               # both sides
    # rigging: two shrouds, a forestay, the halyard and the sheet
    for p0, p1 in ((mast1, Vector((0.2, 0.18, 0.03))), (mast1, Vector((-0.2, 0.18, 0.03))),
                   (mast1, Vector((0, 0.66, 0.03))), (Vector((0, -0.34, 0.12)), Vector((0.1, -0.55, 0.05)))):
        tube(m, [p0, p1], [0.0025, 0.0025], 3, lambda i: {}, 0.5, 0.55, 0.0, 0.1, tip=False)
    # rudder and tiller at the stern
    st = Vector((0, -0.68, 0.0))
    K.fin(m, [(0, 0), (0.0, -0.2), (0.07, -0.22), (0.1, -0.1), (0.06, 0.04)], st, (0, -1, 0), (0, 0, 1), 0.012, {},
          (0.5, 0.46, 1.0, 0.5), (0.5, 0.46, 1.0, 0.5))
    tube(m, [st + Vector((0, 0.0, 0.05)), st + Vector((0.04, 0.26, 0.07))], [0.006, 0.005], 4, lambda i: {}, 0.5, 0.55,
         0.5, 0.9, tip=False)
    person(m, (0.02, -0.46, -0.05), (0, 1), "helm", 2)
    return m


def carrier():
    body, crate = K.Mesh(), K.Mesh()
    hands = person(body, (0, 0, 0), (0, 1), "carry", 1)
    c = (hands[0] + hands[1]) / 2 + Vector((0, 0.01, 0.045))
    box(crate, c, 0.07, 0.055, 0.05, {}, (0.5, 0.46, 1.0, 0.5))                  # a small crate at chest height
    box(crate, c + Vector((0, 0, 0.051)), 0.072, 0.057, 0.004, {}, (0.0, 0.5, 0.5, 0.55))
    return body, crate


def fisher():
    body, rod = K.Mesh(), K.Mesh()
    hands = person(body, (0, 0, 0), (0, 1), "sit", 2)
    h = (hands[0] + hands[1]) / 2
    tip = h + Vector((0.05, 0.42, 0.34))
    tube(rod, [h - Vector((0, 0.05, 0.03)), tip], [0.005, 0.0025], 4, lambda i: {}, 0.5, 0.55, 0.5, 0.9, tip=False)
    tube(rod, [tip, tip + Vector((0, 0.06, -0.55))], [0.0012, 0.0012], 3, lambda i: {}, 0.5, 0.55, 0.0, 0.1, tip=False)
    return body, rod


def mender():
    body = K.Mesh()
    person(body, (0, 0, 0), (0, 1), "mend", 0)
    return body


def cormorant(dry):
    """A cormorant perched upright: long hooked bill, slim S neck, long stiff tail; dry = wings held out to dry.
    Bird scale like the gulls (x1.6 of the towns): ~0.3 studs tall."""
    m = K.Mesh()
    S = 0.226 * 1.6
    body = [Vector((0, -0.08 * S, 0.30 * S)), Vector((0, 0.0, 0.44 * S)), Vector((0, 0.04 * S, 0.58 * S))]
    tube(m, body, [0.09 * S, 0.12 * S, 0.08 * S], 8, lambda i: {}, 0.7, 0.8, 0.0, 0.5, tip=False)
    neck = [Vector((0, 0.04 * S, 0.58 * S)), Vector((0, 0.09 * S, 0.70 * S)), Vector((0, 0.06 * S, 0.80 * S)),
            Vector((0, 0.10 * S, 0.86 * S))]
    tube(m, neck, [0.05 * S, 0.04 * S, 0.035 * S, 0.035 * S], 6, lambda i: {}, 0.7, 0.8, 0.0, 0.5, tip=False)
    sphere(m, (0, 0.12 * S, 0.88 * S), 0.04 * S, 0.055 * S, 0.04 * S, 4, {}, (0.5, 0.7, 0.75, 0.8))
    tube(m, [Vector((0, 0.16 * S, 0.88 * S)), Vector((0, 0.27 * S, 0.865 * S))], [0.014 * S, 0.006 * S], 4,
         lambda i: {}, 0.7, 0.8, 0.75, 1.0)                                        # the hooked bill
    tube(m, [Vector((0, -0.08 * S, 0.30 * S)), Vector((0, -0.2 * S, 0.12 * S))], [0.05 * S, 0.012 * S], 5,
         lambda i: {}, 0.7, 0.8, 0.0, 0.5)                                         # the stiff tail, down onto the rock
    for sx in (-1, 1):                                                           # feet
        tube(m, [Vector((sx * 0.04 * S, 0, 0.3 * S)), Vector((sx * 0.05 * S, 0.03 * S, 0.0))], [0.012 * S, 0.01 * S], 4,
             lambda i: {}, 0.7, 0.8, 0.75, 1.0, tip=False)
    if dry:
        wing = [(0, 0), (0.08, 0.1), (0.2, 0.2), (0.34, 0.24), (0.42, 0.18), (0.4, 0.06), (0.3, -0.02), (0.12, -0.04)]
        for sx in (-1, 1):
            K.fin(m, [(u * S, vv * S) for u, vv in wing], (sx * 0.08 * S, 0.0, 0.56 * S), (sx, 0, 0.35), (0, 0.2, 1),
                  0.012 * S, {}, (0.0, 0.7, 0.5, 0.8), (0.0, 0.7, 0.5, 0.8))
    else:
        for sx in (-1, 1):                                                       # folded wings along the body
            tube(m, [Vector((sx * 0.09 * S, 0.02 * S, 0.52 * S)), Vector((sx * 0.08 * S, -0.12 * S, 0.3 * S))],
                 [0.05 * S, 0.02 * S], 5, lambda i: {}, 0.7, 0.8, 0.0, 0.5)
    return m


def folk_skin(u, v):
    n1 = K.noise(u, v, 40, 81)
    n2 = K.noise(u, v, 140, 82)
    # ---- hull (v < 0.45): planks as strakes along the length, tar below the waterline, a painted band; u >= 0.5 inside
    inside = u >= 0.5
    uu = np.where(inside, (u - 0.5) * 2, u)
    d = np.abs(uu - 0.5) * 2                                     # 0 the keel, 1 the gunwale (half sections)
    wood = K.mix(K.hexc("#6a4a2f"), K.hexc("#7b5839"), n1)
    hullc = K.mix(wood, K.hexc("#2b2622"), K.ss(0.35, 0.28, d))  # tarred bottom
    strake = (np.abs(np.sin(d * math.pi * 7)) < 0.12) * 0.55     # plank seams
    hullc = K.mix(hullc, K.hexc("#2d2016"), strake)
    band = np.exp(-(((d - 0.88) / 0.04) ** 2))
    hullc = K.mix(hullc, K.hexc("#6d3528"), band * 0.75)          # a painted top strake
    insc = K.mix(K.hexc("#5a4130"), K.hexc("#4a3526"), (np.abs(np.sin(d * math.pi * 7)) < 0.12) * 0.6)
    hullc = tuple(np.where(inside, insc[i], hullc[i]) for i in range(3))
    # ---- wood bits (0.45..0.55): pale ash oars/spars, dark iron and rope
    spar = K.mix(K.hexc("#a8865c"), K.hexc("#8d6c46"), n1)
    rope = K.hexc("#4a4036")
    woodbits = tuple(np.where(u < 0.1, rope[i], spar[i]) for i in range(3))
    # ---- sail (0.55..0.70): weathered cream canvas with seams and a patch
    sv = (v - 0.55) / 0.15
    cloth = K.mix(K.hexc("#d6c9aa"), K.hexc("#bfae8a"), n1 * 0.6)
    cloth = K.mix(cloth, K.hexc("#9c8a68"), (np.abs(np.sin(u * math.pi * 10)) < 0.05) * 0.5)
    cloth = K.mix(cloth, K.hexc("#b39a70"), ((np.abs(u - 0.62) < 0.08) & (np.abs(sv - 0.4) < 0.15)) * 0.5)
    # ---- folk (0.70..1.0): three colourways, eight columns (boots, trousers, coat, shirt, skin, cap, scarf, bird)
    col = np.floor(u * 8)
    way = np.clip(np.floor((v - 0.7) / 0.1), 0, 2)
    pal = {
        0: ["#2a2420", "#4a4a52", "#5a3b28", "#cfc4ad", "#c79a7a", "#7a2e2a", "#8a3a2a", "#1c1d1f"],  # waistcoat, red cap
        1: ["#2a2420", "#5c5446", "#2f3a4e", "#d8cfb8", "#b88a6a", "#2f3d52", "#c8a040", "#1c1d1f"],  # navy jacket
        2: ["#1f1c1a", "#3e4038", "#a8862e", "#c8bca4", "#c49474", "#7a6a2a", "#3a4a3a", "#1c1d1f"],  # oilskin smock
    }
    rgb = [np.zeros_like(u) for _ in range(3)]
    for w_ in range(3):
        for c_ in range(8):
            cc = K.hexc(pal[w_][c_])
            msk = (way == w_) & (col == c_)
            for i in range(3):
                rgb[i] = np.where(msk, cc[i], rgb[i])
    # the bird column: black with a bronze-green sheen, a pale throat patch; bill and feet dark grey
    bird = K.mix(K.hexc("#141613"), K.hexc("#2c3a2a"), (n2 > 0.6) * 0.5)
    folk = tuple(rgb)
    out = []
    for i in range(3):
        c = np.where(v < 0.45, hullc[i], np.where(v < 0.55, woodbits[i], np.where(v < 0.70, cloth[i], folk[i])))
        out.append(c * (0.9 + 0.14 * n1))
    return tuple(out)


def bird_skin(u, v):
    n2 = K.noise(u, v, 60, 91)
    body = K.mix(K.hexc("#151714"), K.hexc("#2b3829"), (n2 > 0.55) * 0.55)
    throat = K.hexc("#b9ad8c")
    bill = K.hexc("#3a3632")
    out = []
    for i in range(3):
        c = np.where(u >= 0.75, bill[i], np.where((u >= 0.5) & (u < 0.75), body[i] * 1.1, body[i]))
        c = np.where((v > 0.7) & (v < 0.8) & (u > 0.55) & (u < 0.62), throat[i], c)
        out.append(c)
    return tuple(out)


# ================================================================== build
kimg = K.paint("Kraken2_albedo", 1024, kraken_skin, os.path.join(TEX, "kraken2_albedo.png"))
rimg = K.paint("Serpent2_albedo", 1024, serpent_skin, os.path.join(TEX, "serpent2_albedo.png"))
fimg = K.paint("Folk_albedo", 512, folk_skin, os.path.join(TEX, "folk_albedo.png"))
cimg = K.paint("Cormorant_albedo", 128, bird_skin, os.path.join(TEX, "cormorant_albedo.png"))
kmat, rmat = K.material("Kraken2", kimg), K.material("Serpent2", rimg)
fmat, cmat = K.material("Folk", fimg), K.material("Cormorant", cimg)
for mt, rough in ((kmat, 0.32), (rmat, 0.38), (fmat, 0.8), (cmat, 0.6)):         # wet skins, dry cloth
    b = next(n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough

km, kb = kraken()
kr = kraken_rig(kb)
kob = km.to_object("Kraken", kmat, kr)
rr = serpent_rig()
rm = serpent()
rob = rm.to_object("Serpent", rmat, rr)
rr.location.x = 26

objs = []
hull_m, rower_m, oar_ms, locks = dinghy()
d_hull = hull_m.to_object("Dinghy_Hull", fmat)
d_row = rower_m.to_object("Dinghy_Rower", fmat)
d_oars = [om.to_object("Dinghy_Oar%s" % ("R" if i == 0 else "L"), fmat) for i, (om, lock) in enumerate(oar_ms)]
sk = skiff().to_object("Skiff_v2", fmat)
cb, cc_ = carrier()
car_b, car_c = cb.to_object("Folk_Carrier", fmat), cc_.to_object("Folk_Crate", fmat)
fb, frod = fisher()
fis_b, fis_r = fb.to_object("Folk_Fisher", fmat), frod.to_object("Folk_Rod", fmat)
men = mender().to_object("Folk_Mender", fmat)
cor0 = cormorant(False).to_object("Cormorant", cmat)
cor1 = cormorant(True).to_object("Cormorant_Dry", cmat)
# lay them out apart (export keeps world positions; the pack script re-pivots each model)
lay = [(d_hull, 0), (d_row, 0), (d_oars[0], 0), (d_oars[1], 0), (sk, 3), (car_b, 6), (car_c, 6), (fis_b, 8), (fis_r, 8),
       (men, 10), (cor0, 12), (cor1, 14)]
for ob, x in lay:
    ob.location.x = 40 + x
facts["folk"] = {ob.name: None for ob, _ in lay}
facts["dinghy_oarlocks"] = [[round(p.x + 40, 4), round(p.y, 4), round(p.z, 4)] for p in locks]   # world (laid out)


def _centre(ob):
    ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
    return [round((min(p[i] for p in ws) + max(p[i] for p in ws)) / 2, 4) for i in range(3)]


bpy.context.view_layer.update()
facts["centres"] = {ob.name: _centre(ob) for ob, _ in lay}   # Blender world box centres: the pack script matches them
facts["origins"] = {ob.name: [round(ob.location.x, 4), round(ob.location.y, 4), round(ob.location.z, 4)] for ob, _ in lay}   # feet / seat / keel; every model faces +Y
facts["tris"] = {"Kraken": km.tris(), "Serpent": rm.tris(), "Dinghy_Hull": hull_m.tris(), "Dinghy_Rower": rower_m.tris(),
                 "Skiff_v2": len(sk.data.polygons), "Folk_Carrier": cb.tris(), "Folk_Fisher": fb.tris(),
                 "Folk_Mender": len(men.data.polygons), "Cormorant": len(cor0.data.polygons),
                 "Cormorant_Dry": len(cor1.data.polygons)}
facts["bones"] = {"Kraken": len(kr.data.bones), "Serpent": len(rr.data.bones)}

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "life3.blend"))
K.export_glb(os.path.join(OUT, "myths_v2.glb"), [kr, kob, rr, rob])
K.export_glb(os.path.join(OUT, "folk_v1.glb"), [ob for ob, _ in lay])
facts["myths_v2_kb"] = round(os.path.getsize(os.path.join(OUT, "myths_v2.glb")) / 1024)
facts["folk_v1_kb"] = round(os.path.getsize(os.path.join(OUT, "folk_v1.glb")) / 1024)
json.dump(facts, open(os.path.join(HERE, "life3-facts.json"), "w"), indent=1)
print("LIFE3", json.dumps(facts))

if RENDER:
    import render_life  # noqa: E402
    sel = argv[argv.index("render") + 1] if len(argv) > argv.index("render") + 1 else "all"
    want = {"myths": [kr, kob, rr, rob], "folk": [d_hull, sk, car_b, fis_b, men, cor0, cor1]}
    render_life.run(want.get(sel, want["myths"] + want["folk"]), os.path.join(HERE, "renders"))

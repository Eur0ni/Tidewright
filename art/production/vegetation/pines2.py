"""Pine prototype (4 Dec, Q12 review): the optimisation study next to the detailed benchmark (islands/flora.pine_hq,
unchanged). Metres, Z up. Prototype only: nothing in the harbor uses it until it is approved.

One skeleton per tree (trunk, limbs, twigs and the needle "pads" at their ends), then three ways to clothe it:
  cards     alpha-textured needle sprays only (vegetation/tex/needle_cards_*), several per pad
  geometry  opaque only: a lumpy core per pad with a fringe of thin needle-bundle spikes, no transparency
  hybrid    a smaller opaque core per pad and a few sprays round its rim and on top (the sprays make the edge
            feathery, the core keeps the crown dense without many transparent layers)
and the distance versions of each tree:
  lod1      the same pads as cores only, neighbours merged (from the harbor across the water, the hill behind it)
  lod2      a few big masses on a simple trunk (very far; the island scale)

What makes it read as a pine and not a cone or stacked blocks: a bare lower trunk with dead stubs, limbs in loose
irregular whorls with some left out (gaps you see sky through), needle pads only at the ends of twigs, flattened pads
with a flat underside, crowns that lean downwind, and every tree its own seed.

Cards are two-sided geometry (the back of each card is its own pair of triangles), so they do not depend on Roblox's
DoubleSided setting, and their normals follow the crown (a soft rounded shading instead of flat cards). Roblox imports
custom normals; that, the transparency sorting inside one mesh and the cost on phones are still to verify in Studio.
"""
import math
import random

from mathutils import Matrix, Vector, noise

BARK, CARD, CORE = 0, 1, 2
CELLS = {"clump": (0, 0), "branchlet": (1, 0), "tuft": (0, 1), "sparse": (1, 1)}
Z = Vector((0, 0, 1))
# 4 Dec (Q14, after the Q13 harbor review): "q14" lays the sprays of the hybrid and LOD1 pads out flat round the rim,
# as needle plates, instead of in a ball all round the pad (balls of sprays read as a broadleaf crown, and a single
# big branchlet spray seen from below read as a frond); smaller tufts on the nearest trees. "q13" keeps the prototype
# exactly as reviewed (its renders stay reproducible). The harbor's compose sets it.
LOOK = "q13"


class Mesh:
    """Vertices with optional custom normals, faces with UVs and a material index (BARK, CARD, CORE)."""

    def __init__(self):
        self.co, self.nrm, self.faces, self.uv, self.mat = [], [], [], [], []

    def v(self, p, n=None):
        self.co.append(Vector(p))
        self.nrm.append(Vector(n).normalized() if n is not None else None)
        return len(self.co) - 1

    def f(self, idx, uvs, mat):
        self.faces.append(tuple(idx))
        self.uv.append([tuple(u) for u in uvs])
        self.mat.append(mat)

    def tris(self, mat=None):
        return sum(len(f) - 2 for f, m in zip(self.faces, self.mat) if mat is None or m == mat)

    def extend(self, other):
        off = len(self.co)
        self.co += other.co
        self.nrm += other.nrm
        self.faces += [tuple(i + off for i in f) for f in other.faces]
        self.uv += other.uv
        self.mat += other.mat

    def build(self, name, materials, coll):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(c) for c in self.co], [], self.faces)
        for m in materials:
            me.materials.append(m)
        uvl = me.uv_layers.new(name="UVMap")
        for poly, uvs in zip(me.polygons, self.uv):
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
        me.polygons.foreach_set("material_index", self.mat)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        ns = [tuple(n) if n is not None else tuple(me.vertices[i].normal) for i, n in enumerate(self.nrm)]
        me.normals_split_custom_set_from_vertices(ns)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


# ------------------------------------------------------------------ pieces
def tube(M, pts, r0, r1, sides, seed=0, flare=0.0, wobble=0.0):
    """A tapering bark tube along the points (parallel-transported rings: no twist), radial normals, UVs in metres
    along the length (bark tile later). No end caps: both ends are hidden in the trunk, the ground or a pad."""
    n = len(pts)
    d0 = (pts[1] - pts[0]).normalized()
    u = d0.orthogonal().normalized()
    rings, vs, L = [], [], 0.0
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        r = r0 + (r1 - r0) * i / (n - 1)
        if i == 0:
            r *= 1.0 + flare
        if i:
            L += (pts[i] - pts[i - 1]).length
        ring = []
        for k in range(sides + 1):
            a = 2 * math.pi * (k % sides) / sides
            rad = math.cos(a) * u + math.sin(a) * w
            j = 1.0 + wobble * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, i * 0.7 + seed)))
            ring.append(M.v(p + r * j * rad, rad))
        rings.append(ring)
        vs.append(L)
    circ = 2 * math.pi * max((r0 + r1) * 0.5, 0.02)
    for i in range(n - 1):
        for k in range(sides):
            u0, u1 = k / sides * circ, (k + 1) / sides * circ
            M.f((rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]),
                ((u0, vs[i]), (u1, vs[i]), (u1, vs[i + 1]), (u0, vs[i + 1])), BARK)


def soft_normal(p, centre, face_n, mix):
    """Foliage normal: mostly 'away from the crown centre', a little of the face's own direction."""
    radial = (p - centre)
    radial = radial.normalized() if radial.length > 1e-6 else Z
    fn = face_n if face_n.dot(radial) >= 0 else -face_n
    return (radial * mix + fn * (1 - mix)).normalized()


def card(M, base, along, side, length, width, cell, centre, bend=0.0, mix=0.7):
    """A two-sided needle spray: the twig end at `base`, pointing `along`; `side` spans its width. bend lifts (+) or
    droops (-) the tip (one fold in the middle: 2 x 4 triangles); bend=None: a flat quad (2 x 2 triangles)."""
    along, side = along.normalized(), side.normalized()
    nrm = side.cross(along).normalized()
    cx, cy = CELLS[cell]
    m = 0.006
    u0, u1, v0, v1 = cx * 0.5 + m, cx * 0.5 + 0.5 - m, cy * 0.5 + m, cy * 0.5 + 0.5 - m
    rows = (0.0, 1.0) if bend is None else (0.0, 0.5, 1.0)
    lift = 0.0 if bend is None else bend
    grid = []
    for t in rows:
        c = base + along * length * t + nrm * lift * length * t * t
        grid.append([c - side * width * 0.5, c + side * width * 0.5])
    for eps, flip in ((0.0015, False), (-0.0015, True)):
        idx = []
        for r, t in zip(grid, rows):
            row = []
            for j, p in enumerate(r):
                q = p + nrm * eps
                row.append((M.v(q, soft_normal(q, centre, nrm if not flip else -nrm, mix)), (u0 if j == 0 else u1, v0 + (v1 - v0) * t)))
            idx.append(row)
        for a, b in zip(idx, idx[1:]):
            quad = [a[0], a[1], b[1], b[0]]
            if flip:
                quad = quad[::-1]
            M.f([q[0] for q in quad], [q[1] for q in quad], CARD)


def lump(M, c, rx, ry, rz, rng, centre, segs=6, rings=2, flat=0.5, jag=0.16, mix=0.55, mat=CORE, spin=None):
    """A needle pad's opaque core: a lumpy, flattened dome with a flatter underside. UV: u round it (in metres, the
    texture tiles left-right), v from the shaded underside (0) to the sunlit top (1)."""
    spin = rng.uniform(0, 6.28) if spin is None else spin
    rot = Matrix.Rotation(spin, 3, "Z")
    c = Vector(c)
    seed = rng.uniform(0, 100)
    top = c + Vector((0, 0, rz))
    bot = c + Vector((0, 0, -rz * flat))
    lats = [math.pi / 2 - math.pi * (i + 1) / (rings + 1) for i in range(rings)]
    circ = 2 * math.pi * (rx + ry) * 0.5
    reps = max(1, round(circ / 1.6))
    ring_ix = []
    for li, lat in enumerate(lats):
        row = []
        for k in range(segs + 1):
            a = 2 * math.pi * (k % segs) / segs + (0.5 * 2 * math.pi / segs if li % 2 else 0.0)
            j = 1.0 + jag * noise.noise(Vector((math.cos(a) * 1.7 + seed, math.sin(a) * 1.7, lat * 2)))
            loc = Vector((math.cos(a) * rx * math.cos(lat) * j, math.sin(a) * ry * math.cos(lat) * j,
                          (rz if lat >= 0 else rz * flat) * math.sin(lat)))
            p = c + rot @ loc
            n = soft_normal(p, centre, (p - c).normalized(), mix)
            row.append((M.v(p, n), (k / segs * reps, 0.5 + 0.5 * math.sin(lat))))
        ring_ix.append(row)
    ti = M.v(top, soft_normal(top, centre, Z, mix))
    bi = M.v(bot, soft_normal(bot, centre, -Z, mix * 0.6))
    for k in range(segs):
        a, b = ring_ix[0][k], ring_ix[0][k + 1]
        M.f((ti, a[0], b[0]), ((a[1][0] + 0.5 * reps / segs, 1.0), a[1], b[1]), mat)
        a, b = ring_ix[-1][k], ring_ix[-1][k + 1]
        M.f((bi, b[0], a[0]), ((a[1][0] + 0.5 * reps / segs, 0.0), b[1], a[1]), mat)
    for r0, r1 in zip(ring_ix, ring_ix[1:]):
        for k in range(segs):
            M.f((r0[k][0], r1[k][0], r1[k + 1][0], r0[k + 1][0]), (r0[k][1], r1[k][1], r1[k + 1][1], r0[k + 1][1]), mat)


def spike(M, base, d, length, w, centre, rng):
    """A needle bundle as geometry: a thin three-sided spike (3 triangles), its base hidden in the core."""
    d = d.normalized()
    u = d.orthogonal().normalized()
    v_ = d.cross(u)
    a0 = rng.uniform(0, 6.28)
    b = [base + w * (math.cos(a0 + i * 2.094) * u + math.sin(a0 + i * 2.094) * v_) for i in range(3)]
    tip = base + d * length
    ti = M.v(tip, soft_normal(tip, centre, d, 0.6))
    bi = [M.v(p, soft_normal(p, centre, (p - base).normalized(), 0.6)) for p in b]
    for i in range(3):
        M.f((bi[i], bi[(i + 1) % 3], ti), ((0.1 * i, 0.55), (0.1 * i + 0.1, 0.55), (0.1 * i + 0.05, 0.98)), CORE)


# ------------------------------------------------------------------ skeleton
def skeleton(kind, h, seed, wind=(1.0, 0.3)):
    """Trunk, limbs, dead stubs and needle pads for one tree. Pads: centre, radii, outward direction, role."""
    rng = random.Random(seed)
    wv = Vector((wind[0], wind[1], 0)).normalized()
    base = Vector((0, 0, 0))
    S = dict(kind=kind, h=h, trunk=None, limbs=[], stubs=[], pads=[], wv=wv)

    def wig(f, amp):
        return Vector((noise.noise(Vector((f * 3, seed, 0))) * amp, noise.noise(Vector((seed, f * 3, 5))) * amp, 0))

    if kind == "umbrella":                               # stone pine: a bare bole forking into a flat, broad dome
        # the crown is a flattened dome about 0.9 h across, built of overlapping needle pads in rings (centre, middle,
        # rim) with a few left out (gaps), the rim drooping a little; the limbs fork from the bole and reach into it
        lean = wv * h * rng.uniform(0.05, 0.09)
        fz = h * rng.uniform(0.5, 0.58)
        fork = base + lean + Vector((0, 0, fz))
        S["trunk"] = ([base - Vector((0, 0, 0.3)), base + lean * 0.2 + wig(0.3, h * 0.012) + Vector((0, 0, fz * 0.4)),
                       base + lean * 0.6 + wig(0.6, h * 0.012) + Vector((0, 0, fz * 0.75)), fork], h * 0.027, h * 0.02)
        R = h * rng.uniform(0.42, 0.48)
        ctr = fork + Vector((wv.x, wv.y, 0)) * R * 0.12
        top_z = fz + h * rng.uniform(0.3, 0.35)
        rim_z = fz + h * 0.13
        n = rng.randint(4, 5)
        a_l = rng.uniform(0, 6.28)
        ends = []
        for i in range(n):
            a = a_l + 2 * math.pi * i / n + rng.uniform(-0.35, 0.35)
            out = Vector((math.cos(a), math.sin(a), 0))
            e = Vector((ctr.x, ctr.y, 0)) + out * R * rng.uniform(0.42, 0.55) + Vector((0, 0, fz + h * rng.uniform(0.15, 0.2)))
            mid = fork.lerp(e, 0.45) + Vector((0, 0, h * 0.05))
            S["limbs"].append(([fork, mid, e], h * 0.016, h * 0.009, 5))
            ends.append(e)
        for ring, (rr, cnt, size) in enumerate(((0.0, 1, (0.16, 0.2)), (0.45, rng.randint(5, 6), (0.15, 0.19)),
                                                (0.86, rng.randint(9, 11), (0.13, 0.17)))):
            a0_ = rng.uniform(0, 6.28)
            for i in range(cnt):
                if ring == 2 and rng.random() < 0.13:      # a gap at the rim: sky through the crown
                    continue
                a = a0_ + 2 * math.pi * i / cnt + (rng.uniform(-0.25, 0.25) if cnt > 1 else 0.0)
                r = R * rr * rng.uniform(0.88, 1.1)
                o = Vector((math.cos(a), math.sin(a), 0))
                p = Vector((ctr.x, ctr.y, 0)) + o * r
                z = rim_z + (top_z - rim_z) * max(0.0, 1.0 - (r / R) ** 2.6) + h * rng.uniform(-0.015, 0.015)
                rx = h * rng.uniform(*size)
                S["pads"].append(dict(c=Vector((p.x, p.y, z)), rx=rx, ry=rx * rng.uniform(0.75, 0.95),
                                      rz=rx * rng.uniform(0.36, 0.46), out=o if r > 0.1 else wv, role="top" if ring < 2 else "side"))
                e = min(ends, key=lambda q: (Vector((q.x, q.y, 0)) - p).length)      # a twig from the nearest limb end
                tip = Vector((p.x, p.y, z - rx * 0.25))
                S["limbs"].append(([e, e.lerp(tip, 0.5) + Vector((0, 0, h * 0.01)), tip], h * 0.007, h * 0.004, 3))
    elif kind == "maritime":                             # maritime pine: tall, open, leaning; pads at branch ends
        lean = wv * h * rng.uniform(0.08, 0.15)
        fs = (0.0, 0.2, 0.4, 0.6, 0.8, 0.97)
        tr = [base + lean * f * f + wig(f, h * 0.018) + Vector((0, 0, h * f)) for f in fs]
        tr[0] = tr[0] - Vector((0, 0, 0.3))
        S["trunk"] = (tr, h * 0.03, h * 0.009)

        def on_trunk(f):
            return base + lean * f * f + wig(f, h * 0.018) + Vector((0, 0, h * f))
        for k in range(rng.randint(3, 5)):               # dead stubs on the bare lower trunk
            f = rng.uniform(0.18, 0.42)
            a = rng.uniform(0, 6.28)
            p = on_trunk(f)
            S["stubs"].append(([p, p + Vector((math.cos(a), math.sin(a), -0.15)) * h * rng.uniform(0.03, 0.07)], h * 0.005, h * 0.002, 4))
        n = rng.randint(10, 13)
        az = rng.uniform(0, 6.28)
        for k in range(n):
            f = 0.45 + 0.47 * (k + rng.uniform(-0.3, 0.3)) / (n - 1)
            az += 2.4 + rng.uniform(-0.5, 0.5)
            if rng.random() < 0.12:                      # a missing branch: sky through the crown
                continue
            out = (Vector((math.cos(az), math.sin(az), 0)) + wv * 0.35)
            out = Vector((out.x, out.y, 0)).normalized()
            p = on_trunk(f)
            reach = h * (0.27 - 0.22 * (f - 0.45) / 0.47) * rng.uniform(0.7, 1.2)
            rise = h * (0.0 if f < 0.6 else 0.06) + h * rng.uniform(0.0, 0.04)
            m_ = p + out * reach * 0.5 + Vector((0, 0, -h * 0.02 if f < 0.6 else h * 0.02))
            t = p + out * reach + Vector((0, 0, rise)) + wv * h * 0.03
            S["limbs"].append(([p, m_, t], h * 0.011 * (reach / (h * 0.2)) ** 0.5, h * 0.004, 4))
            rx = h * rng.uniform(0.11, 0.15) * (1.15 - 0.4 * f)
            S["pads"].append(dict(c=t + Vector((0, 0, h * 0.015)), rx=rx, ry=rx * rng.uniform(0.7, 0.95),
                                  rz=rx * rng.uniform(0.4, 0.55), out=out, role="side" if f < 0.75 else "top"))
            if f > 0.62 and rng.random() < 0.6:          # foliage close to the trunk in the upper crown
                q = p.lerp(t, 0.3) + Vector((0, 0, h * 0.03))
                rq = rx * rng.uniform(0.7, 0.85)
                S["pads"].append(dict(c=q, rx=rq, ry=rq * 0.85, rz=rq * 0.5, out=out, role="side"))
            if reach > h * 0.12 and rng.random() < 0.9:
                b = az + rng.uniform(-0.8, 0.8)
                o2 = Vector((math.cos(b), math.sin(b), 0))
                q0 = p.lerp(t, 0.55)
                q = q0 + o2 * reach * 0.3 + Vector((0, 0, h * 0.02))
                S["limbs"].append(([q0, q], h * 0.005, h * 0.003, 3))
                rq = rx * rng.uniform(0.7, 0.85)
                S["pads"].append(dict(c=q + Vector((0, 0, h * 0.01)), rx=rq, ry=rq * 0.85, rz=rq * 0.5, out=o2, role="side"))
        top = tr[-1]
        S["pads"].append(dict(c=top + Vector((0, 0, h * 0.02)), rx=h * 0.085, ry=h * 0.07, rz=h * 0.045, out=wv, role="top"))
        S["pads"].append(dict(c=top.lerp(tr[-2], 0.4) + wv * h * 0.04, rx=h * 0.08, ry=h * 0.065, rz=h * 0.04, out=wv, role="top"))
    elif kind == "windswept":                            # bent by the weather: trunk and crown streaming downwind
        fs = (0.0, 0.25, 0.5, 0.75, 1.0)
        tr = [base + wv * h * 0.55 * f ** 1.7 + wig(f, h * 0.02) + Vector((0, 0, h * (0.95 * f - 0.25 * f * f))) for f in fs]
        tr[0] = tr[0] - Vector((0, 0, 0.3))
        S["trunk"] = (tr, h * 0.045, h * 0.014)
        for k, f in enumerate((0.45, 0.6, 0.75, 0.9, 1.0)):
            i0 = min(int(f * 4), 3)
            p = tr[i0].lerp(tr[i0 + 1], f * 4 - i0)
            side = Vector((-wv.y, wv.x, 0)) * rng.uniform(-0.6, 0.6)
            t = p + (wv + side).normalized() * h * rng.uniform(0.18, 0.3) + Vector((0, 0, h * rng.uniform(-0.02, 0.04)))
            S["limbs"].append(([p, p.lerp(t, 0.5) + Vector((0, 0, h * 0.03)), t], h * 0.014, h * 0.006, 4))
            rx = h * rng.uniform(0.15, 0.2)
            S["pads"].append(dict(c=t + Vector((0, 0, h * 0.02)), rx=rx, ry=rx * 0.6, rz=rx * 0.38, out=wv, role="top", stretch=True))
        for k in range(2):                               # short stubs on the weather side
            p = tr[2 + k]
            S["stubs"].append(([p, p - wv * h * 0.06 + Vector((0, 0, h * 0.01))], h * 0.006, h * 0.003, 3))
    else:                                                # young: whorls up a straight stem, lumpy and lopsided
        tr = [base + wv * h * 0.03 * f + wig(f, h * 0.01) + Vector((0, 0, h * f)) for f in (0.0, 0.35, 0.7, 0.98)]
        tr[0] = tr[0] - Vector((0, 0, 0.2))
        S["trunk"] = (tr, h * 0.035, h * 0.012)
        for k, f in enumerate((0.22, 0.36, 0.5, 0.63, 0.76)):
            p = base + wv * h * 0.03 * f + Vector((0, 0, h * f))
            a0 = rng.uniform(0, 6.28)
            for j in range(rng.randint(3, 4)):
                if rng.random() < 0.15:
                    continue
                a = a0 + j * 2 * math.pi / 3.5 + rng.uniform(-0.4, 0.4)
                out = Vector((math.cos(a), math.sin(a), 0))
                reach = h * (0.34 - 0.32 * f) * rng.uniform(0.8, 1.15)
                t = p + out * reach + Vector((0, 0, h * 0.04))
                S["limbs"].append(([p, t], h * 0.008, h * 0.004, 3))
                rx = h * (0.16 - 0.09 * f) * rng.uniform(0.85, 1.1)
                S["pads"].append(dict(c=t + Vector((0, 0, h * 0.01)), rx=rx, ry=rx * 0.85, rz=rx * 0.5, out=out, role="side"))
        S["pads"].append(dict(c=tr[-1] + Vector((0, 0, h * 0.01)), rx=h * 0.1, ry=h * 0.085, rz=h * 0.09, out=wv, role="top"))
    # crown centre (for foliage normals): the pads' weighted middle, a little lower
    tot = sum(p["rx"] for p in S["pads"])
    cc = sum((p["c"] * p["rx"] for p in S["pads"]), Vector()) / tot
    S["centre"] = cc - Vector((0, 0, h * 0.05))
    return S


# ------------------------------------------------------------------ clothing
def pad_cloud(M, P, rng, centre, n, inset, len_k, plate=False, brush=False):
    """Needle sprays spread over the pad's whole rounded surface (top, sides and a little underneath), each starting
    inside (its bare twig end hidden in the core) and pointing outward and up, as pine shoots turn up; a little random
    tilt and roll. From any side the pad reads as a fuzzy clump and the core's outline disappears behind needles.
    The 4 Dec first try (flat fronds round the rim only) read as palm leaves sticking out of dark lumps.
    plate=True (Q14): the sprays sit on the top and the rim only and fan out nearly level with a slight upturn, so the
    pad reads as a flat needle plate with a dark underside; mostly tufts and clumps (the branchlet spray is the one
    that reads as a frond), none hanging under the pad.
    brush=True (Q14, the hybrid of the nearest trees): many short tufts over the pad's upper half, pointing out and
    up, so from below the pad is a dense dark mass with a needly edge instead of a few long sprays on a twig (which
    read as a frond against the sky)."""
    c, rx, ry, rz = P["c"], P["rx"], P["ry"], P["rz"]
    golden = math.pi * (3 - 5 ** 0.5)
    a_off = rng.uniform(0, 6.28)
    for i in range(n):
        z = (0.85 - 1.05 * (i + 0.5) / n) if plate else ((0.95 - 1.05 * (i + 0.5) / n) if brush else (1.0 - 1.55 * (i + 0.5) / n))
        rad = math.sqrt(max(0.0, 1.0 - z * z))
        a = a_off + i * golden + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(a) * rad, math.sin(a) * rad, z))
        if plate:                                        # base near the rim, just above the core's middle
            base = c + Vector((d.x * rx * (inset + 0.25), d.y * ry * (inset + 0.25), max(d.z, 0.0) * rz * 0.6))
            out = Vector((d.x, d.y, 0.12 + 0.3 * max(d.z, 0.0) ** 2))
        else:
            base = c + Vector((d.x * rx * inset, d.y * ry * inset, d.z * rz * inset))
            out = Vector((d.x, d.y, d.z * 0.6 + 0.35))
        if P.get("stretch"):
            out = out.normalized() + P["out"] * 0.7
        out = (out.normalized() + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * (0.22 if not plate else 0.14)).normalized()
        if plate:                                        # the spray's face turned towards the sky, rolled a little
            side = Matrix.Rotation(rng.uniform(-0.5, 0.5), 3, out) @ out.cross(Z).normalized() if abs(out.z) < 0.95 else out.orthogonal().normalized()
        else:
            side = Matrix.Rotation(rng.uniform(0, 6.28), 3, out) @ out.orthogonal().normalized()
        ln = rx * len_k * rng.uniform(0.8, 1.15)
        if brush:
            cell = rng.choices(("tuft", "clump"), (0.6, 0.4))[0]
        elif plate:
            cell = rng.choices(("tuft", "clump", "branchlet"), (0.5, 0.4, 0.1))[0]
        elif z > 0.45:
            cell = rng.choices(("tuft", "clump", "branchlet"), (0.4, 0.4, 0.2))[0]
        elif z < -0.05:
            cell = rng.choices(("sparse", "clump"), (0.5, 0.5))[0]
        else:
            cell = rng.choices(("clump", "branchlet", "tuft"), (0.55, 0.25, 0.2))[0]
        card(M, base, out, side, ln, ln * 0.8, cell, centre, bend=None)


def pine(kind, h, seed, style="hybrid", wind=(1.0, 0.3), at=(0, 0, 0), heading=0.0):
    """One tree as a Mesh, placed at `at`. style: cards | geometry | hybrid | lod1 | lod2."""
    S = skeleton(kind, h, seed, wind)
    rng = random.Random(seed * 7 + 3)
    M = Mesh()
    centre = S["centre"]
    tr, r0, r1 = S["trunk"]
    if style == "lod2":
        tube(M, [tr[0], tr[len(tr) // 2], tr[-1]], r0, r1, 4)
        for pts, a, b, sides in S["limbs"]:              # the main limbs, so the crown sits on the tree
            if a >= h * 0.012:
                tube(M, [pts[0], pts[-1]], a, b, 3)
    else:
        tube(M, tr, r0, r1, 7 if style != "lod1" else 5, seed=seed, flare=0.5, wobble=0.1 if style != "lod1" else 0.0)
        for pts, a, b, sides in S["limbs"]:
            if style == "lod1" and a < h * 0.009:
                continue
            tube(M, pts if style != "lod1" else [pts[0], pts[-1]], a, b, sides if style != "lod1" else 3)
        if style not in ("lod1",):
            for pts, a, b, sides in S["stubs"]:
                tube(M, pts, a, b, 3)
    pads = S["pads"]
    if style == "cards":
        for P in pads:
            pad_cloud(M, P, rng, centre, 18 if P["rx"] > 1.3 else 13, 0.25, 1.0)
    elif style == "geometry":
        for P in pads:
            lump(M, P["c"], P["rx"], P["ry"], P["rz"], rng, centre, segs=7, rings=3, flat=0.45, jag=0.2)
            n_rim = 12 if P["rx"] > h * 0.075 else 9
            for i in range(n_rim):
                a = 2 * math.pi * i / n_rim + rng.uniform(-0.25, 0.25)
                o = Vector((math.cos(a), math.sin(a), 0))
                el = math.radians(rng.uniform(-35, 5))
                d = o * math.cos(el) + Z * math.sin(el)
                b = P["c"] + Vector((o.x * P["rx"] * 0.82, o.y * P["ry"] * 0.82, -P["rz"] * 0.15))
                spike(M, b, d, min(P["rx"] * rng.uniform(0.35, 0.55), 0.7), min(h * 0.006, 0.06), centre, rng)
            for i in range(4):
                a = rng.uniform(0, 6.28)
                o = Vector((math.cos(a), math.sin(a), 0))
                d = (o * 0.6 + Z).normalized()
                b = P["c"] + Vector((o.x * P["rx"] * 0.4, o.y * P["ry"] * 0.4, P["rz"] * 0.75))
                spike(M, b, d, min(P["rx"] * rng.uniform(0.25, 0.4), 0.5), min(h * 0.005, 0.05), centre, rng)
    elif style == "hybrid" and LOOK == "q14":
        # a wider, flatter core and many short tufts over its upper half (brush): about 20 more triangles a pad
        # than q13 (it is only the few trees nearest the spawn)
        for P in pads:
            lump(M, P["c"], P["rx"] * 0.74, P["ry"] * 0.72, P["rz"] * 0.66, rng, centre, segs=7, rings=2, flat=0.3, jag=0.2)
            pad_cloud(M, P, rng, centre, 18 if P["rx"] > 1.3 else 15, 0.55, 0.48, brush=True)
    elif style == "hybrid":
        for P in pads:
            lump(M, P["c"], P["rx"] * 0.55, P["ry"] * 0.55, P["rz"] * 0.75, rng, centre, segs=7, rings=2, flat=0.6, jag=0.22)
            pad_cloud(M, P, rng, centre, 13 if P["rx"] > 1.3 else 10, 0.38, 0.95)
    elif style == "lod1":
        # far (the hill from the quay, across the water): close neighbours merged in pairs, each a small core under
        # five or six sprays (sprays alone read as separate fans). The 4 Dec first try merged whole clusters into big cores with a few huge sprays: dark blocks.
        # Small on screen at that distance, so its overdraw costs little (see the od-lod1 numbers)
        used = set()
        for i, P in enumerate(pads):
            if i in used:
                continue
            grp = [P]
            for j in range(i + 1, len(pads)):
                if j not in used and (pads[j]["c"] - P["c"]).length < (P["rx"] + pads[j]["rx"]) * 0.6:
                    grp.append(pads[j])
                    used.add(j)
                    break
            c = sum((g["c"] * g["rx"] for g in grp), Vector()) / sum(g["rx"] for g in grp)
            spread = max((g["c"] - c).length for g in grp)
            rx = max(g["rx"] for g in grp) + spread * 0.5
            Q = dict(c=c, rx=rx, ry=rx * 0.85, rz=max(g["rz"] for g in grp), out=P["out"], stretch=P.get("stretch"))
            if LOOK == "q14":                            # a flat plate: wide low core, sprays level round its rim
                lump(M, c, rx * 0.72, rx * 0.62, Q["rz"] * 0.58, rng, centre, segs=6, rings=2, flat=0.35, jag=0.2)
                pad_cloud(M, Q, rng, centre, 6 if len(grp) > 1 else 5, 0.45, 0.8, plate=True)
            else:
                lump(M, c, rx * 0.6, rx * 0.5, Q["rz"] * 0.75, rng, centre, segs=6, rings=2, flat=0.6, jag=0.22)
                pad_cloud(M, Q, rng, centre, 6 if len(grp) > 1 else 5, 0.4, 0.95)
    elif style == "lod2":
        n = 3 if kind in ("young", "windswept") else 4
        groups = [[] for _ in range(n + 1)]              # n round the crown and one in its middle
        far_ = max((Vector((P["c"].x - centre.x, P["c"].y - centre.y, 0))).length for P in pads) or 1.0
        for P in pads:
            d = P["c"] - centre
            k = int(((math.atan2(d.y, d.x) + math.pi) / (2 * math.pi)) * n) % n
            if kind == "young":
                k = min(int(P["c"].z / (h / n)), n - 1)
            elif Vector((d.x, d.y, 0)).length < 0.3 * far_:
                k = n
            groups[k].append(P)
        for grp in groups:
            if not grp:
                continue
            c = sum((g["c"] for g in grp), Vector()) / len(grp)
            spread = max((g["c"] - c).length for g in grp) + max(g["rx"] for g in grp)
            lump(M, c, spread * 0.7, spread * 0.6, spread * 0.32, rng, centre, segs=5, rings=2, flat=0.5, jag=0.25)
    # place: heading round Z, then move
    rot = Matrix.Rotation(heading, 3, "Z")
    off = Vector(at)
    M.co = [rot @ p + off for p in M.co]
    M.nrm = [rot @ n if n is not None else None for n in M.nrm]
    return M


def gorse(M, at, r, seed):
    """A gorse bush without transparency: two or three lumps with a fringe of spines (about 70-110 triangles)."""
    rng = random.Random(seed)
    c0 = Vector(at)
    for k in range(rng.randint(2, 3)):
        a = rng.uniform(0, 6.28)
        c = c0 + Vector((math.cos(a), math.sin(a), 0)) * r * rng.uniform(0.15, 0.45) + Vector((0, 0, r * 0.35))
        rr = r * rng.uniform(0.5, 0.7)
        lump(M, c, rr, rr * 0.85, rr * 0.62, rng, c0 + Vector((0, 0, r * 0.2)), segs=6, rings=2, flat=0.35, jag=0.3)
        for i in range(7):
            b_ = a + 2 * math.pi * i / 7 + rng.uniform(-0.3, 0.3)
            o = Vector((math.cos(b_), math.sin(b_), rng.uniform(-0.1, 0.6))).normalized()
            spike(M, c + o * rr * 0.75, o, rr * rng.uniform(0.35, 0.55), rr * 0.07, c0, rng)

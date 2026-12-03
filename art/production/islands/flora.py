"""Coastal pines, second pass (after review: "generic cone trees"). Studs. Low enough for the board (60-130 tris).

A coastal pine is a trunk that bends and forks, carrying a few separate, flattened masses of needles at the branch
ends, with sky between them; on an exposed coast the whole tree leans and streams away from the weather.
- umbrella: the stone pine: a tall bare trunk that forks high up into a broad, flat-topped crown of 3-5 clumps;
- maritime: taller and looser: clumps stacked up a leaning trunk, the lower ones on side branches;
- windswept: low and bent, the crown dragged into one long mass downwind;
- young: small and still roughly conical, but lumpy and lopsided.
"""
import bmesh, math, random
from mathutils import Vector, Matrix, noise


def _clump(bm, c, rx, ry, rz, rng, mat_index=None, segs=6):
    """A flattened, lumpy mass of needles: a low-poly ellipsoid (6 x 3, about 24 triangles) with its top squashed flat and its
    vertices pushed about, so no two clumps match."""
    res = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=3, radius=1.0)
    vs = res["verts"]
    rot = Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z")
    for v in vs:
        p = v.co.copy()
        if p.z > 0.3:
            p.z = 0.3 + (p.z - 0.3) * 0.45           # flat-topped
        j = 1.0 + 0.22 * noise.noise(p * 2.3 + Vector((rng.uniform(0, 50), 0, 0)))
        p = rot @ Vector((p.x * rx * j, p.y * ry * j, p.z * rz))
        v.co = Vector(c) + p
    return vs


def _trunk(bm, pts, r0, r1):
    """A bent trunk: a 5-sided tube through the points, tapering."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        r = r0 + (r1 - r0) * i / (n - 1)
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        rings.append([bm.verts.new(p + r * (math.cos(a) * u + math.sin(a) * w)) for a in [2 * math.pi * k / 5 for k in range(5)]])
    fs = []
    for a, b in zip(rings, rings[1:]):
        for k in range(5):
            fs.append(bm.faces.new((a[k], a[(k + 1) % 5], b[(k + 1) % 5], b[k])))
    return fs


def pine(bm_pine, bm_trunk, at, height, kind, seed, wind=(1.0, 0.0)):
    rng = random.Random(seed)
    base = Vector(at)
    wx, wy = wind
    wv = Vector((wx, wy, 0)).normalized() if (wx or wy) else Vector((1, 0, 0))
    h = height
    if kind == "umbrella":
        lean = wv * h * 0.12 + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0))
        pts = [base, base + lean * 0.3 + Vector((0, 0, h * 0.3)), base + lean * 0.8 + Vector((0, 0, h * 0.56))]
        _trunk(bm_trunk, pts, h * 0.045, h * 0.025)
        top = pts[-1]
        n = rng.randint(3, 5)
        for k in range(n):
            a = 2 * math.pi * k / n + rng.uniform(-0.4, 0.4)
            reach = h * rng.uniform(0.12, 0.24)
            end = top + Vector((math.cos(a) * reach, math.sin(a) * reach, h * rng.uniform(0.06, 0.14)))
            _trunk(bm_trunk, [top, end], h * 0.02, h * 0.012)
            _clump(bm_pine, end + Vector((0, 0, h * 0.06)), h * rng.uniform(0.22, 0.3), h * rng.uniform(0.19, 0.27), h * 0.13, rng)
        _clump(bm_pine, top + Vector((0, 0, h * 0.2)), h * 0.25, h * 0.22, h * 0.13, rng)
    elif kind == "maritime":
        lean = wv * h * 0.18
        pts = [base, base + lean * 0.25 + Vector((0, 0, h * 0.3)), base + lean * 0.6 + Vector((0, 0, h * 0.62)),
               base + lean + Vector((0, 0, h * 0.92))]
        _trunk(bm_trunk, pts, h * 0.04, h * 0.018)
        for k, f in enumerate((0.45, 0.62, 0.78, 0.95)):
            p = base + lean * f + Vector((0, 0, h * f))
            a = rng.uniform(0, 6.28)
            off = Vector((math.cos(a), math.sin(a), 0)) * h * (0.12 if k < 3 else 0.0) + wv * h * 0.05
            if k < 3:
                _trunk(bm_trunk, [p - Vector((0, 0, h * 0.05)), p + off], h * 0.015, h * 0.01)
            s = (1.0 - 0.3 * f)
            _clump(bm_pine, p + off, h * 0.24 * s, h * 0.2 * s, h * 0.11, rng)
    elif kind == "windswept":
        bend = wv * h * 0.55
        pts = [base, base + bend * 0.15 + Vector((0, 0, h * 0.3)), base + bend * 0.45 + Vector((0, 0, h * 0.55)),
               base + bend * 0.8 + Vector((0, 0, h * 0.68))]
        _trunk(bm_trunk, pts, h * 0.05, h * 0.022)
        for k, f in enumerate((0.35, 0.65, 1.0)):
            p = base + bend * f * 0.85 + Vector((0, 0, h * (0.5 + 0.2 * f)))
            _clump(bm_pine, p + wv * h * 0.12, h * 0.26, h * 0.13, h * 0.09, rng)
    else:  # young
        pts = [base, base + wv * h * 0.05 + Vector((0, 0, h * 0.25))]
        _trunk(bm_trunk, pts, h * 0.05, h * 0.035)
        for k, f in enumerate((0.28, 0.5, 0.7, 0.88)):
            s = 1.0 - f * 0.75
            p = base + wv * h * 0.06 * f + Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), h * f))
            _clump(bm_pine, p, h * 0.24 * s, h * 0.21 * s, h * 0.13, rng, segs=5)


# ---------------------------------------------------------------------------------------------------------------
# 3 Dec evening (owner brief: "improve the pine trees ... to match the architectural quality"): the close-up pine for
# the spawn harbor and island close-ups. The board keeps pine() above (60-130 triangles); this one is about
# 700-1,800 triangles and is meant to be seen from the street.
# A real stone or maritime pine carries its needles in upward-facing tufts at the ends of twigs, many tufts to a
# branch, with sky between the branches; the bark is in plates. So: a flared, plated trunk that forks, limbs that
# fork again, and at every twig end a cluster of star-rimmed needle pads (the spiky rim is the needle tips against the
# sky, the drooping underside the hanging needles), tilted outwards from the cluster's centre.

def _pad(bm, c, r, tilt_axis, tilt, rng, spikes=5):
    """One needle tuft: a star-rimmed pad (40 triangles): a raised crown, a spiky rim, a drooping underside."""
    rot = Matrix.Rotation(tilt, 3, tilt_axis) @ Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z")
    c = Vector(c)
    k = spikes
    top = bm.verts.new(c + rot @ Vector((0, 0, r * rng.uniform(0.32, 0.42))))
    bot = bm.verts.new(c + rot @ Vector((0, 0, -r * rng.uniform(0.42, 0.55))))
    up_, lo_, rim = [], [], []
    for i in range(k):
        a = 2 * math.pi * i / k
        up_.append(bm.verts.new(c + rot @ Vector((math.cos(a) * r * 0.55, math.sin(a) * r * 0.55, r * 0.22))))
        lo_.append(bm.verts.new(c + rot @ Vector((math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, -r * 0.3))))
    for i in range(2 * k):
        a = math.pi * i / k
        rr = r * (rng.uniform(0.95, 1.12) if i % 2 == 0 else rng.uniform(0.62, 0.72))
        dz = (-0.08 if i % 2 == 0 else 0.04) * r
        rim.append(bm.verts.new(c + rot @ Vector((math.cos(a) * rr, math.sin(a) * rr, dz))))
    for i in range(k):
        j = (i + 1) % k
        r0, r1, r2 = rim[2 * i], rim[2 * i + 1], rim[(2 * i + 2) % (2 * k)]
        bm.faces.new((top, up_[i], up_[j]))
        bm.faces.new((up_[i], r0, r1))
        bm.faces.new((up_[i], r1, up_[j]))
        bm.faces.new((up_[j], r1, r2))
        bm.faces.new((bot, lo_[j], lo_[i]))
        bm.faces.new((lo_[i], r1, r0))
        bm.faces.new((lo_[i], lo_[j], r1))
        bm.faces.new((lo_[j], r2, r1))


def _tube(bm, pts, r0, r1, sides=5, flare=0.0, wobble=0.0, seed=0):
    """A tapering tube through the points (bark plates come from the material); flare widens the first ring."""
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        r = r0 + (r1 - r0) * i / (n - 1)
        if i == 0:
            r *= 1.0 + flare
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            j = 1.0 + wobble * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, i * 0.7 + seed)))
            ring.append(bm.verts.new(p + r * j * (math.cos(a) * u + math.sin(a) * w)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if n:
        bm.faces.new(rings[-1])                     # the cut end (outward: the ring runs anticlockwise about d)


def _cluster(bm_n, bm_b, tip, along, r, rng, pads, wv):
    """Needle pads round a twig end: one big pad on top, the rest round it, tilted outwards and a little downwind."""
    along = Vector(along).normalized() if Vector(along).length > 1e-6 else Vector((0, 0, 1))
    side = Vector((along.x, along.y, 0))
    side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
    _pad(bm_n, tip + Vector((0, 0, r * 0.35)) + side * r * 0.15, r * 1.1, Vector((-side.y, side.x, 0)), 0.18, rng)
    for i in range(pads - 1):
        a = 2 * math.pi * i / (pads - 1) + rng.uniform(-0.4, 0.4)
        out = Vector((math.cos(a), math.sin(a), 0))
        d = r * rng.uniform(0.75, 1.05)
        p = tip + out * d + wv * r * 0.25 + Vector((0, 0, rng.uniform(-0.35, 0.1) * r))
        _tube(bm_b, [tip - along * r * 0.2, p - Vector((0, 0, r * 0.15))], r * 0.05, r * 0.03, sides=3)
        _pad(bm_n, p, r * rng.uniform(0.78, 0.98), Vector((-out.y, out.x, 0)), rng.uniform(0.25, 0.55), rng)


def _bend(a, b, sag, rng):
    """Three points from a to b, the middle lifted (limbs reach up then out) and jittered."""
    m = a.lerp(b, 0.5) + Vector((rng.uniform(-1, 1) * sag * 0.3, rng.uniform(-1, 1) * sag * 0.3, sag))
    return [a, m, b]


def pine_hq(bm_needles, bm_bark, at, height, kind, seed, wind=(1.0, 0.0)):
    rng = random.Random(seed)
    base = Vector(at)
    wx, wy = wind
    wv = Vector((wx, wy, 0)).normalized() if (wx or wy) else Vector((1, 0, 0))
    h = height
    roots = [base - Vector((0, 0, h * 0.03))]

    def trunk(pts, r0, r1):
        _tube(bm_bark, roots + pts, r0, r1, sides=7, flare=0.55, wobble=0.12, seed=seed)

    if kind == "umbrella":                       # stone pine: a tall bare bole, forking into a broad flat crown
        lean = wv * h * 0.1 + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 0)) * h * 0.05
        fork = base + lean + Vector((0, 0, h * 0.55))
        trunk([base + lean * 0.35 + Vector((0, 0, h * 0.28)), fork], h * 0.04, h * 0.026)
        limbs = rng.randint(3, 4)
        for i in range(limbs):
            a = 2 * math.pi * i / limbs + rng.uniform(-0.35, 0.35)
            out = Vector((math.cos(a), math.sin(a), 0))
            end = fork + out * h * rng.uniform(0.17, 0.25) + Vector((0, 0, h * rng.uniform(0.17, 0.25)))
            _tube(bm_bark, _bend(fork, end, h * 0.04, rng), h * 0.02, h * 0.011, sides=5)
            for j in range(rng.randint(2, 3)):    # each limb forks into twigs that end in needle clusters
                b = a + rng.uniform(-0.75, 0.75)
                o2 = Vector((math.cos(b), math.sin(b), 0))
                tip = end + o2 * h * rng.uniform(0.07, 0.14) + Vector((0, 0, h * rng.uniform(0.02, 0.07)))
                _tube(bm_bark, [end, tip], h * 0.009, h * 0.005, sides=4)
                _cluster(bm_needles, bm_bark, tip, tip - end, h * rng.uniform(0.07, 0.085), rng, 4, wv)
        _cluster(bm_needles, bm_bark, fork + Vector((0, 0, h * 0.33)), Vector((0, 0, 1)), h * 0.085, rng, 5, wv)
        _tube(bm_bark, [fork, fork + Vector((0, 0, h * 0.32))], h * 0.016, h * 0.008, sides=5)
    elif kind == "maritime":                     # maritime pine: tiers of branches up a leaning trunk, thinning upward
        lean = wv * h * 0.16
        pts = [base + lean * f * f + Vector((0, 0, h * f)) for f in (0.25, 0.5, 0.75, 0.97)]
        trunk(pts, h * 0.035, h * 0.012)
        for k, f in enumerate((0.42, 0.55, 0.68, 0.8, 0.9)):
            p = base + lean * f * f + Vector((0, 0, h * f))
            for j in range(2 if k < 4 else 1):
                a = rng.uniform(0, 6.28) + j * 2.6
                out = Vector((math.cos(a), math.sin(a), 0))
                reach = h * (0.2 - 0.12 * f) * rng.uniform(0.85, 1.15)
                tip = p + out * reach + wv * h * 0.05 + Vector((0, 0, h * 0.04))
                _tube(bm_bark, _bend(p, tip, h * 0.025, rng), h * 0.011, h * 0.006, sides=4)
                _cluster(bm_needles, bm_bark, tip, tip - p, h * (0.075 - 0.025 * f), rng, 4, wv)
        top = pts[-1]
        _cluster(bm_needles, bm_bark, top + Vector((0, 0, h * 0.03)), Vector((0, 0, 1)), h * 0.06, rng, 4, wv)
    elif kind == "windswept":                    # bent low by the weather, its crown dragged downwind
        bend = wv * h * 0.55
        pts = [base + bend * f * f + Vector((0, 0, h * (0.3 + 0.4 * f) * f / max(f, 1e-3) * f)) for f in (0.3, 0.55, 0.8, 1.0)]
        trunk(pts, h * 0.045, h * 0.016)
        for k, f in enumerate((0.45, 0.65, 0.82, 1.0)):
            p = pts[min(k, 3)]
            tip = p + wv * h * 0.16 + Vector((rng.uniform(-0.1, 0.1) * h, rng.uniform(-0.1, 0.1) * h, h * 0.03))
            _tube(bm_bark, [p, tip], h * 0.012, h * 0.006, sides=4)
            _cluster(bm_needles, bm_bark, tip, wv, h * 0.08, rng, 4, wv)
    else:                                        # young: still roughly conical, lumpy and lopsided
        pts = [base + wv * h * 0.04 * f + Vector((0, 0, h * f)) for f in (0.4, 0.75, 0.95)]
        trunk(pts, h * 0.04, h * 0.015)
        for k, f in enumerate((0.3, 0.48, 0.64, 0.78)):
            p = base + wv * h * 0.04 * f + Vector((0, 0, h * f))
            for j in range(3 if k < 2 else 2):
                a = rng.uniform(0, 6.28) + j * 2.1
                out = Vector((math.cos(a), math.sin(a), 0))
                tip = p + out * h * (0.22 - 0.2 * f) + Vector((0, 0, h * 0.02))
                _tube(bm_bark, [p, tip], h * 0.012, h * 0.006, sides=3)
                _cluster(bm_needles, bm_bark, tip, out, h * (0.09 - 0.05 * f), rng, 3, wv)
        _cluster(bm_needles, bm_bark, pts[-1], Vector((0, 0, 1)), h * 0.05, rng, 3, wv)


def shrub(bm, at, r, seed):
    """A gorse or broom bush on the bank: three to five needle pads heaped together (120-200 triangles)."""
    rng = random.Random(seed)
    c = Vector(at)
    for i in range(rng.randint(3, 5)):
        a = rng.uniform(0, 6.28)
        p = c + Vector((math.cos(a), math.sin(a), 0)) * r * rng.uniform(0.2, 0.6) + Vector((0, 0, r * rng.uniform(0.25, 0.55)))
        _pad(bm, p, r * rng.uniform(0.55, 0.8), Vector((-math.sin(a), math.cos(a), 0)), rng.uniform(0.1, 0.4), rng, spikes=6)

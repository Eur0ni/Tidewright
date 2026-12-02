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
        pts = [base, base + lean * 0.3 + Vector((0, 0, h * 0.35)), base + lean * 0.8 + Vector((0, 0, h * 0.68))]
        _trunk(bm_trunk, pts, h * 0.045, h * 0.025)
        top = pts[-1]
        n = rng.randint(3, 5)
        for k in range(n):
            a = 2 * math.pi * k / n + rng.uniform(-0.4, 0.4)
            reach = h * rng.uniform(0.12, 0.24)
            end = top + Vector((math.cos(a) * reach, math.sin(a) * reach, h * rng.uniform(0.06, 0.14)))
            _trunk(bm_trunk, [top, end], h * 0.02, h * 0.012)
            _clump(bm_pine, end + Vector((0, 0, h * 0.06)), h * rng.uniform(0.15, 0.22), h * rng.uniform(0.13, 0.2), h * 0.1, rng)
        _clump(bm_pine, top + Vector((0, 0, h * 0.2)), h * 0.18, h * 0.16, h * 0.1, rng)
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
            s = (1.0 - 0.35 * f)
            _clump(bm_pine, p + off, h * 0.17 * s, h * 0.14 * s, h * 0.08, rng)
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

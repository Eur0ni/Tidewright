"""Mesh helpers for the Tidewright ship (used by build_ship.py, runs inside Blender).

Everything is built as plain vertex/face lists first, then turned into Blender meshes, so the
same helpers work headless (blender -b) and through the Blender MCP.
Faces are oriented on creation (away from / toward a point, or along a direction), so normals
come out right for MeshParts without a recalculation pass.
"""
import math
from mathutils import Vector, Matrix

V = Vector


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def newell(pts):
    nx = ny = nz = 0.0
    n = len(pts)
    for k in range(n):
        x1, y1, z1 = pts[k]
        x2, y2, z2 = pts[(k + 1) % n]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    return V((nx, ny, nz))


def frame(axis):
    """An orthonormal (U, W, A) frame whose A is `axis`."""
    a = V(axis).normalized()
    ref = V((0, 0, 1)) if abs(a.z) < 0.9 else V((1, 0, 0))
    u = a.cross(ref).normalized()
    w = a.cross(u)
    return u, w, a


class Mesh:
    """Vertices, faces and a material index per face."""

    def __init__(self):
        self.v, self.f, self.fm = [], [], []
        self.mat = 0

    def add(self, p):
        self.v.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.v) - 1

    def face(self, idx, away=None, toward=None, along=None):
        idx = list(idx)
        pts = [self.v[i] for i in idx]
        n = newell(pts)
        c = V((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), sum(p[2] for p in pts) / len(pts)))
        want = None
        if away is not None:
            want = c - V(away)
        elif toward is not None:
            want = V(toward) - c
        elif along is not None:
            want = V(along)
        if want is not None and n.dot(want) < 0:
            idx.reverse()
        self.f.append(idx)
        self.fm.append(self.mat)

    def extend(self, o):
        off = len(self.v)
        self.v += o.v
        self.f += [[i + off for i in f] for f in o.f]
        self.fm += o.fm

    def mirrored(self):
        m = Mesh()
        m.v = [(-x, y, z) for (x, y, z) in self.v]
        m.f = [list(reversed(f)) for f in self.f]
        m.fm = list(self.fm)
        return m

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def sym(dst, build):
    """Build a starboard part with build(mesh) and add it plus its port mirror to dst."""
    m = Mesh()
    m.mat = dst.mat
    build(m)
    dst.extend(m)
    dst.extend(m.mirrored())


# ------------------------------------------------------------------ solids


def box(m, c, size, R=None, bevel=0.0):
    """A box centred on c, rotated by the 3x3 matrix R, with chamfered edges when bevel > 0."""
    c = V(c)
    R = R if R is not None else Matrix.Identity(3)
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    if bevel <= 0:
        P = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    P[(sx, sy, sz)] = m.add(c + R @ V((sx * hx, sy * hy, sz * hz)))
        for s in (-1, 1):
            m.face([P[(s, -1, -1)], P[(s, 1, -1)], P[(s, 1, 1)], P[(s, -1, 1)]], away=c)
            m.face([P[(-1, s, -1)], P[(1, s, -1)], P[(1, s, 1)], P[(-1, s, 1)]], away=c)
            m.face([P[(-1, -1, s)], P[(1, -1, s)], P[(1, 1, s)], P[(-1, 1, s)]], away=c)
        return
    b = min(bevel, hx * 0.45, hy * 0.45, hz * 0.45)
    P = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                P[(sx, sy, sz, 'x')] = m.add(c + R @ V((sx * hx, sy * (hy - b), sz * (hz - b))))
                P[(sx, sy, sz, 'y')] = m.add(c + R @ V((sx * (hx - b), sy * hy, sz * (hz - b))))
                P[(sx, sy, sz, 'z')] = m.add(c + R @ V((sx * (hx - b), sy * (hy - b), sz * hz)))
    for s in (-1, 1):
        m.face([P[(s, -1, -1, 'x')], P[(s, 1, -1, 'x')], P[(s, 1, 1, 'x')], P[(s, -1, 1, 'x')]], away=c)
        m.face([P[(-1, s, -1, 'y')], P[(1, s, -1, 'y')], P[(1, s, 1, 'y')], P[(-1, s, 1, 'y')]], away=c)
        m.face([P[(-1, -1, s, 'z')], P[(1, -1, s, 'z')], P[(1, 1, s, 'z')], P[(-1, 1, s, 'z')]], away=c)
    for a in (-1, 1):
        for bb in (-1, 1):
            m.face([P[(a, bb, -1, 'x')], P[(a, bb, 1, 'x')], P[(a, bb, 1, 'y')], P[(a, bb, -1, 'y')]], away=c)
            m.face([P[(a, -1, bb, 'x')], P[(a, 1, bb, 'x')], P[(a, 1, bb, 'z')], P[(a, -1, bb, 'z')]], away=c)
            m.face([P[(-1, a, bb, 'y')], P[(1, a, bb, 'y')], P[(1, a, bb, 'z')], P[(-1, a, bb, 'z')]], away=c)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                m.face([P[(sx, sy, sz, 'x')], P[(sx, sy, sz, 'y')], P[(sx, sy, sz, 'z')]], away=c)


def beam(m, a, b, w, h, bevel=0.02, up=(0, 0, 1)):
    """A beveled timber from point a to point b, w wide and h tall (h measured towards `up`)."""
    a, b = V(a), V(b)
    d = b - a
    L = d.length
    x = d.normalized()
    z = V(up) - x * x.dot(V(up))
    if z.length < 1e-6:
        z = x.orthogonal()
    z.normalize()
    y = z.cross(x)
    R = Matrix((x, y, z)).transposed()
    box(m, (a + b) / 2, (L, w, h), R, bevel)


def tube(m, pts, radii, n=6, cap=True, loop=False):
    """A tube along a polyline, radius per point, with parallel-transported rings."""
    pts = [V(p) for p in pts]
    N = len(pts)
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * N
    tans = []
    for i in range(N):
        if loop:
            t = pts[(i + 1) % N] - pts[(i - 1) % N]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == N - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        tans.append(t.normalized())
    u = frame(tans[0])[0]
    rings = []
    for i in range(N):
        if i > 0:
            u = u - tans[i] * u.dot(tans[i])
            if u.length < 1e-6:
                u = tans[i].orthogonal()
            u.normalize()
        w = tans[i].cross(u)
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            ring.append(m.add(pts[i] + (u * math.cos(a) + w * math.sin(a)) * radii[i]))
        rings.append(ring)
    segs = N if loop else N - 1
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % N]
        c = (pts[i] + pts[(i + 1) % N]) / 2
        for k in range(n):
            k2 = (k + 1) % n
            m.face([r0[k], r0[k2], r1[k2], r1[k]], away=c)
    if cap and not loop:
        m.face(rings[0], along=-tans[0])
        m.face(rings[-1], along=tans[-1])


def lathe(m, base, prof, n=12, axis=(0, 0, 1), caps=True):
    """Revolve a (radius, height) profile, listed bottom to top, around `axis` through `base`."""
    base = V(base)
    U, W, A = frame(axis)
    rings = []
    for (r, h) in prof:
        c = base + A * h
        if r <= 1e-6:
            rings.append([m.add(c)])
        else:
            rings.append([m.add(c + (U * math.cos(2 * math.pi * k / n) + W * math.sin(2 * math.pi * k / n)) * r) for k in range(n)])
    for i in range(len(prof) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1 and len(r1) == 1:
            continue
        dr = prof[i + 1][0] - prof[i][0]
        dh = prof[i + 1][1] - prof[i][1]
        for k in range(n):
            k2 = (k + 1) % n
            if len(r0) == 1:
                q = [r0[0], r1[k], r1[k2]]
            elif len(r1) == 1:
                q = [r0[k], r0[k2], r1[0]]
            else:
                q = [r0[k], r0[k2], r1[k2], r1[k]]
            cf = V((0, 0, 0))
            for i_ in q:
                cf += V(m.v[i_])
            cf /= len(q)
            rad = (cf - base) - A * (cf - base).dot(A)
            rad = rad.normalized() if rad.length > 1e-9 else U
            m.face(q, along=rad * dh - A * dr)
    if caps:
        if len(rings[0]) > 1:
            m.face(rings[0], along=-A)
        if len(rings[-1]) > 1:
            m.face(rings[-1], along=A)


def slab(m, outline, half_t, X=(1, 0, 0), offset=0.0):
    """Extrude a closed outline (points in a plane with normal X) by +-half_t: keel, rudder, knee of the head."""
    X = V(X).normalized()
    pts = [V(p) + X * offset for p in outline]
    n = len(pts)
    a = [m.add(p + X * half_t) for p in pts]
    b = [m.add(p - X * half_t) for p in pts]
    # outline winding: the newell normal of the outline tells which side is "out" for each edge
    nrm = newell([tuple(p) for p in pts])
    sign = 1.0 if nrm.dot(X) >= 0 else -1.0
    m.face(a, along=X)
    m.face(b, along=-X)
    for k in range(n):
        k2 = (k + 1) % n
        e = pts[k2] - pts[k]
        out = e.cross(X) * sign
        m.face([a[k], a[k2], b[k2], b[k]], along=out)


def prism(m, poly, height, up=(0, 0, 1)):
    """A convex polygon (bottom face points) extruded by `height` along `up`."""
    up = V(up).normalized() * height
    bot = [m.add(p) for p in poly]
    top = [m.add(V(p) + up) for p in poly]
    c = sum((V(p) for p in poly), V()) / len(poly) + up / 2
    m.face(bot, away=c + up)
    m.face(top, away=c - up)
    n = len(poly)
    for k in range(n):
        k2 = (k + 1) % n
        m.face([bot[k], bot[k2], top[k2], top[k]], away=c)


def grid(m, rows, ref, mode='away', close=False):
    """Quads between consecutive rows of points (each row a list of Vectors of equal length)."""
    idx = [[m.add(p) for p in row] for row in rows]
    for i in range(len(rows) - 1):
        cols = len(rows[i])
        for j in range(cols - (0 if close else 1)):
            j2 = (j + 1) % cols
            q = [idx[i][j], idx[i][j2], idx[i + 1][j2], idx[i + 1][j]]
            r = ref(i, j) if callable(ref) else ref
            if mode == 'away':
                m.face(q, away=r)
            elif mode == 'toward':
                m.face(q, toward=r)
            else:
                m.face(q, along=r)
    return idx


def bezier(p0, p1, p2, n=8):
    p0, p1, p2 = V(p0), V(p1), V(p2)
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (k / (n - 1) for k in range(n))]

"""Shared toolkit for the six figurehead builders (Blender 5.x, run headless).

- The bow, measured from the approved ship (bow.json, made by measure_bow.py): the stem's front edge, the bowsprit's
  underside, the bobstay rope, and the ATT_Figurehead mount (25 deg about X). Everything is modelled in the ship's
  world frame against those lines, then stored relative to the mount, so the piece lands on the Roblox attachment
  with no offset or extra turn.
- Builders: profile solids (a carved outline extruded with rounded edges), tubes along a path with varying radius,
  blobs (metaballs) for organic masses, and finish() which fuses organic parts into one carved surface (voxel
  remesh, smoothing) and reduces it to a game budget.
"""
import bpy, bmesh, json, math, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "bow.json")) as f:
    BOW = json.load(f)
MOUNT = Matrix(BOW["mount"])
_STEM = [(s[0], s[1]) for s in BOW["stem_front"] if s[0] <= 4.0]


def stem_y(z):
    """y of the stem's front edge at height z (the stem rakes forward going up)."""
    pts = _STEM
    if z <= pts[0][0]:
        return pts[0][1]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return pts[-1][1]


def sprit_z(y):
    """Underside of the bowsprit above a point y (straight line fitted through the measured underside)."""
    return 4.8219 + 0.3375 * (-14.6 - y)


def bobstay_y(z):
    """The bobstay rope ahead of the stem at height z (it leaves the stem at about z 2.45)."""
    return -14.455 - 1.9617 * (z - 2.5)


STEM_HALF = 0.18  # the cutwater is 0.36 m thick


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_object(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = smooth
    return ob


def bake_to_mesh(ob, name=None):
    """Turn any object (curve, metaball, modifiers) into a plain mesh object in the same place."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.transform(ob.matrix_world)
    out = bpy.data.objects.new(name or ob.name + "_mesh", me)
    bpy.context.scene.collection.objects.link(out)
    data = ob.data
    bpy.data.objects.remove(ob)
    if data is not None and data.users == 0:
        if isinstance(data, bpy.types.Curve):
            bpy.data.curves.remove(data)
        elif isinstance(data, bpy.types.MetaBall):
            bpy.data.metaballs.remove(data)
    return out


def _yz_to_curve_local(p):
    """World (y, z) on the centre plane -> the 2D curve's local (x, y): local x = -world y, local y = world z."""
    return Vector((-p[0], p[1], 0.0))


def profile_solid(name, outline_yz, half_width, bevel=0.03, resolution=8, width_fn=None, sharp=False):
    """A carved silhouette: a closed smooth outline in the ship's centre plane (world y, z), extruded to both sides
    (x = +-half_width) with rounded edges. width_fn(z) -> scale of the half width at height z (tapering pieces)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = half_width
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.resolution_u = resolution
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(outline_yz) - 1)
    for bp, p in zip(sp.bezier_points, outline_yz):
        bp.co = _yz_to_curve_local(p)
        bp.handle_left_type = bp.handle_right_type = "VECTOR" if sharp else "AUTO"
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    # curve local x -> world -y, local y -> world z, local z (extrude) -> world x
    ob.matrix_world = Matrix(((0, 0, 1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    out = bake_to_mesh(ob, name)
    if width_fn is not None:
        for v in out.data.vertices:
            v.co.x *= width_fn(v.co.z)
    for p in out.data.polygons:
        p.use_smooth = True
    return out


def tube(name, points, radii, resolution=4, bevel_res=4, caps=True):
    """A smooth tube through world points with a radius per point (curve with bevel, per-point radius)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_mode = "ROUND"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = caps
    cu.resolution_u = resolution
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p, r in zip(sp.bezier_points, points, radii):
        bp.co = Vector(p)
        bp.radius = r
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return bake_to_mesh(ob, name)


def band(name, path_yz, inward_yz, half_widths, thicknesses, corner=0.022, x0=0.0, cap=True):
    """A carved band swept along a path in the centre plane: each station is a rounded rectangle, half_width wide
    to each side (x) and `thickness` deep towards `inward` (a unit 2D direction in y, z). Used for the scroll's
    throat and coil (the turns sit side by side with a groove between them)."""
    bm = bmesh.new()
    rings = []
    for (y, z), (ny, nz), hw, th in zip(path_yz, inward_yz, half_widths, thicknesses):
        rc = min(corner, hw * 0.45, th * 0.45)
        ring = []
        # corners (x, depth) going round: outer-right, inner-right, inner-left, outer-left
        for cx, cd, a0 in ((hw - rc, rc, -90), (hw - rc, th - rc, 0), (-(hw - rc), th - rc, 90), (-(hw - rc), rc, 180)):
            for k in range(3):
                a = math.radians(a0 + 45 * k)
                px = cx + rc * math.cos(a)
                pd = cd + rc * math.sin(a) * (1 if a0 in (0, 90) else 1)
                ring.append(Vector((x0 + px, y + ny * pd, z + nz * pd)))
        rings.append([bm.verts.new(p) for p in ring])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def plate(name, path, wdir, tdir, half_widths, thickness, tip_round=True, sides=8):
    """A carved plate (a feather, a leaf, a fin) swept along a 3D path: at each station a flattened rounded section,
    half_width wide along `wdir` and `thickness` deep along `tdir` (both world vectors, per station or one for
    all). The last station closes to a rounded tip. Layer several, each a little proud of the one under it, to get
    the stepped depth of carved feathers."""
    bm = bmesh.new()
    rings = []
    n = len(path)
    for i, p in enumerate(path):
        w = Vector(wdir[i] if isinstance(wdir, list) else wdir).normalized()
        t = Vector(tdir[i] if isinstance(tdir, list) else tdir).normalized()
        hw = half_widths[i]
        th = thickness[i] if isinstance(thickness, list) else thickness
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(Vector(p) + w * (hw * math.cos(a)) + t * (th * 0.5 * math.sin(a)))
        rings.append([bm.verts.new(q) for q in ring])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm)


def spiral_points(centre_yz, x, r0, r1, a0, turns, n=48, clockwise=True):
    """Points of a flat spiral on the side plane x = const (world), from radius r0 at angle a0 inwards to r1."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a = a0 + (-1 if clockwise else 1) * t * turns * 2 * math.pi
        r = r0 + (r1 - r0) * t
        pts.append((x, centre_yz[0] - r * math.cos(a), centre_yz[1] + r * math.sin(a)))
    return pts


def blobs(name, elements, resolution=0.03, threshold=0.6):
    """Organic masses: elements = [(centre, radius, (sx, sy, sz) scale, rotation quaternion or None, negative)]."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = resolution
    mb.render_resolution = resolution
    mb.threshold = threshold
    for el in elements:
        c, r, s = el[0], el[1], el[2]
        rot = el[3] if len(el) > 3 else None
        neg = el[4] if len(el) > 4 else False
        e = mb.elements.new()
        e.type = "ELLIPSOID"
        e.co = Vector(c)
        e.radius = r
        e.size_x, e.size_y, e.size_z = s
        if rot is not None:
            e.rotation = rot
        e.use_negative = neg
    ob = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(ob)
    return bake_to_mesh(ob, name)


class Frame:
    """A carving's own axes in the ship's world: origin o, `fwd` pointing where the figure looks, `up` its top,
    `side` to its left. P(a, b, c) = o + a*fwd + b*up + c*side. Elements are given in these axes."""

    def __init__(self, origin, tilt_deg):
        t = math.radians(tilt_deg)
        self.o = Vector(origin)
        self.fwd = Vector((0, -math.cos(t), math.sin(t)))
        self.up = Vector((0, math.sin(t), math.cos(t)))
        self.side = Vector((1, 0, 0))

    def P(self, a, b, c=0.0):
        return self.o + self.fwd * a + self.up * b + self.side * c

    def quat(self, pitch_deg=0.0, yaw_deg=0.0, roll_deg=0.0):
        """Rotation that turns an element's (x, y, z) into (side, fwd, up), then tilts it by pitch (about side,
        nose up), yaw (about up, towards +side) and roll (about fwd)."""
        X = self.fwd.cross(self.up)
        m = Matrix((X, self.fwd, self.up)).transposed()
        r = (Matrix.Rotation(math.radians(yaw_deg), 3, self.up) @ Matrix.Rotation(math.radians(pitch_deg), 3, X)
             @ Matrix.Rotation(math.radians(roll_deg), 3, self.fwd))
        return (r @ m).to_quaternion()


MB_SHRINK = 0.396  # a lone metaball's surface sits at 0.396 of its radius (threshold 0.6)


def blob_el(frame, a, b, c, half, pitch=0.0, yaw=0.0, roll=0.0, kind="ELLIPSOID", neg=False, round_=0.10):
    """One sculpting volume in a carving frame, given by the half extents it should have (width, length, height)."""
    if kind == "CUBE":  # a cube element's size is its core half size in metres (not scaled by the radius)
        r = round_ / MB_SHRINK
        size = tuple(max(0.001, h - round_) for h in half)
    else:
        r = 1.0
        size = tuple(h / MB_SHRINK for h in half)
    return {"co": frame.P(a, b, c), "r": r, "size": size, "rot": frame.quat(pitch, yaw, roll), "kind": kind, "neg": neg}


def sculpt(name, els, resolution=0.02, threshold=0.6):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = resolution
    mb.threshold = threshold
    for el in els:
        e = mb.elements.new()
        e.type = el["kind"]
        e.co = el["co"]
        e.radius = el["r"]
        e.size_x, e.size_y, e.size_z = el["size"]
        e.rotation = el["rot"]
        e.use_negative = el["neg"]
    ob = bpy.data.objects.new(name, mb)
    bpy.context.scene.collection.objects.link(ob)
    return bake_to_mesh(ob, name)


def tag_parts(parts, rules):
    """Stage B part slots (5 Dec): every face of a part gets the slot number of the first name prefix it matches
    (0 when none). It is the faces' material index, so it survives join and the rigging cut; stage_b.py reads it.
    Geometry is untouched."""
    for ob in parts:
        idx = next((i for pre, i in rules if ob.name.startswith(pre)), 0)
        for p in ob.data.polygons:
            p.material_index = idx


def join(name, objs):
    bm = bmesh.new()
    for ob in objs:
        tmp = ob.data.copy()
        tmp.transform(ob.matrix_world)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    for ob in objs:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    return mesh_object(name, bm)


def _slab(name, a, b, away, depth=12.0):
    """A big box in the centre plane: its face runs through the (y, z) points a-b and it extends `away`."""
    bm = bmesh.new()
    pts = [a, b, (b[0] + away[0] * depth, b[1] + away[1] * depth), (a[0] + away[0] * depth, a[1] + away[1] * depth)]
    vs = [bm.verts.new((x, y, z)) for x in (-3.0, 3.0) for (y, z) in pts]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, smooth=False)


def rigging_cutters(clear=0.08):
    """Boxes that remove anything within `clear` of the bobstay (below / ahead of it) or of the bowsprit's underside
    (above it), so every figurehead clears the rigging by construction."""
    d = Vector((-1.9617, 1.0)).normalized()          # along the bobstay, rising forward
    n = Vector((-d.y, d.x)) if -d.y > 0 else Vector((d.y, -d.x))  # normal pointing up and aft (+y, +z)
    if n.y < 0:
        n = -n
    a = (bobstay_y(2.0) + n.x * clear, 2.0 + n.y * clear)
    b = (bobstay_y(5.5) + n.x * clear, 5.5 + n.y * clear)
    bob = _slab("CutBobstay", a, b, (-n.x, -n.y))
    s1 = (-14.0, sprit_z(-14.0) - clear)
    s2 = (-20.0, sprit_z(-20.0) - clear)
    sp = Vector((0.3375, 1.0)).normalized()           # the bowsprit underside's normal pointing up-aft... upwards
    spr = _slab("CutSprit", s1, s2, (0.0, 1.0))
    return [bob, spr]


def cut_clear(ob, clear=0.08):
    """One closed part, cut clear of the bobstay and the bowsprit (use it per part: a boolean over several
    overlapping shells is undefined and drops some of them)."""
    name = ob.name
    cutters = rigging_cutters(clear)
    for c in cutters:
        m = ob.modifiers.new("Cut" + c.name, "BOOLEAN")
        m.operation, m.solver, m.object = "DIFFERENCE", "EXACT", c
    out = bake_to_mesh(ob, name + "_cut")
    for c in cutters:
        me = c.data
        bpy.data.objects.remove(c)
        bpy.data.meshes.remove(me)
    out.name = name
    return out


def finish(ob, voxel=0.012, smooth_iters=6, target_tris=4000, keep_sharp=False, cutters=None):
    """Fuse overlapping parts into one carved surface (voxel remesh), soften it like sanded wood, cut it clear of the
    rigging, then reduce it to the game budget. Returns the high-detail copy too (the bake source for Stage B)."""
    m = ob.modifiers.new("Remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    m.use_smooth_shade = True
    s = ob.modifiers.new("Smooth", "LAPLACIANSMOOTH")
    s.iterations = smooth_iters
    s.lambda_factor = 0.4
    s.use_volume_preserve = True
    for c in (cutters if cutters is not None else rigging_cutters()):
        bo = ob.modifiers.new("Cut" + c.name, "BOOLEAN")
        bo.operation = "DIFFERENCE"
        bo.solver = "EXACT"
        bo.object = c
        c.hide_render = c.hide_viewport = True
    high = bake_to_mesh(ob, ob.name + "_high")
    for c in (cutters or []):
        pass
    for o in [o for o in bpy.data.objects if o.name.startswith("Cut")]:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    low = high.copy()
    low.data = high.data.copy()
    low.name = high.name.replace("_high", "_LOD0")
    bpy.context.scene.collection.objects.link(low)
    tris = sum(len(p.vertices) - 2 for p in low.data.polygons)
    d = low.modifiers.new("Decimate", "DECIMATE")
    d.ratio = min(1.0, target_tris / max(1, tris))
    d.use_collapse_triangulate = True
    low = bake_to_mesh(low, low.name)
    for p in low.data.polygons:
        p.use_smooth = True
    return high, low


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def to_mount_space(ob):
    """Store the mesh relative to ATT_Figurehead: the object's origin and turn become the mount's."""
    ob.data.transform(MOUNT.inverted() @ ob.matrix_world)
    ob.matrix_world = MOUNT.copy()


def save(path, objs, facts, collection_name):
    coll = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(coll)
    for ob in objs:
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    att = bpy.data.objects.new("ATT_Figurehead", None)
    att.empty_display_type = "ARROWS"
    att.empty_display_size = 0.5
    att.matrix_world = MOUNT.copy()
    coll.objects.link(att)
    with open(os.path.splitext(path)[0] + "-facts.json", "w") as f:
        json.dump(facts, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=True)
    print("SAVED", path)


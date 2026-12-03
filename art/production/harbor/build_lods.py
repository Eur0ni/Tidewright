"""Building LODs made from the approved LOD0, never redrawn (PERFORMANCE.md, step 4).

  blender -b <name>/<name>.blend --factory-startup --python build_lods.py -- [render=1]
      -> <name>/<name>_lods.blend (collections LOD0, LOD1), <name>/<name>-lods.json, <name>/renders_lods/*.jpg

LOD0  close-ups (the spawn street, the shops): the approved building, unchanged.
LOD1  harbor distance: LOD0 minus the faces the builder tagged as close-up detail (face attribute "lod" = 1: strap
      hinges and pins on shutters and doors, door plank strips and ring, rafter tails, gutter brackets). Pieces that
      still read at harbor distance stay (flower-box plants, shutter ledges, glazing bars, quoins). Every face it keeps
      IS a LOD0 face, so it uses the same UVs and the same texture sets (no extra memory). No decimation.
      Faces buried in the stone mass (the backs of lintels, sills, quoins) are left out too: nobody can see them.
      Each flower-box plant becomes one small shell (convex hull of its widest ring, top and foot); the boxes stay.
No LOD2: the plan has none for buildings (LOD1 meets the budget); a far model for the board would be its own massing.
Workbench clay renders through the game's camera (70 degree vertical field of view) at the same close camera and at
18 m (51 studs, across the spawn street) and 45 m (130 studs, across the harbor), where LOD0 and LOD1 must match.
"""
import bpy, bmesh, os, sys, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = dict(a.split("=", 1) for a in A if "=" in a)
RENDER = OPT.get("render", "1") == "1"
SRC = bpy.data.filepath
NAME = os.path.splitext(os.path.basename(SRC))[0]
DIR = os.path.dirname(SRC)
sc = bpy.context.scene
STUDS = 5 / 1.75
main = [o for o in sc.objects if o.type == "MESH" and not o.name.startswith("ScalePlayer")]
if len(main) != 1:
    raise SystemExit("build_lods: expected one building mesh, found %s" % [o.name for o in main])
ob0 = main[0]


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def per_mat(me):
    out = {}
    for p in me.polygons:
        m = me.materials[p.material_index].name.split(".")[0]
        out[m] = out.get(m, 0) + len(p.vertices) - 2
    return out


def copy_mesh(src, name):
    me = src.data.copy()
    me.name = name
    o = bpy.data.objects.new(name, me)
    o.matrix_world = src.matrix_world.copy()
    return o


# ------------------------------------------------------------------ LOD1: drop tagged detail
ob1 = copy_mesh(ob0, ob0.name + "_LOD1")
bm = bmesh.new()
bm.from_mesh(ob1.data)
lay = bm.faces.layers.int.get("lod")
tagged = [f for f in bm.faces if lay is not None and f[lay] == 1]
bmesh.ops.delete(bm, geom=tagged, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
# faces nobody can see: the backs of lintels, sills, quoins and string courses buried in the stone mass. A face is
# hidden when the space just in front of it (4 mm along its normal) is inside the stone at its centre and at points
# near each corner, by ray parity in three directions that must all agree. Any doubt (overlapping stone volumes,
# straddling faces) keeps the face.
stone_i = {i for i, m in enumerate(ob1.data.materials) if m and m.name.split(".")[0] == "Stone"}
tri_v = [v.co.copy() for v in bm.verts]
tri_f = []
for f in bm.faces:
    if f.material_index in stone_i:
        vs = [v.index for v in f.verts]
        for k in range(1, len(vs) - 1):
            tri_f.append((vs[0], vs[k], vs[k + 1]))
bvh = BVHTree.FromPolygons(tri_v, tri_f)
DIRS = (Vector((0.577, 0.577, 0.577)), Vector((-0.6, 0.48, -0.64)), Vector((0.31, -0.84, 0.44)))


def inside(p):
    for d in DIRS:
        n, o = 0, p.copy()
        for _ in range(64):
            hit = bvh.ray_cast(o, d)
            if hit[0] is None:
                break
            n += 1
            o = hit[0] + d * 1e-4
        if n % 2 == 0:
            return False
    return True


hidden = []
for f in bm.faces:
    if f.material_index in stone_i:
        continue
    c = f.calc_center_median()
    pts = [c] + [c + (v.co - c) * 0.85 for v in f.verts]
    if all(inside(p + f.normal * 0.004) for p in pts):
        hidden.append(f)
bmesh.ops.delete(bm, geom=hidden, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")

# flower boxes (approved 4 Dec: keep the boxes, simplify the plants at distance): the five lathed plants of each box
# become small shells (the convex hull of each plant's widest ring, top and foot). Same material; the box
# and the window bars stay exactly as in LOD0.
plant_i = {i for i, m in enumerate(ob1.data.materials) if m and m.name.split(".")[0] == "Plant"}
pf = [f for f in bm.faces if f.material_index in plant_i]
proxies = 0
if pf:
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    par = {}

    def find(i):
        while par.setdefault(i, i) != i:
            par[i] = par[par[i]]
            i = par[i]
        return i

    for f in pf:
        for e in f.edges:
            a, b = find(e.verts[0].index), find(e.verts[1].index)
            if a != b:
                par[a] = b
    parts = {}
    for f in pf:
        for v in f.verts:
            parts.setdefault(find(v.index), set()).add(v)
    pmat = min(plant_i)
    shells = []
    for vs in parts.values():                       # one small shell per plant: the row of bumps above the box stays
        c = sum((v.co for v in vs), Vector()) / len(vs)
        rad = lambda v: math.hypot(v.co.x - c.x, v.co.y - c.y)
        rmax = max(rad(v) for v in vs)
        ring = sorted([v for v in vs if rad(v) > rmax - 0.003], key=lambda v: math.atan2(v.co.y - c.y, v.co.x - c.x))
        ring = ring[::max(1, math.ceil(len(ring) / 6))]                          # at most 6 points round the widest ring
        shells.append([v.co.copy() for v in ring] + [max(vs, key=lambda v: v.co.z).co.copy(), min(vs, key=lambda v: v.co.z).co.copy()])
    bmesh.ops.delete(bm, geom=pf, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    uv = bm.loops.layers.uv.active
    for pts in shells:
        nv = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=nv)
        junk = list({g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert) and g.is_valid})
        if junk:
            bmesh.ops.delete(bm, geom=junk, context="VERTS")
        for f in [g for g in res["geom"] if isinstance(g, bmesh.types.BMFace) and g.is_valid]:
            f.material_index = pmat
            f.smooth = True
            if uv is not None:
                for lp in f.loops:
                    lp[uv].uv = (lp.vert.co.x + lp.vert.co.y, lp.vert.co.z)
            proxies += 1
bm.to_mesh(ob1.data)
bm.free()

facts = {"name": NAME, "lod0": tris(ob0.data), "lod1": tris(ob1.data),
         "lod0_by_material": per_mat(ob0.data), "lod1_by_material": per_mat(ob1.data), "tagged_faces": len(tagged), "hidden_faces_removed": len(hidden), "plant_shell_faces": proxies,
         "note": "LOD1 keeps LOD0's faces and UVs exactly (no decimation), except the plants: one small shell per plant."}
json.dump(facts, open(os.path.join(DIR, NAME + "-lods.json"), "w"), indent=1)
print("LODS %s: LOD0 %d, LOD1 %d triangles (tagged faces %d, hidden faces %d, plant shells %d faces)" % (NAME, facts["lod0"], facts["lod1"], len(tagged), len(hidden), proxies))

# ------------------------------------------------------------------ save the three side by side in collections
cols = {}
for k, o in ((0, ob0), (1, ob1)):
    c = bpy.data.collections.new("LOD%d" % k)
    sc.collection.children.link(c)
    cols[k] = c
    if k:
        c.objects.link(o)
for c in list(ob0.users_collection):
    c.objects.unlink(ob0)
cols[0].objects.link(ob0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, NAME + "_lods.blend"), copy=True)

# ------------------------------------------------------------------ clay comparison renders (Workbench: seconds)
if RENDER:
    out = os.path.join(DIR, "renders_lods")
    os.makedirs(out, exist_ok=True)
    for o in sc.objects:
        if o.name.startswith("ScalePlayer"):
            o.hide_render = True
    pts = [ob0.matrix_world @ v.co for v in ob0.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c = (lo + hi) / 2
    size = max(hi - lo)
    bpy.ops.mesh.primitive_plane_add(size=size * 40, location=(c.x, c.y, -0.002))
    gm = bpy.data.materials.new("GroundClay")
    gm.diffuse_color = (0.66, 0.64, 0.60, 1)
    bpy.context.active_object.data.materials.append(gm)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    try:
        sh.studio_light = "outdoor.sl"
    except Exception:
        pass
    sh.show_cavity, sh.cavity_type, sh.show_shadows, sh.shadow_intensity = True, "BOTH", True, 0.45
    sc.display.light_direction = (0.45, -0.55, 0.7)
    sc.display.render_aa = "8"
    sc.world = sc.world or bpy.data.worlds.new("W")
    sc.world.color = (0.80, 0.84, 0.88)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = "Standard"
    cd = bpy.data.cameras.new("C")
    cd.clip_end = 5000
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 900, 640

    def show(k):
        for j, o in ((0, ob0), (1, ob1)):
            o.hide_render = j != k

    cd.sensor_fit = "VERTICAL"
    cd.angle_y = math.radians(70)                   # Roblox's default camera field of view

    def shoot(fname, dist_m, k, eye_z=None):
        show(k)
        d = Vector((-0.55, -1.0, 0.0)).normalized()
        cam.location = c + d * dist_m
        cam.location.z = eye_z if eye_z is not None else c.z + 0.32 * dist_m
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, fname)
        bpy.ops.render.render(write_still=True)

    for k in (0, 1):                               # what LOD1 drops, seen close
        shoot("l%d-close.jpg" % k, size * 0.95, k)
    for k in (0, 1):                               # a player across the spawn street (eye height ~1.6 m + camera)
        shoot("d1-lod%d-18m.jpg" % k, 18.0, k, eye_z=4.0)
    for k in (0, 1):                               # across the harbor
        shoot("d2-lod%d-45m.jpg" % k, 45.0, k, eye_z=8.0)
    print("RENDERED", out)

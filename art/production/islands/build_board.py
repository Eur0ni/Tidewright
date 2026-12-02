"""The 21-island strategy board greybox (Blender preview, NOT a Roblox screenshot), in studs, from the real data:
src/shared/Config/Map.luau (positions, kinds, lanes; six-fold: homes and coves on r 300, reefs r 170, great ports
r 60) and tools/BuildWorld.luau (island radius home 22 / great 19 / cove 14 / reef 13, height 9 / 8 / 6 / 4).
Roblox (x, z) maps to Blender (x, -z). Nothing about the topology changes: only what the islands look like.

Each island gets its own eroded base (seeded, so no two are alike), then dressing by kind:
- home: a harbor inlet facing the bay's centre, a town (houses, a storehouse, a small light), a dock, pines
- great port: a bigger town, a light, storehouses, a watchtower, a dock on the outer side
- cove: a beach facing the centre, a fishing hamlet, a dock, pines
- reef: low and rocky, a few wind-shaped pines
Forts (the Fort action) shown on G2, C3 and R5 as a demo. Ownership rings: home + reef of each seat in its colour,
the rest neutral. Ships: the approved ship's board LOD at each home.

  blender -b --factory-startup --python build_board.py -- [out_dir]
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import islandkit as I
from islandkit import K, X, Y, Z
from mathutils import Vector, Matrix

OUT = os.path.join(I.HERE, "board")
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(I.HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
HEIGHT = {"home": 9, "great": 8, "cove": 6, "reef": 4}
SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]
FORTS = {"G2", "C3", "R5"}


def place(radius, degrees):
    a = math.radians(degrees)
    return round(math.sin(a) * radius * 10) / 10, round(-math.cos(a) * radius * 10) / 10


ISL = []
for k in range(1, 7):
    ISL.append(("H%d" % k, "home", *place(300, (k - 1) * 60), k))
    ISL.append(("C%d" % k, "cove", *place(300, (k - 1) * 60 + 30), None))
    ISL.append(("R%d" % k, "reef", *place(170, (k - 1) * 60), k))
for g in range(1, 4):
    ISL.append(("G%d" % g, "great", *place(60, (g - 1) * 120 + 30), None))
LANES = []
w = lambda k: (k - 1) % 6 + 1
for k in range(1, 7):
    LANES += [("H%d" % k, "R%d" % k), ("H%d" % k, "C%d" % k), ("H%d" % k, "C%d" % w(k - 1)), ("R%d" % k, "C%d" % k),
              ("R%d" % k, "C%d" % w(k - 1)), ("R%d" % k, "R%d" % w(k + 1))]
for g in range(1, 4):
    LANES += [("G%d" % g, "R%d" % (2 * g - 1)), ("G%d" % g, "R%d" % (2 * g)), ("G%d" % g, "G%d" % (g % 3 + 1))]
POS = {i[0]: Vector((i[2], -i[3], 0)) for i in ISL}
KIND = {i[0]: i[1] for i in ISL}

I.clear_scene()
rng = random.Random(21)
islands, tri_count = {}, {}


def colour_mat(name, hexcol):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1,)
    return m


def dress(iid, kind, c, seed):
    R, H = SIZE[kind], HEIGHT[kind]
    to_c = math.atan2(-c.y, -c.x)
    inlet = to_c if kind == "home" else (to_c + math.pi if kind == "great" else None)
    beach = to_c if kind == "cove" else None
    base, h, Rt = I.island_base(R, H, seed, beach=beach, inlet=inlet, strata=4 if kind != "reef" else 2)
    G = K.Geo()
    r2 = random.Random(seed)
    taken = []

    def spot(u0, u1, a0=None, spread=math.pi, clear=3.0):
        for _ in range(60):
            a = (a0 + r2.uniform(-spread, spread)) if a0 is not None else r2.uniform(0, 2 * math.pi)
            u = r2.uniform(u0, u1)
            p = Vector((math.cos(a), math.sin(a), 0)) * Rt(a) * u
            if all((p - q).length > clear for q in taken):
                taken.append(p)
                return p, a
        return None, None

    side = inlet if inlet is not None else (beach if beach is not None else r2.uniform(0, 6.28))
    town = {"home": 7, "great": 10, "cove": 3, "reef": 0}[kind]
    if iid in FORTS:                                        # the fort takes the high ground; the town gives way to it
        town = max(0, town - 5)
        fa = side + math.pi
        fp = Vector((math.cos(fa), math.sin(fa), 0)) * Rt(fa) * 0.2
        fr = 7.5 if kind != "reef" else 5.5
        I.fort(G, (fp.x, fp.y, h(fp.x, fp.y)), r=fr, yaw=r2.uniform(0, 1), wall_h=2.8)
        taken.append(fp)
        taken += [fp + Vector((math.cos(a), math.sin(a), 0)) * fr * 0.8 for a in [k * 0.7 for k in range(9)]]
    for k in range(town):
        p, a = spot(0.12, 0.52, side, 1.4, 4.3)
        if p is None:
            continue
        yaw = a + math.pi / 2 + r2.uniform(-0.25, 0.25)
        z = h(p.x, p.y) - 0.1
        if kind == "great" and k < 2 or kind == "home" and k == 0:
            I.store(G, (p.x, p.y, z), yaw)
        else:
            I.house(G, (p.x, p.y, z), yaw, w=r2.uniform(2.6, 3.4), d=r2.uniform(2.1, 2.6), wall=r2.uniform(1.9, 2.6))
    if kind in ("home", "great"):
        la = side + 0.55
        lp = Vector((math.cos(la), math.sin(la), 0)) * Rt(la) * 0.66
        I.light(G, (lp.x, lp.y, h(lp.x, lp.y)), 6.5 if kind == "home" else 8.0)
        taken.append(lp)
    if kind == "great":
        tp, _ = spot(0.2, 0.45, side + math.pi, 1.0, 4)
        if tp is not None:
            I.tower(G, (tp.x, tp.y, h(tp.x, tp.y)))
    if kind in ("home", "great", "cove"):
        d = Vector((math.cos(side), math.sin(side), 0))
        start = d * (Rt(side) * (0.86 if kind != "cove" else 0.9))
        I.dock(G, start, d, 8.0 if kind != "cove" else 6.0, z=0.45)
    trees = {"home": 16, "great": 7, "cove": 12, "reef": 6}[kind]
    for k in range(trees):
        p, a = spot(0.05, 0.6 if kind != "reef" else 0.5, None, 0, 2.0)
        if p is None:
            continue
        kd = "wind" if kind == "reef" or r2.random() < 0.25 else ("small" if r2.random() < 0.35 else "mature")
        ht = {"mature": r2.uniform(5.0, 7.0), "small": r2.uniform(3.0, 4.2), "wind": r2.uniform(3.5, 5.0)}[kd]
        I.pine(G["Pine"], G["Trunk"], (p.x, p.y, h(p.x, p.y) - 0.15), ht, kd, seed=seed * 100 + k, lean=(0.8, 0.3))
    for k in range({"home": 9, "great": 7, "cove": 7, "reef": 4}[kind]):   # boulders along the waterline
        a = r2.uniform(0, 6.28)
        q = Vector((math.cos(a), math.sin(a), 0)) * Rt(a) * r2.uniform(0.95, 1.05)
        s = r2.uniform(1.2, 2.4)
        bmesh.ops.create_icosphere(G["Rock"], subdivisions=1, radius=s,
                                   matrix=Matrix.Translation((q.x, q.y, r2.uniform(-0.4, 0.4))) @ Matrix.Diagonal((1.0, r2.uniform(0.7, 1.1), r2.uniform(0.55, 0.8), 1.0)))
    if kind == "reef":                                      # rocks breaking the surface round a reef
        for k in range(5):
            a = r2.uniform(0, 6.28)
            q = Vector((math.cos(a), math.sin(a), 0)) * Rt(a) * r2.uniform(1.15, 1.4)
            bmesh.ops.create_icosphere(G["Rock"], subdivisions=1, radius=r2.uniform(0.8, 1.6), matrix=Matrix.Translation((q.x, q.y, -0.3)))
    parts = [base] + G.build(iid)
    ob = K.join("Island_" + iid, parts)
    ob.data.transform(Matrix.Translation(c))
    return ob


for iid, kind, x, z, seat in ISL:
    ob = dress(iid, kind, POS[iid], seed=sum(ord(ch) * (i + 3) for i, ch in enumerate(iid)) + 7)
    islands[iid] = ob
    tri_count[iid] = K.triangles(ob)

# rings, lanes, sea
neutral = colour_mat("Neutral", "B8B8B0")
seatm = [colour_mat("Seat%d" % (k + 1), SEATS[k]) for k in range(6)]
rings = []
for iid, kind, x, z, seat in ISL:
    owned = seat if iid[0] in "HR" else None
    bm = bmesh.new()
    K.torus(bm, POS[iid] + Vector((0, 0, 0.25)), (0, 0, 1), SIZE[kind] * 1.12 + 3.0, 0.7 if owned else 0.45, 48, 6)
    me = bpy.data.meshes.new("Ring_" + iid)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(seatm[owned - 1] if owned else neutral)
    o = bpy.data.objects.new("Ring_" + iid, me)
    bpy.context.scene.collection.objects.link(o)
    rings.append(o)
lane_bm = bmesh.new()
for a, b in LANES:
    pa, pb = POS[a], POS[b]
    d = (pb - pa).normalized()
    s = Vector((-d.y, d.x, 0))
    L0 = SIZE[KIND[a]] * 1.12 + 4.5
    L1 = (pb - pa).length - SIZE[KIND[b]] * 1.12 - 4.5
    t = L0
    while t < L1:
        e = min(t + 3.5, L1)
        p0, p1 = pa + d * t, pa + d * e
        vs = [lane_bm.verts.new(p + s * w_ + Vector((0, 0, 0.12))) for p, w_ in ((p0, -0.8), (p1, -0.8), (p1, 0.8), (p0, 0.8))]
        lane_bm.faces.new(vs)
        t += 6.0
lane_me = bpy.data.meshes.new("Lanes")
lane_bm.to_mesh(lane_me)
lane_bm.free()
lane_me.materials.append(colour_mat("LaneMat", "9FB2BB"))
lanes = bpy.data.objects.new("Lanes", lane_me)
bpy.context.scene.collection.objects.link(lanes)
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 0))
sea = bpy.context.active_object
sea.data.materials.append(colour_mat("SeaMat", "2E4A52"))

# ships: the approved ship's board LOD (17 studs) at each home, heading for the bay
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [c for c in src.collections if c == "LOD2_Roblox"]
shipc = dst.collections[0]
hull = colour_mat("ShipHull", "5A4433")
sail = colour_mat("ShipSail", "D2C8B4")
proto = [o for o in shipc.all_objects if o.type == "MESH"]
ships = []
for k in range(1, 7):
    c = POS["H%d" % k]
    d = (-c).normalized()
    p = c + d * (SIZE["home"] * 1.12 + 7.0)
    heading = math.atan2(d.y, d.x) - math.pi / 2 + math.pi       # the model's bow is -Y
    for o in proto:
        n = o.copy()
        bpy.context.scene.collection.objects.link(n)
        n.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(0.4261, 4) @ o.matrix_world
        mat = seatm[k - 1] if "Pennant" in o.name else (sail if "Sail" in o.name else hull)
        n.data = o.data
        if n.material_slots:
            for sl in n.material_slots:
                sl.link = "OBJECT"
                sl.material = mat
        ships.append(n)
for o in proto:
    o.hide_render = True
facts = {"islands": len(ISL), "lanes": len(LANES), "triangles_per_island": tri_count,
         "triangles_islands_total": sum(tri_count.values()), "forts_demo": sorted(FORTS),
         "ship_triangles_each": sum(len(p.vertices) - 2 for o in proto for p in o.data.polygons)}
with open(os.path.join(OUT, "board-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps({k: v for k, v in facts.items() if k != "triangles_per_island"}))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "board_greybox.blend"), relative_remap=True)

"""Material look-dev of a whole spawn-harbor layout (Cycles): the town judged as one place, not one house at a time.
A REVIEW PICTURE, not production: the layout is still a proposal, and nothing here is saved into a .blend.

  blender -b composed/B/harbor_B.blend --factory-startup --python dress_layout.py -- <out_dir>
          [shots=street,sea,elevated] [samples=32] [pct=100]

- The five approved buildings get exactly their reviewed v2 materials (harbor_materials.py: the same palette, recipe
  and plinth finder as texture_harbor.py). Each building's pieces are moved to an origin at its own foot first, so
  the height-based weathering (damp, salt, the plinth) starts at its own ground, as in its own renders.
- The landmarks (tavern, Chandler, warehouse, merchant house) are still in GEOMETRY review: they get library
  materials in their own palettes only so the street does not read half clay. Not a material proposal for them.
- Quay, paving and props: the same library (rubble, dressed stone, cobbles, timber, iron). The ship: library timber
  and canvas, not its approved texture set (that set is not in Git). Hillside, pine needles and sea: simple look-dev
  recipes here (the islands' terrain and pines have no materials yet).
- Needs harbor_<V>.blend composed after 3 Dec (pieces tagged tw_group / tw_building / tw_base by compose_harbor.py).
Shots (late afternoon, the intended harbor light): street = a player who turns round from the spawn to the houses;
sea = the town from the water; elevated = the whole harbor from above the lighthouse side.

look=v2 (default since 3 Dec evening, after layout B was approved): the five approved buildings are their BAKED game
versions (<b>/<b>_baked.blend from bake/apply_bakes.py: the shared texture sets, each house's tints), placed exactly
where the layout put them; the ship keeps its own approved materials and texture set; coastal water (swell and chop,
shallow water lighter near the quay, foam where water meets walls, rocks, piles and the hull); a sky with late
afternoon cloud and a glow round the sun, seen by the camera only (the light on the town is unchanged); cobbles and
structural timber v2. look=v1 reproduces the Q11 pictures' setup.
"""
import bpy, os, sys, math, json, time
T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import harbor_materials as HM
sys.path.insert(0, os.path.join(HERE, "..", "vegetation"))
import veg_materials as VM                                   # 4 Dec: the Q13 pines' image materials (cards, cores)
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOTS = OPT.get("shots", "street,sea,elevated").split(",")
SAMPLES = int(OPT.get("samples", 32))
LOOK = OPT.get("look", "v2")
PCT = int(OPT.get("pct", 100))
BORDER = OPT.get("border")                                  # x0,y0,x1,y1 (0-1, y up): render only that part (checks)
HILL = OPT.get("hill", "q13")                               # q14: the hill material with rock strata (Q14)
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
facts = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "layout-facts.json")))
P = {k: Vector((v[0], v[1], 0)) for k, v in facts["proposed_gameplay_m"].items()}
# landmarks: palettes chosen so no two neighbours share one (geometry still in review: context only)
LANDMARK_PALETTE = {"tavern-v2": "red", "chandler-shop-v2": "green", "warehouse-v2": "blue", "merchant-house-v2": "cream"}

meshes = [o for o in sc.objects if o.type == "MESH"]
if not any("tw_building" in o for o in meshes):
    raise SystemExit("dress_layout: this layout has no tw_building tags; compose it again with compose_harbor.py")


def sea(name):
    g = ML.N(name)
    p = g.coords("Object")
    h = g.add(g.mul(g.noise(p, 0.35, 3.0, 0.5), 0.7), g.mul(g.noise(p, 2.2, 3.0, 0.55), 0.3))
    col = g.cmix(ML.srgb("#1c3338"), ML.srgb("#2a4a4c"), g.noise(p, 0.08, 2.0, 0.5))
    g.set(color=col, rough=0.07, metal=0.0, spec=0.5, normal=g.bump(h, 0.3, 0.08))
    return g.mat


from nature_materials import ao_all, pine_v2, bark, rock_v2, shrub_v2, hillside_v2, sea_v2, sky_v2      # moved there unchanged (4 Dec)


def hillside(name):
    g = ML.N(name)
    p = g.coords("Object")
    flat = g.ss(0.55, 0.85, g.up())                         # scrub and grass on the gentle parts, rock on the steep
    patch = g.noise(p, 0.25, 3.0, 0.55)
    scrub = g.cmix(ML.srgb("#4f5a34"), ML.srgb("#6e6a44"), g.ss(0.4, 0.65, patch))
    scrub = g.cmul(scrub, g.add(0.85, g.mul(g.noise(p, 3.0, 3.0, 0.6), 0.3)))
    rock = g.cmul(ML.srgb("#7c766c"), g.add(0.8, g.mul(g.noise(p, 1.5, 4.0, 0.55), 0.35)))
    g.set(color=g.cmix(rock, scrub, flat), rough=0.92, normal=g.bump(g.noise(p, 6.0, 3.0, 0.6), 0.5, 0.05))
    return g.mat


def pine_foliage(name):
    g = ML.N(name)
    p = g.coords("Object")
    clump = g.noise(p, 1.2, 3.0, 0.55)
    col = g.cmix(ML.srgb("#27331f"), ML.srgb("#44532e"), g.ss(0.35, 0.7, clump))
    col = g.cmul(col, g.add(0.8, g.mul(g.noise(p, 9.0, 3.0, 0.6), 0.35)))
    g.set(color=col, rough=0.85, normal=g.bump(g.noise(p, 14.0, 3.0, 0.6), 0.7, 0.05))
    return g.mat


made = {}


def mat_for(key, make):
    if key not in made:
        made[key] = make()
    return made[key]


def assign(o, table, tag):
    for i, m in enumerate(o.data.materials):
        if m is None:
            continue
        base = m.name.split(".")[0]
        if base in table:
            o.data.materials[i] = mat_for(base + tag, table[base])


# ------------------------------------------------------------------ buildings, each in its own palette
by_b = {}
for o in meshes:
    if "tw_building" in o:
        by_b.setdefault(o["tw_building"], []).append(o)
report = {}
if LOOK == "v2":
    # the approved buildings as their baked game versions, where the layout put them (same transform as place())
    for name in list(by_b):
        src = os.path.join(HERE, name, name + "_baked.blend")
        if name not in HM.BUILDING_PALETTE or not os.path.exists(src):
            continue
        parts = by_b.pop(name)
        if "tw_rot" not in parts[0]:
            raise SystemExit("dress_layout: compose the layout again (tw_rot tags, 3 Dec evening)")
        base, rot = Vector(tuple(parts[0]["tw_base"])), float(parts[0]["tw_rot"])
        for o in parts:
            bpy.data.objects.remove(o, do_unlink=True)
        with bpy.data.libraries.load(src, link=False) as (fr, to):
            to.objects = [n for n in fr.objects if n.endswith("_LOD0")]
        for o in to.objects:
            sc.collection.objects.link(o)
            o.matrix_world = Matrix.Translation(base) @ Matrix.Rotation(rot, 4, "Z") @ o.matrix_world
            o["tw_baked"] = name
        report[name] = {"baked": src.replace(HERE, "harbor"), "tris": sum(len(p.vertices) - 2 for o in to.objects for p in o.data.polygons)}
    meshes = [o for o in sc.objects if o.type == "MESH"]
for name, parts in by_b.items():
    base = Vector(tuple(parts[0]["tw_base"]))
    for o in parts:                                         # origin at the building's foot (pieces are baked in place)
        o.data.transform(Matrix.Translation(-base))
        o.matrix_world = Matrix.Translation(base)
    pal = HM.BUILDING_PALETTE.get(name) or LANDMARK_PALETTE.get(name, "blue")
    foot = HM.find_footing(parts)
    table = HM.recipes(pal, "v2", foot, tag="_" + name)
    for o in parts:
        assign(o, table, "_" + name)
    report[name] = {"palette": pal, "approved": name in HM.BUILDING_PALETTE, "footing": foot and [round(x, 2) for x in foot]}
print("BUILDINGS", json.dumps(report))

# ------------------------------------------------------------------ everything else: one shared library set
town = HM.recipes("blue", "v2", None, tag="_town")
for o in meshes:
    if "tw_building" in o or "tw_baked" in o:
        continue
    grp = o.get("tw_group", "")
    if o.name.startswith("Sea"):
        o.data.materials[0] = mat_for("sea", (lambda: sea_v2("L_SeaV2")) if LOOK == "v2" else (lambda: sea("L_Sea")))
        continue
    if LOOK == "v2" and grp == "ship":                      # its own approved materials and texture set
        continue
    if o.name.startswith("Hill"):                           # the hillside (built outside place(), so untagged); every
        for i, m in enumerate(o.data.materials):            # piece carries the whole shared slot list: match by name
            if m and m.name.split(".")[0] == "Ground":
                o.data.materials[i] = ((mat_for("hill3", lambda: hillside_v2("L_HillsideV3", strata=True)) if HILL == "q14" else
                                        mat_for("hill2", lambda: hillside_v2("L_HillsideV2"))) if LOOK == "v2" else
                                       mat_for("hill", lambda: hillside("L_Hillside")))
        continue
    if grp == "players":
        o.hide_render = "spawnmark" in o.name.lower() or all(m and m.name.startswith("Brass") for m in o.data.materials)
        for i in range(len(o.data.materials)):
            o.data.materials[i] = mat_for("player", lambda: ML.flat("L_Player", "#8a8682", 0.7))
        continue
    if any(c.name.startswith("LOD0") for c in o.users_collection):    # the ship (its own file's LOD0 collection)
        for i, m in enumerate(o.data.materials):
            k = "Cloth" if m and m.name.startswith("Cloth") else "Timber"
            o.data.materials[i] = mat_for("ship" + k, lambda k=k: ML.canvas("L_Sail") if k == "Cloth" else
                                          ML.timber("L_ShipTimber", "dark_structural", coords="UV", weather=0.3))
        continue
    for i, m in enumerate(o.data.materials):
        if m is None:
            continue
        b = m.name.split(".")[0]
        if b == "Plant":                                    # outside the houses, plants are the pines
            o.data.materials[i] = (mat_for("pine2", lambda: pine_v2("L_PineNeedlesV2")) if LOOK == "v2" else
                                   mat_for("pine", lambda: pine_foliage("L_PineNeedles")))
        elif b == "Bark":
            o.data.materials[i] = mat_for("bark", lambda: bark("L_Bark"))
        elif b == "Rock":
            o.data.materials[i] = mat_for("rock", lambda: rock_v2("L_Rock"))
        elif b == "Shrub":
            o.data.materials[i] = mat_for("shrub", lambda: shrub_v2("L_Gorse"))
        elif b == "NeedleCards":
            o.data.materials[i] = mat_for("cards", lambda: VM.needle_cards("L_NeedleCards"))
        elif b == "NeedleCore":
            o.data.materials[i] = mat_for("core", lambda: VM.needle_core("L_NeedleCore"))
        elif b in town:
            o.data.materials[i] = mat_for(b + "_town", town[b])
print("MATERIALS", len(made), "made, %.1f s" % (time.time() - T0))

# ------------------------------------------------------------------ cameras
cd = bpy.data.cameras.new("C")
cd.clip_end = 3000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
xs = [v[0] for v in facts["proposed_gameplay_m"].values()]
cx = (min(xs) + max(xs)) / 2 + 4
s20 = P["spawn_20"]


def shoot(fname, eye, target, lens=35, fov=None, res=(1280, 720)):
    ML.cycles(sc, SAMPLES, res)
    if "cards" in made:                                     # alpha needle cards stack up: more transparent bounces
        sc.cycles.transparent_max_bounces = 32
        sc.cycles.texture_limit_render = "1024"
    sc.render.resolution_percentage = PCT
    if BORDER:
        sc.render.use_border, sc.render.use_crop_to_border = True, True
        sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = map(float, BORDER.split(","))
    ML.late_afternoon(sc, 235.0, 16.0)
    if LOOK == "v2":
        sky_v2(sc, 235.0, 16.0)
        sc.cycles.texture_limit_render = "1024"          # the game sets are 1024; the ship's larger maps capped
    if fov:
        cd.sensor_fit, cd.angle = "VERTICAL", math.radians(fov)
    else:
        cd.sensor_fit, cd.lens = "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, fname)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("WROTE", fname, "render %.1f s (%.1f s since Blender opened the script)" % (time.time() - t, time.time() - T0))


if "street" in SHOTS:       # the game camera (vertical FOV 70) of a player who has turned round to face the houses
    shoot("l1-afternoon-street.jpg", s20 + Vector((0.5, -3.0, 2.7)), s20 + Vector((-1.0, 12.0, 4.4)), fov=70)
if "sea" in SHOTS:
    shoot("l2-afternoon-from-the-sea.jpg", (cx, -82, 15), (cx - 2, 8, 6), lens=35)
if "elevated" in SHOTS:
    shoot("l3-afternoon-elevated.jpg", (cx + 40, -52, 40), (cx - 2, 4, 0), lens=30)
if "hill" in SHOTS:         # 3 Dec evening: from the back lane up the hillside (pines, gorse, rock, terrain up close)
    hills = [o for o in sc.objects if o.type == "MESH" and o.name.startswith("Hill")]
    hy = min((o.matrix_world @ Vector(c)).y for o in hills for c in o.bound_box)
    # a walker on the bank above the lane, eye height above the ground, looking up the slope (the houses are behind:
    # the first two tries from the lane looked into a house and a roof)
    ex, ey = cx - 4, hy + 5.0
    gz = None
    for o in hills:
        ok, loc, nrm, idx = o.ray_cast(o.matrix_world.inverted() @ Vector((ex, ey, 300)), Vector((0, 0, -1)))
        if ok:
            gz = (o.matrix_world @ loc).z
    gz = 6.0 if gz is None else gz
    print("HILL CAMERA at x=%.1f y=%.1f ground %.1f" % (ex, ey, gz))
    shoot("l4-afternoon-hillside.jpg", (ex, ey, gz + 1.7), (ex + 5, ey + 26, gz + 15.0), lens=26)

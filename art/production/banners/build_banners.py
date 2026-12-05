"""The six cosmetic banners, after art/TIDEWRIGHT_Art_Pack/07_Banners (Flat_Patterns = the cloth artwork, 2:1;
Ship_Previews = how they fly). Stage A: cloth geometry, attachment and UVs; no materials.

- Every banner flies from a slim flagstaff stepped on the main truck (origin = ATT_Banner, 0.1 m below the truck
  top): an iron cap, a 1.8 m staff, a ball finial, a sleeve hem along the hoist with three rings round the staff.
  The staff lifts the cloth clear of the stays that meet the mast just below the truck.
- Cloth: a swallow-tailed flag flying forward (-Y) with a frozen wind pose (travelling wave, droop, twist). A grid
  dense enough to bend smoothly (28 x 8), double-sided (Roblox culls back faces), UVs planar from the 2:1 artwork so
  emblems are not squashed by the taper.
- The captain pennant on the fore truck is a different object and is never touched.

  blender -b --factory-startup --python build_banners.py -- [names]   ->  <name>/<name>_banner.blend
"""
import bpy, bmesh, math, os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lanterns"))
import lankit as K
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.normpath(os.path.join(HERE, "..", "..", "TIDEWRIGHT_Art_Pack", "07_Banners", "Flat_Patterns"))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
STAFF_TOP = 1.9
# name: (title, pattern, length, hoist, tip/hoist, notch (fraction of length), wave amplitude, wave count, phase, droop)
BANNERS = {
    "plain-pennant": ("Plain Pennant", "plain_pennant_pattern.png", 6.0, 0.75, 0.30, 0.16, 0.30, 1.6, 0.10, 0.55),
    "anchor": ("Anchor", "anchor_banner_pattern.png", 3.7, 1.30, 0.42, 0.20, 0.22, 1.1, 0.30, 0.35),
    "crossed-oars": ("Crossed Oars", "crossed_oars_banner_pattern.png", 3.9, 1.30, 0.38, 0.18, 0.26, 1.25, 0.55, 0.40),
    "compass-rose": ("Compass Rose", "compass_banner_pattern.png", 3.7, 1.35, 0.40, 0.20, 0.20, 1.0, 0.80, 0.30),
    "gull-and-wave": ("Gull and Wave", "gull_wave_banner_pattern.png", 3.6, 1.40, 0.45, 0.17, 0.24, 1.15, 0.15, 0.35),
    "lighthouse": ("Lighthouse", "lighthouse_banner_pattern.png", 3.8, 1.30, 0.40, 0.21, 0.23, 1.2, 0.65, 0.38),
}
NU, NS = 28, 4          # segments along; segments across EACH half (so 8 across)


def cloth_point(u, s, L, H, tipr, amp, waves, phase, droop, z0):
    """u 0..1 along (0 = hoist), s = height across in metres from the centreline (+ up)."""
    w = 2 * math.pi * (waves * u - phase)
    lat = 1.7 * amp * math.sin(w) * (u ** 0.8)                                   # the main travelling wave
    lat += 0.35 * amp * math.sin(2.3 * w + 0.7) * u * u                          # a quicker ripple towards the tail
    lat += s * 0.30 * math.sin(w + 1.2) * u                                      # diagonal folds: the cloth twists as it waves
    along = -u * L * (1 - 0.05 * abs(math.sin(w)))
    z = z0 + s * (1 - 0.06 * u * abs(math.cos(w))) - droop * u * u + 0.07 * math.sin(1.7 * w) * u
    return Vector((lat, along, z))


def build(name):
    K.clear_scene()
    title, pattern, L, H, tipr, notch, amp, waves, phase, droop = BANNERS[name]
    zc = STAFF_TOP - 0.12 - H / 2                 # centre of the hoist
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")

    def height(u):
        return H * (1 - (1 - tipr) * u ** 1.4)

    def inner(u):                                  # the swallow-tail cut opens from the centre over the last `notch`
        if u <= 1 - notch:
            return 0.0
        return (u - (1 - notch)) / notch * height(1.0) / 2 * 0.72

    faces = []
    for sign in (1, -1):                           # top half then bottom half
        grid = []
        for i in range(NU + 1):
            u = i / NU
            h2, a = height(u) / 2, inner(u)
            row = []
            for j in range(NS + 1):
                s = sign * (a + (h2 - a) * j / NS)
                row.append((bm.verts.new(cloth_point(u, s, L, H, tipr, amp, waves, phase, droop, zc)), u, s))
            grid.append(row)
        for i in range(NU):
            for j in range(NS):
                q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
                if sign < 0:
                    q = q[::-1]
                f = bm.faces.new([v for v, _, _ in q])
                for loop, (_, uu, ss) in zip(f.loops, q):
                    loop[uv].uv = (uu, 0.5 + ss / H)
                faces.append(f)
    # the halves share the centreline before the swallow tail: weld it, then add the back side (reversed copy)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    dup = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
    bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
    cloth = K.obj_from_bm("Cloth", bm, "Glass", sharp_deg=80)    # slot reused below; renamed to Cloth
    # hem (sleeve) along the hoist, staff, cap, finial, rings
    G = K.Geo()
    hoist_top, hoist_bot = zc + H / 2, zc - H / 2
    K.tube(G["Frame"], [Vector((0, -0.035, hoist_bot)), Vector((0, -0.035, hoist_top))], 0.022, n=8)
    K.lathe(G["Bracket"], [(0, 0.08), (0.075, 0.08), (0.075, 0.12), (0.045, 0.14), (0, 0.14)], 12, flat=False)
    K.lathe(G["Trim"], [(0, 0.12), (0.032, 0.12), (0.026, STAFF_TOP), (0, STAFF_TOP)], 10, flat=False)
    K.lathe(G["Trim"], [(0.05 * math.sin(math.radians(a)), STAFF_TOP + 0.05 - 0.05 * math.cos(math.radians(a)))
                        for a in range(0, 181, 30)], 10, flat=False)
    for zz in (hoist_bot + 0.06, (hoist_bot + hoist_top) / 2, hoist_top - 0.06):
        K.torus(G["Bracket"], (0, 0, zz), Z, 0.04, 0.008, 12, 6)
    parts = G.build("B")
    ob = K.join("Banner_%s_LOD0" % "".join(w.title() for w in name.split("-")), [cloth] + parts)
    names = {"Frame": "Hem", "Glass": "Cloth", "Bracket": "Fittings", "Trim": "Staff"}
    for m in ob.data.materials:
        pass
    # rename slots for Stage B: cloth / hem / staff / iron fittings (the kit's slot names are shared with lanterns)
    facts = {"name": title, "object": ob.name, "pattern": "TIDEWRIGHT_Art_Pack/07_Banners/Flat_Patterns/" + pattern,
             "triangles": K.triangles(ob), "cloth_triangles": len(faces) * 4,
             "cloth_m": {"length": L, "hoist": H, "tip_hoist": round(H * tipr, 2), "swallowtail_depth": round(L * notch, 2)},
             "staff_m": {"height_above_truck": STAFF_TOP - 0.1},
             "material_slots": {"Glass": "Cloth (double-sided)", "Frame": "Hem / sleeve", "Trim": "Staff (wood)",
                                "Bracket": "Iron cap and rings"},
             "origin": "ATT_Banner (main truck, 0.1 m below its top); cloth flies forward (-Y)"}
    out = os.path.join(HERE, name)
    os.makedirs(out, exist_ok=True)
    coll = bpy.data.collections.new("Banner_" + name)
    bpy.context.scene.collection.children.link(coll)
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)
    # the artwork as an image texture on the cloth slot: used only for the UV check render, not a final material
    img = bpy.data.images.load(os.path.join(PACK, pattern))
    img.filepath = bpy.path.relpath(img.filepath) if False else img.filepath
    mat = bpy.data.materials["Glass"]
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.nodes.active = tex
    with open(os.path.join(out, "%s_banner-facts.json" % name), "w") as f:
        json.dump(facts, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "%s_banner.blend" % name), relative_remap=True)
    print("FACT", json.dumps(facts))


def wave_strip(name, out_jpg, frames=4):
    """Disposable animation-feasibility preview: the same cloth at 4 phases of the wave (a looping animation would
    blend these with ~6 bones along the length), side by side, side view."""
    K.clear_scene()
    title, pattern, L, H, tipr, notch, amp, waves, phase, droop = BANNERS[name]
    for k in range(frames):
        bm = bmesh.new()
        ph = phase + k / frames
        rows = []
        for i in range(NU + 1):
            u = i / NU
            h = H * (1 - (1 - tipr) * u ** 1.4)
            rows.append([bm.verts.new(cloth_point(u, -h / 2 + h * j / (2 * NS), L, H, tipr, amp, waves, ph, droop, 0)
                                      + Vector((0, 0, -k * (H + 0.9)))) for j in range(2 * NS + 1)])
        for i in range(NU):
            for j in range(2 * NS):
                bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
        K.obj_from_bm("F%d" % k, bm, "Glass", sharp_deg=80)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.show_cavity = "STUDIO", True
    sc.render.resolution_x, sc.render.resolution_y = 900, 1100
    sc.render.image_settings.file_format = "JPEG"
    sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0.93, 0.92, 0.89)
    cd = bpy.data.cameras.new("C")
    cd.type, cd.ortho_scale = "ORTHO", frames * (H + 0.9) + 0.6
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cz = -(frames - 1) * (H + 0.9) / 2
    cam.location = (14, -L / 2, cz + 2.0)
    cam.rotation_euler = (Vector((0, -L / 2, cz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = out_jpg
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in (ARGS or list(BANNERS)):
        build(n)
    if not ARGS:
        wave_strip("anchor", os.path.join(HERE, "wave-feasibility-anchor.jpg"))

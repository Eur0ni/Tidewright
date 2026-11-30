"""Export the approved ship for the Roblox TEST import (v2 behind a developer switch; v1 stays the default).

blender -b tidewright_ship.blend --factory-startup --python export_roblox.py -- <out_dir> [lods=0,1,2]

Writes, per LOD, into <out_dir>:
  ShipV2_LOD<n>.glb        the ship, ONE mesh per material (a Roblox MeshPart shows one material), in studs, with
                           the upload-size textures for that LOD embedded (textures/export/lod<n>)
  ShipV2_Looks_LOD<n>.glb  one small square per cosmetic material (6 sails, 6 hulls x 3 slots; LOD2: 6 atlases and
                           6 sails), so the importer also creates those materials' textures
and tools/Prototypes/ShipV2Data.luau: what the importer must find (parts, triangles, centres, size) and where the
attachment points are, for tools/ShipV2Import.luau to check and assemble the models.

Nothing in the .blend is changed: the export works on copies and never saves.
Axes: Blender (x, y, z) -> Roblox (-x, z, y) x SCALE: front (the bow) at -Z, up +Y, starboard +X.
SCALE makes the whole ship (jib-boom to stern) 17 studs long, the size of today's board ship.
"""
import bpy
import math
import os
import sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
OUT = argv[0] if argv else os.path.join(HERE, "roblox_export")
LODS = [int(x) for x in (argv[1].split("=")[1] if len(argv) > 1 else "0,1,2").split(",")]
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
DATA_LUAU = os.path.join(REPO, "tools", "Prototypes", "ShipV2Data.luau")
EXPORT = os.path.join(HERE, "textures", "export")
os.makedirs(OUT, exist_ok=True)
SHIP_LONGEST = 17.0
SAILS = ["plain", "crimson", "striped", "night", "charter", "gull"]
HULLS = ["tarred", "white", "green", "copper", "blue", "ember"]
scene = bpy.context.scene
COLL = {0: "LOD0", 1: "LOD1", 2: "LOD2_Roblox"}

# ------------------------------------------------------------------ scale and axes
mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in bpy.data.collections["LOD2_Roblox"].objects:
    if o.type == 'MESH':
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn[i], w[i]) for i in range(3)))
            mx = Vector((max(mx[i], w[i]) for i in range(3)))
SCALE = SHIP_LONGEST / max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
PRE = Matrix.Scale(SCALE, 4) @ Matrix.Rotation(math.pi, 4, 'Z')    # then the glTF exporter turns Z-up into Y-up


def rbx(p):
    """A Blender point (metres) as Roblox studs in the model's frame."""
    return (-p[0] * SCALE, p[2] * SCALE, p[1] * SCALE)


# ------------------------------------------------------------------ materials for export


def use_textures(folder):
    for img in bpy.data.images:
        if img.source != 'FILE' or not img.filepath:
            continue
        cand = os.path.join(EXPORT, folder, os.path.basename(bpy.path.abspath(img.filepath)))
        if os.path.exists(cand):
            img.filepath = cand
            img.reload()


def flat_sail(key):
    name = "SailFlat." + key
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Roughness"].default_value = 0.88
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(EXPORT, "lod2", "sail_%s_albedo.png" % key))
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return mat


# The captain's cloth is tinted in Roblox (SurfaceAppearance.Color / MeshPart.Color), so export it untinted:
# glTF has no "multiply by a colour node", and a baked tint could not be changed per captain.
for mname in ("Captain_Colour", "Captain_Flat"):
    m = bpy.data.materials.get(mname)
    if not m:
        continue
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for link in list(b.inputs["Base Color"].links):
        nt.links.remove(link)
    tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and "albedo" in n.image.name), None)
    if tex:
        nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (0.72, 0.70, 0.66, 1.0)

# ------------------------------------------------------------------ one mesh per material


def base(mat):
    return mat.name.split(".")[0]


def deselect():
    for o in bpy.context.view_layer.objects:
        o.select_set(False)


def parts_by_material(lod, work):
    """Copies of the LOD's meshes, joined and split again by material. Returns the new objects."""
    deselect()
    copies = []
    for o in bpy.data.collections[COLL[lod]].objects:
        if o.type != 'MESH':
            continue
        c = o.copy()
        c.data = o.data.copy()
        c.parent = None
        c.matrix_world = o.matrix_world.copy()
        work.objects.link(c)
        if lod == 2:
            for slot in c.material_slots:
                if base(slot.material) == "Sail":
                    slot.material = flat_sail("plain")
        copies.append(c)
    for c in copies:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='MATERIAL')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = [o for o in work.objects if o.type == 'MESH']
    for o in parts:
        used = {p.material_index for p in o.data.polygons}
        mat = o.material_slots[next(iter(used))].material
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        o.name = {"Body_LOD2": "Body", "SailFlat": "Sail", "Captain_Colour": "Captain", "Captain_Flat": "Captain"}.get(base(mat), base(mat))
        o.data.name = o.name
        o.data.transform(PRE @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        o.data.update()
    return parts


def export(objs, path, jpeg):
    deselect()
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
              export_materials='EXPORT', export_cameras=False, export_lights=False, export_animations=False,
              export_extras=False)
    if jpeg:
        kw.update(export_image_format='JPEG', export_jpeg_quality=90)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop("export_jpeg_quality", None)
        bpy.ops.export_scene.gltf(**kw)
    return os.path.getsize(path)


def swatch(work, name, mat, k):
    me = bpy.data.meshes.new(name)
    x = k * 1.5
    me.from_pydata([(x, 0, 0), (x + 1, 0, 0), (x + 1, 0, 1), (x, 0, 1)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    me.uv_layers[0].data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    work.objects.link(ob)
    return ob


data = {}
for lod in LODS:
    work = bpy.data.collections.new("ExportWork%d" % lod)
    scene.collection.children.link(work)
    use_textures("lod%d" % lod)
    parts = parts_by_material(lod, work)
    info = {"parts": {}}
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in parts:
        # the mesh is already in "pre-export" space: Blender axes, studs, turned half round
        pts = [v.co for v in o.data.vertices]
        a = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        bb = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        c = (a + bb) / 2
        # pre-export Blender (x, y, z) -> glTF / Roblox (x, z, -y)
        info["parts"][o.name] = {"tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
                                 "centre": (c.x, c.z, -c.y), "size": (bb.x - a.x, bb.z - a.z, bb.y - a.y),
                                 "material": o.material_slots[0].material.name}
        lo = Vector((min(lo[i], a[i]) for i in range(3)))
        hi = Vector((max(hi[i], bb[i]) for i in range(3)))
    info["min"] = (lo.x, lo.z, -hi.y)
    info["max"] = (hi.x, hi.z, -lo.y)
    size = export(parts, os.path.join(OUT, "ShipV2_LOD%d.glb" % lod), jpeg=(lod == 0))
    info["file_mb"] = round(size / 1e6, 2)
    # the cosmetic looks as swatches
    looks = []
    k = 0
    if lod == 2:
        names = [("Body_LOD2." + h, bpy.data.materials["Body_LOD2." + h]) for h in HULLS] + [("Sail." + s, flat_sail(s)) for s in SAILS]
    else:
        names = [("Sail." + s, bpy.data.materials["Sail." + s]) for s in SAILS]
        for slot in ("Hull_Planks", "Hull_Bottom", "Trim"):
            names += [("%s.%s" % (slot, h), bpy.data.materials["%s.%s" % (slot, h)]) for h in HULLS]
    for (look, mat) in names:
        looks.append(swatch(work, "Look__" + look.replace(".", "__"), mat, k))
        k += 1
    lsize = export(looks, os.path.join(OUT, "ShipV2_Looks_LOD%d.glb" % lod), jpeg=(lod == 0))
    info["looks"] = [n for (n, _) in names]
    info["looks_mb"] = round(lsize / 1e6, 2)
    data[lod] = info
    for o in list(work.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(work)
    print("EXPORTED LOD%d: %d parts, %.2f MB; looks %d, %.2f MB" % (lod, len(info["parts"]), info["file_mb"], len(names), info["looks_mb"]))

# ------------------------------------------------------------------ attachment points (Roblox frame, studs)
# The .blend's "Port" and "Starboard" lantern empties are named the wrong way round for a ship whose bow points to
# -Y (starboard is then -X in Blender). Here they get their true sides: Roblox +X is starboard.
ATT = {"ATT_Figurehead": "Figurehead", "ATT_Lantern_Stern": "LanternStern", "ATT_Lantern_Port": "LanternStarboard",
       "ATT_Lantern_Starboard": "LanternPort", "ATT_Banner": "Banner", "ATT_CaptainPennant": "CaptainPennant"}
attach = {}
axes = {}  # the empties' turn too (the figurehead mount leans with the stem, -25 deg about Blender X)
M_RBX = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))  # rbx() as a matrix: Blender (x, y, z) -> Roblox (-x, z, y)
for bname, rname in ATT.items():
    e = bpy.data.objects[bname]
    attach[rname] = rbx(e.matrix_world.translation)
    r = M_RBX @ e.matrix_world.to_3x3().normalized() @ M_RBX  # the same turn in the Roblox frame
    right, up = r.col[0], r.col[1]
    if (right - Vector((1, 0, 0))).length > 1e-4 or (up - Vector((0, 1, 0))).length > 1e-4:
        axes[rname] = (tuple(right), tuple(up))


def v3(t):
    return "Vector3.new(%.4f, %.4f, %.4f)" % tuple(t)


lines = ["--!strict",
         "-- Written by prototypes/blender-ship/export_roblox.py: what the Roblox import of the v2 ship must contain.",
         "-- The model's frame: studs, the origin midship on the waterline, front (the bow) at -Z, starboard at +X.",
         "-- Do not edit by hand: run the export again.",
         "",
         "return {",
         "\tscale = %.6f, -- studs per Blender metre" % SCALE,
         "\tattachments = {"]
for name, p in attach.items():
    lines.append("\t\t%s = %s," % (name, v3(p)))
lines.append("\t},")
lines.append("\t-- attachments that are turned: CFrame.fromMatrix(position, right, up) (the others face the ship's way)")
lines.append("\taxes = {")
for name, (right, up) in axes.items():
    lines.append("\t\t%s = { right = %s, up = %s }," % (name, v3(right), v3(up)))
lines.append("\t},")
lines.append("\tlods = {")
for lod in sorted(data):
    info = data[lod]
    lines.append("\t\t[%d] = {" % lod)
    lines.append("\t\t\tmin = %s," % v3(info["min"]))
    lines.append("\t\t\tmax = %s," % v3(info["max"]))
    lines.append("\t\t\tparts = {")
    for name, p in sorted(info["parts"].items()):
        lines.append("\t\t\t\t%s = { tris = %d, centre = %s, size = %s, material = \"%s\" }," % (name, p["tris"], v3(p["centre"]), v3(p["size"]), p["material"]))
    lines.append("\t\t\t},")
    lines.append("\t\t\tlooks = { %s }," % ", ".join('"%s"' % n for n in info["looks"]))
    lines.append("\t\t},")
lines.append("\t},")
lines.append("}")
os.makedirs(os.path.dirname(DATA_LUAU), exist_ok=True)
with open(DATA_LUAU, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines) + "\n")
print("SCALE %.5f; wrote %s" % (SCALE, DATA_LUAU))

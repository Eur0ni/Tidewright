"""Q22 Stage C: the 18 approved cosmetic parts (6 figureheads, 6 stern lanterns, 6 banners) as GLBs for Studio's Import 3D,
plus cosmetics.json for the Roblox side (tools/CosmeticImport.luau, src/client/Match/CosmeticArt.luau).

  blender -b --factory-startup --python cosmetics/export_cosmetics_glb.py -- <out_dir> [only=figureheads|lanterns|banners]

Every part is moved into its mount's own frame (ATT_Figurehead, ATT_Lantern_Stern, ATT_Banner: the origin at the mount)
and scaled to the v2 ship's studs (0.426126 studs per metre), so in Roblox it sits at the ship's Root attachment of the
same name. Studio's Import 3D (Scale Unit Stud, Set Pivot to Scene Origin) turns Blender (x, y, z) into Roblox (-x, z, y).
One clean material per texture set (LOD1 and LOD2 of a figurehead share the 512 set), so each image uploads once.
The banners keep their 7-bone rig (Hoist, Fly1..Fly6) in the rest pose; the wind (Stage D) moves the bones by script.
"""
import bpy, bmesh, os, sys, json
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
ONLY = OPT.get("only", "")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
S = 0.426126  # studs per Blender metre: the v2 ship (tools/Prototypes/ShipV2Data.scale)

ITEMS = [  # Config/Cosmetics id, slot, the Stage B file
    ("fig-plain", "figurehead", "figureheads/plain-bow/plain_bow_stageb.blend"),
    ("fig-gull", "figurehead", "figureheads/gull/gull_stageb.blend"),
    ("fig-serpent", "figurehead", "figureheads/sea-serpent/sea_serpent_stageb.blend"),
    ("fig-whale", "figurehead", "figureheads/whale/whale_stageb.blend"),
    ("fig-lady", "figurehead", "figureheads/lady-of-the-lantern/lady_of_the_lantern_stageb.blend"),
    ("fig-kraken", "figurehead", "figureheads/kraken/kraken_stageb.blend"),
    ("lantern-brass", "lantern", "lanterns/brass/brass_lantern_baked.blend"),
    ("lantern-green", "lantern", "lanterns/sea-green/sea-green_lantern_baked.blend"),
    ("lantern-red", "lantern", "lanterns/harbor-red/harbor-red_lantern_baked.blend"),
    ("lantern-moon", "lantern", "lanterns/moonlight/moonlight_lantern_baked.blend"),
    ("lantern-twin", "lantern", "lanterns/twin/twin_lantern_baked.blend"),
    ("lantern-storm", "lantern", "lanterns/storm/storm_lantern_baked.blend"),
    ("banner-plain", "banner", "banners/plain-pennant/plain-pennant_banner_stageb.blend"),
    ("banner-gull", "banner", "banners/gull-and-wave/gull-and-wave_banner_stageb.blend"),
    ("banner-anchor", "banner", "banners/anchor/anchor_banner_stageb.blend"),
    ("banner-compass", "banner", "banners/compass-rose/compass-rose_banner_stageb.blend"),
    ("banner-oars", "banner", "banners/crossed-oars/crossed-oars_banner_stageb.blend"),
    ("banner-lighthouse", "banner", "banners/lighthouse/lighthouse_banner_stageb.blend"),
]
MOUNT = {"figurehead": "Figurehead", "lantern": "LanternStern", "banner": "Banner"}
ATT = {"figurehead": "ATT_Figurehead", "lantern": "ATT_Lantern_Stern", "banner": "ATT_Banner"}
GROUP = {"figurehead": "figureheads", "lantern": "lanterns", "banner": "banners"}

sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)


def rbx(v):  # Blender (x, y, z) in the mount frame, already in studs -> Roblox (-x, z, y)
    return [round(-v.x, 4), round(v.z, 4), round(v.y, 4)]


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def part_of(mname):
    n = mname.split(".")[0]
    for p in ("G_", "L_", "Banner_"):
        if n.startswith(p):
            n = n[len(p):]
            break
    if n.startswith("Figurehead"):
        return "Body"
    return n.split("_")[0] or "Part"


HINT = {"base": ("albedo", "color", "colour", "diffuse", "base"), "rough": ("rough",), "metal": ("metal",), "normal": ("normal", "nrm", "nor")}


def upstream(sock):
    found, seen, stack = [], set(), [l.from_node for l in sock.links]
    while stack:
        n = stack.pop(0)
        if n.name in seen:
            continue
        seen.add(n.name)
        if n.type == "TEX_IMAGE" and n.image:
            found.append(n.image)
        for i in n.inputs:
            for l in i.links:
                stack.append(l.from_node)
    return found


def pick(images, kind):
    for img in images:
        nm = (img.name + " " + os.path.basename(img.filepath)).lower()
        if any(h in nm for h in HINT[kind]):
            return img
    return images[0] if images else None


def relink(img, folder):
    if img.packed_file or not img.filepath:
        return True
    p = bpy.path.abspath(img.filepath)
    if os.path.exists(p):
        return True
    base = os.path.basename(p.replace("\\", "/")) or img.name
    for d in (folder, os.path.join(folder, "tex")):
        c = os.path.join(d, base)
        if os.path.exists(c):
            img.filepath = c
            img.reload()
            return True
    return False


clean_cache = {}
missing = []


def clean(m, key, folder):
    """a plain Principled material with the set's images wired straight in (what the glTF exporter reads best)"""
    if m is None:
        return None, {"textured": False}
    if m.name in clean_cache:
        return clean_cache[m.name]
    b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.use_nodes else None
    imgs = {}
    if b:
        imgs["base"] = pick(upstream(b.inputs["Base Color"]), "base")
        imgs["rough"] = pick(upstream(b.inputs["Roughness"]), "rough")
        imgs["metal"] = pick(upstream(b.inputs["Metallic"]), "metal")
        imgs["normal"] = pick(upstream(b.inputs["Normal"]), "normal")
    for k, img in list(imgs.items()):
        if img and not relink(img, folder):
            missing.append(f"{key}: {img.name} ({img.filepath})")
            imgs[k] = None
    nm = bpy.data.materials.new(key)
    nm.use_nodes = True
    nt = nm.node_tree
    nb = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    info = {"textured": bool(imgs.get("base")), "maps": sorted(k for k, v in imgs.items() if v)}

    def tex(img, colour):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        if not colour:
            img.colorspace_settings.name = "Non-Color"
        return t

    if imgs.get("base"):
        nt.links.new(tex(imgs["base"], True).outputs["Color"], nb.inputs["Base Color"])
    else:
        col = b.inputs["Base Color"].default_value[:] if b else (0.8, 0.8, 0.8, 1)
        nb.inputs["Base Color"].default_value = col
        info["color"] = [round(c, 4) for c in col[:3]]
    for kind, sock in (("rough", "Roughness"), ("metal", "Metallic")):
        if imgs.get(kind):
            nt.links.new(tex(imgs[kind], False).outputs["Color"], nb.inputs[sock])
        elif b:
            nb.inputs[sock].default_value = b.inputs[sock].default_value
            info[kind] = round(b.inputs[sock].default_value, 3)
    if imgs.get("normal"):
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tex(imgs["normal"], False).outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], nb.inputs["Normal"])
    if b and b.inputs["Alpha"].default_value < 0.999 and not b.inputs["Alpha"].links:
        nb.inputs["Alpha"].default_value = b.inputs["Alpha"].default_value
        info["alpha"] = round(b.inputs["Alpha"].default_value, 3)
        try:
            nm.surface_render_method = "BLENDED"
        except AttributeError:
            nm.blend_method = "BLEND"
    clean_cache[m.name] = (nm, info)
    return nm, info


def split_by_material(o, prefix):
    """one object per material (slots that repeat a material count once); vertex groups, armature modifier and parent kept"""
    me = o.data
    by_mat = {}
    for i, m in enumerate(me.materials):
        by_mat.setdefault(m.name if m else "NONE", []).append(i)
    used = {p.material_index for p in me.polygons}
    out = []
    for mname, slots in by_mat.items():
        if not used.intersection(slots):
            continue
        m = me.materials[slots[0]]
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in slots], context="FACES")
        name = f"{prefix}_{part_of(mname)}"
        k = 2
        while name in bpy.data.objects:
            name = f"{prefix}_{part_of(mname)}{k}"
            k += 1
        nme = bpy.data.meshes.new(name)
        bm.to_mesh(nme)
        bm.free()
        nme.materials.clear()
        nme.materials.append(m)
        for p in nme.polygons:
            p.material_index = 0
        ob = bpy.data.objects.new(name, nme)
        for vg in o.vertex_groups:
            ob.vertex_groups.new(name=vg.name)
        sc.collection.objects.link(ob)
        ob.parent = o.parent
        ob.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        ob.matrix_basis = o.matrix_basis.copy()
        for mod in o.modifiers:
            if mod.type == "ARMATURE":
                nmod = ob.modifiers.new("Armature", "ARMATURE")
                nmod.object = mod.object
        out.append((ob, m))
    bpy.data.objects.remove(o, do_unlink=True)
    return out


manifest = {"studs_per_m": S, "items": {}, "missing_images": missing}
groups = {"figureheads": [], "lanterns": [], "banners": []}
for cid, slot, rel in ITEMS:
    src = os.path.join(ROOT, rel.replace("/", os.sep))
    folder = os.path.dirname(src)
    if not os.path.exists(src):
        print("MISSING FILE", src)
        manifest["items"][cid] = {"slot": slot, "error": "missing file"}
        continue
    with bpy.data.libraries.load(src, link=False) as (fr, to):
        to.objects = list(fr.objects)
    objs = [o for o in to.objects if o]
    for o in objs:  # linked and updated, so parented empties (GLOW_n under the lantern) have their real world matrix
        if o.name not in sc.collection.objects:
            sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    att =next((o for o in objs if o.name.split(".")[0] == ATT[slot]), None)
    mount = att.matrix_world.copy() if att else Matrix.Identity(4)
    T = Matrix.Scale(S, 4) @ mount.inverted()
    entry = {"slot": slot, "mount": MOUNT[slot], "source": rel, "lods": {}, "glows": [], "mount_found": att is not None}
    rig = next((o for o in objs if o.type == "ARMATURE"), None) if slot == "banner" else None
    if rig:
        rig.name = f"{cid}_Rig"
        if rig.animation_data:
            rig.animation_data.action = None
        for pb in rig.pose.bones:
            pb.location, pb.rotation_quaternion, pb.rotation_euler, pb.scale = (0, 0, 0), (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
        rw = rig.matrix_world.copy()
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        # Every banner's bones get the banner's name in front ("anchor_Hoist"): Studio's import joins bones of the same
        # name from different rigs into one chain, and a skinned MeshPart finds its bones by name. The meshes' vertex
        # groups follow the rename.
        short = cid.split("-", 1)[1]
        meshes = [o for o in objs if o.type == "MESH" and o.parent == rig]
        bpy.ops.object.mode_set(mode="EDIT")
        ebs = list(rig.data.edit_bones)
        ends = {eb.name: (T @ (rw @ eb.head), T @ (rw @ eb.tail), eb.use_connect) for eb in ebs}  # all first: a connected
        for eb in ebs:                                                                     # bone's head is its parent's tail
            eb.use_connect = False
        for eb in ebs:
            eb.head, eb.tail = ends[eb.name][0], ends[eb.name][1]
        for eb in ebs:
            eb.use_connect = ends[eb.name][2]
        bpy.ops.object.mode_set(mode="OBJECT")
        for bn in list(rig.data.bones):
            old = bn.name
            bn.name = f"{short}_{old}"
            for o in meshes:
                vg = o.vertex_groups.get(old)
                if vg:
                    vg.name = bn.name
        rig.matrix_world = Matrix.Identity(4)
        entry["bones"] = [bn.name for bn in rig.data.bones]
        entry["rig"] = rig.name
        groups["banners"].append(rig)
    for o in objs:
        base = o.name.split(".")[0]
        if o.type == "EMPTY" and base.startswith("GLOW_"):
            entry["glows"].append(rbx(T @ o.matrix_world.translation))
        if o.type != "MESH" or o.hide_render or "_LOD" not in base:
            continue
        lod = "LOD" + base.rsplit("_LOD", 1)[1][:1]
        wm = o.matrix_world.copy()
        o.data = o.data.copy()
        if rig:
            o.data.transform(T @ wm)
            o.parent = rig
            o.matrix_parent_inverse = Matrix.Identity(4)
            o.matrix_basis = Matrix.Identity(4)
        else:
            o.parent = None
            o.data.transform(T @ wm)
            o.matrix_world = Matrix.Identity(4)
            for mod in list(o.modifiers):
                o.modifiers.remove(mod)
        parts = {}
        for ob, m in split_by_material(o, f"{cid}_{lod}"):
            key = f"{cid}_{part_of(m.name) if m else 'Part'}_{'1024' if lod == 'LOD0' else '512'}"
            nm, info = clean(m, key, folder)
            if nm:
                ob.data.materials[0] = nm
            parts[ob.name] = dict(info, part=ob.name[len(cid) + len(lod) + 2:], tris=tris(ob.data))
            groups[GROUP[slot]].append(ob)
        entry["lods"][lod] = parts
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for ob in groups[GROUP[slot]]:
        if ob.type == "MESH" and ob.name.startswith(cid + "_LOD0"):
            for v in ob.data.vertices:
                lo = Vector((min(lo.x, v.co.x), min(lo.y, v.co.y), min(lo.z, v.co.z)))
                hi = Vector((max(hi.x, v.co.x), max(hi.y, v.co.y), max(hi.z, v.co.z)))
    if lo.x < 1e8:
        a, b = rbx(lo), rbx(hi)
        entry["bbox_studs"] = {"min": [min(a[i], b[i]) for i in range(3)], "max": [max(a[i], b[i]) for i in range(3)]}
    manifest["items"][cid] = entry
    print("ITEM", cid, {k: sum(p["tris"] for p in v.values()) for k, v in entry["lods"].items()})


def export(objs, fname):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=os.path.join(OUT, fname), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
              export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False, export_extras=False,
              export_skins=True, export_image_format="JPEG", export_jpeg_quality=90)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    if "export_vertex_color" in props:
        kw["export_vertex_color"] = "NONE"
    if "export_rest_position_armature" in props:
        kw["export_rest_position_armature"] = True
    if "export_def_bones" in props:
        kw["export_def_bones"] = False
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop("export_jpeg_quality", None)
        bpy.ops.export_scene.gltf(**kw)
    return round(os.path.getsize(kw["filepath"]) / 1e6, 2)


for g, objs in groups.items():
    if objs and ONLY in ("", g):
        manifest[g + "_glb_mb"] = export(objs, f"cosmetics_{g}.glb")
        print("EXPORTED", g, manifest[g + "_glb_mb"], "MB")
json.dump(manifest, open(os.path.join(OUT, "cosmetics.json"), "w"), indent=1)
print("MISSING IMAGES", len(missing), missing[:6])
print("COSMETICS DONE", len(manifest["items"]))

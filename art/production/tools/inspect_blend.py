# Writes what a .blend holds to a text file: objects (type, parent, modifiers, materials, triangles), images, actions
# (frame range, slots), armature bones.
# blender -b <file.blend> --factory-startup --python tools/inspect_blend.py -- <out.txt>
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else "inspect.txt"
L = ["blender " + bpy.app.version_string, "file " + bpy.data.filepath]
for ob in bpy.data.objects:
    line = "OBJ %s type %s parent %s" % (ob.name, ob.type, ob.parent.name if ob.parent else None)
    if ob.parent_type == 'BONE':
        line += " bone " + ob.parent_bone
    if ob.type == 'MESH':
        me = ob.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        line += " tris %d mats %s vgroups %d" % (tris, [m.name if m else None for m in me.materials], len(ob.vertex_groups))
    mods = [(m.type, getattr(m, 'object', None) and m.object.name) for m in ob.modifiers]
    if mods:
        line += " mods %s" % mods
    if ob.animation_data and ob.animation_data.action:
        line += " action " + ob.animation_data.action.name
    line += " collections %s" % [c.name for c in ob.users_collection]
    L.append(line)
for im in bpy.data.images:
    L.append("IMG %s %s %s" % (im.name, im.filepath, tuple(im.size)))
for a in bpy.data.actions:
    L.append("ACTION %s range %s users %d" % (a.name, tuple(a.frame_range), a.users))
for ob in bpy.data.objects:
    if ob.type == 'ARMATURE':
        for b in ob.data.bones:
            L.append("BONE %s parent %s len %.3f" % (b.name, b.parent.name if b.parent else None, b.length))
        if ob.animation_data:
            L.append("NLA %s" % [(t.name, [s.action.name for s in t.strips if s.action]) for t in ob.animation_data.nla_tracks])
with open(out, "w") as fh:
    fh.write("\n".join(L) + "\n")
print("wrote", out)

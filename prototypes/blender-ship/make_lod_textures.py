"""The texture sets that will really be uploaded to Roblox, scaled in Blender from textures/ (the 1024 masters).

blender -b --factory-startup --python make_lod_textures.py

Writes textures/export/lod0 and textures/export/lod1 (same file names as the masters, so a material can be pointed at
either folder). LOD2's hull-and-rig atlas is baked by bake_lod2.py into textures/export/lod2; this script adds the
256 px sail colour maps there.

Sizes are chosen by what the map shows, not one size for everything:
  detail  the maps you read up close: hull planks, trim, deck, sails, copper (colour and normal)
  support roughness and metalness maps, ropes, iron, brass, spars, flags: half the detail size
  flat    maps that are one plain value (glass, lantern glass, deadeye, sail roughness): 64 px
"""
import bpy
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "textures")
OUT = os.path.join(SRC, "export")
SIZES = {0: {"detail": 1024, "support": 512, "flat": 64}, 1: {"detail": 512, "support": 256, "flat": 64}}
FLAT = re.compile(r"^(glass|lantern_glass|deadeye)_|^sail_rough$")
DETAIL = re.compile(r"^(planks_\w+|trim_\w+|deck|copper|sail_\w+)_(albedo|normal)$")


def kind(name):
    if FLAT.search(name):
        return "flat"
    if DETAIL.search(name):
        return "detail"
    return "support"


def scaled(src, size, dst):
    img = bpy.data.images.load(src)
    w, h = img.size
    f = size / max(w, h)
    if f < 1.0:
        img.scale(max(1, int(round(w * f))), max(1, int(round(h * f))))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    img.filepath_raw = dst
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


count = {0: 0, 1: 0, 2: 0}
for f in sorted(os.listdir(SRC)):
    if not f.endswith(".png"):
        continue
    name = f[:-4]
    for lod in (0, 1):
        scaled(os.path.join(SRC, f), SIZES[lod][kind(name)], os.path.join(OUT, "lod%d" % lod, f))
        count[lod] += 1
    if re.match(r"^sail_\w+_albedo$", name):
        scaled(os.path.join(SRC, f), 256, os.path.join(OUT, "lod2", f))
        count[2] += 1
print("EXPORT_TEXTURES lod0=%d lod1=%d lod2_sails=%d" % (count[0], count[1], count[2]))

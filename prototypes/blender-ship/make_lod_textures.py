"""Smaller texture sets for the gameplay LODs, scaled in Blender from textures/ (run after make_textures.py).

blender -b --factory-startup --python make_lod_textures.py

  LOD0  textures/          1024 x 1024 (banner 1024 x 512): every map (colour, normal, roughness, metalness)
  LOD1  textures/lod1/      512 x 512: every map, a quarter of the memory
  LOD2  textures/lod2/      256 x 256: colour maps only (at board distance normal and roughness maps add
                                       nothing you can see; roughness becomes one value per part)
"""
import bpy
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "textures")
# the colour maps the board piece (LOD2) needs: its parts, plus every sail and hull cosmetic
LOD2_MAPS = ["planks_tarred", "planks_tar", "trim_tarred", "planks_inner", "deck", "spar_wood", "spar_dark",
             "rope_standing", "captain", "banner_plain", "planks_white", "planks_green", "planks_blue", "planks_ember",
             "copper", "trim_white", "trim_ember"] + ["sail_" + k for k in ("plain", "crimson", "striped", "night", "charter", "gull")]


def scaled(name, size, out_dir):
    src = os.path.join(SRC, name + ".png")
    img = bpy.data.images.load(src)
    w, h = img.size
    f = size / max(w, h)
    img.scale(max(1, int(w * f)), max(1, int(h * f)))
    os.makedirs(out_dir, exist_ok=True)
    img.filepath_raw = os.path.join(out_dir, name + ".png")
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


n1 = n2 = 0
for f in sorted(os.listdir(SRC)):
    if f.endswith(".png"):
        scaled(f[:-4], 512, os.path.join(SRC, "lod1"))
        n1 += 1
for base in LOD2_MAPS:
    if os.path.exists(os.path.join(SRC, base + "_albedo.png")):
        scaled(base + "_albedo", 256, os.path.join(SRC, "lod2"))
        n2 += 1
print("LOD_TEXTURES lod1=%d lod2=%d" % (n1, n2))

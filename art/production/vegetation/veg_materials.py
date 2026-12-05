"""Image-based materials for the pine prototype: what a Roblox SurfaceAppearance can show (colour with alpha, normal,
roughness; no procedural noise, no translucency). Shared by proto_pines.py and the harbor's dress_layout.py."""
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")


def _img(path, cs, alpha=False):
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = cs
    if alpha:
        im.alpha_mode = "STRAIGHT"
    return im


def image_material(name, prefix, alpha, normal_strength=0.8, spec=0.4):
    """colour (+ alpha) / normal / roughness from vegetation/tex/<prefix>_*.png through the mesh's UVMap."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    uv = nt.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = _img(os.path.join(TEX, prefix + "_color.png"), "sRGB", alpha)
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = _img(os.path.join(TEX, prefix + "_normal.png"), "Non-Color")
    tr = nt.nodes.new("ShaderNodeTexImage")
    tr.image = _img(os.path.join(TEX, prefix + "_rough.png"), "Non-Color")
    for t in (tc, tn, tr):
        nt.links.new(uv.outputs["UV"], t.inputs["Vector"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.uv_map = "UVMap"
    nm.inputs["Strength"].default_value = normal_strength
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        nt.links.new(tc.outputs["Alpha"], bsdf.inputs["Alpha"])
    nt.links.new(tr.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Specular IOR Level"].default_value = spec
    return mat


# A composed .blend already holds plain placeholder materials called NeedleCards / NeedleCore (the slot names the
# meshes are built with), and image_material() returns an existing material of that name: the harbor's first Q13
# render came out with white, untextured cards. dress_layout.py therefore asks for its own names (L_...)
def needle_cards(name="NeedleCards"):
    return image_material(name, "needle_cards", True)


def needle_core(name="NeedleCore"):
    return image_material(name, "needle_mass", False, normal_strength=0.6, spec=0.3)


def overdraw(name, colour, see_through):
    """Overdraw counting: every front face a ray crosses adds `colour` (cards: red, opaque: green); see_through=False
    stops the ray (the depth test: what lies behind an opaque surface is never shaded)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], inv.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = colour
    nt.links.new(inv.outputs[0], em.inputs["Strength"])
    if see_through:
        tp = nt.nodes.new("ShaderNodeBsdfTransparent")
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(tp.outputs[0], add.inputs[0])
        nt.links.new(em.outputs[0], add.inputs[1])
        nt.links.new(add.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat

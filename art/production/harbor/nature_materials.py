"""Nature materials for the harbor v2 look and everything that shares it (vegetation prototypes, islands):
pine needles, bark, coastal rock, gorse, hillside, coastal water and the camera sky. Moved unchanged out of
dress_layout.py on 4 Dec so other scripts can use them (dress_layout imports them back)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML


def ao_all(g, distance, samples):
    """Ambient occlusion that sees other objects too (the matlib helper looks only at its own object)."""
    o = g.ao(distance, samples)
    o.node.only_local = False
    return o


def pine_v2(name):
    """Needles: dark inside the crown, lighter and yellower where the tufts face the sky and the outer tips catch
    light (occlusion inside the crown), patches of fresh growth, fine needle relief."""
    g = ML.N(name)
    p = g.coords("Object")
    open_ = g.ss(0.45, 0.95, g.ao(1.4, 6))
    col = g.cmix(ML.srgb("#1b2514"), ML.srgb("#38482a"), open_)
    col = g.cmix(col, ML.srgb("#5d6a36"), g.mul(g.ss(0.58, 0.78, g.noise(p, 0.8, 3.0, 0.5)), g.mul(open_, g.ss(0.2, 0.9, g.up()))))
    col = g.cmul(col, g.add(0.8, g.mul(g.noise(p, 12.0, 3.0, 0.6), 0.32)))
    nd = g.noise(g.coords("Object", (1.0, 1.0, 3.0)), 30.0, 2.0, 0.6)
    g.set(color=col, rough=0.74, spec=0.35, normal=g.bump(g.add(nd, g.mul(g.noise(p, 6.0, 3.0, 0.6), 0.5)), 0.7, 0.03))
    return g.mat


def bark(name):
    """Pine bark: orange-brown plates, taller than wide, split by dark grey furrows, greying where weathered."""
    g = ML.N(name)
    p = g.coords("Object", (1.0, 1.0, 0.4))
    edge = g.voronoi(p, 17.0, feature="DISTANCE_TO_EDGE", rand=1.0)
    furrow = g.mul(g.sub(1.0, g.ss(0.0, 0.05, edge)), g.add(0.55, g.mul(g.noise(p, 9.0, 3.0, 0.6), 0.6)))
    plate = g.cmix(ML.srgb("#5f4536"), ML.srgb("#7b5a45"), g.noise(p, 5.0, 3.0, 0.55))
    plate = g.cmix(plate, ML.srgb("#77716b"), g.mul(g.ss(0.5, 0.72, g.noise(g.coords("Object"), 1.4, 3.0, 0.6)), 0.65))
    col = g.cmix(plate, ML.srgb("#2c2520"), g.clamp(furrow))
    g.set(color=col, rough=0.9, normal=g.bump(g.add(g.mul(g.sub(1.0, furrow), 0.8), g.mul(g.noise(p, 18.0, 3.0, 0.6), 0.2)), 0.8, 0.02))
    return g.mat


def rock_v2(name, g=None):
    """Coastal rock: grey stone in bedding bands, crevices dark, pale and orange lichen on what faces the sky."""
    own = g is None
    g = g or ML.N(name)
    p = g.coords("Object")
    base = g.cmul(ML.srgb("#7a766e"), g.add(0.76, g.mul(g.noise(p, 0.9, 4.0, 0.55), 0.42)))
    band = g.wave(p, 1.4, 5.0, 2.0, "Z", "SIN")
    base = g.cmix(base, ML.srgb("#5c5853"), g.mul(g.ss(0.55, 0.9, band), 0.45))
    sky = g.ss(0.25, 0.8, g.up())
    base = g.cmix(base, ML.srgb("#a59d74"), g.mul(g.ss(0.6, 0.7, g.noise(p, 2.2, 3.0, 0.6)), g.mul(sky, 0.7)))
    base = g.cmix(base, ML.srgb("#a87442"), g.mul(g.ss(0.7, 0.76, g.noise(p, 4.0, 2.0, 0.5, w=None)), g.mul(sky, 0.5)))
    base = g.cmul(base, g.add(0.45, g.mul(g.ao(0.5, 6), 0.55)))
    if not own:
        return base
    g.set(color=base, rough=0.86, normal=g.bump(g.add(g.noise(p, 3.5, 4.0, 0.6), g.mul(band, 0.25)), 0.6, 0.05))
    return g.mat


def shrub_v2(name):
    """Gorse: dark olive spines, lighter where the bush faces out, a sprinkle of late yellow flowers."""
    g = ML.N(name)
    p = g.coords("Object")
    open_ = g.ss(0.45, 0.95, g.ao(0.6, 6))
    col = g.cmix(ML.srgb("#222a15"), ML.srgb("#4a5430"), open_)
    col = g.cmix(col, ML.srgb("#c9a83c"), g.mul(g.ss(0.77, 0.81, g.noise(p, 9.0, 2.0, 0.5)), g.mul(open_, 0.85)))
    g.set(color=col, rough=0.8, normal=g.bump(g.noise(p, 25.0, 2.0, 0.6), 0.7, 0.03))
    return g.mat


def hillside_v2(name, strata=False):
    """The hill: dry and green grass in drifts, heather patches, bare earth, rock in bands on the steep parts.
    strata=True (Q14): the Q12 sea view (rock from 0.62 to 0.86) showed rock faces on the bank, but up close the bank
    was all rock; the fix (0.42 to 0.62) left the bank all grass from the sea (the Q13 'lost rock faces', not the
    coarser mesh: both meshes have the same steep area). Now Q12's threshold, broken up: big patches move it a lot
    (rock sheets with grass tongues between them) and a weak, wide, distorted level banding a little (ledges; the
    first try's strong 1.8 m bands read as contour lines), so the bank is rock again from the sea and broken up
    close."""
    g = ML.N(name)
    p = g.coords("Object")
    if strata:
        patch = g.noise(p, 0.09, 3.0, 0.55)
        level = g.wave(p, 0.2, 9.0, 2.0, "Z", "SIN")
        upx = g.add(g.up(), g.add(g.mul(g.sub(patch, 0.5), 0.42), g.mul(g.sub(level, 0.5), 0.07)))
        flat = g.ss(0.62, 0.86, upx)
    else:
        flat = g.ss(0.42, 0.62, g.up())               # rock only past about 55 degrees (the bank was all "rock")
    grass = g.cmix(ML.srgb("#4f5b2c"), ML.srgb("#7a7346"), g.ss(0.4, 0.66, g.noise(p, 0.18, 3.0, 0.55)))
    grass = g.cmix(grass, ML.srgb("#56463f"), g.mul(g.ss(0.58, 0.7, g.noise(p, 0.33, 3.0, 0.6)), 0.75))
    grass = g.cmix(grass, ML.srgb("#6d5b44"), g.mul(g.ss(0.66, 0.74, g.noise(p, 0.9, 4.0, 0.6)), 0.55))
    grass = g.cmul(grass, g.add(0.78, g.mul(g.noise(p, 4.5, 3.0, 0.6), 0.36)))
    blades = g.noise(g.coords("Object", (1.0, 1.0, 0.25)), 38.0, 2.0, 0.7)        # blade-scale streaks up close
    grass = g.cmul(grass, g.add(0.72, g.mul(blades, 0.5)))
    grass = g.cmix(grass, ML.srgb("#9a8e5c"), g.mul(g.ss(0.66, 0.8, blades), 0.35))   # dry tips catching the sun
    rock = rock_v2(None, g)
    tuft = g.add(g.noise(p, 9.0, 3.0, 0.65), g.mul(blades, 0.6))
    g.set(color=g.cmix(rock, grass, flat), rough=0.93, normal=g.bump(g.add(g.mul(tuft, flat), g.noise(p, 2.0, 3.0, 0.6)), 0.75, 0.05))
    return g.mat


def sea_v2(name):
    """Coastal water: a long low swell from the south-west with chop on it, darker blue-green out in the harbor and
    lighter green-grey in the shallows by the quay and the rocks, and foam where the water meets something. The
    'meets something' comes from ambient occlusion on the water itself: within 1.5 m of a wall, rock, pile or hull
    the water is partly hidden from the sky, and there it froths (broken into lacy patches, densest at the contact).
    Shallows use the same trick over 7 m."""
    g = ML.N(name)
    p = g.coords("Object")
    sw = g.coords("Object", (0.22, 0.6, 1.0))                     # swell crests run along X (wind off the sea)
    h = g.add(g.mul(g.noise(sw, 1.0, 3.0, 0.5), 0.55), g.add(g.mul(g.noise(p, 1.7, 4.0, 0.55), 0.3), g.mul(g.noise(p, 7.0, 3.0, 0.5), 0.12)))
    near = g.sub(1.0, ao_all(g, 1.5, 8))
    shallow = g.ss(0.02, 0.45, g.sub(1.0, ao_all(g, 7.0, 6)))
    # 3 Dec evening, after the first preview (a black mirror, foam too soft): lighter water, softer reflections,
    # ripples that read from the quay, a lacy foam line at the contact and broken foam a little farther out
    lace = g.ss(0.46, 0.66, g.add(g.noise(p, 1.6, 5.0, 0.65), g.mul(g.noise(g.coords("Object", (1.0, 3.0, 1.0)), 0.9, 3.0, 0.5), 0.25)))
    far = g.sub(1.0, ao_all(g, 3.2, 6))
    foam = g.clamp(g.add(g.mul(g.ss(0.05, 0.4, near), g.add(0.35, g.mul(lace, 0.9))),
                         g.mul(g.ss(0.12, 0.4, far), g.mul(g.ss(0.6, 0.72, g.noise(p, 2.2, 4.0, 0.6)), 0.6))))
    deep = g.cmix(ML.srgb("#1b3236"), ML.srgb("#24403f"), g.noise(p, 0.05, 2.0, 0.5))
    col = g.cmix(deep, ML.srgb("#3b5b52"), g.mul(shallow, 0.85))
    col = g.cmix(col, ML.srgb("#d3d6cf"), g.mul(foam, 0.9))
    rough = g.add(0.075, g.add(g.mul(foam, 0.55), g.mul(g.noise(p, 0.3, 2.0, 0.5), 0.05)))
    g.set(color=col, rough=g.clamp(rough), metal=0.0, spec=0.5, normal=g.bump(g.sub(h, g.mul(foam, 0.25)), 0.6, 0.28))
    return g.mat


def sky_v2(scene, azimuth_deg=235.0, elevation_deg=16.0):
    """What the camera sees of the sky (not the light): the approved gradient with a warm haze band on the horizon,
    a glow round the low sun and a thin late-afternoon cloud layer, brighter and warmer towards the sun."""
    w = scene.world
    nt = w.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    light_bg = out.inputs["Surface"].links[0].from_node
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    sun = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))

    def math_(op, a, b=None):
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                nt.links.new(v, m.inputs[i])
        return m.outputs[0]
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    dot.inputs[1].default_value = sun
    glow = math_("POWER", math_("MAXIMUM", dot.outputs["Value"], 0.0), 18.0)
    halo = math_("POWER", math_("MAXIMUM", dot.outputs["Value"], 0.0), 4.0)
    z = sep.outputs[2]
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(math_("MAXIMUM", z, 0.0), ramp.inputs["Fac"])
    el_ = ramp.color_ramp.elements
    el_[0].position, el_[0].color = 0.0, ML.srgb("#e3c7a2")
    el_[1].position, el_[1].color = 0.55, ML.srgb("#4f74a0")
    e = el_.new(0.12)
    e.color = ML.srgb("#b9b0a4")
    # clouds: a layer seen in perspective (direction / height), thin near the horizon
    cz = math_("MAXIMUM", z, 0.04)
    cu = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(math_("DIVIDE", sep.outputs[0], cz), cu.inputs[0])
    nt.links.new(math_("DIVIDE", math_("MULTIPLY", sep.outputs[1], 2.2), cz), cu.inputs[1])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.55
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(cu.outputs[0], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.52, 0.72
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value, fade.inputs["From Max"].default_value = 0.03, 0.2
    nt.links.new(z, fade.inputs["Value"])
    cloud = math_("MULTIPLY", math_("MULTIPLY", mr.outputs["Result"], fade.outputs["Result"]), 0.75)
    ccol = nt.nodes.new("ShaderNodeMix")
    ccol.data_type = "RGBA"
    ccol.inputs[6].default_value = ML.srgb("#b8aea6")
    ccol.inputs[7].default_value = ML.srgb("#f4d6ae")
    nt.links.new(halo, ccol.inputs[0])
    sky = nt.nodes.new("ShaderNodeMix")
    sky.data_type = "RGBA"
    nt.links.new(cloud, sky.inputs[0])
    nt.links.new(ramp.outputs[0], sky.inputs[6])
    nt.links.new(ccol.outputs[2], sky.inputs[7])
    add = nt.nodes.new("ShaderNodeMix")
    add.data_type = "RGBA"
    add.blend_type = "ADD"
    nt.links.new(math_("ADD", math_("MULTIPLY", glow, 1.2), math_("MULTIPLY", halo, 0.18)), add.inputs[0])
    nt.links.new(sky.outputs[2], add.inputs[6])
    add.inputs[7].default_value = ML.srgb("#ffd7a0")
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.inputs["Strength"].default_value = 0.95
    nt.links.new(add.outputs[2], cam_bg.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(light_bg.outputs[0], mix.inputs[1])
    nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])

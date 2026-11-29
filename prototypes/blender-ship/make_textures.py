"""Tidewright ship: PBR textures made in Blender (Cycles), written to textures/.

blender -b --factory-startup --python make_textures.py -- [only=name,name] [size=1024]

Every tiling texture is built from shader nodes on a 1 x 1 plane seen from above and rendered as emission, so the
maps are exactly what the node graph says. Seamless tiling: every noise is 4D noise fed with a point on a torus
(cos/sin of u and of v), so the left edge meets the right edge and the top meets the bottom. Plank and plate
layouts use whole numbers of rows and joints per tile for the same reason.

Maps per set: *_albedo (sRGB colour), *_normal (OpenGL tangent space, +Y up, linear), *_rough (linear),
*_metal (linear, metals only). Roblox SurfaceAppearance takes these four directly.

Colours follow the art pack (art/TIDEWRIGHT_Art_Pack/04_Hulls, 03_Sails) and the crimson ship painting: dark tarred
oak, worn paint, brass, iron, manila and tarred rope, heavy canvas. Nothing glossy or glowing.
"""
import bpy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")
ART = os.path.normpath(os.path.join(HERE, "..", "..", "art", "TIDEWRIGHT_Art_Pack"))
os.makedirs(OUT, exist_ok=True)
ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
ONLY = set(ARGS["only"].split(",")) if "only" in ARGS else None
SIZE = int(ARGS.get("size", 1024))
TAU = 2 * math.pi


def srgb(h):
    """'#rrggbb' -> linear RGBA (shader colours are linear)."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 12
scene.cycles.use_denoising = False
scene.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
scene.render.resolution_x = SIZE
scene.render.resolution_y = SIZE
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_depth = '8'
scene.render.film_transparent = False
world = bpy.data.worlds.new("Black")
world.color = (0, 0, 0)
scene.world = world
me = bpy.data.meshes.new("Swatch")
# The swatch reaches a little past the frame (UVs -E..1+E) so the edge pixels are filtered from real texture, not
# from the black background; every pattern wraps (fract of the UVs), so what lies past the edge is the other side.
E = 0.03
me.from_pydata([(-0.5 - E, -0.5 - E, 0), (0.5 + E, -0.5 - E, 0), (0.5 + E, 0.5 + E, 0), (-0.5 - E, 0.5 + E, 0)], [], [(0, 1, 2, 3)])
me.uv_layers.new(name="UVMap")
me.uv_layers[0].data.foreach_set("uv", [-E, -E, 1 + E, -E, 1 + E, 1 + E, -E, 1 + E])
plane = bpy.data.objects.new("Swatch", me)
scene.collection.objects.link(plane)
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 1.0
cam = bpy.data.objects.new("Cam", cam_data)
cam.location = (0, 0, 5)
scene.collection.objects.link(cam)
scene.camera = cam


class Graph:
    """A tiny node-building helper. Values are sockets or plain numbers."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        try:
            self.mat.use_nodes = True
        except Exception:
            pass
        self.nt = self.mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self.emit = self.nt.nodes.new("ShaderNodeEmission")
        self.nt.links.new(self.emit.outputs[0], self.out.inputs["Surface"])
        tc = self.nt.nodes.new("ShaderNodeTexCoord")
        sep = self.nt.nodes.new("ShaderNodeSeparateXYZ")
        self.nt.links.new(tc.outputs["UV"], sep.inputs[0])
        self.u, self.v = self.fract(sep.outputs[0]), self.fract(sep.outputs[1])

    def _in(self, sock, val):
        if isinstance(val, (int, float)):
            sock.default_value = val
        elif isinstance(val, tuple):
            sock.default_value = val
        else:
            self.nt.links.new(val, sock)

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        self._in(n.inputs[0], a)
        if b is not None:
            self._in(n.inputs[1], b)
        if c is not None:
            self._in(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b):
        return self.m('ADD', a, b)

    def sub(self, a, b):
        return self.m('SUBTRACT', a, b)

    def mul(self, a, b):
        return self.m('MULTIPLY', a, b)

    def fract(self, a):
        return self.m('FRACT', a)

    def floor(self, a):
        return self.m('FLOOR', a)

    def ss(self, e0, e1, x):
        """smoothstep(e0, e1, x); e0 > e1 gives the falling version."""
        if e0 < e1:
            return self._smooth(e0, e1, x)
        return self.sub(1.0, self._smooth(e1, e0, x))

    def _smooth(self, e0, e1, x):
        n = self.nt.nodes.new("ShaderNodeMapRange")
        n.interpolation_type = 'SMOOTHSTEP'
        n.clamp = True
        self._in(n.inputs["Value"], x)
        n.inputs["From Min"].default_value = e0
        n.inputs["From Max"].default_value = e1
        return n.outputs["Result"]

    def mix(self, a, b, t):
        """lerp for floats."""
        return self.add(a, self.mul(self.sub(b, a), t))

    def noise(self, ku, kv, detail=4.0, rough=0.55, seed=0.0, x=None, y=None):
        """Seamless 4D noise, 0..1. ku/kv: features per tile along u/v. Optional x/y replace u/v."""
        x = x if x is not None else self.u
        y = y if y is not None else self.v
        ru, rv = ku / TAU, kv / TAU
        cu, su = self.m('COSINE', self.mul(x, TAU)), self.m('SINE', self.mul(x, TAU))
        cv, sv = self.m('COSINE', self.mul(y, TAU)), self.m('SINE', self.mul(y, TAU))
        comb = self.nt.nodes.new("ShaderNodeCombineXYZ")
        self._in(comb.inputs[0], self.add(self.mul(cu, ru), seed * 7.13))
        self._in(comb.inputs[1], self.mul(su, ru))
        self._in(comb.inputs[2], self.mul(cv, rv))
        n = self.nt.nodes.new("ShaderNodeTexNoise")
        n.noise_dimensions = '4D'
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        self.nt.links.new(comb.outputs[0], n.inputs["Vector"])
        self._in(n.inputs["W"], self.add(self.mul(sv, rv), seed * 3.71))
        return n.outputs["Fac"]

    def rnd(self, a, b=0.0):
        """A repeatable random 0..1 from one or two cell numbers."""
        comb = self.nt.nodes.new("ShaderNodeCombineXYZ")
        self._in(comb.inputs[0], a)
        self._in(comb.inputs[1], b)
        n = self.nt.nodes.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = '3D'
        self.nt.links.new(comb.outputs[0], n.inputs["Vector"])
        return n.outputs["Value"]

    def rgb(self, col):
        n = self.nt.nodes.new("ShaderNodeRGB")
        n.outputs[0].default_value = col
        return n.outputs[0]

    def cmix(self, a, b, t):
        """lerp for colours (a, b sockets or RGBA tuples)."""
        n = self.nt.nodes.new("ShaderNodeMix")
        n.data_type = 'RGBA'
        n.blend_type = 'MIX'
        self._in(n.inputs[0], t)
        self._in(n.inputs[6], a if not isinstance(a, tuple) else a)
        self._in(n.inputs[7], b if not isinstance(b, tuple) else b)
        return n.outputs[2]

    def cmul(self, a, f):
        n = self.nt.nodes.new("ShaderNodeMix")
        n.data_type = 'RGBA'
        n.blend_type = 'MULTIPLY'
        n.inputs[0].default_value = 1.0
        self._in(n.inputs[6], a)
        comb = self.nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            self._in(comb.inputs[i], f)
        self.nt.links.new(comb.outputs[0], n.inputs[7])
        return n.outputs[2]

    def image(self, path):
        n = self.nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path, check_existing=True)
        n.interpolation = 'Cubic'
        n.extension = 'EXTEND'
        tc = self.nt.nodes.new("ShaderNodeTexCoord")
        self.nt.links.new(tc.outputs["UV"], n.inputs["Vector"])
        return n.outputs["Color"]

    def image_soft(self, path, px=2.5, taps=3):
        """The picture averaged over a small square (px picture pixels): softens printed weave that would read
        as coarse burlap when one picture spans a 16 m sail, but keeps seams, stripes and emblems."""
        img = bpy.data.images.load(path, check_existing=True)
        step = px / max(img.size[0], 1)
        acc = None
        k = 0
        for i in range(taps):
            for j in range(taps):
                n = self.nt.nodes.new("ShaderNodeTexImage")
                n.image = img
                n.interpolation = 'Cubic'
                n.extension = 'EXTEND'
                tc = self.nt.nodes.new("ShaderNodeTexCoord")
                mp = self.nt.nodes.new("ShaderNodeMapping")
                mp.inputs["Location"].default_value = ((i - (taps - 1) / 2) * step, (j - (taps - 1) / 2) * step, 0)
                self.nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
                self.nt.links.new(mp.outputs[0], n.inputs["Vector"])
                acc = n.outputs["Color"] if acc is None else self.cmix(acc, n.outputs["Color"], 1.0 / (k + 1))
                k += 1
        return acc

    def bw(self, col):
        n = self.nt.nodes.new("ShaderNodeRGBToBW")
        self._in(n.inputs[0], col)
        return n.outputs[0]

    def normal_from(self, height, strength=1.0, distance=0.004):
        """Tangent-space normal colour from a height socket (the plane's X is U and Y is V)."""
        b = self.nt.nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = distance
        self._in(b.inputs["Height"], height)
        vm = self.nt.nodes.new("ShaderNodeVectorMath")
        vm.operation = 'MULTIPLY_ADD'
        self.nt.links.new(b.outputs["Normal"], vm.inputs[0])
        vm.inputs[1].default_value = (0.5, 0.5, 0.5)
        vm.inputs[2].default_value = (0.5, 0.5, 0.5)
        return vm.outputs[0]

    def grey(self, val):
        comb = self.nt.nodes.new("ShaderNodeCombineColor")
        for i in range(3):
            self._in(comb.inputs[i], val)
        return comb.outputs[0]

    def render(self, sock, name, data, aspect=1.0):
        self._in(self.emit.inputs["Color"], sock)
        self.emit.inputs["Strength"].default_value = 1.0
        plane.data.materials.clear()
        plane.data.materials.append(self.mat)
        scene.view_settings.view_transform = 'Raw' if data else 'Standard'
        scene.view_settings.look = 'None'
        # a 2:1 texture (the banner) squeezes the swatch into a 2:1 frame
        scene.render.resolution_y = int(SIZE / aspect)
        plane.scale = (1.0, 1.0 / aspect, 1.0)
        cam_data.ortho_scale = 1.0
        scene.render.filepath = os.path.join(OUT, name + ".png")
        bpy.ops.render.render(write_still=True)
        scene.render.resolution_y = SIZE
        plane.scale = (1.0, 1.0, 1.0)
        print("TEX", name)


def wanted(name):
    return ONLY is None or name in ONLY


# ------------------------------------------------------------------ planks (hull, trim, bottom, inner bulwark)
# One plank layout, many finishes. Tile = 4 m along the planks (U) x 4 m across (V).
PLANK_FINISHES = {
    # name: (base, base2, worn/under, grime, paint?, rough base)
    "tarred": ("#120d09", "#1c1510", "#43372a", "#070504", False, 0.78),
    "blacktar": ("#17120f", "#211a15", "#4a3c2e", "#0a0807", False, 0.70),
    "white": ("#c9c2b2", "#b9b2a1", "#4a3a2a", "#3a342c", True, 0.78),
    "green": ("#2c4a36", "#365a40", "#3e2f22", "#141c16", True, 0.70),
    "blue": ("#1d2f55", "#24386a", "#4a3a2a", "#0c1222", True, 0.66),
    "ember": ("#181513", "#221c18", "#6a2a16", "#0a0807", False, 0.86),
    "tar": ("#141210", "#1c1915", "#2c241c", "#080706", False, 0.88),
    "inner": ("#5e2a1c", "#6e3322", "#3a2a1c", "#1e100a", True, 0.74),
}


def planks(rows, joints, finish, name, nails=None, maps=("albedo", "normal", "rough")):
    g = Graph(name)
    vv = g.mul(g.v, rows)
    row = g.floor(vv)
    fv = g.fract(vv)
    off = g.rnd(row, 1.7)
    uu = g.fract(g.add(g.u, off))
    seg = g.floor(g.mul(uu, joints))
    fu = g.fract(g.mul(uu, joints))
    pid = g.rnd(row, g.add(seg, 11.0))
    # grooves between strakes and at the butts
    edge_v = g.m('MINIMUM', fv, g.sub(1.0, fv))
    edge_u = g.m('MINIMUM', fu, g.sub(1.0, fu))
    groove = g.m('MAXIMUM', g.ss(0.07, 0.0, edge_v), g.ss(0.012 * joints / 4.0, 0.0, edge_u))
    # grain: long streaks along the plank, shifted per plank
    grain = g.noise(5, rows * 9, 6.0, 0.6, seed=0.0, x=g.add(g.u, g.mul(pid, 0.37)))
    rings = g.noise(14, rows * 3, 3.0, 0.5, seed=4.0)
    cup = g.mul(g.m('POWER', g.sub(g.mul(fv, 2.0), 1.0), 2.0), 0.18)
    height = g.sub(g.add(g.sub(1.0, g.mul(groove, 0.9)), g.mul(grain, 0.22)), cup)
    # nails / treenails: pairs at every frame (6 per tile) and at the butts
    nail = None
    if nails:
        fr = g.fract(g.mul(g.u, 6.0))
        du = g.mul(g.sub(fr, 0.5), 4.0 / 6.0)
        dv1 = g.mul(g.sub(fv, 0.3), 4.0 / rows)
        dv2 = g.mul(g.sub(fv, 0.7), 4.0 / rows)
        d1 = g.m('SQRT', g.add(g.mul(du, du), g.mul(dv1, dv1)))
        d2 = g.m('SQRT', g.add(g.mul(du, du), g.mul(dv2, dv2)))
        nail = g.m('MAXIMUM', g.ss(0.016, 0.010, d1), g.ss(0.016, 0.010, d2))
        height = g.add(height, g.mul(nail, 0.12 if nails == "brass" else -0.06))
    base, base2, under, grime_c, paint, rough0 = PLANK_FINISHES[finish]
    tone = g.add(g.mul(pid, 0.6), g.mul(grain, 0.4))
    col = g.cmix(srgb(base), srgb(base2), tone)
    col = g.cmul(col, g.add(0.62, g.mul(grain, 0.7)))
    col = g.cmul(col, g.add(0.9, g.mul(rings, 0.2)))
    # the top edge of each strake catches the light and wears paler; the seam below it stays dark
    col = g.cmix(col, srgb(under), g.mul(g.ss(0.84, 0.97, fv), 0.22 if paint else 0.14))
    # vertical grime streaks running down the side, and dirt in the grooves
    streak = g.mul(g.noise(46, 2.2, 3.0, 0.5, seed=9.0), g.noise(7, 1.4, 2.0, 0.5, seed=13.0))
    grime = g.m('MAXIMUM', g.mul(g.ss(0.2, 0.5, streak), 0.55), g.mul(groove, 0.8))
    wear = g.ss(0.62, 0.78, g.noise(9, rows * 0.9, 5.0, 0.62, seed=21.0))
    if paint:
        # paint chipped and rubbed through to the dark wood underneath, most at the plank edges
        chip = g.m('MAXIMUM', wear, g.mul(g.ss(0.18, 0.0, edge_v), g.ss(0.55, 0.7, g.noise(30, rows * 2, 4.0, 0.6, seed=5.0))))
        col = g.cmix(col, g.cmul(g.cmix(srgb(under), srgb("#2a1e14"), grain), 0.9), g.mul(chip, 0.85))
    else:
        col = g.cmix(col, srgb(under), g.mul(wear, 0.22))
    col = g.cmix(col, srgb(grime_c), g.mul(grime, 0.85))
    if not paint:
        # weathering on bare tarred wood: a grey salt-and-sun bloom in patches, the odd plank dried paler where the
        # tar has gone, and dark tar runs below the seams
        bloom = g.ss(0.5, 0.78, g.noise(6, rows * 0.6, 4.0, 0.6, seed=31.0))
        col = g.cmix(col, srgb("#57524a"), g.mul(bloom, 0.15))
        dry = g.mul(g.ss(0.8, 0.9, pid), g.add(0.5, g.mul(grain, 0.5)))
        col = g.cmix(col, srgb("#3a3027"), g.mul(dry, 0.45))
        runs = g.mul(g.ss(0.62, 0.8, g.noise(70, 1.6, 2.0, 0.5, seed=37.0)), g.ss(1.0, 0.45, fv))
        col = g.cmix(col, srgb("#070504"), g.mul(runs, 0.6))
    if nails == "brass":
        col = g.cmix(col, srgb("#9a7a3a"), nail)
    elif nails:
        col = g.cmix(col, srgb("#3a2c20"), g.mul(nail, 0.6))
    rough = g.add(rough0, g.add(g.mul(grime, 0.08), g.mul(g.sub(grain, 0.5), 0.1)))
    if paint:
        rough = g.add(rough, g.mul(wear, 0.08))
    if nails == "brass":
        rough = g.mix(rough, 0.45, nail)
    if "albedo" in maps:
        g.render(col, name + "_albedo", False)
    if "normal" in maps:
        g.render(g.normal_from(height, 1.0, 0.0035), name + "_normal", True)
    if "rough" in maps:
        g.render(g.grey(rough), name + "_rough", True)


# ------------------------------------------------------------------ other materials
def deck():
    g = Graph("deck")
    rows, joints = 22, 1
    vv = g.mul(g.v, rows)
    row = g.floor(vv)
    fv = g.fract(vv)
    off = g.rnd(row, 3.3)
    uu = g.fract(g.add(g.u, off))
    fu = g.fract(g.mul(uu, joints))
    pid = g.rnd(row, 5.0)
    edge_v = g.m('MINIMUM', fv, g.sub(1.0, fv))
    edge_u = g.m('MINIMUM', fu, g.sub(1.0, fu))
    caulk = g.m('MAXIMUM', g.ss(0.06, 0.02, edge_v), g.ss(0.004, 0.0015, edge_u))
    grain = g.noise(4, rows * 10, 6.0, 0.6, x=g.add(g.u, g.mul(pid, 0.41)))
    plug_fr = g.fract(g.mul(g.u, 7.0))
    du = g.mul(g.sub(plug_fr, 0.5), 4.0 / 7.0)
    dv = g.mul(g.sub(fv, 0.5), 4.0 / rows)
    plug = g.ss(0.014, 0.009, g.m('SQRT', g.add(g.mul(du, du), g.mul(dv, dv))))
    height = g.add(g.sub(1.0, g.mul(caulk, 0.8)), g.mul(grain, 0.15))
    col = g.cmix(srgb("#7d6a52"), srgb("#8f7b61"), g.add(g.mul(pid, 0.7), g.mul(grain, 0.3)))
    col = g.cmul(col, g.add(0.82, g.mul(grain, 0.3)))
    stain = g.ss(0.55, 0.75, g.noise(5, 5, 4.0, 0.6, seed=8.0))
    col = g.cmix(col, srgb("#4a3c2c"), g.mul(stain, 0.45))
    col = g.cmix(col, srgb("#9a8a70"), g.mul(plug, 0.5))
    col = g.cmix(col, srgb("#14100c"), caulk)
    rough = g.add(0.8, g.mul(g.sub(grain, 0.5), 0.1))
    g.render(col, "deck_albedo", False)
    g.render(g.normal_from(height, 1.0, 0.003), "deck_normal", True)
    g.render(g.grey(rough), "deck_rough", True)


SPAR_FINISHES = {"wood": ("#4e3d2c", "#625040", 0.66), "dark": ("#161412", "#22201c", 0.68), "fitting": ("#4a3826", "#5a4430", 0.72)}


def spar():
    """Round timber: grain along U, fine checks (cracks) along the grain. Tile 2 m x 2 m."""
    g = Graph("spar")
    grain = g.noise(3, 70, 6.0, 0.6)
    fine = g.noise(8, 160, 3.0, 0.5, seed=2.0)
    checks = g.ss(0.70, 0.76, g.noise(2.5, 40, 2.0, 0.4, seed=6.0))
    knots = g.ss(0.80, 0.86, g.noise(4, 4, 2.0, 0.5, seed=11.0))
    height = g.sub(g.add(0.6, g.mul(grain, 0.25)), g.add(g.mul(checks, 0.45), g.mul(knots, 0.2)))
    g.render(g.normal_from(height, 0.9, 0.003), "spar_normal", True)
    for fin, (a, b, r0) in SPAR_FINISHES.items():
        if not wanted("spar_" + fin) and ONLY is not None and "spar" not in ONLY:
            continue
        col = g.cmix(srgb(a), srgb(b), grain)
        col = g.cmul(col, g.add(0.85, g.mul(fine, 0.25)))
        col = g.cmix(col, srgb("#2a1c10" if fin != "dark" else "#3a3228"), g.mul(g.m('MAXIMUM', checks, knots), 0.7))
        if fin == "dark":
            wear = g.ss(0.66, 0.8, g.noise(6, 20, 4.0, 0.6, seed=17.0))
            col = g.cmix(col, srgb("#5a4632"), g.mul(wear, 0.6))
        g.render(col, "spar_%s_albedo" % fin, False)
        g.render(g.grey(g.add(r0, g.mul(g.sub(fine, 0.5), 0.12))), "spar_%s_rough" % fin, True)


def rope():
    """Laid rope: three strands twisting along U. Tile 0.5 m along x 0.5 m round (tubes map V round the rope)."""
    g = Graph("rope")
    twist = g.fract(g.add(g.mul(g.u, 18.0), g.mul(g.v, 18.0)))
    strand = g.m('SINE', g.mul(twist, math.pi))
    fibre = g.noise(60, 200, 3.0, 0.5)
    height = g.add(g.mul(strand, 0.8), g.mul(fibre, 0.2))
    g.render(g.normal_from(height, 1.0, 0.004), "rope_normal", True)
    g.render(g.grey(g.add(0.82, g.mul(g.sub(fibre, 0.5), 0.1))), "rope_rough", True)
    for fin, (a, b) in {"standing": ("#1a1612", "#2a241c"), "running": ("#5e4c36", "#766046")}.items():
        col = g.cmix(srgb(a), srgb(b), g.add(g.mul(strand, 0.6), g.mul(fibre, 0.4)))
        col = g.cmul(col, g.add(0.7, g.mul(strand, 0.35)))
        g.render(col, "rope_%s_albedo" % fin, False)


def metal(name, base, dark, rust, rough0, metal0, rustiness):
    """Iron, brass, copper fittings: worn metal with patina or rust in the low spots. Tile 1 m."""
    g = Graph(name)
    n1 = g.noise(10, 10, 6.0, 0.62)
    n2 = g.noise(40, 40, 4.0, 0.55, seed=3.0)
    pits = g.ss(0.66, 0.72, g.noise(60, 60, 2.0, 0.5, seed=5.0))
    rmask = g.ss(1.0 - rustiness, 1.0 - rustiness + 0.18, g.add(g.mul(n1, 0.7), g.mul(n2, 0.3)))
    height = g.sub(g.add(0.6, g.mul(n2, 0.1)), g.add(g.mul(pits, 0.3), g.mul(rmask, -0.08)))
    col = g.cmix(srgb(base), srgb(dark), g.mul(n1, 0.7))
    col = g.cmix(col, srgb(rust), rmask)
    col = g.cmix(col, srgb(dark), g.mul(pits, 0.6))
    g.render(col, name + "_albedo", False)
    g.render(g.normal_from(height, 0.7, 0.002), name + "_normal", True)
    g.render(g.grey(g.mix(g.add(rough0, g.mul(g.sub(n2, 0.5), 0.12)), 0.85, rmask)), name + "_rough", True)
    g.render(g.grey(g.mix(metal0, 0.0, rmask)), name + "_metal", True)


def copper_plates():
    """Copper sheathing below the waterline (the Copper Bottom hull): overlapping plates with nail rows and
    verdigris. Tile 4 m x 4 m: 12 rows of plates, 3 plates per row."""
    g = Graph("copper")
    rows, joints = 12, 3
    vv = g.mul(g.v, rows)
    row = g.floor(vv)
    fv = g.fract(vv)
    off = g.mul(g.m('MODULO', row, 2.0), 0.5 / joints)
    uu = g.fract(g.add(g.u, off))
    fu = g.fract(g.mul(uu, joints))
    pid = g.rnd(row, g.floor(g.mul(uu, joints)))
    lap = g.ss(0.04, 0.0, fv)
    butt = g.ss(0.012, 0.0, g.m('MINIMUM', fu, g.sub(1.0, fu)))
    nrow = g.m('MAXIMUM', g.ss(0.1, 0.07, g.m('ABSOLUTE', g.sub(fv, 0.06))), g.ss(0.1, 0.07, g.m('ABSOLUTE', g.sub(fv, 0.94))))
    dots = g.ss(0.35, 0.2, g.m('ABSOLUTE', g.sub(g.fract(g.mul(g.u, 3 * 22.0)), 0.5)))
    nails = g.mul(nrow, dots)
    dent = g.noise(16, 16, 4.0, 0.6, seed=2.0)
    height = g.add(g.sub(g.add(0.6, g.mul(fv, 0.08)), g.mul(g.m('MAXIMUM', lap, butt), 0.5)), g.add(g.mul(nails, 0.1), g.mul(dent, 0.08)))
    fine = g.noise(28, 28, 5.0, 0.6, seed=6.0)
    patina = g.mul(g.ss(0.45, 0.7, g.add(g.mul(g.noise(9, 9, 6.0, 0.62, seed=4.0), 0.6), g.add(g.mul(fine, 0.25), g.mul(pid, 0.15)))), 0.85)
    col = g.cmix(srgb("#6a4026"), srgb("#8a5634"), g.add(g.mul(pid, 0.5), g.mul(dent, 0.5)))
    col = g.cmul(col, g.add(0.8, g.mul(fine, 0.35)))
    col = g.cmix(col, g.cmix(srgb("#3e5e4e"), srgb("#5a7a66"), fine), patina)
    col = g.cmix(col, srgb("#2a2a20"), g.mul(g.m('MAXIMUM', lap, butt), 0.6))
    g.render(col, "copper_albedo", False)
    g.render(g.normal_from(height, 1.0, 0.003), "copper_normal", True)
    g.render(g.grey(g.mix(0.42, 0.8, patina)), "copper_rough", True)
    g.render(g.grey(g.mix(0.9, 0.0, patina)), "copper_metal", True)


def cloth(name, base="#d8d2c4"):
    """Plain woven cloth (captain pennant, to be tinted in Roblox; flag fabric). UV 0..1 per piece."""
    g = Graph(name)
    wu = g.m('SINE', g.mul(g.u, TAU * 180))
    wv = g.m('SINE', g.mul(g.v, TAU * 90))
    weave = g.mul(g.add(g.mul(wu, wv), 1.0), 0.5)
    folds = g.noise(3, 2, 3.0, 0.5, seed=1.0)
    height = g.add(g.mul(weave, 0.25), g.mul(folds, 0.6))
    col = g.cmul(g.rgb(srgb(base)), g.add(0.88, g.add(g.mul(weave, 0.08), g.mul(folds, 0.08))))
    g.render(col, name + "_albedo", False)
    g.render(g.normal_from(height, 0.6, 0.004), name + "_normal", True)
    g.render(g.grey(g.add(0.86, g.mul(weave, 0.06))), name + "_rough", True)


SAILS = {"plain": "plain_canvas_texture", "crimson": "crimson_canvas_texture", "striped": "striped_storm_texture",
         "night": "night_sails_texture", "charter": "charter_sails_texture", "gull": "gull_sails_texture"}
# A dye correction per design: (colour to move towards, how far). The art pack's crimson cloth is a pure saturated
# red (about rgb 109,12,14); the canonical painting's sails are a deeper, duller burgundy (about rgb 100,40,42), so
# the crimson is moved most of the way there. The others keep their painted colours.
SAIL_DYE = {"crimson": ("#6c2630", 0.72)}
PANELS = 12   # cloths (vertical panels) across one sail


def sails():
    """Sail cloth for the six sail cosmetics. The colour and design come from the art pack's flat cloth pictures
    (one picture spans one sail); Blender adds weather (darker at the foot and clews, sun-faded head), and the
    normal map is made from the picture's own seams and weave plus a finer woven grain."""
    for key, fname in SAILS.items():
        if ONLY is not None and ("sail_" + key) not in ONLY and "sails" not in ONLY:
            continue
        g = Graph("sail_" + key)
        art = g.image_soft(os.path.join(ART, "03_Sails", "Flat_Cloth", fname + ".png"), px=3.0, taps=3)
        lum = g.bw(g.image_soft(os.path.join(ART, "03_Sails", "Flat_Cloth", fname + ".png"), px=5.0, taps=3))
        foot = g.ss(0.35, 0.0, g.v)
        clew = g.mul(g.ss(0.3, 0.0, g.v), g.ss(0.75, 1.0, g.m('ABSOLUTE', g.sub(g.mul(g.u, 2.0), 1.0))))
        blot = g.ss(0.55, 0.8, g.noise(4, 4, 4.0, 0.6, seed=3.0))
        grime = g.m('MAXIMUM', g.mul(foot, 0.22), g.add(g.mul(clew, 0.3), g.mul(blot, 0.1)))
        col = art
        if key in SAIL_DYE:
            col = g.cmix(col, srgb(SAIL_DYE[key][0]), SAIL_DYE[key][1])
        # the sail is sewn from vertical cloths: each one takes the dye a little differently, with a doubled seam
        # between them; sun fades the cloth in broad patches; a reef band (a doubled strip with reef points) crosses
        # it 38% down; the edges are doubled (tabling); rain streaks run down from the head
        pu = g.mul(g.u, PANELS)
        pid = g.rnd(g.floor(pu), 5.0)
        pf = g.fract(pu)
        seam = g.ss(0.05, 0.015, g.m('MINIMUM', pf, g.sub(1.0, pf)))
        stitch = g.mul(g.ss(0.09, 0.06, g.m('ABSOLUTE', g.sub(g.m('MINIMUM', pf, g.sub(1.0, pf)), 0.075))),
                       g.ss(0.5, 0.3, g.m('ABSOLUTE', g.sub(g.fract(g.mul(g.v, 90.0)), 0.5))))
        col = g.cmul(col, g.add(0.91, g.mul(pid, 0.17)))
        fade = g.ss(0.45, 0.8, g.noise(3, 3, 4.0, 0.6, seed=11.0))
        col = g.cmix(col, g.cmul(g.cmix(col, srgb("#b9a58c"), 0.5), 1.12), g.mul(fade, 0.22))
        band = g.ss(0.022, 0.016, g.m('ABSOLUTE', g.sub(g.v, 0.62)))
        points = g.mul(g.mul(g.ss(0.62, 0.615, g.v), g.ss(0.565, 0.575, g.v)),
                       g.ss(0.06, 0.03, g.m('ABSOLUTE', g.sub(g.fract(g.add(pu, 0.5)), 0.5))))
        edge = g.m('MINIMUM', g.m('MINIMUM', g.u, g.sub(1.0, g.u)), g.m('MINIMUM', g.v, g.sub(1.0, g.v)))
        tabling = g.ss(0.03, 0.02, edge)
        streak = g.mul(g.ss(0.55, 0.75, g.noise(40, 1.5, 2.0, 0.5, seed=19.0)), g.ss(0.2, 0.9, g.v))
        col = g.cmul(col, g.sub(1.0, g.add(g.add(g.mul(seam, 0.16), g.mul(stitch, 0.09)),
                                           g.add(g.mul(band, 0.14), g.add(g.mul(points, 0.4), g.mul(tabling, 0.16))))))
        col = g.cmul(col, g.sub(1.0, g.mul(streak, 0.14)))
        col = g.cmix(col, srgb("#2a2019"), grime)
        g.render(col, "sail_%s_albedo" % key, False)
        # normal map: the art's own cloth relief, the sewn seams and reef band standing proud, soft creases
        crease = g.noise(5, 3, 3.0, 0.5, seed=7.0)
        height = g.add(g.add(g.mul(lum, 1.2), g.mul(crease, 0.5)),
                       g.add(g.mul(seam, 0.5), g.add(g.mul(band, 0.4), g.mul(tabling, 0.4))))
        g.render(g.normal_from(height, 1.0, 0.006), "sail_%s_normal" % key, True)
    if ONLY is None or "sails" in ONLY or "sail_rough" in ONLY:
        g = Graph("sail_rough")
        g.render(g.grey(g.add(0.86, g.mul(g.noise(6, 6, 3.0, 0.5), 0.08))), "sail_rough", True)


def banner():
    g = Graph("banner_plain")
    art = g.image(os.path.join(ART, "07_Banners", "Flat_Patterns", "plain_pennant_pattern.png"))
    g.render(art, "banner_plain_albedo", False, aspect=2.0)


def flat(name, col, rough, metal=None):
    g = Graph(name)
    g.render(g.rgb(srgb(col)), name + "_albedo", False)
    g.render(g.grey(rough), name + "_rough", True)
    if metal is not None:
        g.render(g.grey(metal), name + "_metal", True)


# ------------------------------------------------------------------ run
JOBS = [
    ("planks_tarred", lambda: planks(16, 1, "tarred", "planks_tarred", nails="tree")),
    ("planks_white", lambda: planks(16, 1, "white", "planks_white", nails="tree", maps=("albedo", "rough"))),
    ("planks_green", lambda: planks(16, 1, "green", "planks_green", nails="tree", maps=("albedo", "rough"))),
    ("planks_blue", lambda: planks(16, 1, "blue", "planks_blue", nails="brass", maps=("albedo", "rough", "normal"))),
    ("planks_ember", lambda: planks(16, 1, "ember", "planks_ember", nails="tree", maps=("albedo", "rough"))),
    ("planks_tar", lambda: planks(16, 1, "tar", "planks_tar", nails="tree", maps=("albedo", "rough"))),
    ("planks_inner", lambda: planks(16, 1, "inner", "planks_inner", nails="tree", maps=("albedo", "rough"))),
    ("trim_tarred", lambda: planks(4, 1, "blacktar", "trim_tarred", maps=("albedo", "rough", "normal"))),
    ("trim_white", lambda: planks(4, 1, "white", "trim_white", maps=("albedo", "rough"))),
    ("trim_green", lambda: planks(4, 1, "green", "trim_green", maps=("albedo", "rough"))),
    ("trim_blue", lambda: planks(4, 1, "blue", "trim_blue", maps=("albedo", "rough"))),
    ("trim_ember", lambda: planks(4, 1, "inner", "trim_ember", maps=("albedo", "rough"))),
    ("deck", deck),
    ("spar", spar),
    ("rope", rope),
    ("iron", lambda: metal("iron", "#2a2826", "#141312", "#5a3418", 0.62, 0.85, 0.32)),
    ("brass", lambda: metal("brass", "#a07c3c", "#5e4620", "#3e5a44", 0.42, 1.0, 0.22)),
    ("copper", copper_plates),
    ("captain", lambda: cloth("captain", "#dcd8d0")),
    ("sails", sails),
    ("banner", banner),
    ("glass", lambda: flat("glass", "#0e1214", 0.2)),
    ("lantern_glass", lambda: flat("lantern_glass", "#c8a060", 0.3)),
    ("deadeye", lambda: flat("deadeye", "#2a1e14", 0.7)),
]
for key, job in JOBS:
    if ONLY is None or key in ONLY:
        job()
print("TEXTURES DONE", OUT)

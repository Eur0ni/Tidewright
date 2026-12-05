"""Tidewright material library (Blender 5.x, Cycles). One source for every Stage B material: lanterns, banners and
the harbor use the same recipes, so a metal, a stone or a timber looks the same on every asset.

Recipes are procedural node graphs in metres (object or world coordinates), with the local weathering that sells
age: crevices (Ambient Occlusion), worn edges (Bevel), surfaces facing up or down (normal), height above the ground.
For Roblox they are baked to texture sets (see bake_maps) or replaced by the ship's shared tiling sets; see each
asset's README for which.

Colours follow the art pack and the approved ship (prototypes/blender-ship/make_textures.py): brass #a07c3c with
dark #5e4620 and patina #3e5a44, iron #2a2826 with rust #5a3418. Nothing glossy or new-looking: these are working
fittings on a sailing ship and a lived-in harbor.
"""
import bpy, math, os

# Ray budget of the AO and Bevel masks (crevices, worn edges). None = each recipe's own count (game bakes, final
# material renders). An integer caps every mask node at that many rays: for previews only, set through the environment
# variable TIDEWRIGHT_MASK_SAMPLES (blendrun jobs can pass it); measured on the harbor house before use.
MASK_SAMPLES = int(os.environ["TIDEWRIGHT_MASK_SAMPLES"]) if os.environ.get("TIDEWRIGHT_MASK_SAMPLES") else None


def srgb(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)


class N:
    """A small node-graph builder for one material. Values are sockets, numbers or RGBA tuples."""

    def __init__(self, name, reuse=False):
        if reuse and name in bpy.data.materials:
            self.mat = bpy.data.materials[name]
        else:
            self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        for n in list(self.nt.nodes):
            self.nt.nodes.remove(n)
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")
        self.bsdf = self.nt.nodes.new("ShaderNodeBsdfPrincipled")
        self.nt.links.new(self.bsdf.outputs[0], self.out.inputs["Surface"])
        self._tc = None
        self._geo = None

    # plumbing
    def put(self, sock, val):
        if isinstance(val, (int, float)):
            sock.default_value = val
        elif isinstance(val, tuple):
            sock.default_value = val
        else:
            self.nt.links.new(val, sock)

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def m(self, op, a, b=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        return n.outputs[0]

    def add(self, a, b):
        return self.m("ADD", a, b)

    def sub(self, a, b):
        return self.m("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.m("MULTIPLY", a, b)

    def clamp(self, a):
        return self.m("ADD", a, 0.0, clamp=True)

    def ss(self, e0, e1, x):
        """smoothstep; e0 > e1 gives the falling edge."""
        lo, hi = (e0, e1) if e0 < e1 else (e1, e0)
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.put(n.inputs["Value"], x)
        n.inputs["From Min"].default_value = lo
        n.inputs["From Max"].default_value = hi
        r = n.outputs["Result"]
        return r if e0 < e1 else self.sub(1.0, r)

    def mix(self, a, b, t):
        return self.add(a, self.mul(self.sub(b, a), t))

    def cmix(self, a, b, t, blend="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(n.inputs[0], t)
        self.put(n.inputs[6], a)
        self.put(n.inputs[7], b)
        return n.outputs[2]

    def cmul(self, a, f):
        return self.cmix(a, self.grey(f), 1.0, "MULTIPLY")

    def grey(self, v):
        n = self.node("ShaderNodeCombineColor")
        for i in range(3):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    # inputs
    def tc(self):
        if self._tc is None:
            self._tc = self.node("ShaderNodeTexCoord")
        return self._tc

    def geo(self):
        if self._geo is None:
            self._geo = self.node("ShaderNodeNewGeometry")
        return self._geo

    def coords(self, space="Object", scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        mp = self.node("ShaderNodeMapping")
        self.nt.links.new(self.tc().outputs[space], mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = scale
        mp.inputs["Rotation"].default_value = rot
        mp.inputs["Location"].default_value = loc
        return mp.outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, dist=0.0, w=None):
        n = self.node("ShaderNodeTexNoise")
        if w is not None:
            n.noise_dimensions = "4D"
            n.inputs["W"].default_value = w
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = dist
        self.put(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def voronoi(self, vec, scale, feature="F1", rand=1.0, out="Distance"):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rand
        self.put(n.inputs["Vector"], vec)
        return n.outputs[out]

    def wave(self, vec, scale, dist, detail=2.0, direction="X", profile="SIN"):
        n = self.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=direction, wave_profile=profile)
        n.inputs["Scale"].default_value = scale
        n.inputs["Distortion"].default_value = dist
        n.inputs["Detail"].default_value = detail
        self.put(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def ao(self, distance, samples=8, inside=False):
        """1 = open, 0 = deep crevice (Cycles)."""
        if MASK_SAMPLES:
            samples = min(samples, MASK_SAMPLES)
        n = self.node("ShaderNodeAmbientOcclusion", samples=samples, only_local=True, inside=inside)
        n.inputs["Distance"].default_value = distance
        return n.outputs["AO"]

    def edge(self, radius, lo=0.985, hi=0.9):
        """0 on flat surfaces, 1 on worn convex edges and corners (Bevel normal against the true normal)."""
        b = self.node("ShaderNodeBevel", samples=min(4, MASK_SAMPLES) if MASK_SAMPLES else 4)
        b.inputs["Radius"].default_value = radius
        d = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.nt.links.new(b.outputs[0], d.inputs[0])
        self.nt.links.new(self.geo().outputs["Normal"], d.inputs[1])
        return self.ss(lo, hi, d.outputs["Value"])

    def up(self):
        """World normal's Z: 1 facing the sky, -1 facing down."""
        s = self.node("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.geo().outputs["Normal"], s.inputs[0])
        return s.outputs[2]

    def zpos(self, space="Object"):
        s = self.node("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.tc().outputs[space], s.inputs[0])
        return s.outputs[2]

    def bump(self, height, strength, distance=0.002, normal=None):
        b = self.node("ShaderNodeBump")
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = distance
        self.put(b.inputs["Height"], height)
        if normal is not None:
            self.nt.links.new(normal, b.inputs["Normal"])
        return b.outputs["Normal"]

    def scratches(self, vec, scale, amount):
        """Fine directional scratches: two crossing sets of thin distorted bands. Returns 0..1 (1 = in a scratch)."""
        acc = None
        for i, (d, r) in enumerate((("X", (0.3, 0.5, 0.2)), ("Y", (1.1, 0.2, 0.9)))):
            mp = self.node("ShaderNodeMapping")
            self.put(mp.inputs["Vector"], vec)
            mp.inputs["Rotation"].default_value = r
            w = self.wave(mp.outputs[0], scale * (1 + 0.37 * i), 6.0 + 3 * i, 3.0, d, "SAW")
            line = self.ss(0.975, 0.995, w)
            gate = self.ss(0.55, 0.7, self.noise(vec, scale * 0.08, 2.0, 0.5))
            s = self.mul(line, gate)
            acc = s if acc is None else self.m("MAXIMUM", acc, s)
        return self.mul(acc, amount)

    def set(self, **kw):
        names = {"color": "Base Color", "metal": "Metallic", "rough": "Roughness", "normal": "Normal",
                 "ior": "IOR", "transmission": "Transmission Weight", "alpha": "Alpha", "spec": "Specular IOR Level",
                 "emit": "Emission Color", "emit_strength": "Emission Strength", "coat": "Coat Weight",
                 "sheen": "Sheen Weight", "subsurface": "Subsurface Weight"}
        for k, v in kw.items():
            self.put(self.bsdf.inputs[names[k]], v)
        return self


# ------------------------------------------------------------------ metals
METALS = {
    # name: base, dark tarnish, polished, patina/rust, roughness, metallic, patina amount, rust (dielectric) mode
    "aged_brass":      ("#8a6a36", "#4a3619", "#c29c56", "#4f7a62", 0.50, 1.0, 0.75, False),
    "polished_brass":  ("#9c7a3e", "#5a4420", "#cca862", "#557c64", 0.44, 1.0, 0.5, False),
    "bronze":          ("#6a4e2c", "#332413", "#9c7a46", "#477a5e", 0.54, 1.0, 1.0, False),
    "tarnished_copper": ("#7e4a2e", "#3e2216", "#b4744a", "#4a7a66", 0.52, 1.0, 0.85, False),
    "pewter":          ("#7e7e7a", "#454543", "#aeaea8", "#5e625a", 0.50, 1.0, 0.35, False),   # v1 Moonlight (read as clean steel)
    "aged_pewter":     ("#6c6b65", "#3a3935", "#b8b7ae", "#3f413e", 0.52, 1.0, 0.75, False),   # dark oxide film in the joints
    "worn_iron":       ("#2a2826", "#141312", "#5c5a56", "#5a3418", 0.64, 0.85, 0.5, True),
    "storm_iron":      ("#26292a", "#121414", "#585c5c", "#3a2416", 0.68, 0.8, 0.55, True),   # dark rust: not copper-like
}


# Extras per metal, used only with weathering="v2": film = how much the tarnish film dulls the metal (less metallic,
# rougher), rough_var = roughness spread from tarnish (v1: 0.14), salt = pale salt and oxide bloom on tops open to the sky,
# cloud = extra hand-sized tarnish clouds (reads on thin parts, where the 30 cm clouds do not), grime = crevice
# darkening (v1: 0.45).
METAL_AGE = {
    "aged_pewter": dict(film=0.3, rough_var=0.24, salt=0.3, cloud=0.4, grime=0.6),
}


def metal(name, kind, scale=1.0, patina=None, weathering="v1"):
    """Worn metal at real size (object coordinates in metres): layered tarnish (three scales), rain streaks, fine
    scratches, oxidation (verdigris or rust) collecting in joints, round rivets and on surfaces that hold water,
    and bright worn metal on the edges where hands and ropes rub. Nothing new or shiny.

    weathering="v2" (3 Dec, first used on Brass and Moonlight) corrects where the weather lands:
    - rain streaks only on walls that are open to the sky. v1 also ran its tall streak noise over flat tops, where it
      turns into 5 cm spots: the blotchy Brass floor, which sits inside the glass where no rain reaches;
    - tops open to the sky collect broad soft water stains instead;
    - sheltered surfaces (behind the glass, under the roof) get a little soot and heat tarnish instead of verdigris;
    - crevices reach 3 cm instead of 6 (v1 drew a wide green halo round the oil fount);
    - plus the metal's METAL_AGE extras.
    v1 stays the default, so the lanterns already baked keep matching their reviewed pictures."""
    base, dark, polished, ox, rough, metallic, amt, rusty = METALS[kind]
    amt = amt if patina is None else patina
    v2 = weathering == "v2"
    age = METAL_AGE.get(kind, {}) if v2 else {}
    g = N(name)
    p = g.coords("Object", (scale,) * 3)
    broad = g.noise(p, 3.0, 5.0, 0.6)
    mid = g.noise(p, 9.0, 4.0, 0.6)
    mott = g.noise(p, 34.0, 4.0, 0.55)
    tarn = g.ss(0.38, 0.68, g.add(g.add(g.mul(broad, 0.5), g.mul(mid, 0.35)), g.mul(mott, 0.15)))
    streak = g.ss(0.5, 0.78, g.noise(g.coords("Object", (20 * scale, 20 * scale, 1.6 * scale)), 1.0, 3.0, 0.55))
    scr = g.scratches(p, 9.0, 1.0)
    cav = g.sub(1.0, g.ao(0.03 if v2 else 0.06, 4))  # 0 open .. 1 deep
    edge = g.edge(0.005, 0.99, 0.9)
    upf = g.ss(0.35, 0.9, g.up())                    # tops that hold salt water
    if v2:
        sky = g.ss(0.35, 0.8, g.ao(0.8, 8))           # 1 open to rain, 0 behind the glass or under the roof
        wall = g.ss(0.85, 0.5, g.m("ABSOLUTE", g.up()))   # 1 on walls, 0 on flat tops and floors
        streak = g.mul(g.mul(streak, wall), sky)
        pool = g.ss(0.35, 0.75, g.noise(p, 2.2, 3.0, 0.5))  # broad, soft stains where water stands
        upf = g.mul(g.mul(upf, sky), g.add(0.35, g.mul(pool, 0.65)))
    ox_mask = g.add(g.mul(g.ss(0.1, 0.45, cav), g.add(0.45, g.mul(g.ss(0.3, 0.7, mid), 0.9))),
                    g.add(g.mul(upf, 0.25), g.mul(streak, 0.3)))
    ox_mask = g.clamp(g.mul(ox_mask, amt))
    col = g.cmix(srgb(base), srgb(dark), g.add(g.mul(tarn, 0.8), g.mul(mott, 0.12)))
    col = g.cmix(col, srgb(dark), g.mul(streak, 0.35))
    if age.get("cloud"):
        col = g.cmix(col, srgb(dark), g.mul(g.ss(0.4, 0.72, g.noise(p, 11.0, 3.0, 0.55)), age["cloud"]))
    if v2:                                           # soot and heat tarnish where the weather cannot reach
        col = g.cmix(col, srgb(dark), g.mul(g.sub(1.0, sky), g.add(0.12, g.mul(broad, 0.2))))
    col = g.cmix(col, srgb(polished), g.mul(edge, 0.75))
    col = g.cmix(col, srgb(polished), g.mul(scr, 0.4))
    col = g.cmix(col, srgb(ox), g.mul(g.ss(0.18, 0.55, ox_mask), 0.9))
    bloom = None
    if age.get("salt"):
        bloom = g.mul(g.mul(upf, g.ss(0.45, 0.75, mid)), age["salt"])
        col = g.cmix(col, srgb("#a7a9a4"), bloom)
    col = g.cmul(col, g.sub(1.0, g.mul(cav, age.get("grime", 0.45))))  # grime in the deepest corners
    r = g.add(rough, g.mul(tarn, age.get("rough_var", 0.14)))
    r = g.sub(r, g.mul(edge, 0.2))
    r = g.add(r, g.mul(g.sub(0.5, scr), 0.08))
    if v2:
        r = g.add(r, g.mul(g.sub(mott, 0.5), 0.1))  # fine, even variation (hand-rubbed, never uniform)
    r = g.mix(r, 0.82 if not rusty else 0.9, g.ss(0.18, 0.55, ox_mask))
    met = g.mix(metallic, 0.0, g.ss(0.2, 0.6, ox_mask))
    if age.get("film"):
        met = g.clamp(g.sub(met, g.mul(tarn, age["film"])))
    if bloom is not None:
        r = g.mix(r, 0.85, bloom)
        met = g.mix(met, 0.0, bloom)
    h = g.add(g.mul(mott, 0.4), g.sub(g.mul(g.ss(0.2, 0.6, ox_mask), 0.5), g.mul(scr, 0.3)))
    if rusty:
        pit = g.ss(0.62, 0.7, g.noise(p, 60.0, 2.0, 0.5))
        h = g.sub(h, g.mul(pit, 0.4))
        col = g.cmix(col, srgb(dark), g.mul(pit, 0.4))
    g.set(color=col, metal=met, rough=g.clamp(r), normal=g.bump(h, 0.25, 0.0015))
    g.kind = kind
    return g.mat


def glass(name, tint, frost=0.0, soot=0.25):
    """Lantern glass: tinted, slightly greasy, with soot clouding it in patches. Shadow rays pass through tinted (no
    caustics needed), so the flame inside lights the ship and the glass colours that light."""
    g = N(name)
    p = g.coords("Object")
    smear = g.noise(p, 14.0, 3.0, 0.5)
    cloud = g.ss(0.45, 0.85, g.noise(g.coords("Object", (1, 1, 0.3)), 3.0, 2.0, 0.5))
    col = g.cmix(srgb(tint), srgb("#4a3e30"), g.mul(cloud, soot))
    g.set(color=col, transmission=1.0, ior=1.47, rough=g.add(frost, g.mul(smear, 0.08)), metal=0.0)
    tr = g.node("ShaderNodeBsdfTransparent")
    g.put(tr.inputs["Color"], col)
    lp = g.node("ShaderNodeLightPath")
    mx = g.node("ShaderNodeMixShader")
    g.nt.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    g.nt.links.new(g.bsdf.outputs[0], mx.inputs[1])
    g.nt.links.new(tr.outputs[0], mx.inputs[2])
    g.nt.links.new(mx.outputs[0], g.out.inputs["Surface"])
    return g.mat


def flame(name, strength=18.0, color="#ffb35a"):
    g = N(name)
    em = g.node("ShaderNodeEmission")
    em.inputs["Color"].default_value = srgb(color)
    em.inputs["Strength"].default_value = strength
    g.nt.links.new(em.outputs[0], g.out.inputs["Surface"])
    return g.mat


def wick(name):
    return flat(name, "#2e261e", 0.95)


def flat(name, hexcol, rough=0.8, metal=0.0):
    g = N(name)
    g.set(color=srgb(hexcol), rough=rough, metal=metal)
    return g.mat


# ------------------------------------------------------------------ timber
TIMBERS = {
    # name: light, dark, weathered (grey), roughness
    "staff_pine":      ("#8a6a44", "#5a4028", "#7a7266", 0.62),
    "dark_structural": ("#4a3424", "#22160e", "#5e574e", 0.78),
    "dock_old":        ("#6e6458", "#3a3028", "#8c8a82", 0.86),
    "door_oak":        ("#5e4028", "#2e1e12", "#6a6258", 0.74),
}


def timber(name, kind, coords="UV", grain="X", scale=1.0, weather=0.35, paint=None, paint_wear=0.35, paint_style="v1",
           style="v1"):
    """Sawn timber at real size. coords='UV' expects UVs in metres with the grain along U (the harbor kit and the
    ship do this); coords='Object' uses object space with the grain along `grain`. Weathering greys the wood where it
    faces the sky and at the ends; paint (hex) is worn back to the wood on edges and low down.
    paint_style="v2" (3 Dec; Q3 found v1 paint plastic, with the grain and wear too faint): chalky, uneven sheen;
    the grain shows through the paint (thinner over the ridges, brush strokes along the grain); hairline cracks along
    the grain; larger chips that bare silver-grey wood on the edges and low down.
    style="v2" (3 Dec evening, raw timber only; Q3 scored the structural timber 3, "still v1"): fine fibres along the
    grain, raised grain (the soft wood between the rings wears away), long drying checks, old tar worn off in patches,
    a slow tone drift along each piece and the odd rusted nail head. Painted wood ignores it."""
    light, dark, grey_, rough = TIMBERS[kind]
    if style == "v2" and paint is None and kind == "dark_structural":
        light, dark = "#5a4230", "#2c1e14"                    # v2: a shade lighter, so grain and checks can read
    g = N(name)
    st = {"X": (0.6, 9.0, 9.0), "Y": (9.0, 0.6, 9.0), "Z": (9.0, 9.0, 0.6)}[grain]
    if coords == "UV":
        st = (0.6, 9.0, 9.0)
        p = g.coords("UV", tuple(s * scale for s in st))
        praw = g.coords("UV", (scale,) * 3)
    else:
        p = g.coords("Object", tuple(s * scale for s in st))
        praw = g.coords("Object", (scale,) * 3)
    rings = g.wave(p, 1.0, 6.0, 3.0, {"X": "Y", "Y": "X", "Z": "X"}[grain] if coords != "UV" else "Y", "SIN")
    streak = g.noise(p, 3.0, 6.0, 0.65)
    knots = g.ss(0.78, 0.86, g.noise(praw, 2.5, 2.0, 0.4))
    cav = g.sub(1.0, g.ao(0.06, 6))
    edge = g.edge(0.01, 0.98, 0.85)
    upf = g.ss(0.2, 0.9, g.up())
    col = g.cmix(srgb(light), srgb(dark), g.clamp(g.add(g.mul(rings, 0.45), g.mul(streak, 0.4))))
    col = g.cmix(col, srgb(dark), g.mul(knots, 0.7))
    wmask = g.clamp(g.mul(g.add(g.mul(upf, 0.6), g.add(0.25, g.mul(g.noise(praw, 1.5, 3.0, 0.5), 0.5))), weather))
    col = g.cmix(col, srgb(grey_), wmask)
    r = g.add(rough, g.mul(g.sub(streak, 0.5), 0.1))
    h = g.add(g.mul(rings, 0.25), g.mul(streak, 0.5))
    if style == "v2" and paint is None:
        gdir = {"X": "Y", "Y": "X", "Z": "X"}[grain] if coords != "UV" else "Y"
        # pass 2: v1's ring stripes kept (they read at street distance), fibres and checks added on top; old tar only
        # in patches; the edges worn lighter like the dressed stone's arrises
        fibre = g.noise(p, 26.0, 3.0, 0.6)                                       # 7 cm long, 4 mm wide
        drift = g.noise(praw, 0.45, 2.0, 0.5)                                     # one piece lighter, the next darker
        col = g.cmul(col, g.add(0.9, g.add(g.mul(g.sub(fibre, 0.5), 0.5), g.mul(drift, 0.22))))
        late = g.ss(0.35, 0.75, rings)                                            # raised late wood
        col = g.cmul(col, g.add(0.9, g.mul(late, 0.22)))
        chk = g.mul(g.ss(0.955, 0.99, g.wave(p, 0.9, 10.0, 3.0, gdir, "SAW")), g.mul(g.ss(0.53, 0.62, g.noise(praw, 1.1, 2.0, 0.5)), g.ss(0.35, 0.6, g.noise(p, 0.7, 2.0, 0.5))))   # sparse, tapering
        col = g.cmul(col, g.sub(1.0, g.mul(chk, 0.75)))
        tar = g.mul(g.ss(0.5, 0.66, g.noise(praw, 0.9, 4.0, 0.6)), g.sub(1.0, wmask))
        col = g.cmix(col, g.cmul(col, 0.6), g.mul(tar, 0.3))
        r = g.sub(r, g.mul(tar, 0.14))
        tedge = g.edge(0.012, 0.99, 0.9)
        col = g.cmix(col, srgb(grey_), g.mul(tedge, 0.35))
        nv = g.voronoi(praw, 3.2, out="Distance")
        nsel = g.ss(0.86, 0.9, g.voronoi(praw, 3.2, out="Color"))                # one cell in eight has a nail
        head = g.mul(g.ss(0.016, 0.01, nv), nsel)
        halo = g.mul(g.ss(0.06, 0.012, nv), nsel)
        col = g.cmix(col, srgb("#7a4422"), g.mul(halo, 0.5))
        col = g.cmix(col, srgb("#1c1a18"), head)
        r = g.add(r, g.mul(halo, 0.06))
        h = g.add(g.add(h, g.mul(late, 0.35)), g.sub(g.mul(fibre, 0.15), g.add(g.mul(chk, 0.8), g.mul(head, -0.2))))
    if paint is not None and paint_style == "v2":
        gdir = {"X": "Y", "Y": "X", "Z": "X"}[grain] if coords != "UV" else "Y"
        crack = g.mul(g.ss(0.9, 0.97, g.wave(p, 2.3, 9.0, 3.0, gdir, "SAW")), g.ss(0.45, 0.6, g.noise(praw, 3.0, 3.0, 0.5)))
        brush = g.wave(p, 14.0, 4.0, 2.0, gdir, "SIN")
        low = g.ss(0.6, 0.0, g.zpos())
        # chips 3-15 cm: mostly on edges and low down where boots, ropes and spray reach, a few in the field
        chip = g.ss(0.47, 0.55, g.add(g.mul(g.noise(praw, 3.5, 5.0, 0.65), 0.75), g.add(g.mul(edge, 0.6), g.mul(low, 0.3))))
        chip = g.clamp(g.add(g.mul(chip, paint_wear * 2.2), g.mul(edge, paint_wear)))
        pc = g.cmix(srgb(paint), g.cmul(srgb(paint), 0.72), g.mul(g.noise(praw, 2.0, 3.0, 0.5), 0.6))
        pc = g.cmul(pc, g.add(0.84, g.add(g.mul(g.add(g.mul(rings, 0.6), g.mul(streak, 0.5)), 0.2), g.mul(brush, 0.05))))   # grain through thin paint
        pc = g.cmix(pc, g.cmix(srgb(paint), srgb("#d8d2c4"), 0.3), g.mul(upf, 0.45))  # sun-faded on top
        pc = g.cmix(pc, srgb("#cfcac0"), g.mul(g.ss(0.5, 0.8, g.noise(praw, 1.2, 3.0, 0.5)), 0.1))   # chalking
        bare = g.cmix(col, srgb(grey_), 0.45)                                       # wood under old paint: silvered
        col = g.cmul(g.cmix(pc, bare, chip), g.sub(1.0, g.mul(crack, 0.45)))
        r = g.mix(g.add(0.8, g.mul(g.noise(praw, 9.0, 3.0, 0.5), 0.1)), r, chip)     # chalky, never plastic
        h = g.add(h, g.sub(g.mul(g.sub(1.0, chip), 0.22), g.add(g.mul(crack, 0.3), g.mul(brush, -0.04))))
    elif paint is not None:
        chip = g.ss(0.55, 0.62, g.add(g.mul(g.noise(praw, 7.0, 4.0, 0.6), 0.7), g.mul(edge, 0.6)))
        chip = g.clamp(g.add(g.mul(chip, paint_wear * 2.0), g.mul(edge, paint_wear)))
        pc = g.cmix(srgb(paint), g.cmul(srgb(paint), 0.72), g.mul(g.noise(praw, 2.0, 3.0, 0.5), 0.6))
        pc = g.cmix(pc, g.cmix(srgb(paint), srgb("#d8d2c4"), 0.25), g.mul(upf, 0.4))   # sun-faded on top
        col = g.cmix(pc, col, chip)
        r = g.mix(0.6, r, chip)
        h = g.add(h, g.mul(g.sub(1.0, chip), 0.3))
    col = g.cmul(col, g.sub(1.0, g.mul(cav, 0.45)))
    grime = g.ss(0.55, 0.0, g.zpos())                          # splash and dirt low down, scuffs where feet and hands go
    col = g.cmix(col, g.cmul(col, 0.62), g.mul(grime, 0.7))
    bs = 0.42 if (style == "v2" and paint is None) else 0.3
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, bs, 0.003))
    return g.mat


# ------------------------------------------------------------------ masonry, roofing, paving (harbor)
def _tri_weights(g, sharp=4.0):
    """Blend weights of the three box projections from the object-space normal (sharper = harder switch)."""
    s = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.tc().outputs["Normal"], s.inputs[0])
    ws = [g.m("POWER", g.m("ABSOLUTE", s.outputs[i]), sharp) for i in range(3)]
    tot = g.add(g.add(ws[0], ws[1]), g.add(ws[2], 1e-4))
    return [g.m("DIVIDE", w, tot) for w in ws]


def _planes(g, space="Object", jitter=0.0):
    """The three projection planes of a point (metres): X-facing walls use (y, z), Y-facing (x, z), tops (x, y)."""
    s = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.tc().outputs[space], s.inputs[0])
    x, y, z = s.outputs[0], s.outputs[1], s.outputs[2]
    out = []
    for a, b in ((y, z), (x, z), (x, y)):
        c = g.node("ShaderNodeCombineXYZ")
        g.put(c.inputs[0], a)
        g.put(c.inputs[1], b)
        out.append(c.outputs[0])
    return out


def _bricks(g, vec, width, row, mortar, offset=0.5, wobble=0.0, squash=1.0):
    """Coursed blocks: returns (per-block random 0..1, mortar mask 1 in the joints)."""
    if wobble:
        nz = g.node("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 3.0
        nz.inputs["Detail"].default_value = 2.0
        g.put(nz.inputs["Vector"], vec)
        vm = g.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
        g.nt.links.new(nz.outputs["Color"], vm.inputs[0])
        vm.inputs[1].default_value = (wobble, wobble, 0)
        g.put(vm.inputs[2], vec)
        vec = vm.outputs[0]
    b = g.node("ShaderNodeTexBrick", offset=offset, offset_frequency=2, squash=squash, squash_frequency=3)
    b.inputs["Color1"].default_value = (0, 0, 0, 1)
    b.inputs["Color2"].default_value = (1, 1, 1, 1)
    b.inputs["Mortar"].default_value = (1, 1, 1, 1)
    b.inputs["Scale"].default_value = 1.0
    b.inputs["Mortar Size"].default_value = mortar
    b.inputs["Mortar Smooth"].default_value = 0.6       # rounded arrises, not sawn edges
    b.inputs["Bias"].default_value = 0.0
    b.inputs["Brick Width"].default_value = width
    b.inputs["Row Height"].default_value = row
    g.put(b.inputs["Vector"], vec)
    sep = g.node("ShaderNodeSeparateColor")
    g.nt.links.new(b.outputs["Color"], sep.inputs[0])
    return sep.outputs[0], b.outputs["Fac"]


def _tri_bricks(g, width, row, mortar, sharp=4.0, wobble=0.012, space="Object", squash=1.0):
    w = _tri_weights(g, sharp)
    pl = _planes(g, space)
    rnd, mor = None, None
    for wi, p in zip(w, pl):
        r, m = _bricks(g, p, width, row, mortar, wobble=wobble, squash=squash)
        rnd = g.mul(r, wi) if rnd is None else g.add(rnd, g.mul(r, wi))
        mor = g.mul(m, wi) if mor is None else g.add(mor, g.mul(m, wi))
    return rnd, mor


def _weather(g, col, rough, z, cav, space_scale=1.0, damp=0.8, salt=0.5, streaks=0.5, lichen=0.3):
    """Local weathering for walls standing on the ground (z in metres above the paving):
    damp rising from the foundations, salt bloom low down, darkening in sheltered spots (under eaves, in reveals),
    runoff streaks down the face, sparse lichen on surfaces open to the sky."""
    p = g.coords("Object", (space_scale,) * 3)
    dampm = g.mul(g.ss(1.1, 0.05, z), g.add(0.6, g.mul(g.noise(p, 2.0, 3.0, 0.5), 0.6)))
    col = g.cmul(col, g.sub(1.0, g.mul(dampm, 0.38 * damp)))
    col = g.cmix(col, srgb("#4e5a3e"), g.mul(g.ss(0.25, 0.0, z), 0.25 * damp))
    rough = g.sub(rough, g.mul(dampm, 0.12 * damp))
    saltm = g.mul(g.mul(g.ss(0.15, 0.4, z), g.ss(1.4, 0.7, z)), g.ss(0.55, 0.75, g.noise(p, 3.5, 4.0, 0.6)))
    col = g.cmix(col, srgb("#d9d6cc"), g.mul(saltm, 0.35 * salt))
    st = g.ss(0.52, 0.72, g.noise(g.coords("Object", (22 * space_scale, 22 * space_scale, 0.9 * space_scale)), 1.0, 3.0, 0.55))
    col = g.cmul(col, g.sub(1.0, g.mul(st, 0.26 * streaks)))
    col = g.cmul(col, g.sub(1.0, g.mul(g.ss(0.1, 0.7, cav), 0.5)))
    col = g.cmul(col, g.sub(1.0, g.mul(g.ss(0.45, 0.75, g.noise(p, 0.7, 3.0, 0.5)), 0.14)))   # broad grime: age
    up = g.ss(0.55, 0.95, g.up())
    lich = g.mul(g.ss(0.66, 0.74, g.noise(p, 4.0, 5.0, 0.6)), g.add(0.3, up))
    col = g.cmix(col, srgb("#a29a6a"), g.mul(lich, 0.4 * lichen))
    return col, rough


STONES = {
    # wall stone: light, dark, warm accent, mortar, block width, course height, joint, roughness
    "coastal": ("#958f85", "#78716a", "#8a7a66", "#a69e8f", 0.92, 0.38, 0.024, 0.86),
    "quay":    ("#7e7a72", "#4c4943", "#6a5e4e", "#8c867a", 1.15, 0.46, 0.014, 0.82),
}


def stone_wall(name, kind="coastal", wash=None):
    """Weathered coastal stone in coursed blocks (box-projected in object space, metres). wash = a limewash colour
    over the stones (thin, worn through on the arrises)."""
    li, da, wa, mo, bw, rh, jt, rough = STONES[kind]
    g = N(name)
    # coursed rubble: long and short stones (squashed every third course), joints that wobble, calm colour
    rnd, mor = _tri_bricks(g, bw, rh, jt, wobble=0.035, squash=0.62)
    p = g.coords("Object")
    speck = g.noise(p, 40.0, 3.0, 0.6)
    broad = g.noise(p, 1.3, 4.0, 0.55)
    col = g.cmix(srgb(li), srgb(da), g.clamp(g.add(g.mul(rnd, 0.45), g.mul(broad, 0.35))))
    col = g.cmix(col, srgb(wa), g.mul(g.ss(0.6, 0.9, rnd), 0.5))
    col = g.cmul(col, g.add(0.8, g.mul(speck, 0.4)))
    pits = g.ss(0.62, 0.72, g.noise(p, 55.0, 2.0, 0.5))
    col = g.cmul(col, g.sub(1.0, g.mul(pits, 0.25)))
    if wash:
        col = g.cmix(col, srgb(wash), g.mul(g.sub(1.0, g.mul(g.edge(0.02), 0.8)), 0.7))
    col = g.cmix(col, srgb(mo), g.ss(0.25, 0.7, mor))
    r = g.add(rough, g.mul(g.sub(speck, 0.5), 0.1))
    col, r = _weather(g, col, r, g.zpos(), g.sub(1.0, g.ao(0.7, 6)))
    pillow = g.sub(1.0, g.ss(0.0, 0.95, mor))
    face = g.noise(p, 22.0, 8.0, 0.7)                          # a rough, split face on every stone
    h = g.add(g.mul(pillow, 0.8), g.add(g.mul(face, 0.35), g.sub(g.mul(g.noise(p, 6.0, 5.0, 0.6), 0.3), g.mul(pits, 0.2))))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.9, 0.015))
    return g.mat


def _tri_rubble(g, across=2.8, tall=2.3, sharp=4.0):
    """Random rubble, box-projected: a Voronoi pattern per projection plane, stretched so stones lie wider than tall
    (bedded) with outlines bent by noise (no straight crazy-paving edges). Returns (per-stone random 0..1, joint mask
    1 in the joints, stone face 0..1: 0 at the joint, 1 a little way in, so faces are flat with rounded arrises)."""
    w = _tri_weights(g, sharp)
    rnd = mor = dome = None
    for wi, p in zip(w, _planes(g)):
        nz = g.node("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 5.0
        nz.inputs["Detail"].default_value = 2.0
        g.put(nz.inputs["Vector"], p)
        mp = g.node("ShaderNodeMapping")
        g.put(mp.inputs["Vector"], p)
        mp.inputs["Scale"].default_value = (across, across * tall, 1.0)
        vm = g.node("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
        g.nt.links.new(nz.outputs["Color"], vm.inputs[0])
        vm.inputs[1].default_value = (0.45, 0.45, 0.0)
        g.nt.links.new(mp.outputs[0], vm.inputs[2])
        ve = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        vf = g.node("ShaderNodeTexVoronoi", feature="F1")
        for v in (ve, vf):
            v.inputs["Scale"].default_value = 1.0
            v.inputs["Randomness"].default_value = 0.8
            g.nt.links.new(vm.outputs[0], v.inputs["Vector"])
        sep = g.node("ShaderNodeSeparateColor")
        g.nt.links.new(vf.outputs["Color"], sep.inputs[0])
        r = sep.outputs[0]
        # field stones have rounded corners: far from the stone's centre the face gives way to mortar (F1 distance),
        # so corners round off instead of meeting in sharp crazy-paving points
        rounded = g.mul(g.sub(0.74, vf.outputs["Distance"]), 0.5)  # split field stone, not beach cobbles
        d = g.m("MINIMUM", ve.outputs["Distance"], rounded)
        # joint width wanders: tight where stones were fitted, wide where they meet badly
        d = g.add(d, g.mul(g.sub(g.noise(p, 7.0, 2.0, 0.5), 0.5), 0.07))
        # spalls: small pinning stones wedged into the wide gaps between big stones (a smaller Voronoi)
        vs = g.node("ShaderNodeVectorMath", operation="SCALE")
        g.nt.links.new(vm.outputs[0], vs.inputs[0])
        vs.inputs["Scale"].default_value = 3.6
        se = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
        sf = g.node("ShaderNodeTexVoronoi", feature="F1")
        for v in (se, sf):
            v.inputs["Scale"].default_value = 1.0
            v.inputs["Randomness"].default_value = 0.9
            g.nt.links.new(vs.outputs[0], v.inputs["Vector"])
        # 3 Dec: a pinning stone is a whole small stone or nothing. Before, the gap's outline cut the small cells
        # into thin sharp crescents and stars (Q3 window close-up). Now a cell is used only when its own centre lies
        # deep in a wide gap (the big pattern sampled at the cell's centre), and its corners are rounded like the
        # big stones'.
        ctr = g.node("ShaderNodeVectorMath", operation="SCALE")
        g.nt.links.new(sf.outputs["Position"], ctr.inputs[0])
        ctr.inputs["Scale"].default_value = 1.0 / 3.6
        vc = g.node("ShaderNodeTexVoronoi", feature="F1")
        vc.inputs["Scale"].default_value = 1.0
        vc.inputs["Randomness"].default_value = 0.8
        g.nt.links.new(ctr.outputs[0], vc.inputs["Vector"])
        deep = g.ss(-0.01, -0.05, g.mul(g.sub(0.74, vc.outputs["Distance"]), 0.5))
        sround = g.m("MINIMUM", se.outputs["Distance"], g.mul(g.sub(0.6, sf.outputs["Distance"]), 0.5))
        gap = g.mul(deep, g.ss(0.03, -0.02, d))          # inside the gap; may touch the big stones' edges
        spall = g.mul(gap, g.ss(0.05, 0.12, sround))
        m = g.mul(g.ss(0.075, 0.02, d), g.sub(1.0, g.mul(spall, 0.8)))
        dm = g.m("MAXIMUM", g.ss(0.01, 0.12, d), g.mul(spall, 0.35))   # spalls sit back in the joint
        r = g.mix(r, g.add(0.35, g.mul(r, 0.3)), spall)  # spalls: mid colours, never the odd dark or brown one
        rnd = g.mul(r, wi) if rnd is None else g.add(rnd, g.mul(r, wi))
        mor = g.mul(m, wi) if mor is None else g.add(mor, g.mul(m, wi))
        dome = g.mul(dm, wi) if dome is None else g.add(dome, g.mul(dm, wi))
    return rnd, mor, dome


def rubble_wall(name, wash=None, tint=None):
    """v2 harbor wall (3 Dec): coastal random rubble, not coursed blocks. Q3 found the coursed recipe read as cut
    ashlar. Field stones of mixed geology (grey granite, warm sandstone, a few dark blue-grey), bedded wider than tall,
    in deep, recessed lime mortar that is lighter than the stone and dirty low down; rounded, split faces."""
    g = N(name)
    rnd, mor, dome = _tri_rubble(g)
    p = g.coords("Object")
    speck = g.noise(p, 45.0, 3.0, 0.6)
    broad = g.noise(p, 1.1, 4.0, 0.55)
    col = g.cmix(srgb("#8e8981"), srgb("#9c9080"), g.ss(0.3, 0.7, rnd))            # grey and warm stones, close in value
    col = g.cmix(col, srgb("#6c6e6e"), g.mul(g.ss(0.9, 0.96, rnd), 0.7))            # the odd darker grey one
    col = g.cmix(col, srgb("#857a69"), g.mul(g.ss(0.08, 0.0, rnd), 0.6))            # and a dull brown one
    col = g.cmul(col, g.add(0.84, g.add(g.mul(speck, 0.26), g.mul(broad, 0.12))))
    pits = g.ss(0.62, 0.72, g.noise(p, 55.0, 2.0, 0.5))
    col = g.cmul(col, g.sub(1.0, g.mul(pits, 0.2)))
    if tint:                                       # each house's own stone: a slight warm or cool cast
        col = g.cmix(col, srgb(tint), 1.0, blend="MULTIPLY")
    # old lime mortar, set back from the faces: about the stone's value, darker in the recess, not a light outline
    mortar = g.cmix(srgb("#a29a8b"), srgb("#7e776b"), g.ss(0.3, 0.7, g.noise(p, 6.0, 3.0, 0.5)))
    mortar = g.cmul(mortar, g.add(0.5, g.mul(g.noise(p, 30.0, 3.0, 0.6), 0.32)))      # gritty and recessed: darker
    col = g.cmix(col, mortar, g.ss(0.15, 0.85, mor))
    cover = None
    if wash:
        # 3 Dec: a lime wash brushed over stone AND mortar (it fills the joints), worn back in patches on the stone
        # faces where weather reaches. (Washing only the stones, as before, left white stones in dark joints: spotty.)
        patch = g.noise(p, 2.2, 4.0, 0.6)
        fine = g.noise(p, 14.0, 4.0, 0.6)
        cover = g.clamp(g.add(g.add(0.62, g.mul(mor, 0.4)), g.add(g.mul(dome, -0.12), g.add(g.mul(g.sub(patch, 0.5), 0.8), g.mul(g.sub(fine, 0.5), 0.25)))))
        col = g.cmix(col, g.cmul(srgb(wash), g.add(0.9, g.mul(speck, 0.15))), cover)
    col = g.cmul(col, g.add(0.9, g.mul(g.noise(p, 9.0, 4.0, 0.6), 0.2)))              # tone drifts within each stone
    r = g.add(0.86, g.add(g.mul(g.sub(speck, 0.5), 0.1), g.mul(mor, 0.06)))
    if cover is not None:
        r = g.add(r, g.mul(cover, 0.05))                                              # lime is dead matte
    col, r = _weather(g, col, r, g.zpos(), g.sub(1.0, g.ao(0.7, 6)))
    face = g.noise(p, 16.0, 8.0, 0.7)
    h = g.add(g.mul(dome, 0.55), g.add(g.mul(face, 0.4), g.sub(g.mul(g.noise(p, 4.0, 5.0, 0.6), 0.25), g.mul(pits, 0.15))))
    h = g.sub(h, g.mul(mor, 0.2))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.5, 0.02))
    return g.mat


def window_glass(name, interior="#25211d", curtain="#6e5c4a"):
    """v2 harbor windows (3 Dec): old crown glass with a room behind it. Q3 found the glazing flat and empty. A dark
    interior that is a little lighter low down, a curtain or inner shutter in some windows (soft folds), and wavy
    reflections from glass that is not quite flat. Bakes to a small colour map for Roblox."""
    g = N(name)
    p = g.coords("Object")
    wob = g.noise(p, 4.0, 2.0, 0.5)
    folds = g.wave(g.coords("Object", (1.0, 1.0, 0.2)), 9.0, 1.5, 1.0, "X", "SIN")
    folds2 = g.wave(g.coords("Object", (1.0, 1.0, 0.2)), 9.0, 1.5, 1.0, "Y", "SIN")
    which = g.ss(0.48, 0.6, g.noise(p, 1.4, 2.0, 0.5))                   # some windows have a curtain
    cur = g.cmul(srgb(curtain), g.add(0.55, g.mul(g.add(folds, folds2), 0.25)))
    col = g.cmix(srgb(interior), cur, g.mul(which, 0.8))
    col = g.cmul(col, g.add(0.7, g.mul(g.noise(p, 0.9, 2.0, 0.5), 0.6)))  # rooms differ in brightness
    g.set(color=col, rough=g.add(0.03, g.mul(wob, 0.05)), metal=0.0, spec=0.55, normal=g.bump(wob, 0.12, 0.01))
    return g.mat


def shop_glass(name, interior="#25211d"):
    """Big panes (the landmarks' shop fronts, loft windows and roof lights, 4 Dec): the v2 window glass without the
    per-window curtain, which as a repeating tile became blotches: a dark room, lighter in broad soft places, and the
    wavy reflections of old glass. A repeating set for Roblox (bake_sets.py GLASS)."""
    g = N(name)
    p = g.coords("Object")
    wob = g.noise(p, 4.0, 2.0, 0.5)
    col = g.cmul(srgb(interior), g.add(0.8, g.mul(g.noise(p, 1.6, 2.0, 0.5), 0.4)))
    g.set(color=col, rough=g.add(0.03, g.mul(wob, 0.05)), metal=0.0, spec=0.55, normal=g.bump(wob, 0.12, 0.01))
    return g.mat


def dressed_stone(name, colour="#a49c8e", style="v1", footing=None, damp=0.8):
    """Dressed stone (quoins, lintels, sills, voussoirs, string courses): finer, lighter, chipped arrises.
    style="v2" (3 Dec): real masonry instead of v1's regular tooling stripes (they read as wood grain): mineral colour
    in three scales with sand grains and dark specks, a little iron staining, worn (slightly smoother, lighter)
    arrises with a few small chips, restrained erosion on faces open to the sky and low down. footing=(top, cx, cy,
    hx, hy) turns the plinth below `top` inside that footprint into big footing blocks: joints about every 1.15 m,
    pitched (gently bulging) faces, darker and damp towards the ground."""
    if style == "v2":
        return _dressed_v2(name, colour, footing, damp)
    g = N(name)
    p = g.coords("Object")
    fine = g.noise(p, 30.0, 4.0, 0.6)
    broad = g.noise(p, 2.0, 3.0, 0.5)
    edge = g.edge(0.012, 0.99, 0.9)
    chip = g.mul(edge, g.ss(0.5, 0.65, g.noise(p, 12.0, 3.0, 0.6)))
    col = g.cmul(g.cmix(srgb(colour), srgb("#8e877a"), g.mul(broad, 0.5)), g.add(0.9, g.mul(fine, 0.18)))
    col = g.cmix(col, srgb("#d6d0c4"), g.mul(chip, 0.5))
    r = g.add(0.8, g.mul(fine, 0.1))
    col, r = _weather(g, col, r, g.zpos(), g.sub(1.0, g.ao(0.5, 6)), streaks=0.6, lichen=0.2)
    tool = g.wave(g.coords("Object", (1, 1, 1)), 60.0, 2.0, 2.0, "Z", "SIN")   # fine tooling marks
    h = g.add(g.sub(g.mul(fine, 0.45), g.mul(chip, 0.5)), g.mul(tool, 0.08))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.7, 0.01))
    return g.mat


FOOT_BLOCK = 1.15      # footing block length (m); the bakes use 1.2 so that two blocks repeat exactly in a 2.4 m strip


def _dressed_v2(name, colour, footing, damp):
    g = N(name)
    p = g.coords("Object")
    broad = g.noise(p, 1.6, 3.0, 0.5)
    mid = g.noise(p, 7.0, 4.0, 0.55)
    fine = g.noise(p, 38.0, 4.0, 0.6)
    grain = g.noise(p, 150.0, 2.0, 0.5)                                         # sand grains, feldspar
    col = g.cmix(srgb(colour), srgb("#958d80"), g.ss(0.35, 0.7, broad))        # same greys as the rubble
    col = g.cmix(col, srgb("#a28d70"), g.mul(g.ss(0.56, 0.74, mid), 0.3))      # iron staining, restrained
    col = g.cmul(col, g.add(0.9, g.add(g.mul(fine, 0.12), g.mul(grain, 0.1))))
    col = g.cmul(col, g.add(0.92, g.mul(g.noise(p, 13.0, 3.0, 0.55), 0.16)))       # mottling you see at door distance
    col = g.cmix(col, srgb("#5c5853"), g.mul(g.ss(0.7, 0.78, grain), 0.35))    # the odd dark mineral speck
    edge = g.edge(0.015, 0.99, 0.9)
    chip = g.mul(edge, g.ss(0.62, 0.72, g.noise(p, 14.0, 3.0, 0.6)))           # a few small chips, not a ragged rim
    col = g.cmix(col, srgb("#c2bbae"), g.mul(edge, 0.16))                      # worn arrises catch the light
    col = g.cmix(col, srgb("#cec7ba"), g.mul(chip, 0.3))
    z = g.zpos()
    up = g.ss(0.6, 0.95, g.up())
    pits = g.ss(0.66, 0.74, g.noise(p, 60.0, 2.0, 0.5))
    ero = g.clamp(g.add(g.mul(up, 0.6), g.mul(g.ss(0.8, 0.1, z), 0.4)))         # sills and the base weather most
    col = g.cmul(col, g.sub(1.0, g.mul(g.mul(pits, g.add(0.35, ero)), 0.22)))
    r = g.add(0.82, g.add(g.mul(fine, 0.08), g.sub(g.mul(pits, 0.06), g.mul(edge, 0.08))))
    h = g.add(g.mul(fine, 0.3), g.add(g.mul(mid, 0.25), g.sub(g.mul(grain, 0.2), g.add(g.mul(pits, 0.3), g.mul(chip, 0.45)))))
    if footing:
        top, cx, cy, hx, hy = footing
        s = g.node("ShaderNodeSeparateXYZ")
        g.nt.links.new(g.tc().outputs["Object"], s.inputs[0])
        ax = g.m("ABSOLUTE", g.sub(s.outputs[0], cx))
        ay = g.m("ABSOLUTE", g.sub(s.outputs[1], cy))
        foot = g.mul(g.mul(g.ss(hx + 0.12, hx + 0.08, ax), g.ss(hy + 0.12, hy + 0.08, ay)), g.ss(top - 0.004, top - 0.03, z))
        brnd, bmor = _tri_bricks(g, FOOT_BLOCK, 0.95, 0.012, wobble=0.01)    # one course of long footing blocks
        col_f = g.cmul(col, g.add(0.8, g.mul(brnd, 0.14)))                      # each block its own tone, darker
        col_f = g.cmix(col_f, srgb("#6f6a60"), g.mul(bmor, 0.8))                # recessed joints
        col = g.cmix(col, col_f, foot)
        bulge = g.mul(g.sub(1.0, bmor), g.mul(g.noise(p, 2.5, 3.0, 0.5), 0.6))   # pitched faces, not sawn flat
        h = g.add(h, g.mul(foot, g.sub(bulge, g.mul(bmor, 0.5))))
        r = g.add(r, g.mul(foot, 0.04))
    col, r = _weather(g, col, r, z, g.sub(1.0, g.ao(0.5, 6)), damp=damp, streaks=0.2, lichen=0.2)   # few streaks: they read as stripes
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.6, 0.01))
    return g.mat


def slate(name, colour="#4b5159"):
    """Aged slate roofing: rows of slates laid along the eaves (projected from above: rows run along X),
    each slate a slightly different grey, thicker at its tail (the lap), moss and salt in places."""
    g = N(name)
    w = _tri_weights(g, 10.0)
    pl = _planes(g)
    rnd, mor = None, None
    for wi, pp in zip(w, pl):
        r, m = _bricks(g, pp, 0.32, 0.17, 0.006, wobble=0.004)
        rnd = g.mul(r, wi) if rnd is None else g.add(rnd, g.mul(r, wi))
        mor = g.mul(m, wi) if mor is None else g.add(mor, g.mul(m, wi))
    p = g.coords("Object")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.tc().outputs["Object"], sep.inputs[0])
    lap = g.m("FRACT", g.mul(sep.outputs[1], 1.0 / 0.17))            # sawtooth across each course
    col = g.cmix(srgb(colour), srgb("#33373d"), g.mul(rnd, 0.7))
    col = g.cmix(col, srgb("#5a5462"), g.mul(g.ss(0.75, 0.95, rnd), 0.5))
    col = g.cmul(col, g.add(0.9, g.mul(g.noise(p, 25.0, 3.0, 0.6), 0.2)))
    col = g.cmul(col, g.sub(1.0, g.mul(mor, 0.5)))
    moss = g.mul(g.ss(0.68, 0.78, g.noise(p, 2.2, 5.0, 0.6)), g.add(0.4, g.mul(mor, 0.8)))
    col = g.cmix(col, srgb("#6f7448"), g.mul(moss, 0.45))
    salt = g.ss(0.62, 0.8, g.noise(p, 5.0, 4.0, 0.6))
    col = g.cmix(col, srgb("#9a9a96"), g.mul(salt, 0.18))
    r = g.add(0.62, g.add(g.mul(rnd, 0.14), g.mul(moss, 0.2)))
    h = g.add(g.mul(lap, 0.5), g.sub(g.mul(rnd, 0.15), g.mul(mor, 0.6)))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.6, 0.02))
    return g.mat


def plaster(name, colour="#d9d1c1"):
    """Lime render: patchy, softly stained, with damp and runoff."""
    g = N(name)
    p = g.coords("Object")
    patch = g.noise(p, 1.8, 5.0, 0.6)
    fine = g.noise(p, 22.0, 4.0, 0.6)
    col = g.cmix(srgb(colour), g.cmul(srgb(colour), 0.82), g.mul(patch, 0.6))
    col = g.cmul(col, g.add(0.94, g.mul(fine, 0.1)))
    r = g.add(0.9, g.mul(fine, 0.06))
    col, r = _weather(g, col, r, g.zpos(), g.sub(1.0, g.ao(0.7, 6)), streaks=0.8, lichen=0.1)
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(g.add(g.mul(fine, 0.4), g.mul(patch, 0.3)), 0.2, 0.01))
    return g.mat


def cobbles(name, space="Object", scale=1.0, style="v1"):
    """Cobblestone paving: rounded setts in dark joints, tops polished by feet, dirt in the joints, damp patches.
    style="v2" (3 Dec evening; Q3 scored the v1 cobbles 3: a random crazy-paving of round blobs): granite setts laid in
    courses, see _setts."""
    if style == "v2":
        return _setts(name, space, scale)
    g = N(name)
    p = g.coords(space, (scale, scale, scale))
    s = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(p, s.inputs[0])
    c2 = g.node("ShaderNodeCombineXYZ")
    g.put(c2.inputs[0], s.outputs[0])
    g.put(c2.inputs[1], g.mul(s.outputs[1], 1.25))
    v = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    v.inputs["Scale"].default_value = 4.2                 # setts about 25 cm across
    g.nt.links.new(c2.outputs[0], v.inputs["Vector"])
    vc = g.node("ShaderNodeTexVoronoi", feature="F1")
    vc.inputs["Scale"].default_value = 4.2
    g.nt.links.new(c2.outputs[0], vc.inputs["Vector"])
    cell = g.node("ShaderNodeSeparateColor")
    g.nt.links.new(vc.outputs["Color"], cell.inputs[0])
    rnd = cell.outputs[0]
    joint = g.ss(0.09, 0.02, v.outputs["Distance"])
    dome = g.ss(0.0, 0.35, v.outputs["Distance"])
    fine = g.noise(p, 30.0, 3.0, 0.6)
    col = g.cmix(srgb("#837e75"), srgb("#68635c"), g.add(g.mul(rnd, 0.7), g.mul(fine, 0.2)))
    col = g.cmix(col, srgb("#7a6a58"), g.mul(g.ss(0.75, 0.95, rnd), 0.6))
    col = g.cmix(col, srgb("#2e2a24"), g.mul(joint, 0.85))
    dampm = g.ss(0.6, 0.8, g.noise(p, 0.6, 3.0, 0.5))
    col = g.cmul(col, g.sub(1.0, g.mul(dampm, 0.2)))
    r = g.sub(g.add(0.78, g.mul(joint, 0.15)), g.add(g.mul(dome, 0.18), g.mul(dampm, 0.2)))
    h = g.add(g.mul(dome, 0.8), g.mul(fine, 0.1))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.7, 0.03))
    return g.mat


def _setts(name, space="Object", scale=1.0):
    """v2 harbor paving: granite setts laid in courses along X (12.5 cm deep), each course its own sett length
    (17-24 cm) and its own offset, so the joints never line up into a grid. Every sett is a rounded, hand-hewn block
    (ragged edges from noise), its own stone (mostly grey granite, some blue-grey, the odd warm or pink one), domed
    and polished on top by feet and cart wheels, a little tilted as it settled. The joints are sunk and filled with
    dark grit and sand, with moss in the quieter patches. Hollows hold a film of damp.
    (Pass 1 used Blender's brick texture: straight, crisp joints that read as bathroom tiles.)"""
    g = N(name)
    p = g.coords(space, (scale, scale, scale))
    s = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(p, s.inputs[0])
    x, y = s.outputs[0], s.outputs[1]

    def white(w=None, vec=None, out="Value"):
        n = g.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D" if vec is None else "3D")
        if vec is None:
            g.put(n.inputs["W"], w)
        else:
            g.put(n.inputs["Vector"], vec)
        return n.outputs[out]

    rh = 0.125
    yy = g.add(y, g.mul(g.sub(g.noise(p, 1.6, 2.0, 0.5), 0.5), 0.05))         # courses wander gently
    row = g.m("FLOOR", g.m("DIVIDE", yy, rh))
    fy = g.sub(g.m("DIVIDE", yy, rh), row)
    w = g.add(0.17, g.mul(white(row), 0.07))                                   # this course's sett length
    xx = g.m("DIVIDE", g.add(x, g.mul(white(g.add(row, 17.3)), 0.6)), w)
    col_i = g.m("FLOOR", xx)
    fx = g.sub(xx, col_i)
    cell = g.node("ShaderNodeCombineXYZ")
    g.put(cell.inputs[0], col_i)
    g.put(cell.inputs[1], row)
    rnd = white(vec=cell.outputs[0])
    rnd2 = g.m("FRACT", g.mul(rnd, 7.31))
    dx = g.mul(g.m("MINIMUM", fx, g.sub(1.0, fx)), w)                          # metres to the sett's ends
    dy = g.mul(g.m("MINIMUM", fy, g.sub(1.0, fy)), rh)                         # and to its sides
    rr = 0.03                                                                   # rounded corners
    qx, qy = g.sub(rr, dx), g.sub(rr, dy)
    mx, my = g.m("MAXIMUM", qx, 0.0), g.m("MAXIMUM", qy, 0.0)
    ln = g.m("SQRT", g.add(g.mul(mx, mx), g.mul(my, my)))
    e = g.sub(rr, g.add(ln, g.m("MINIMUM", g.m("MAXIMUM", qx, qy), 0.0)))     # depth inside the sett (m)
    e = g.add(e, g.mul(g.sub(g.noise(p, 26.0, 3.0, 0.6), 0.5), 0.016))         # hewn, ragged arrises
    jw = g.add(0.006, g.mul(g.noise(p, 3.0, 2.0, 0.5), 0.008))                 # joints 1.2-2.8 cm wide
    joint = g.ss(0.014, 0.006, g.sub(e, g.sub(jw, 0.006)))
    dome = g.ss(0.0, 0.03, g.sub(e, jw))                                       # flat-topped, rounded arris
    fine = g.noise(p, 34.0, 3.0, 0.6)
    grain = g.noise(p, 75.0, 2.0, 0.5)                                         # granite crystals
    col = g.cmix(srgb("#706c66"), srgb("#55524d"), g.ss(0.15, 0.85, rnd))       # grey granite, light to dark
    col = g.cmix(col, srgb("#5a5e62"), g.mul(g.ss(0.62, 0.7, rnd2), 0.5))       # blue-grey
    col = g.cmix(col, srgb("#74675b"), g.mul(g.ss(0.92, 0.96, rnd2), 0.7))      # the odd warm one
    col = g.cmix(col, srgb("#7a6c68"), g.mul(g.ss(0.05, 0.01, rnd2), 0.6))      # and a pinkish one
    col = g.cmul(col, g.add(0.84, g.add(g.mul(fine, 0.14), g.mul(grain, 0.2))))
    col = g.cmix(col, srgb("#2e2b27"), g.mul(g.ss(0.66, 0.74, grain), 0.45))    # dark mica specks
    col = g.cmix(col, srgb("#b0aba2"), g.mul(g.ss(0.3, 0.22, grain), 0.25))     # and pale feldspar
    polish = g.mul(g.ss(0.3, 1.0, dome), g.add(0.45, g.mul(g.noise(p, 0.8, 2.0, 0.5), 0.6)))
    col = g.cmix(col, g.cmul(col, 1.06), g.mul(polish, 0.5))
    col = g.cmul(col, g.add(0.8, g.mul(dome, 0.2)))                             # sides of each sett in shadow-dirt
    moss = g.mul(g.ss(0.55, 0.75, g.noise(p, 1.3, 4.0, 0.6)), g.ss(0.4, 0.7, g.noise(p, 9.0, 3.0, 0.6)))
    jcol = g.cmix(srgb("#3a342d"), srgb("#6a6153"), g.ss(0.4, 0.7, g.noise(p, 18.0, 3.0, 0.6)))   # grit and sand
    jcol = g.cmix(jcol, srgb("#4a5233"), g.mul(moss, 0.75))
    col = g.cmix(col, jcol, joint)
    dampm = g.ss(0.58, 0.8, g.noise(p, 0.55, 3.0, 0.5))
    col = g.cmul(col, g.sub(1.0, g.mul(dampm, 0.22)))
    r = g.sub(g.add(0.8, g.mul(joint, 0.12)), g.add(g.mul(polish, 0.24), g.mul(dampm, 0.22)))
    tilt = g.mul(g.sub(rnd2, 0.5), g.mul(g.sub(fx, 0.5), 0.5))                  # settled: one end lower
    top = g.mul(g.noise(p, 9.0, 3.0, 0.6), 0.18)                                 # hewn tops, not pillows
    h = g.add(g.mul(dome, 0.45), g.add(g.add(g.mul(fine, 0.08), g.mul(top, dome)), g.sub(tilt, g.mul(joint, 0.25))))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.6, 0.03))
    return g.mat


def canvas(name, colour="#cfc4ac"):
    g = N(name)
    p = g.coords("Object")
    weave = g.mul(g.add(g.mul(g.m("SINE", g.mul(g.zpos(), 2 * math.pi / 0.003)), 0.5), 0.5), 1.0)
    stain = g.ss(0.55, 0.8, g.noise(p, 2.5, 4.0, 0.6))
    col = g.cmix(srgb(colour), g.cmul(srgb(colour), 0.75), g.mul(stain, 0.5))
    col = g.cmul(col, g.add(0.92, g.mul(g.noise(p, 50.0, 2.0, 0.5), 0.12)))
    g.set(color=col, rough=0.9, sheen=0.4, normal=g.bump(g.noise(p, 60.0, 2.0, 0.5), 0.15, 0.002))
    return g.mat


def carved_wood(name, light="#5a4030", dark="#2a1c12", grey_="#6a625a", grain="Z", weather=0.25, rough=0.72, facets=0.0):
    """Carved figurehead timber (5 Dec, figureheads Stage B): one block of oak with the grain running straight through
    the carving (object space), oiled and darkened by years at sea. Dirt and old oil sit dark in the carved hollows,
    the high points are rubbed a little lighter and smoother, tops weather grey, fine fibres and a raised late wood.
    No nails, tar or sawn ends: a carving, not structural timber."""
    g = N(name)
    st = {"X": (0.6, 9.0, 9.0), "Y": (9.0, 0.6, 9.0), "Z": (9.0, 9.0, 0.6)}[grain]
    p = g.coords("Object", st)
    praw = g.coords("Object")
    gdir = {"X": "Y", "Y": "X", "Z": "X"}[grain]
    rings = g.wave(p, 1.0, 6.0, 3.0, gdir, "SIN")
    streak = g.noise(p, 3.0, 6.0, 0.65)
    fibre = g.noise(p, 26.0, 3.0, 0.6)
    late = g.ss(0.35, 0.75, rings)
    col = g.cmix(srgb(light), srgb(dark), g.clamp(g.add(g.mul(rings, 0.45), g.mul(streak, 0.4))))
    col = g.cmul(col, g.add(0.9, g.add(g.mul(g.sub(fibre, 0.5), 0.45), g.mul(late, 0.18))))
    cav = g.sub(1.0, g.ao(0.05, 8))
    edge = g.edge(0.008, 0.98, 0.85)
    upf = g.ss(0.3, 0.95, g.up())
    wmask = g.clamp(g.mul(g.add(g.mul(upf, 0.6), g.mul(g.noise(praw, 2.0, 3.0, 0.5), 0.5)), weather))
    col = g.cmix(col, srgb(grey_), wmask)
    col = g.cmix(col, srgb("#76563e"), g.mul(edge, 0.35))                  # rubbed high points
    col = g.cmul(col, g.sub(1.0, g.mul(cav, 0.55)))                         # dirt and old oil in the carving
    r = g.add(rough, g.add(g.mul(g.sub(streak, 0.5), 0.08), g.mul(cav, 0.08)))
    r = g.sub(r, g.mul(edge, 0.12))
    h = g.add(g.add(g.mul(rings, 0.2), g.mul(streak, 0.35)), g.add(g.mul(late, 0.3), g.mul(fibre, 0.15)))
    if facets:                                    # the carver's tool marks: shallow scooped cuts with low ridges
        h = g.add(h, g.mul(g.voronoi(praw, 22.0, "F1"), facets))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.35, 0.002))
    return g.mat


def gilt(name, gold="#b08a3e", bole="#8a5a2c", wood="#3a2818"):
    """Aged gilding on a carving (5 Dec: the Plain Bow's border, "restrained brass detailing"): gold leaf over an
    ochre bole, rubbed through on the high points and edges to the bole and here and there to the wood, tarnished
    and dirty in the hollows. Metal only where the leaf is intact; never new or shiny."""
    g = N(name)
    p = g.coords("Object")
    edge = g.edge(0.008, 0.98, 0.85)
    cav = g.sub(1.0, g.ao(0.04, 8))
    wear = g.ss(0.52, 0.62, g.add(g.mul(g.noise(p, 9.0, 4.0, 0.6), 0.7), g.mul(edge, 0.5)))      # leaf rubbed off
    deep = g.ss(0.64, 0.72, g.add(g.mul(g.noise(p, 6.0, 4.0, 0.6), 0.6), g.mul(edge, 0.6)))      # down to the wood
    leaf = g.cmix(srgb(gold), g.cmul(srgb(gold), 0.7), g.mul(g.noise(p, 3.0, 3.0, 0.5), 0.7))     # tarnish
    col = g.cmix(leaf, srgb(bole), wear)
    col = g.cmix(col, srgb(wood), g.mul(deep, 0.8))
    col = g.cmul(col, g.sub(1.0, g.mul(cav, 0.5)))
    r = g.add(g.mix(0.38, 0.75, wear), g.mul(cav, 0.15))
    g.set(color=col, rough=g.clamp(r), metal=g.mul(g.sub(1.0, wear), 0.85),
          normal=g.bump(g.noise(p, 40.0, 2.0, 0.5), 0.1, 0.001))
    return g.mat


def painted_carving(name, paint, light="#7a5c40", dark="#46321f", wear=0.35, grain="Z", rough=0.6, facets=0.6,
                    patch=(2.5, 0.8), scales=0.0, scale_size=0.03, alt=None, alt_attr="bake_belly"):
    """Painted figurehead carving (5 Dec, Stage B for The Whale's blue-grey and The Gull's white, grey wings and
    yellow beak): old oil paint on carved oak, faded unevenly, the grain telegraphing through it, worn to the wood on
    the rubbed high points and edges and in streaks along the grain, dirty in the carved hollows. The paint stands a
    hair proud of the bare wood (a small step in the normal). wear 0 = sound paint, 1 = mostly bare.
    scales > 0 (6 Dec, the Sea Serpent: "small scales as baked normals"): small carved scales, cells about scale_size
    across with cut grooves between them, in the normal and a little dirt in the grooves; no geometry.
    alt: a second paint, blended in by the mesh's float attribute alt_attr (0..1; the serpent's pale belly band)."""
    g = N(name)
    st = {"X": (0.6, 9.0, 9.0), "Y": (9.0, 0.6, 9.0), "Z": (9.0, 9.0, 0.6)}[grain]
    p = g.coords("Object", st)
    praw = g.coords("Object")
    gdir = {"X": "Y", "Y": "X", "Z": "X"}[grain]
    rings = g.wave(p, 1.0, 6.0, 3.0, gdir, "SIN")
    streak = g.noise(p, 3.0, 6.0, 0.65)
    fibre = g.noise(p, 26.0, 3.0, 0.6)
    wood = g.cmix(srgb(light), srgb(dark), g.clamp(g.add(g.mul(rings, 0.45), g.mul(streak, 0.4))))
    wood = g.cmul(wood, g.add(0.9, g.mul(g.sub(fibre, 0.5), 0.45)))
    edge = g.edge(0.01, 0.98, 0.85)
    cav = g.sub(1.0, g.ao(0.05, 8))
    # worn in patches a hand wide, longer along the grain, and on the edges (the first try used the grain's own
    # coordinates, which made specks a centimetre across: a speckled bird, not old paint)
    a_, l_ = patch                      # (across, along) the grain: bigger numbers, smaller patches that way
    sw = {"X": (l_, a_, a_), "Y": (a_, l_, a_), "Z": (a_, a_, l_)}[grain]
    pw = g.coords("Object", sw)
    lo = 0.66 - 0.3 * wear
    bare = g.ss(lo, lo + 0.05, g.add(g.mul(g.noise(pw, 4.0, 5.0, 0.62), 0.9), g.mul(edge, 0.5)))
    coat = g.cmix(srgb(paint), g.cmul(srgb(paint), 0.82), g.mul(g.noise(praw, 4.0, 3.0, 0.5), 0.6))   # faded unevenly
    if alt:
        at = g.node("ShaderNodeAttribute", attribute_name=alt_attr)
        coat = g.cmix(coat, srgb(alt), g.clamp(at.outputs["Fac"]))
    coat = g.cmul(coat, g.add(0.95, g.mul(g.sub(fibre, 0.5), 0.14)))                                # grain showing
    col = g.cmix(coat, wood, bare)
    col = g.cmul(col, g.sub(1.0, g.mul(cav, 0.45)))
    r = g.add(g.mix(rough, 0.78, bare), g.mul(cav, 0.08))
    h = g.add(g.mul(g.sub(1.0, bare), 0.25), g.add(g.mul(streak, 0.2), g.mul(fibre, 0.1)))
    h = g.add(h, g.mul(g.voronoi(praw, 22.0, "F1"), facets))   # tool marks under the paint: it is carved, not cast
    if scales > 0:
        cell = g.ss(0.015, 0.16, g.voronoi(praw, 1.0 / scale_size, "DISTANCE_TO_EDGE"))   # 0 in the groove, 1 on a scale
        h = g.add(h, g.mul(cell, scales))
        col = g.cmul(col, g.sub(1.0, g.mul(g.sub(1.0, cell), 0.36 * scales)))
    g.set(color=col, rough=g.clamp(r), metal=0.0, normal=g.bump(h, 0.3, 0.002))
    return g.mat


def whale_skin(name, kind="body"):
    """The living sperm whale's skin (5 Dec, consolidated review: "natural grey skin, tonal variation, restrained
    scarring, wet roughness, not plastic"). Object space of ambient-whale/build_whale.py: head toward -Y (snout at
    y -6.5), up +Z, metres. Dark slate grey with a brown cast, mottled in body-sized and hand-sized patches, paler on
    the belly; the corrugated "prune" skin behind the head (irregular rings round the body), smoother on the head and
    the tail; a few pale scars on the head (round squid-sucker rings and thin scratches), kept sparse; wet and fairly
    glossy, a little rougher in the wrinkles and scars. kind "jaw": the lower jaw, its top and the lips cream white."""
    g = N(name)
    p = g.coords("Object")
    sep = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(g.tc().outputs["Object"], sep.inputs[0])
    y, z = sep.outputs[1], sep.outputs[2]
    big = g.noise(p, 0.28, 3.0, 0.5)                                  # body-sized tonal variation
    mid = g.noise(p, 1.6, 4.0, 0.55)                                  # hand-sized mottling
    fine = g.noise(p, 9.0, 3.0, 0.6)
    col = g.cmix(srgb("#2c2b2b"), srgb("#5c5853"), g.clamp(g.add(g.mul(big, 1.45), -0.22)))
    col = g.cmix(col, srgb("#6b6763"), g.mul(g.ss(0.58, 0.72, mid), 0.55))
    col = g.cmix(col, srgb("#242323"), g.mul(g.ss(0.42, 0.3, mid), 0.4))
    belly = g.mul(g.ss(-0.35, -1.05, z), g.add(0.55, g.mul(mid, 0.6)))   # paler underneath, edge broken by the mottling
    col = g.cmix(col, srgb("#7c7873"), g.clamp(belly))
    spots = g.mul(g.ss(0.66, 0.74, g.noise(p, 0.9, 3.0, 0.5)), g.ss(-0.6, -1.15, z))
    col = g.cmix(col, srgb("#b9b4ab"), g.mul(spots, 0.7))              # a few pale belly patches
    # the prune skin: irregular rings round the body, strongest from behind the head to the hump
    rings = g.wave(p, 1.9, 9.0, 3.0, "Y", "SIN")
    cross = g.noise(g.coords("Object", (3.0, 0.7, 3.0)), 2.2, 4.0, 0.6)
    wr_amt = g.add(0.22, g.mul(g.mul(g.ss(-3.2, -1.8, y), g.ss(6.5, 3.5, y)), 0.78))
    wrink = g.mul(g.add(g.mul(rings, 0.65), g.mul(cross, 0.35)), wr_amt)
    head = g.ss(-1.6, -2.6, y)                                        # 1 on the head (y < -2.6)
    # scars: round sucker rings and thin scratches, on the head, sparse
    d = g.voronoi(p, 5.0, "F1")
    ring = g.mul(g.ss(0.08, 0.11, d), g.ss(0.16, 0.13, d))
    ring = g.mul(ring, g.ss(0.6, 0.7, g.noise(p, 1.3, 2.0, 0.5)))
    # long, nearly straight scratches in loose parallel groups (the first try used the generic wavy scratches,
    # which read as branching veins on the head)
    scr = None
    for i, (rot, sc_) in enumerate((((0.2, 0.4, 0.35), 0.9), ((1.2, 0.1, -0.5), 1.3))):
        mp = g.node("ShaderNodeMapping")
        g.put(mp.inputs["Vector"], p)
        mp.inputs["Rotation"].default_value = rot
        w = g.wave(mp.outputs[0], sc_, 1.2, 1.0, "X", "SAW")
        s_ = g.mul(g.ss(0.972, 0.992, w), g.ss(0.54, 0.64, g.noise(p, 0.7 + 0.3 * i, 2.0, 0.5)))   # (2nd try: too faint)
        scr = s_ if scr is None else g.m("MAXIMUM", scr, s_)
    scar = g.mul(g.clamp(g.add(g.mul(ring, 0.8), g.mul(scr, 0.7))), g.add(g.mul(head, 0.85), 0.15))
    col = g.cmix(col, srgb("#94908a"), g.mul(scar, 0.75))
    col = g.cmul(col, g.add(0.94, g.mul(g.sub(fine, 0.5), 0.16)))
    col = g.cmul(col, g.sub(1.0, g.mul(wrink, 0.12)))                 # a little darker in the creases
    if kind == "jaw":
        top = g.ss(0.05, 0.55, g.up())                               # the jaw's top surface and its lips
        cream = g.cmix(srgb("#d6d1c7"), srgb("#bdb7ac"), g.mul(mid, 0.8))
        col = g.cmix(col, cream, g.clamp(g.add(top, g.mul(g.ss(0.6, 0.7, mid), 0.35))))
    r = g.add(0.3, g.mul(g.sub(mid, 0.5), 0.14))
    r = g.add(r, g.add(g.mul(wrink, 0.12), g.mul(scar, 0.18)))
    h = g.add(g.mul(wrink, 0.7), g.add(g.mul(fine, 0.12), g.mul(scar, -0.15)))
    g.set(color=col, rough=g.clamp(r), metal=0.0, spec=0.5, normal=g.bump(h, 0.32, 0.012))
    return g.mat


def rope(name, colour="#a08a62"):
    g = N(name)
    p = g.coords("UV")
    s = g.node("ShaderNodeSeparateXYZ")
    g.nt.links.new(p, s.inputs[0])
    strands = g.m("SINE", g.mul(g.add(g.mul(s.outputs[0], 1.0 / 0.012), g.mul(s.outputs[1], 1.0 / 0.02)), 2 * math.pi))
    col = g.cmul(srgb(colour), g.add(0.8, g.mul(strands, 0.15)))
    g.set(color=col, rough=0.9, normal=g.bump(strands, 0.5, 0.004))
    return g.mat


def painted_wood(name, colour, kind="door_oak", wear=0.35, style="v1"):
    return timber(name, kind, coords="UV", paint=colour, paint_wear=wear, weather=0.2, paint_style=style)


# ------------------------------------------------------------------ render setup and lighting
_DEVICE = None


def render_device():
    """'GPU' when this machine has a Cycles GPU (OptiX, CUDA, HIP or oneAPI), else 'CPU'. Checked once per Blender
    run. The same jobs then render on a desktop with a graphics card without edits; this laptop (Intel HD 520) has
    none, so it stays on the CPU. TIDEWRIGHT_DEVICE=CPU forces the CPU (e.g. to compare)."""
    global _DEVICE
    if _DEVICE:
        return _DEVICE
    _DEVICE = "CPU"
    if os.environ.get("TIDEWRIGHT_DEVICE", "").upper() == "CPU":
        return _DEVICE
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                pr.compute_device_type = kind
                pr.refresh_devices()
            except Exception:
                continue
            gpus = [d for d in pr.devices if d.type == kind]
            if gpus:
                for d in pr.devices:
                    d.use = d.type == kind
                _DEVICE = "GPU"
                print("RENDER DEVICE", kind, [d.name for d in gpus])
                break
    except Exception as e:
        print("RENDER DEVICE check failed, using CPU:", e)
    return _DEVICE


def cycles(scene, samples=64, res=(1200, 1200), exposure=0.0):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = render_device()
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.use_denoising = True
    try:
        c.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 4, 2, 2
    c.transmission_bounces, c.transparent_max_bounces = 4, 6
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy = 1.0
    try:
        c.texture_limit_render = "512"       # previews: image textures capped at 512 px (keeps Cycles inside this laptop's RAM)
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure


def _world_gradient(scene, zenith, horizon, ground, strength=1.0, sun_glow=None, soft=0.47):
    w = bpy.data.worlds.new("Env")
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0
    mr.inputs["From Max"].default_value = 1.0
    nt.links.new(sep.outputs[2], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], ramp.inputs["Fac"])
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, srgb(ground)
    el[1].position, el[1].color = 1.0, srgb(zenith)
    e = el.new(0.5)
    e.color = srgb(horizon)
    e2 = el.new(soft)
    e2.color = srgb(ground)
    nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    scene.world = w
    return w


def _light(scene, name, kind, loc, target, energy, color=(1, 1, 1), size=1.0, angle=None):
    from mathutils import Vector
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    if kind == "SUN" and angle is not None:
        ld.angle = math.radians(angle)
    if kind == "POINT":
        ld.shadow_soft_size = size
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def clear_lights(scene):
    for o in list(scene.objects):
        if o.type == "LIGHT" and o.name.startswith("RIG_"):
            bpy.data.objects.remove(o)


def studio(scene, centre, size):
    """Neutral product lighting: soft key, fill and rim softboxes in a grey room (for judging materials)."""
    from mathutils import Vector
    clear_lights(scene)
    c = Vector(centre)
    _world_gradient(scene, "#c4c8cc", "#8e9296", "#4a4c4e", 0.55, soft=0.2)
    d = size * 3.0
    _light(scene, "RIG_key", "AREA", c + Vector((d * 0.8, d * 0.9, d * 0.7)), c, 260 * size * size, (1.0, 0.97, 0.93), size * 1.6)
    _light(scene, "RIG_fill", "AREA", c + Vector((-d * 1.0, d * 0.5, d * 0.2)), c, 90 * size * size, (0.92, 0.95, 1.0), size * 2.0)
    _light(scene, "RIG_rim", "AREA", c + Vector((-d * 0.3, -d * 1.0, d * 0.9)), c, 200 * size * size, (1.0, 1.0, 1.0), size * 1.2)


def late_afternoon(scene, azimuth_deg=235.0, elevation_deg=17.0, strength=3.2):
    """The intended harbor light: low warm sun, blue-violet sky fill, long shadows."""
    clear_lights(scene)
    _world_gradient(scene, "#5d7fa8", "#d9b48c", "#7a7068", 0.9, soft=0.3)   # hazy below the horizon, no black band
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    ld = bpy.data.lights.new("RIG_sun", "SUN")
    ld.energy, ld.color, ld.angle = strength, (1.0, 0.74, 0.5), math.radians(1.2)
    ob = bpy.data.objects.new("RIG_sun", ld)
    scene.collection.objects.link(ob)
    from mathutils import Vector
    ob.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
    return ob


def neutral_day(scene, azimuth_deg=215.0, elevation_deg=48.0):
    """Neutral daylight for judging colour: white sun, grey-blue sky."""
    clear_lights(scene)
    _world_gradient(scene, "#9fb2c4", "#c9cdd0", "#6a6a66", 1.0, soft=0.2)
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    ld = bpy.data.lights.new("RIG_sun", "SUN")
    ld.energy, ld.color, ld.angle = 3.0, (1.0, 0.98, 0.95), math.radians(2.0)
    ob = bpy.data.objects.new("RIG_sun", ld)
    scene.collection.objects.link(ob)
    from mathutils import Vector
    ob.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
    return ob


def dusk(scene, azimuth_deg=250.0):
    """Blue hour: the lanterns matter, a faint warm glow left on the horizon."""
    clear_lights(scene)
    _world_gradient(scene, "#1c2a48", "#8a6a62", "#0c0e12", 0.35)
    az, el = math.radians(azimuth_deg), math.radians(3.0)
    d = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    ld = bpy.data.lights.new("RIG_sun", "SUN")
    ld.energy, ld.color, ld.angle = 0.0, (1.0, 0.55, 0.35), math.radians(4)   # the sun is down: sky light only
    ob = bpy.data.objects.new("RIG_sun", ld)
    scene.collection.objects.link(ob)
    from mathutils import Vector
    ob.rotation_euler = Vector(d).to_track_quat("Z", "Y").to_euler()
    return ob

"""Where every face of an approved building goes in the shared texture sets: used by bake_detail.py (which bakes the
per-palette DETAIL atlas from representative pieces in place) and apply_bakes.py (which maps every building onto the
sets). Keeping both in one module means the bake and the mapping can never disagree.

Sets (see bake_sets.py): repeating tiles RUBBLE, LIMEWASH, PLASTER, DRESSED, SLATE, TIMBER, METAL; the strip atlas
TRIM (footing, damp foot of rubble walls, damp foot of limewashed walls); and one DETAIL atlas per palette (shutters,
doors, window frames, glass, plants, chimney pots, the brass ring), baked from real pieces so their worn edges,
occlusion and curtains are the approved ones.
"""
import json, math, os
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SETS_DIR = os.path.join(HERE, "sets")

# slot -> set for the repeating sets (Stone depends on the palette: limewash or bare rubble)
TILE_SLOT = {"Dressed": "DRESSED", "Roof": "SLATE", "Timber": "TIMBER", "Iron": "METAL", "Plaster": "PLASTER"}
DETAIL_SLOTS = ("Shutter", "Door", "WinFrame", "Glass", "Plant", "Clay", "Brass")

# DETAIL regions: (main length A, main width B, thickness T) in metres for card-unwrapped pieces; "uv" regions take
# the builder's own UVs (metres) as they are. The largest piece of each type sets the region; smaller ones use
# the same layout (cropped), so every shutter of a palette shares one baked shutter.
DETAIL_TYPES = {
    "shutter":  dict(kind="card", size=(1.46, 0.53, 0.045)),
    "ledge":    dict(kind="card", size=(0.46, 0.10, 0.03)),
    "door":     dict(kind="card", size=(2.33, 1.08, 0.07)),
    "groove":   dict(kind="card", size=(1.80, 0.01, 0.01)),
    "frame":    dict(kind="card", size=(1.36, 0.07, 0.04)),
    "glass_a":  dict(kind="card", size=(1.36, 0.91, 0.02)),
    "glass_b":  dict(kind="card", size=(1.36, 0.91, 0.02)),
    "plant":    dict(kind="uv", size=(0.64, 0.31)),
    "clay":     dict(kind="uv", size=(0.83, 0.80)),
    "brass":    dict(kind="uv", size=(0.38, 0.08)),
}
GAP = 0.03          # metres between a card's main face and its edge strips, and between regions
DETAIL_PX = 1024


def region_extent(t):
    d = DETAIL_TYPES[t]
    if d["kind"] == "uv":
        return d["size"][0] + 0.02, d["size"][1] + 0.02
    A, B, T = d["size"]
    return A + GAP + T, B + GAP + T


def pack_detail():
    """Shelf-pack the DETAIL regions into a square; returns (side in metres, {type: (x0, y0)})."""
    items = sorted(DETAIL_TYPES, key=lambda t: -region_extent(t)[1])
    area = sum((region_extent(t)[0] + GAP) * (region_extent(t)[1] + GAP) for t in items)
    side = math.sqrt(area) * 1.05
    while True:
        pos, x, y, row_h, ok = {}, 0.0, 0.0, 0.0, True
        for t in items:
            w, h = region_extent(t)
            if x + w > side:
                x, y = 0.0, y + row_h + GAP
                row_h = 0.0
            if x + w > side:
                ok = False
                break
            pos[t] = (x, y)
            x += w + GAP
            row_h = max(row_h, h)
        if ok and y + row_h <= side:
            return side, pos
        side *= 1.03


# ------------------------------------------------------------------ pieces
def slot_name(m):
    """Builder slot of a material: Stone, Stone.001 and the recipe copy H_Stone all mean Stone."""
    if m is None:
        return ""
    n = m.name.split(".")[0]
    return n[2:] if n.startswith("H_") else n


def pieces(bm, me):
    """Connected pieces per material: list of (slot name, [faces])."""
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        mi = f.material_index
        stack, comp = [f], []
        seen.add(f.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen and y.material_index == mi:
                        seen.add(y.index)
                        stack.append(y)
        name = slot_name(me.materials[mi]) if mi < len(me.materials) else ""
        out.append((name, comp))
    return out


def footprint(bm, me):
    """Centre and half sizes of the building's main mass (Stone or Plaster faces), on plan."""
    xs, ys = [], []
    for f in bm.faces:
        n = slot_name(me.materials[f.material_index])
        if n in ("Stone", "Plaster"):
            for v in f.verts:
                xs.append(v.co.x)
                ys.append(v.co.y)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return cx, cy, max((max(xs) - min(xs)) / 2, 0.1), max((max(ys) - min(ys)) / 2, 0.1)


def bbox(faces):
    vs = [v.co for f in faces for v in f.verts]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    return lo, hi


def classify(slot, faces):
    lo, hi = bbox(faces)
    d = sorted([hi.x - lo.x, hi.y - lo.y, hi.z - lo.z], reverse=True)
    if slot == "Shutter":
        return "shutter" if d[0] > 0.8 else "ledge"
    if slot == "Door":
        return "door" if d[1] > 0.3 else "groove"
    if slot == "WinFrame":
        return "frame"
    if slot == "Glass":
        return "glass" if d[0] <= 1.45 and d[2] < 0.06 else "lantern"     # the lighthouse lantern and lens
    return {"Plant": "plant", "Clay": "clay", "Brass": "brass"}.get(slot)


def piece_frame(faces, fp):
    """Card axes for a piece on a wall: n = outward (the wall's normal), r = to the right seen from outside, z up.
    A = the longer of r / z (U runs along it, so painted grain runs along each piece), B the other."""
    lo, hi = bbox(faces)
    c = (lo + hi) / 2
    cx, cy, hx, hy = fp
    if abs(c.x - cx) / hx > abs(c.y - cy) / hy:
        n = Vector((1 if c.x > cx else -1, 0, 0))
    else:
        n = Vector((0, 1 if c.y > cy else -1, 0))
    r = Vector((-n.y, n.x, 0))
    z = Vector((0, 0, 1))
    ext = lambda ax: abs((hi - lo).dot(ax))
    A, B = (z, r) if ext(z) >= ext(r) else (r, z)
    vs = [v.co for f in faces for v in f.verts]
    mins = [min(v.dot(ax) for v in vs) for ax in (A, B, n)]
    return A, B, n, mins


def card_uvs(faces, uvl, fp, t, origin, side, back="main"):
    """Card unwrap into region t at origin (metres in the atlas): front and back on the main rectangle (a, b), long
    edges on a strip above, ends on a strip to the right. back="dump" puts the back face on a zero-area point (for
    the representative bake, so the face against the wall never paints over the front)."""
    A_, B_, T_ = DETAIL_TYPES[t]["size"]
    A, B, n, (a0, b0, t0) = piece_frame(faces, fp)
    ox, oy = origin
    for f in faces:
        fn = f.normal
        dn, da, db = fn.dot(n), fn.dot(A), fn.dot(B)
        for lp in f.loops:
            p = lp.vert.co
            a, b, tt = p.dot(A) - a0, p.dot(B) - b0, p.dot(n) - t0
            if abs(dn) >= max(abs(da), abs(db)):
                if dn < 0 and back == "dump":
                    u, v = side - 0.001, side - 0.001
                else:
                    u, v = ox + a, oy + b
            elif abs(db) >= abs(da):
                u, v = ox + a, oy + B_ + GAP + tt
            else:
                u, v = ox + A_ + GAP + tt, oy + b
            lp[uvl].uv = (u / side, v / side)


def uv_region(faces, uvl_src, uvl, origin, side):
    """Builder UVs (metres, starting near 0) moved into a region."""
    ox, oy = origin
    for f in faces:
        for lp in f.loops:
            u, v = lp[uvl_src].uv
            lp[uvl].uv = ((ox + max(u, 0.0)) / side, (oy + max(v, 0.0)) / side)


def load_sets():
    out = {}
    for name in ("RUBBLE", "LIMEWASH", "PLASTER", "DRESSED", "SLATE", "TIMBER", "METAL", "TRIM", "FOOTING",
                 "PAINTED", "GLASS", "CANVAS", "COBBLES"):
        p = os.path.join(SETS_DIR, name + ".json")
        if os.path.exists(p):
            with open(p) as fh:
                out[name] = json.load(fh)
    return out

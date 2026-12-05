"""Stage B material schemes for the figureheads (5 Dec, after the consolidated review approved the geometry of the
Plain Bow, the ambient whale and, after minor corrections, The Whale and The Gull).

A scheme says which faces get which material and makes the recipes. It never changes geometry: only the material
slot of each face. Faces are found from the approved mesh itself (its loose parts and normals), so the builders
stay as they were approved.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
from mathutils import Vector


def components(bm):
    """Loose parts of a mesh (the builders join their pieces without fusing them)."""
    seen, out = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, comp = [f], []
        seen.add(f.index)
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.edges:
                for y in e.link_faces:
                    if y.index not in seen:
                        seen.add(y.index)
                        stack.append(y)
        out.append(comp)
    return out


def bbox(faces):
    vs = [v.co for f in faces for v in f.verts]
    return (Vector([min(v[i] for v in vs) for i in range(3)]), Vector([max(v[i] for v in vs) for i in range(3)]))


def plain_bow(bm):
    """Wood everywhere; the band's chamfered borders and the eye bosses' rims gilt: the art pack sheet's yellow
    border, read as the restrained brass detailing the review asked for. Mount space keeps x as the width (the
    mount turns about X), so a chamfer is a face whose normal is partly sideways (0.4 < |n.x| < 0.92).
    The band is the only part wider than the neck (it stands proud as the border); the eye bosses are the two small
    parts off the centre line."""
    slots, report = {}, []
    for comp in components(bm):
        lo, hi = bbox(comp)
        w, cx = hi.x - lo.x, (lo.x + hi.x) / 2
        kind = "band" if w >= 0.44 else ("eye" if w < 0.15 and abs(cx) > 0.15 else "body")
        gilt = 0
        for f in comp:
            g = kind in ("band", "eye") and 0.3 < abs(f.normal.x) < 0.97   # (0.4-0.92 missed the swept corners'
                                                                          # facets at 22.5 and 67.5 degrees: 4 faces)
            slots[f.index] = 1 if g else 0
            gilt += g
        report.append({"part": kind, "faces": len(comp), "width_m": round(w, 3), "gilt_faces": gilt})
    return ["Wood", "Gilt"], slots, report


def by_slot(names):
    """For builders that tag their parts (figkit.tag_parts): the slot is already each face's material index."""
    def classify(bm):
        slots, count = {}, [0] * len(names)
        for f in bm.faces:
            i = f.material_index if f.material_index < len(names) else 0
            slots[f.index] = i
            count[i] += 1
        return list(names), slots, [{"part": n, "faces": c} for n, c in zip(names, count)]
    return classify


def by_group(obj_name, group_to_part, names):
    """For meshes with part vertex groups (the ambient whale): each face goes to the part of the group holding most
    of its weight; groups not listed fall to names[0]."""
    def classify(bm):
        import bpy
        vg = {g.index: g.name for g in bpy.data.objects[obj_name].vertex_groups}
        dl = bm.verts.layers.deform.active
        slots, count = {}, [0] * len(names)
        for f in bm.faces:
            tot = {}
            for v in f.verts:
                for gi, w in v[dl].items():
                    tot[gi] = tot.get(gi, 0.0) + w
            best = max(tot, key=tot.get) if tot else None
            part = group_to_part.get(vg.get(best), names[0])
            i = names.index(part)
            slots[f.index] = i
            count[i] += 1
        return list(names), slots, [{"part": n, "faces": c} for n, c in zip(names, count)]
    return classify


PC = ML.painted_carving
SCHEMES = {
    "plain-bow": dict(file="plain-bow/plain_bow.blend", prefix="Figurehead_PlainBow", classify=plain_bow,
                      materials=lambda: {"Wood": ML.carved_wood("FB_Wood", facets=0.5), "Gilt": ML.gilt("FB_Gilt", gold="#a3864c", bole="#7a5530")},
                      lod1=1200, lod2=260),
    # the sheet's gull: weathered white paint, the wings a soft grey, the beak a worn yellow ochre, a dark eye
    "gull": dict(file="gull/gull_figurehead.blend", prefix="Figurehead_Gull", classify=by_slot(["Body", "Wing", "Beak", "Eye"]),
                 materials=lambda: {"Body": PC("FG_Body", "#cfc6b4", light="#a08a6c", dark="#6e5a44", wear=0.4, grain="Y"),
                                    "Wing": PC("FG_Wing", "#aaa69d", light="#a08a6c", dark="#6e5a44", wear=0.42, grain="Y"),
                                    "Beak": PC("FG_Beak", "#c49a3e", wear=0.3, grain="Y"), "Eye": PC("FG_Eye", "#1c1714", wear=0.1, rough=0.35, facets=0.0)},
                 lod1=1500, lod2=300),
    # the sheet's whale: slate blue-grey paint worn to pale oak in streaks, ivory teeth, a dark eye
    "whale": dict(file="whale/whale_figurehead.blend", prefix="Figurehead_Whale", classify=by_slot(["Paint", "Teeth", "Eye"]),
                  materials=lambda: {"Paint": PC("FW_Paint", "#4d5864", light="#a89478", dark="#7a6a58", wear=0.5, grain="Y", patch=(4.0, 0.6)),
                                     # (pale grey-tan streaks along the grain, as on the sheet; the first try's
                                     # warm wood in round patches read as rust blotches)
                                     "Teeth": PC("FW_Teeth", "#d6cab0", wear=0.2, facets=0.2),
                                     "Eye": PC("FW_Eye", "#241c17", wear=0.1, rough=0.35, facets=0.0)},
                  lod1=1600, lod2=320),
    # the sheet's serpent (6 Dec): sea-green paint worn to pale grey oak along the grain, small carved scales on the
    # body (normal only), the belly, its plates and the bracket pale weathered wood, the crests and frills a deeper green, a dark eye
    "sea-serpent": dict(file="sea-serpent/sea_serpent_figurehead.blend", prefix="Figurehead_SeaSerpent",
                        classify=by_slot(["Body", "Belly", "Fin", "Eye"]),
                        materials=lambda: {"Body": PC("FS_Body", "#66795f", light="#a99a80", dark="#75664f", wear=0.56, grain="Y",
                                                      patch=(3.0, 0.6), scales=0.6, scale_size=0.028, alt="#b4aa92"),
                                           "Belly": PC("FS_Belly", "#b4aa92", light="#a99a80", dark="#75664f", wear=0.3, grain="X", facets=0.4),
                                           "Fin": PC("FS_Fin", "#4b6a52", light="#a99a80", dark="#75664f", wear=0.5, grain="Y", patch=(4.0, 0.6)),
                                           "Eye": PC("FS_Eye", "#221b16", wear=0.1, rough=0.35, facets=0.0)},
                        lod1=1800, lod2=360, lod2_min_part=0.1),    # LOD2: body, tail and bracket only (under a stud)
    # the sheet's kraken (6 Dec): dark weathered oak under an old dark stain, worn through to warm brown wood on the
    # curls' edges and the high points; the suckers a little warmer and more worn, a dark eye
    "kraken": dict(file="kraken/kraken_figurehead.blend", prefix="Figurehead_Kraken", classify=by_slot(["Body", "Sucker", "Eye"]),
                   materials=lambda: {"Body": PC("FK_Body", "#5f564e", light="#8c6a4b", dark="#5a4130", wear=0.5, grain="Z", patch=(3.0, 0.45)),
                                      "Sucker": PC("FK_Sucker", "#6e5a49", light="#957254", dark="#5a4130", wear=0.55, grain="Z", facets=0.3),
                                      "Eye": PC("FK_Eye", "#1e1915", wear=0.1, rough=0.35, facets=0.0)},
                   lod1=1800, lod2=360, lod2_min_part=0.1),
    # the sheet's Lady of the Lantern (6 Dec, Q22): an unpainted figure in pale limed oak (gown, face, hands, hair a
    # little warmer and darker), the cloak in old slate blue-grey paint worn back to the wood along the folds, the
    # corbel in the same pale oak, the lantern in aged brass with sooty glass. Grain runs up the figure (Z).
    # (first bake: the cloak read as a clean saturated blue against the sheet's dusty grey-blue, the oak flat)
    "lady-of-the-lantern": dict(file="lady-of-the-lantern/lady_figurehead.blend", prefix="Figurehead_LadyOfTheLantern",
                                classify=by_slot(["Wood", "Robe", "Cloak", "Skin", "Hair", "Sash", "Brass", "Glass"]),
                                materials=lambda: {"Wood": ML.carved_wood("FL_Wood", light="#c6ad86", dark="#8e7050", grey_="#a39a8a", weather=0.3),
                                                   "Robe": ML.carved_wood("FL_Robe", light="#c5aa83", dark="#86684a", grey_="#a39a89", weather=0.28),
                                                   "Cloak": PC("FL_Cloak", "#69737b", light="#b39b77", dark="#7a654d", wear=0.52, grain="Z", patch=(3.0, 0.7)),
                                                   "Skin": ML.carved_wood("FL_Skin", light="#ceb58f", dark="#987a58", grey_="#aaa190", weather=0.18, rough=0.64),
                                                   "Hair": ML.carved_wood("FL_Hair", light="#b39571", dark="#7c6046", grey_="#9a9182", weather=0.25),
                                                   "Sash": ML.carved_wood("FL_Sash", light="#bea37d", dark="#8a6c4e", grey_="#9e9585", grain="X", weather=0.25),
                                                   "Brass": ML.metal("FL_Brass", "aged_brass", patina=0.25, weathering="v2"),
                                                   "Glass": ML.glass("FL_Glass", "#e6d9b4", 0.25, 0.3)},
                                lod1=2000, lod2=400),
    # the living whale in the bay (not a figurehead; the same Stage B pipeline). README: LODs ~4.8k / 1.5k / 600.
    "ambient-whale": dict(file="../ambient-whale/ambient_whale.blend", prefix="AmbientWhale",
                          classify=by_group("AmbientWhale_LOD0", {"Jaw": "Jaw", "Eye": "Eye"}, ["Skin", "Jaw", "Eye"]),
                          materials=lambda: {"Skin": ML.whale_skin("AW_Skin"), "Jaw": ML.whale_skin("AW_Jaw", kind="jaw"),
                                             "Eye": ML.flat("AW_Eye", "#16120f", rough=0.15)},
                          lod1=1500, lod2=600),
}

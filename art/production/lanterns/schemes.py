"""Each lantern's materials, in one place: texture_lanterns.py (material pictures) and bake_lanterns.py (the game
texture sets) both build them from here, so the baked maps always match the pictures that were reviewed.
Recipes live in art/production/tools/matlib.py (one per metal, shared by every lantern)."""
import matlib as ML

# per design: frame metal, second metal, glass tint, frost, soot (how each lantern keeps its identity), and which
# weathering of matlib.metal it uses. v2 (3 Dec): Brass (floor blotches fixed) and Moonlight (aged pewter); the other
# three stay on v1, which their baked sets were made from, until the material review asks for a re-bake.
SCHEME = {
    "brass":      dict(frame="aged_brass", trim="aged_brass", glass="#f2ead8", frost=0.0, soot=0.3, weather="v2"),
    "sea-green":  dict(frame="bronze", trim="bronze", glass="#4f9a74", frost=0.02, soot=0.2),
    "harbor-red": dict(frame="tarnished_copper", trim="aged_brass", glass="#b0281c", frost=0.0, soot=0.2),
    "moonlight":  dict(frame="aged_pewter", trim="aged_pewter", glass="#c8dcf0", frost=0.32, soot=0.12, weather="v2"),
    "storm":      dict(frame="storm_iron", trim="storm_iron", glass="#dfe8dc", frost=0.0, soot=0.35),
    "twin":       dict(frame="polished_brass", trim="polished_brass", glass="#f0ece4", frost=0.3, soot=0.15),
}
BODY = ("Frame", "Trim", "Lamp", "Wick")      # the slots that share one baked set; Bracket and Glass stay separate


def weathering(name):
    return SCHEME[name].get("weather", "v1")


def materials(name):
    """Material slot name -> procedural material (slots as in lankit.MATS). The bracket is the ship's shared fitting:
    it keeps v1 on every lantern (it is not baked; it will use the ship's iron set)."""
    S, w = SCHEME[name], weathering(name)
    return {"Frame": ML.metal("L_Frame", S["frame"], scale=1.0, weathering=w),
            "Trim": ML.metal("L_Trim", S["trim"], scale=1.0, weathering=w),
            "Glass": ML.glass("L_Glass", S["glass"], S["frost"], S["soot"]), "Bracket": ML.metal("L_Bracket", "worn_iron"),
            "Lamp": ML.metal("L_Lamp", "aged_brass", patina=0.2, weathering=w), "Wick": ML.wick("L_Wick")}

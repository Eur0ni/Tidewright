# Ambient sperm whale: Stage A, geometry

**Status (1 Dec 2026): geometry checkpoint. STOP for Jakub's and ChatGPT's review.** No materials, no rig, no
animation, nothing in Roblox. This is the animal swimming in the bay (it replaces the plain-part placeholder in
`prototypes/board-look`). The carved Whale **figurehead** is a separate task (`../figureheads/`).

![checkpoint](checkpoint-geometry.jpg)

## What it is
- **One editable quad mesh**, built by `build_whale.py` from measured cross-sections (a loft along the body), saved
  as `ambient_whale.blend`. It can be edited by hand like any Blender model.
- **Anatomy, from an adult male (16 m):**
  - a tall, boxy head about a third of the length, with a level top and a blunt front face;
  - a long, narrow lower jaw set under the head;
  - small paddle-shaped pectoral fins, low behind the corner of the mouth;
  - full girth to about 60% of the length, then a taper;
  - a low rounded dorsal hump two thirds back, then five knuckles along the tail stock's ridge;
  - a deep, narrow tail stock with a keel underneath;
  - wide, swept horizontal flukes with a centre notch.
- No reference picture for this whale is on this laptop: ChatGPT's board concept is in the art pack, which is not in
  Git. The shape follows the real animal's proportions.

| | |
|---|---|
| Triangles | 3,212 (1,532 quads, closed: 0 open edges) |
| Size | 16.0 m long, 4.67 m across the flukes, 3.48 m tall |
| Frame | head toward -Y, up +Z, the whale's left = +X (like the ship); origin on the centre line 6.5 m behind the snout |
| Parts (vertex groups) | Body 914 verts, Jaw 158, Fin_L 110, Fin_R 110, Flukes 324 |
| Attachments (empties) | `ATT_Spout` (single blowhole, front left of the head, aimed forward and left), `ATT_FlukePivot`, `ATT_JawHinge` |

Numbers: `whale-facts.json`. Views: `renders/` (side, front, rear, top, two three-quarters, two wireframes).

## Known simplifications (for Stage B, or for the review to call out)
- The front face closes on one centre point. The wireframe shows the fan; smooth shading hides it.
- The jaw tip is a small cone.
- Wrinkled skin, the eye and the blowhole's S-shaped slit are not modelled. They come in Stage B as normal-map
  detail.

## Plan after approval (not started)
- **Stage B:** UVs; one 512 px skin set (dark grey-brown, white lip and belly marks, wrinkles in the normal map).
  LODs: LOD0 about 3.2k triangles (harbor and close views); LOD1 about 1.2k; the board piece about 600 (the brief
  asks for about 2,000, but from 600 studs the whale is only a few pixels).
- **Rig and motion:** a spine chain (about 6 bones), flukes, jaw and fins. Swim, surface, spout (a particle effect
  at `ATT_Spout`) and fluke-up dive, made as Roblox animations. Or the brief's lighter option: 3 baked poses.
- **Its size in the bay** is chosen at import (true scale next to the 40 m ship, or smaller so it reads on the board).

## Rebuild
```
blender -b --factory-startup --python build_whale.py -- .
blender -b ambient_whale.blend --factory-startup --python render_clay.py -- renders
powershell -ExecutionPolicy Bypass -File sheet.ps1 renders checkpoint-geometry.jpg "<title>" "<facts>"
```
On the second laptop: build in about 5 s, eight Workbench views in about 15 s.

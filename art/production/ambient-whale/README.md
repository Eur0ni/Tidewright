# Ambient sperm whale: Stage A, geometry (version 2)

**Status (1 Dec 2026): GEOMETRY REVIEW READY. Stop for Jakub's and ChatGPT's review.**
- No materials, no rig, nothing in Roblox yet.
- This is the living whale in the bay (it replaces the plain-part placeholder in `prototypes/board-look`).
- The carved Whale figurehead is a separate asset (`../figureheads/`).

![checkpoint](checkpoint-geometry.jpg)

## How it was made
- **The side profile is measured, not guessed.** `reference/male16_profile.csv` is the top and bottom edge of the 16 m
  physically mature male in the sperm whale scale chart by Steveoc 86 (Wikimedia Commons, CC BY-SA 4.0,
  `reference/sperm-whale-scale-chart-steveoc86-ccbysa4.png`), traced column by column at 30.4 px per metre.
  - The body's top line, belly line and hump follow that trace.
  - The red line in `renders/7-reference-outline-side.jpg` is the raw trace, drawn over the model.
- **The widths (seen from above) are an estimate** from top-view anatomy; this is the part to judge by eye.
- **One editable mesh** built by `build_whale.py` from cross-sections (a loft along the body), saved as
  `ambient_whale.blend`.
- **Anatomy, with sources:**
  - head 35.6% of the length (a 16 m mature male's head is about 35-36%: chart description, Wikimedia Commons);
  - a tall, blunt block that pinches into a narrow chin over a long, narrow, underslung lower jaw;
  - one S-shaped blowhole at the front of the head, offset to the left, so the blow goes forward and left
    (FAO species sheet; Duke SEAMAP);
  - small eyes low on the head, just behind and above the corner of the mouth;
  - short, rounded, paddle-shaped flippers;
  - a low rounded hump about 64% along the body, then five small knuckles on the tail stock's ridge;
  - a deep, narrow tail stock with a keel underneath;
  - broad, swept flukes 4.4 m across (sources give 4.0-4.6 m), notched in the middle.

| | |
|---|---|
| Triangles | 4,820 (`whale-facts.json`) |
| Size | 16.0 m snout to fluke notch (16.4 m to the fluke tips), 2.88 m tall (the chart: 2.86 m), 4.4 m across the flukes |
| Frame | head toward -Y, up +Z, the whale's left = +X (like the ship); origin on the body 6.5 m behind the snout |
| Parts (vertex groups, for the rig) | Body, Jaw, Fin_L, Fin_R, Flukes, Blowhole, EyeLid, Eye |
| Attachments | `ATT_Spout` (blowhole, aimed forward-left), `ATT_FlukePivot`, `ATT_JawHinge` |
| Topology | quads along the body in even rings (bends cleanly on a spine chain); the blowhole lips are small open strips |

## On the strategy board (`renders_board/`)
The whale is seen beside the real board ship (LOD2 from the approved ship .blend), at true relative scale, with the
game's camera (52 deg down, field of view 50). The `-x3` / `-x4` pictures blow up the middle with real pixels.
- At true scale the whale is 6.8 studs long; the ship is 17.
- From the start view (600 studs) the whale is only a few pixels.
- At 140 studs it reads as a dark log.
- **Decision for the review:** keep true scale (and let a spout puff and a foam ring make it visible), or show it
  1.5-2x bigger on the board.

## Known simplifications (Stage B)
- The skin wrinkles behind the head, the white lips and the eye's detail go into the normal and colour maps.

## Plan after approval
- **Stage B:** UVs and one 512 px skin set; LODs of about 4.8k (close views), 1.5k and 600 (board).
- **Rig and motion:** a spine chain (about 6 bones), flukes, jaw and fins; slow swim, surface, spout (particles at
  `ATT_Spout`), and a fluke-up dive.

## Rebuild
```
blender -b --factory-startup --python build_whale.py -- .
blender -b ambient_whale.blend --factory-startup --python render_clay.py -- renders
blender -b ambient_whale.blend --factory-startup --python render_board.py -- renders_board
powershell -ExecutionPolicy Bypass -File crop_board.ps1 renders_board
powershell -ExecutionPolicy Bypass -File sheet.ps1 <folder of the pictures> checkpoint-geometry.jpg "<title>" "<facts>"
```

# Phase 3 prototype: one harbor at dusk

**In the game since 28 Nov 2026** (Jakub: "put it in"): `harbor.py` is now the source of the real models. Change a
model: edit `harbor.py`, run it, Import 3D `out/HarborKit.glb` (Scale Unit: Stud), run
`require(game.ServerStorage.Tools.HarborKitImport:Clone()).split()`, save the place, then write the models to
`assets/` with `rojo syncback` (a scratch project mapping `ServerStorage.HarborKitImport` to a folder; see the commit
"Phase 3 models into the game's assets"), and rebuild the map with `tools/BuildWorld`. The text below is from the
prototype days.

**A prototype, not in the game.** One home island, its dock and one medium ship, made in Blender from a script, shown
in Studio in a clearly named test folder far from the real bay. Nothing in the game changes. If you like it, say
"put it in"; then the models go through Import 3D and replace the bay's grey blocks (Phase 3 in docs/DESIGN.md).

Pictures: `Check when back/phase3-prototype/` (1 the harbor, 2 the game's high camera, 3 at the water).

## Look at it in Studio
Edit mode, in the command bar (View -> Command Bar) or through the Studio MCP:

```lua
local P = require(game.ServerStorage.Tools.Prototypes.Phase3Harbor:Clone())
P.build()               -- makes Workspace."PROTOTYPE_Phase3_Harbor (not the real bay)" at x = 3000
P.view(1)               -- a camera with the "dusk" look: 1 the harbor, 2 the game's tilt zoomed in, 3 at the water,
                        -- 4 exactly the game's camera (600 studs, 52 degrees down, field of view 50)
P.view(4, "golden")     -- another look: dusk, bluehour, golden, moonlit, afternoon (P.LOOKS)
P.view(0)               -- the game's own lighting back (always do this before saving the place)
P.remove()              -- deletes the folder
```

## The whole bay (`6-whole-bay.jpg`, `7-great-port.jpg`)
After "looks good, continue" (still a prototype, not in the game) the set grew to every island kind and three ship
sizes, and `P.buildBay({ ownerRim = true })` lays out **all 21 islands at their real places** (Config/Map), harbors
facing the middle, docks, the real bay's faint lanes and the start of a match (each captain owns home + reef; a medium
ship at each home pier, a small one sailing to the reef, three large ones near the great ports). Cameras 5-8:
`P.view(5, "golden")` the game camera as a match starts, `6` zoomed in on your harbor, `7` low over the water, `8` a great
port. **Owner-coloured rims** (`ownerRim`) are what make ownership readable from the game camera; without them the
banners are too small up there.

| Model | Triangles | Budget | What |
|---|---|---|---|
| IslandGreat (r 19) | 1,482 | 3,000 | quay and pier, a little town of 3 houses, a red-banded lighthouse, banner |
| IslandCove (r 14) | 952 | 2,000 | wooded: 6 pines, a fisher's hut over a little beach, banner |
| IslandReef (r 13, low) | 816 | 1,500 | bare rock, a beacon lamp, a small banner |
| ShipSmall | 562 | 900 | the medium ship at 0.7x: one mast, ~12 long |
| ShipLarge | 726 | 2,200 | two masts and sails, ~23 long |
Whole bay at the start of a match: about 40,000 triangles (21 islands, 9 docks, 15 ships).

## Which light? (`Check when back/phase3-prototype/4-which-light.jpg`)
Five looks on the same models, each from up close and from the game's own camera:
| Look | Hour | Up close | From the game camera |
|---|---|---|---|
| dusk (the first) | 17:45 | moody, lantern pools | the island almost disappears |
| blue hour | 17:45 | cool, calm | navy sea, the island dim |
| golden | 17:20 | the low sun on the stone, sunset glow | readable, long shadow |
| moonlit | 17:50 | cold, lanterns glow most | deep blue, the island dim |
| afternoon | 16:35 | warm, the clouds in the sea | the most readable |

**My pick: golden or afternoon.** At the game's zoom an island is a few dozen pixels wide, so light alone isn't enough:
Phase 3 islands also need something light-coloured on top that reads from far away, not only dark turf and cliffs.
Tried on the prototype island (`5-rim-and-banner.jpg`): **a pale stone rim** along the top edge (an outline you can
see from the game camera; up close it reads as a stone lip) and **the owner's banner** by the house (the captain's
colour, faces the camera). +96 triangles: the island is now 1,502 of 3,000.

The meshes are made in code (EditableMesh), so **nothing is uploaded**, and they are **not saved with the place**: after
reopening Studio, run `P.build()` again. The camera can be moved freely after `P.view`.

## What's in it
| Model | Triangles | Budget | Pieces |
|---|---|---|---|
| Island (home harbor, radius 22, top 9 over the water) | 1,502 | 3,000 (21 islands: ~63k) | wet dark stone at the tide line, grey-blue cliffs, a pale stone rim, turf sloping down to a stone quay, a harbor master's house with warm windows and the owner's banner, 5 dark pines, boulders, 3 lanterns |
| Dock (an 18-stud pier off the quay) | 788 | 1,000 | weathered planks in two tones, wet pilings, iron bollards, barrels, a rope coil, a lantern at the end |
| Ship (medium, ~17 long) | 562 | 1,500 (~40 ships: ~60k) | tarred hull, plank deck, low rails, stern cabin with lit windows and a stern lantern, mast and yards, a square sail and a pennant in the captain's colour, a canvas jib |

Faceted low-poly (flat normals) with Roblox's own materials (Slate, Basalt, Wood, WoodPlanks, Fabric, Metal, Neon):
no textures of our own, so no uploads. The wet stone shines a little (reflectance). "Paint" pieces (sail, pennant) are
the captain's colour (seat 1 here): the game would tint them per captain.

The prototype's dusk: ClockTime 17.75 (under 17.8, lesson `clocktime-dusk-goes-black`), a thin sea fog, a sunset sky
(see below), cool shadows, warm PointLights in every lantern and window.

## Files
- `harbor.py`: the Blender script (all three models). Run: `blender -b --factory-startup --python prototypes/phase3-harbor/harbor.py`.
  It prints the triangle report.
- `out/Phase3Harbor.glb`: the three models side by side for Import 3D later (front at -Y; pieces named
  `<Model>__<Material>__C_<hex>`, neon `N_<hex>`; roblox-brain `glb-import-loses-colours`, `glb-import-faces-backwards`).
- `tools/Prototypes/Phase3HarborData.luau`: the same triangles for the Studio preview (generated, don't edit).
- `tools/Prototypes/Phase3Harbor.luau`: builds the preview and the dusk view.

## Notes and open questions for Jakub
- **The game's high camera is too dark at dusk** (picture 2): from above the sea reflects the dark upper sky and reads
  black, and the islands are dim. The real bay has the same problem today. Phase 3 needs a lighter look for that camera
  (a moon, more ambient light, a lighter sea), or a slightly earlier hour. Your call.
- **The sky** is "Classical Sunset Sky" by 93i Interactive (Creator Store 15502592084, an original render, Creative
  Commons BY-SA: free to use, credit them if it ships). Only for the preview; checked: one Sky, no scripts. The place
  itself has no Sky (Roblox's default daytime clouds).
- **The sails** use Roblox's Fabric material, which reads as coarse cloth up close. Plain SmoothPlastic would look
  cleaner; easy to switch.
- **Next steps if you say "put it in":** Import 3D of `out/Phase3Harbor.glb` (or one file per model), the 3 ship sizes,
  the other island kinds (great port, cove, reef), lighthouses, then the bay builder places them instead of blocks.

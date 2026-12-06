# Close-inspection islands (Q26) - benchmark H1, waiting for the owners

**Why close zoom looked like blocks:** the board islands never had detailed architecture. settle_v4 houses are boxes
(~145 triangles each, windows painted as black squares); kit v6 "LOD0" is the same boxes on denser terrain. The
detailed Blender architecture existed only as the nine approved spawn-harbor buildings (`harbor/`).

**What this does:** H1 (Saltmere, home 1) rebuilt from its own board seed, so the plots, paths, quay, pier and 30
trees stay where the board has them, with:
- the approved harbor buildings' **LOD1** at miniature scale (0.075-0.115 of true size, lighthouse 0.12), fitted
  to each plot (`fit()`, trades near the quay, least-used first). In Roblox they are clones of `tools/HarborV2Art`, so
  **no new building upload and no new texture memory**;
- new Blender geometry: coursed-stone quay wall with coping, landing steps and bollards; planked pier on posts with
  braces and a ladder; cobbled lanes with kerbs (miniature setts); retaining and drystone garden walls with gates;
  shore rocks; boulders; the watchtower; a boat; pines2 trees (LOD1 needle cards);
- the 16k terrain (47k raw, decimated), its own 1024 bake; the stonework its own 1024 bake.

| Part | Triangles |
|---|---:|
| Buildings (11) | 73,943 |
| Terrain | 16,000 in Blender, 7,725 exported (underwater faces dropped) |
| Stonework, pier, rocks | 5,518 |
| Pines | 14,828 |
| **Total** | **~110k** (IslandLod0 budget 200k: one close-up island + room for a second smaller one) |

## Files
- `build_home_closeup.py`: builds `H1_closeup.blend` and `H1-closeup-facts.json` (where each building goes, in
  Roblox coordinates); `-- render=30,60,140 samples=24` renders the game camera views into `renders/`.
  Checks: same plan as the board (seed, 10 buildings, kinds, 30 trees), no building overlap (OBB), nothing floating,
  every building on the measured terrain.
- `export_home_closeup.py`: bakes and writes `roblox_export/closeup_h1/h1_closeup.glb` (local, git-ignored).
- `closeup_data.js`: writes `tools/IslandCloseupData.luau` from the two JSON files.
- Roblox: `tools/IslandCloseup.luau` builds `ReplicatedStorage.BoardCloseup.H1.LOD0` from HarborV2Art + the imported
  ground `assets/BoardCloseup/H1Ground.rbxm`; `DevBuild.on()` calls it (switch `DevIslandLod0`). IslandArt shows it
  within 90 studs of the camera (gone past 120), at most 2 islands (1 on phones); the ownership ring fades from 110
  to 35 studs (keeps 30%), the near shipping lanes from 100 to 30 (keep 35%).

## Re-import after a Blender change (one upload per file)
1. Run the two Blender scripts one at a time (this laptop runs out of memory with two, or with Studio open).
2. `node art/production/islands/closeup/closeup_data.js`.
3. Studio, Import 3D (Ctrl+M) the glb: Scale Unit **Stud**, Creator **Me**. Move the 5 MeshParts into a Model
   `ReplicatedStorage.Assets.BoardCloseup.H1Ground` (name each part after its parent model, e.g. `H1C_Terrain`) and
   save it to `assets/BoardCloseup/H1Ground.rbxm`. The builder puts each part at its Blender centre and turns it back
   180 degrees (Import 3D still turns the mesh; its reported Orientation says 0 now, but the turn is real).
4. Pine colours come from the part (`PINE_LOOK` in IslandCloseup, as HarborV2.LOOK): Import 3D leaves them grey,
   which made white trees.

## Known gaps (for the owners' review)
- Two building models repeat (FishermanCottage, TownhouseWide), on opposite sides of the town. A palette swap
  would fix the "same model twice in one view" rule.
- Grass is one flat green; no shrubs or flowers yet.
- Raycasts hit the terrain's collision shape (rough), not the drawn surface; only the camera uses them.

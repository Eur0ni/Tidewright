# Board art integration: development-only preparation (not wired into the game)

What the island art (kit v6, board v5) gives a later integration, and what the game would need. Nothing here is in
`src/`, and nothing in the game changes until the owners approve an integration step. Data: `../board/board-v5-manifest.json`.

## What the art provides, per island
- **Base island** at two detail levels: LOD1 for the closest zoom (homes about 4.2-4.5k triangles, great ports about
  3.7k, coves 2.4k, reefs 1.9k) and LOD2 for the full board (about 0.6-1.4k). Turned for the gameplay camera
  (`harbor_faces_deg`); island centres, sizes, rings and lanes unchanged.
- **Fort** at the same two levels, its own object: shown only when the game says a fort stands on the island
  (decision A). About 1.1k triangles at LOD1 and 0.25k at LOD2. The flag uses its own material ("FortFlag") for the owner's colour.
- **Fort point** (`fort.point_roblox`): the fort's yard centre in game coordinates (what `Root.Fort` is today).
- **Art berth** (`berth_art.roblox`): where a ship rests at the harbor mouth, kept at least 25 degrees off every lane.

## What the game would need (each one a separate decision)
1. **Berths:** `BoardView.berth` places ships on the side facing the bay's middle (`berth_game_now`). With harbors
   turned toward the players, the ships belong at the art berths: read a `Berth` attachment from the island model when
   it has one. `TideSailing` already sails round an island's edge into its berth, so moves keep working.
2. **Order arrows:** they are straight lines from berth to berth. From a harbor on the far side they would cross
   the island: start them at the island's edge facing the target.
3. **Forts:** `syncForts` builds a stone tower at `Root.Fort`. Swap in the island's fort model (LOD1/LOD2), with
   the flag tinted the owner's seat colour. The +1 defence rule does not change.
4. **Detail switch:** `IslandLod.luau` (this folder): LOD1 within 300 studs of the camera, LOD2 beyond, hysteresis
   275/325 so nothing flickers; tested offline (`node art/production/islands/integration/test_offline.js`, 6 tests).
   A small client controller calls `IslandLod.update` every few frames and swaps the models. Tune 300 in Studio.
5. **Light:** in the renders (sun from 215 degrees, 48 up) seat 1's camera looks toward the sun and the water shows
   a big glare. Check the game's sun from all six seats when the art goes in.
6. **Whale** (Q17 direction): the uploaded skeletal clips (swim, surface, dive) played by a light client-side
   controller (path, transitions, random surfacing intervals, spout particles in sync); decorative only, never in the
   way of ship selection, movement, rings or readability; 1.5x board scale.

## Not checked yet
Roblox import (triangles, materials, draw calls), frame time on phones, the real switch distance, how the fort models
look in Roblox lighting. Blender counts are not Studio performance (`../../PERFORMANCE.md`).

# The spawn harbor, reworked (PROTOTYPE, not in the game)

Jakub (28 Nov): "the island where u spawn needs a rework ... so it more lively". He brought ChatGPT's pictures on
29 Nov (`art/TIDEWRIGHT_Art_Pack/02_Spawn_Harbor`, not in Git): an eye-level scene, a plan with ten numbered places and
a props sheet. `town.py` builds that plan with the same Blender kit as the islands and today's lobby.

## What's in it (the plan's numbers, seen from the sea, the houses at the back)
1. **The spawn**: a brass compass rose set in the paving, a lamp post each side, 11 studs in front of the houses (room
   for Roblox's camera behind you).
2. **The captains' table** under a sail canopy on four roped posts, a lantern hanging over it, flower pots, and
   **bunting in the six captains' colours** round the canopy and out to the houses. The six chairs keep their
   captain-coloured cushions (now on the backs too) and their names (Chair1..6), so Take a seat still works.
3. **The Chandler's stall** (right of the table): canvas roof, shelves of rope and folded sailcloth, paint pots, a
   lantern, oars, a hanging sign. Its collider is still named `Chandler` (the shop's prompt).
4. **The big ship** moored along the left side, with mooring lines.
5. **Six stone townhouses** across the back: two storeys, shutters in green / blue / red, flower boxes, a dormer, a
   chimney with a clay pot, a lamp by each door, ivy, gulls on the ridges.
6. **The fish market** (left of the table): fish on ice under a blue-and-cream awning, baskets, a barrel.
7. **The tavern**: the left end of the row, a sign with a tankard, barrels by the door.
8. **The lighthouse** on a heap of rocks off the back-right corner: white tower, red band, gallery, glowing lamp room.
9. **The fishing pier** from the right edge out to the lighthouse: planks on posts, rope rails, two lamps, two rowing
   boats tied beside it. You can walk on it.
10. **A rowing dinghy** at the front steps, tied to an iron post.

Plus: a cobbled square with a kerb of big slabs, bollards and rope along the sea edges, worn benches facing the sea,
crates, barrels, a net drying, a notice board, harbor lamp posts, and **harbor folk** like the props sheet: a fisherman
mending a net by the ship, a dockworker rolling a barrel, the fish seller behind her counter, an old sailor with a
white beard on a bench, and a cat. 13,692 triangles (today's lobby: 4,222), 20 lamps, 55 colliders.

## Pictures
- `out/blender-plan.jpg`, `out/blender-eye.jpg`, `out/blender-spawn.jpg`: quick Blender renders (`render.py`) for
  checking the layout. Not the game's look.
- The real look: in Studio (below), cameras 12-15.

## Look at it in Studio
Edit mode, Command Bar (Rojo connected, so `tools/Prototypes` is there):
`local P = require(game.ServerStorage.Tools.Prototypes.Phase3Harbor:Clone()) print(P.buildSpawn()) P.view(13, "afternoon")`
(12 = just spawned, 13 = the plan from the sea, 14 = eye level like ChatGPT's scene, 15 = from the sea past the ship;
`P.buildSpawn({ colliders = true })` shows the colliders in see-through red). Before saving: `P.view(0) P.remove()`.

## Changing it
Edit `town.py`, then `blender -b --factory-startup --python prototypes/spawn-harbor/town.py` (writes
`tools/Prototypes/SpawnHarborData.luau`, `tools/Prototypes/SpawnHarborColliders.luau`, `out/SpawnHarbor.glb`).

## To put it in (after Jakub's "put it in")
- Import 3D `out/SpawnHarbor.glb`, split with `tools/HarborKitImport`, `rojo syncback` to `assets/Props/SpawnHarbor.rbxm`
  (as HarborTown).
- `tools/BuildWorld`: use `SpawnHarbor` instead of `HarborTown`, read `SpawnHarborColliders` (move it to
  `tools/LobbyColliders.luau`), the spawn at the town's (0, 4.5, 4.8), the ship at the `ship` anchor (Roblox
  (42.2, 0, -2)) along the side instead of across the front.
- The harbor folk are part of the town mesh (they don't move). Later they could be real rigs with idle animations.
- Note: the Chandler is now on your **left** as you spawn (the plan has it right of the table seen from the sea).

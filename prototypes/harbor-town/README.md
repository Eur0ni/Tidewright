# The harbor-town lobby (Phase 3)

**In the game since 28 Nov 2026** (Jakub: "work on the prototype more and then put in the game"). It replaced the bare
60 x 40 wooden deck south of the bay. Pictures: `1-as-you-spawn.jpg`, `2-from-the-sea.jpg` (the first prototype),
`3-` and `4-` (the floor), `5-more-harbor-life.jpg` (stalls, net, crane, pots, gulls), `6-in-the-game.jpg`.

## More harbor life (28 Nov): `5-more-harbor-life.jpg`
Two market stalls with red-and-canvas striped awnings and goods on the counters (fish and goods; greens and bread), a
fishing net drying between two poles, a wooden crane at the quay's edge with a crate hanging over the moored ship,
lobster pots by the steps, and three gulls on the roof ridges. 4,222 triangles of the 6,000 budget.

## How it's in the game
- `lobby.py` writes three things: `tools/Prototypes/LobbyData.luau` (the preview), `out/HarborTown.glb` (for Import 3D)
  and `tools/LobbyColliders.luau` (38 invisible colliders from the same numbers as the art: the quay and its walls, the
  steps, every house and both roof slopes, the table, the six chairs, the stalls, the bell, the board, the net, the
  crane's post; crates, barrels, lanterns and pots stay walk-through like all decorations).
- Import 3D of `out/HarborTown.glb`, then `require(game.ServerStorage.Tools.HarborKitImport:Clone()).split()` and
  `rojo syncback` gave `assets/Props/HarborTown.rbxm` (as for the islands; `Check when back/MERGE_STEPS.txt`).
- `tools/BuildWorld.luau` places it where the deck was (its origin at (0, 0, 430), the front facing the bay), builds
  the colliders, moors a large ship with plain canvas sails by the crane, and puts the spawn behind the table facing it
  and the bay. Without the asset it falls back to the old deck.
- Changing the town: edit `lobby.py`, run it, Import 3D again, split, syncback (the colliders update by themselves).
- Playtested: spawn facing the table, down the steps to the water and back up, walls stop you. A tall avatar can step
  up onto the table (harmless).

## The floor (Jakub: "do b", 28 Nov): `3-floor-as-you-spawn.jpg`, `4-floor-from-the-sea.jpg`
Flagstone paving in three stone tones (a little uneven), a lighter round plaza with a dark border under the
Harbormaster's table, and a wooden boardwalk along the water's edge. Now 3,458 triangles of the 6,000 budget.

## What's in it (`lobby.py`, 11 lamps)
- A **stone quay** (64 x 46, the deck's height) with a kerb, a tide-dark foot and steps down to the water.
- A **row of six harbor houses** behind it with warm windows, two dark pines at the ends.
- The **Harbormaster's table** in the middle (docs/DESIGN.md 6: "Spawns on the foggy dock facing the Harbormaster's
  table, which glows. One line: 'Take a seat.'"): round, a sea chart and a glowing lantern on it, **six chairs with
  cushions in the six captains' colours**, one per seat. Phase 4's seats could be these chairs.
- The **Lock bell** on its post (it rings when orders lock), a **notice board** (where the Rules of the bay could hang),
  lanterns along the edge, crates, barrels and a rope coil.
- In the preview, a real large ship (`assets/Ships/ShipLarge`) is moored by the steps.

## Look at it in Studio
Edit mode, Command Bar:
`local P = require(game.ServerStorage.Tools.Prototypes.Phase3Harbor:Clone()) P.buildLobby() P.view(9, "afternoon")`
(9 = as you spawn, 10 = from the sea). Before saving the place: `P.view(0) P.remove()` (meshes made in code don't save).

## Ideas not done yet
- Phase 4: sitting in your colour's chair claims your seat; the notice board shows the Rules of the bay.
- Gulls that take off when you walk near; smoke from the chimneys.

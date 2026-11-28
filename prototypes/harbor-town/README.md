# The harbor-town lobby (Phase 3 prototype)

**A prototype, not in the game.** Today the lobby is a bare 60 x 40 wooden deck south of the bay. This is what it
could be. Pictures: `1-as-you-spawn.jpg` (the player's view; the notice board was turned to face the spawn after
this picture), `2-from-the-sea.jpg`.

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

## "Put it in" would mean
Import 3D of a HarborTown pack (as the islands: `tools/HarborKitImport`), BuildWorld places it where the deck is now
(with an invisible floor to walk on and colliders on the houses, table and chairs), and the spawn behind the table.
Later (Phase 4): sitting in your colour's chair claims your seat.

## Ideas not done yet
- Market stalls or nets, a few gulls on the roofs.

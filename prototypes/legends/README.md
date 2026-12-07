# Legends prototype: the Kraken and the Sea Serpent (Q27 Phase 6, development only)

**Status:** concept models and a light in-game prototype. Not for public players: nothing runs unless the dev switches
are on **and** `Workspace.DevMyths = true` (false by default, even in `DevBuild`). Needs Jakub's yes before it is ever
considered for a real game.

## What they are (original designs for this game)
- **The Kraken**: a giant cephalopod of northern sea tales. A tall maroon mantle with mottled dark spots and pale
  speckles near its top, two fin flaps, large amber eyes with wide dark pupils low on the head, eight arms and two
  longer club tentacles with pale suckers on their inner sides. About 6 studs of mantle above the water, arms 6-10
  studs. It rises at the bay's edge, its arms sway and curl in slow travelling waves, then it sinks.
- **The Sea Serpent**: 26 studs long, deep teal with darker saddle bands, a row of pale flank spots, a bronze scaled
  belly, a low crest of short spines and two blunt brow horns; pale green-gold eyes. It swims along the bay's edge with
  its head raised while humps roll back along its body.
- Nothing is copied from a film, game or book illustration. No gore, no symbols.

## Rules (from the brief; enforced in `src/client/Match/Ambient/MythPlan.luau`, tested in `test/client/MythPlan.spec.luau`)
- Extremely rare: one roll per match, about one match in eight, at most one sighting.
- Only at the bay's edge (385-440 studs from the middle), at least 45 studs from every lane and island; it waits if a
  ship is within 60 studs.
- Turns 3-10 only; timing from the server's phase clock, so every client sees the same moment and place.
- Never attacks, never moves or locks the camera, no cutscene, no text, reveals nothing about the match.

## Files
- Blender source: `art/production/ambient-life/build_life2.py` (also builds the humpback, basking shark and boats).
- Concept renders: `art/production/ambient-life/renders/Kraken-*.jpg`, `Serpent-*.jpg`; the sheet `concept-sheet.jpg`
  here.
- In-game: `Ambient/Myths.luau` (animation), `Ambient/MythPlan.luau` (when and where), `ReplicatedStorage.Assets.Myths`
  (`assets/Myths.rbxm`).

## How to see one in Studio
Play a match with the dev switches, then in the command bar: `workspace:SetAttribute("DevMythNow", "kraken")` or
`"serpent"` (a Workspace attribute set on the server reaches the client). Point the camera at the bay's
edge first (`DevCameraFocus`), or set `DevFollowMyth = true` to have the test camera follow it.

# Selection v2 (prototype, Q23 item 4)

**Status:** prototype only. Waiting for the owners' answer. Nothing here is in `src/`.

## The problem today (Studio, 5 Dec)
- A selected island gets a **filled gold disc** (`BoardView.select`: Neon, see-through 0.35, the ring's radius + 3).
  It covers the island's coast and buildings.
- Its gold is almost the same as the **yellow seat's** colour, so "selected" and "owned by yellow" look alike.
- Where a ship can sail, filled cream discs (see-through 0.7) do the same thing more faintly.

## The proposal
Nothing is filled. Every state is a thin line **outside** the ownership ring, so the island stays fully visible.

| State | Look |
|---|---|
| owned / free | the ownership ring (approved Q20): owner's colour / pale stone. **Unchanged.** |
| target (can sail there) | one fine ivory line, half see-through |
| hover (mouse only) | the same fine line, a little stronger |
| selected | two lines: ivory inside, dark slate just outside. It reads on dark and light water, and next to every seat colour (also white and yellow). Breathes slowly (0 to 0.3 see-through, every 2.4 s) so a phone player finds it at a glance |
| contested | **no such state in the game today.** A proposal for later: a short-dash rust ring |

## How to see it (Studio Play)
1. In Play, put `SelectionPreview.client.luau` into `StarterPlayer.StarterPlayerScripts` as a LocalScript (or paste
   it in the Command Bar's client view), then start a match (`startMatch`).
2. Tap your ship's island: the new selection shows; the old disc is hidden on your screen only.
3. Demo attributes on Workspace: `SelectionDemoContested = "G2"` shows the contested ring; `SelectionDemoHover = "C3"`
   fakes a hover for screenshots.

## What it uses
- The unit rings `Torus_thin` / `Torus_fine` from `assets/BoardDress` (Blender: `export_board_dress_glb.py`). Without
  them it falls back to thin parts.
- Read only: `Orders.selected`, `Workspace.ClientTargets`, `ArtBerths.island(id).ring`. It changes no game state.

## If the owners say "put it in"
Move the drawing into `BoardView.select` (behind a switch first), delete the disc code, keep the hover in Orders.
Check the six seat colours and the phone at full zoom again then.

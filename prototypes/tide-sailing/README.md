# Tide sailing (Phase 3)

**In the game since 28 Nov 2026** (Jakub: "number one u can put in"): on by default; `workspace:SetAttribute(
"TideSailing", false)` brings back the old straight glides to compare. The rest of this page is from the prototype.

**A prototype: switched off, the game plays as before** until Jakub says "put it in". Video: `tide-sailing.mp4`
(30 s of an AI match, the camera held at 300 studs over seat 1's side of the bay).

## What changes in the Tide
- **A move:** the ship turns its bow towards the target, sails out of its berth round the island's edge, across the
  lane on a smooth curve, round the target island, and comes about into its berth. It bobs on the swell, heels in the
  turns and leaves a white foam wake (a Trail at the stern). Before: a straight slide from berth to berth, through
  island edges.
- **A blocked move (bounce):** it sails out to just short of the target, cannon smoke puffs at its bow, and it turns
  back home along the same curve.
- **Pushed out:** a jolt and a puff where it lay, then it sails to its retreat island.
- **Sunk:** a puff, it heels right over and goes down, with a white splash.
- Same timings as before (moves 3 s of the 8 s Tide, pushes and sinkings after), so the report and sounds line up.
  Smoke is Roblox's own particle picture; no new sounds (the fight horn is already in `MatchSounds`).

## Try it
In Studio, press Play, then in the Command Bar (Server side): `workspace:SetAttribute("TideSailing", true)`.
For a close look (Studio only): `workspace:SetAttribute("DevCameraDistance", 300)` and
`workspace:SetAttribute("DevCameraFocus", Vector3.new(0, 0, -170))` hold the strategy camera there.
Remember: in this laptop's big Studio window the far bay can draw black (automatic graphics quality); pick a device
size from "Current device" above the 3D view (e.g. Average Windows).

## Files
- `src/client/Match/TideSailing.luau`: the paths (round each island's edge at berth distance, Catmull-Rom smoothed,
  walked at an even speed), bob and heel, the wake, puffs, bounce / pushed / sink.
- `src/client/Match/BoardView.luau`: uses it when `Workspace.TideSailing` is true; otherwise the old glide.
- `src/client/Match/StrategyCamera.luau`: the Studio-only `DevCameraDistance` / `DevCameraFocus` attributes.

## "Put it in" would mean
Make it the default (remove the attribute check), maybe slower moves (4 s) so the sailing reads, and check FPS on a
phone with many ships moving at once (one RenderStepped per sailing ship).

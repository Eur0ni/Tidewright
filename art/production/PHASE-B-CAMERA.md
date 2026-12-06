# Phase B: the closer inspection camera (design, not built)

**Status (5 Dec 2026):** design only. The owners said the extended camera comes next, but only after the board looks
acceptable from today's camera (Q23). Nothing here is in `src/`. Code read: `src/client/Match/StrategyCamera.luau`,
`IslandLod.luau`, `IslandArt.luau`, `Whale/WhaleRoblox.luau`.

Owner's rule: **"The closer inspection camera must expose the quality of our existing assets."** So Phase B is first a
camera, and second a list of asset gaps that the closer camera reveals. No new wildlife.

## Today's camera (facts from the code)
| Setting | Value |
|---|---|
| Pitch | fixed 52 degrees down |
| Distance | 140 to 760 studs (start 600); wheel, pinch, right stick |
| Field of view | 50 |
| Turn (yaw) | fixed per seat: that seat's home harbor at the bottom |
| Pan | drag, WASD, left stick; within 380 studs of the bay's middle |
| Island detail | LOD1 nearer than 300 studs from the camera, else LOD2 (so at the 600 start every island is LOD2) |
| Whale detail | LOD0 nearer than 90, LOD1 nearer than 260, else LOD2 (phones never LOD0) |
| Studio helpers | `DevCameraDistance`, `DevCameraFocus`, `DevCameraSeat` (Workspace attributes, Studio only) |

## What Phase B adds (proposal)
1. **Lean in.** Below 300 studs, the pitch eases from 52 to about 32 degrees as the camera comes in, and the closest
   distance drops from 140 to about 60. Above 300 nothing changes, so the strategy view stays as approved.
2. **Turn.** Q / E, a two-finger twist, or the right stick's left/right turn the view up to 45 degrees either way from
   the seat's view. It springs back when the player zooms out past 300 (the board always reads the same way at the
   strategy distance).
3. **Look at an island.** A double tap (or Y on a controller) glides the focus to that island and leans in to 90 studs.
   Back (B / Esc / the same island again) returns to the last strategy view.
4. **Nothing else changes:** the same taps, the same orders, no new HUD. The HUD stays visible.

## What the closer camera will expose (check before building)
At 1080p with field of view 50, one stud covers about 1080 / (2 x d x tan 25°) pixels: 19 px at 60 studs, 13 at 90,
8 at 140.

| Asset | Texture density today | Risk at 60-90 studs |
|---|---|---|
| Islands LOD1 (v6 atlas, 1024 px, terrain 1.7x share) | about 15-20 texels per stud on terrain | fine at 90, a little soft at 60 |
| Islands LOD2 (512 px) | about half | must never show below 300 (IslandLod already) |
| Shore foam pictures (512 px over ~71 studs) | about 7 texels per stud | soft at 60: a 1024 version for the close view, or a second detail layer |
| Shallow tint (256 px) | soft by design | fine (it is a gradient) |
| Sea mottle / swell (512 px over 512 / 128 studs) | low | the swell may tile visibly at a low pitch: check, maybe a third, finer layer near the camera |
| Ownership ring (torus, 48 x 8) | mesh | fine |
| Ships v2 (SurfaceAppearance) | made for close-ups | check the sails' edges and the LOD switch |
| Forts (Q22 meshes, vertex colour) | vertex colour | likely the weakest asset up close: check first |
| Whale (LOD0 at < 90) | made for close-ups | the spout shape at a low pitch (Q23 changed it to an upright column) |
| Harbor v2 | close-up asset | not on the board |

## Technical risks
- **The horizon.** At 32 degrees the camera sees farther: the 2048-stud water plane's edge, the Atmosphere haze tuned
  for 52 degrees, and the sky. Haze.match may need a second setting for the low pitch.
- **Tap targets.** Today's island taps hit the hidden old islands. At a low pitch a near island can cover a far one:
  pick the nearest hit (it does already) and check the ring still matches the tap area.
- **Phones.** More LOD1 islands in view at once (memory); the lean-in should cap at LOD1 for 3-4 islands. Measure in
  Studio's device emulation, and on a real phone before acceptance.
- **The phone board today (Q23, device emulation, `Media/q23-audit/after/p01-p03`):** at the start view the island
  names overlap each other and the HUD, and the HUD panels cover about half the board. Phase B should improve the
  phone framing first (where the camera rests, which labels show), before any closer inspection view.
- **Fog of war.** A turned camera must not show ships the fog hides (FogView is per ship, so it should hold; test).

## Order of work (when the owners say go)
1. A prototype behind `DevCameraV2` (Studio only): the lean-in curve and the turn. Screenshots at 140 / 90 / 60 of a
   home, a great port, a cove, a reef, a fort, a ship and the whale.
2. From those pictures, a list of asset gaps (forts and foam first), each with a fix and a cost.
3. Performance on vs off at the closest view (median and p95 frame time, memory), as in `PERFORMANCE.md`.
4. Owner review. Only "put it in" moves it into `src/`.

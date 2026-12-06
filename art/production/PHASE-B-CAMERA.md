# Phase B: the closer inspection camera (Q24: built as a prototype behind `DevCameraV2`)

**Status (6 Dec 2026):** built in Q24 as a prototype, see "What was built" at the end. The design below is from 5 Dec:
design only. The owners said the extended camera comes next, but only after the board looks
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

## What was built (Q24, 6 Dec): behind `DevCameraV2`, a prototype
- **Zoom:** continuous from 600 (the strategic view) to 30 studs, toward the cursor (mouse wheel) or the pinch centre;
  the ground point under the cursor stays put. The pitch eases from the strategic angle to 32 degrees below 140.
- **Focus and back:** F or a double tap focuses the island (60 studs); "Whole bay" (button), Backspace, Home or R3 go
  back to the remembered strategic view. The camera never moves to wildlife.
- **Turning:** only below 200 studs (Q/E, right-mouse drag, two-finger turn, the right stick); above 300 it turns back to
  the seat's own heading, so the board always reads the same way at full zoom.
- **Safety:** the eye slides in front of islands, ships and forts and stays 3 studs above the ground; the look point eases
  to the ground height, so no clipping into cliffs was seen at 30 studs from the front, back or side.
- **Detail:** the two nearest ships within 60 studs show the close-up ship (LOD0), back at 80 (never on phones). Islands
  have no LOD0: up close they are LOD1 (faceted). A close-up island pass is an asset gap for the owners.
- **Checked:** Studio Play with mouse and keys (`Reviews/q24/q24-3-camera-close.jpg`, `q24-camera-demo.mp4`).
  **Not checked:** pinch, touch turning, a controller, a real phone.

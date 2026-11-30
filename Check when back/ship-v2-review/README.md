# Ship V2: Roblox import and validation (29 Nov 2026, evening)

Branch `ui/art-pack-29nov`. V1 is still the default; V2 is only switched on for developers in Studio.
Picture sheet for ChatGPT: `Tidewright-ship-v2-import-review.jpg`; every frame is in `shots/`.
**Status: partly done. Stopped early** because Jakub started a game and free memory fell to ~400 MB. The Xbox / 1920x1080
pass and the shop re-shoot (after its fix) are still to do (see "Not done yet").

## How the switch works (reversibility)
- One switch: `ShipArt.DEFAULT = "v1"` in `src/client/Match/ShipArt.luau`. Players always get it.
- In Studio only, the Workspace attribute `DevShipArt` = `"v2"` or `"v1"` overrides it **live**: board ships, the
  harbor ship and the shop preview redraw at once. Optional: `DevShipLooks` = `"mix"` (each captain a different
  sail + hull) or `"crimson,copper"`; `DevShipRing` = `"base"` / `"thin"`.
- Proven in a playtest: switching to v1 mid-match gave 12 of 12 v1 ships, the harbor's v1 ship back and the v2 copy gone;
  switching back gave v2 again. Nothing is written into the place: the harbor swap only hides v1 on the client.
- v1 assets (`assets/Ships`, `Workspace.Dock.MooredShip`) are untouched. v2 assets: `assets/ShipsV2`.

## Source files
| File | What |
|---|---|
| `src/client/Match/ShipArt.luau` | the switch; board ships (LOD1 / LOD2 by camera distance, 225 / 265 studs dead band); captain rings; `closeUp` (LOD0) and `farPiece` (LOD2) for the harbor and shop |
| `src/client/Match/BoardView.luau` | uses ShipArt when on; redraws all ships when the switch changes; same berths and the same invisible 6x3x17 tap box |
| `src/client/Lobby/HarborShip.luau` | the moored ship: v2 LOD0 near the quay, LOD2 from far away |
| `src/client/Ui/ShipPreview.luau` + `Ui/ChandlerShop.luau` (one `preview` hook) + `Lobby/Chandler.luau` | the real ship in the Chandler's big preview for sail and hull items; paintings otherwise |
| `src/client/Match/StrategyCamera.luau` | phone re-centring (only with v2 on); start distance stays 600 |
| `tools/ShipV2Import.luau`, `tools/Prototypes/ShipV2Data.luau`, `prototypes/blender-ship/export_roblox.py` | the import from the approved Blender files (no geometry rebuilt) |

No rules, server, AI, prices or shop states changed (`git diff` touches only `src/client`, `tools`, `assets/ShipsV2`).

## A. Screenshots (all from Studio playtests of the real implementation)
1. `shots/02-harbor-v2.jpg`: v2 crimson in the real harbor (v1 for comparison: `01-harbor-v1.jpg`)
2. Shop: `shots/first-pass/` (crimson, whitewashed, copper). **First pass only**: the ship was small and dark (a
   ViewportFrame has no sky light). Fixed in code since (broadside framing, brighter light), **not re-shot yet**.
3. `03-v2-hull-close.jpg` 4. `04-v2-sails-rigging.jpg`
5. `10-board-captain-colours-close.jpg` (3 captains, fog turn 8), `06-board-v2-pc-start.jpg` (whole board)
6. `11-phone-844x390-v2-start.jpg` 7. `14-phone-667x315-v2-start.jpg` (custom Studio devices of exactly those sizes)
8. V1 vs V2: `01` / `02` (harbor), `13` / `12` (phone, close zoom)
Gameplay frames: `07-select-ship-panel.jpg`, `08-orders-move-hold.jpg`, `09-after-tide-bounce-peace.jpg`.

## B. Performance (measured; Studio on Jakub's laptop, two Studios open)
Triangles and draw calls from SceneAnalysisService (Studio's own render stats), same match, same camera, 12 ships, mixed looks.

| View | v1 tris / draws | v2 tris / draws |
|---|---|---|
| PC 1782x812, start (600 studs) | 38,786 / 88 | 61,562 / 93 |
| PC 1782x812, closest (140) | 6,240 / 61 | 33,374 / 75 |
| Phone 667x315, start, harbor ship at LOD0 (before the fix) | 61,074 / 135 | 119,226 / 147 |
| Phone 667x315, start, without the harbor close-up | 61,074 / 135 | 83,040 / 131 |
| Phone 667x315, closest | 11,082 / 87 | 30,148 / 100 |

- **Found and fixed:** the harbor's close-up ship (LOD0) cost ~36,000 triangles and 16 draw calls from the match camera
  (950 studs away, off screen). The harbor ship now switches to LOD2 beyond 320 studs (back to LOD0 under 260).
  The fix compiles but is **not re-measured yet**.
- v2 adds ~22k triangles at the start view (12 ships x LOD2) and ~5-14 draw calls. All views stay far under the
  ~600 draw calls Roblox gives as a 60 FPS reference.
- Frame rate: 27-60 FPS in Studio, too noisy to compare (v1 28.4 and v2 59.5 within one minute). **Not a device result.**
- Texture memory (GraphicsTexture) read 118-133 MB in every case, v1 and v2 alike: the tag didn't move measurably.
- Parts in the ship folder: v1 169; v2 97 at LOD2 (3 parts + ring), 277 at LOD1 (18 parts + ring).
- Design LOD counts (Blender, verified on import within 0.00 studs): LOD0 37,830 tris / 19 parts; LOD1 9,448 / 18;
  LOD2 2,187 / 3 (body+rigging atlas, sails, captain pennant).
- At graphics quality 1 (Studio was set there) the start view draws no islands and no ships, v1 or v2: the known
  draw-distance issue (`docs/DESIGN.md`, Phase 3), not caused by v2. v2 q1 start: 30,124 tris / 73 draws.

## C. Gameplay validation
- `runTests`: **65 run, 65 passed** (rules, pacts, oathbreaker, forts, blockade, fog, AI, 40 AI matches). Offline tests 66/66.
- In a v2 match, by mouse in Studio: clicking a v2 ship selected its island (panel opened); clicking a glowing
  neighbour gave a move (server: `ship 1: move C1`); Hold; Launch through More (server: `builds: H1`); agreed a peace
  offer (knot shown, +1 trade coin next turn); Ready; the Tide resolved with a fight ("Blocked at Gull Cove: 1 vs 1,
  a tie stops both") and the launch was rightly refused (the harbor was still occupied).
- Then the AI played my seat to the end (autoplay): forts built, fog turns 4 and 8, turn 12 ended, winner by the coin
  tie-break (7 vs 7 islands). **No errors from the ship code** in the Output.
- LOD swap check on all 12 ships: no move, no turn, no size change, same captain colour (pennant = ring), same look on
  both levels, tap box unchanged. Hysteresis sweep through 225/265: 2 swaps, no flicker.
- Phone re-centring against the live HUD plates (clock, coin, captains, Ready), all six seats identical:
  844x390 9 -> 15 of 21 islands clear; 667x315 8 -> 12 of 21. Lower than the Blender estimate (13 -> 18).
- Rings: matte (SmoothPlastic), no collision, CanQuery off, base style (17.6 x 8.2) on touch screens, thin on PC.
  Readable but small at the start view; clear at close zoom.

## Remaining issues (found, not in this stage's scope)
- At 667x315 the HUD's Ready button overlaps the toasts, and the cards cover most of the board (phone HUD stage).
- At graphics quality 1, nothing past ~470 studs is drawn (known, Phase 3 list).

## Finished 30 Nov (morning)
1. **Shop preview re-shot** at 1920x1080 (Xbox One device): `shots/15-shop-v2-crimson-1920.jpg`, `16-...copper`,
   `19-shop-v2-copper-strip.jpg`. Found and fixed: the sky's UIGradient sat on the ViewportFrame and tinted the ship
   nearly black; the sky is its own frame now. Hull items lower the preview water 0.6 studs so the copper bottom shows
   (ship upright, not heeled).
2. **Harbor LOD fix measured**: from the match camera the harbor ship is LOD2. Phone 844x390 start view: v2
   85,227 tris / 131 draws (was 119,226 / 147), v1 61,074 / 135. PC 1782x812 unchanged: v1 38,786 / 88, v2 61,562 / 93.
3. **Xbox One** (Studio device, 1919x1080): console layout in the TV safe area, controller hints shown (Y Rules,
   X Ready, A crosshair). Through the game's Studio-only DevPadPress: A selected the island under the crosshair
   (`18-xbox-controller-A-select.jpg`), X pressed Ready (the turn went to the Tide). Studio's device has no real
   gamepad (`GamepadEnabled` false): sticks and a real pad need a console or a controller. Seen: the tips card was
   half off-screen left once (maybe mid-animation) - to check.
4. 1920x1080 PC: Studio's custom desktop device gave the game a 1x1 viewport, so PC numbers stay at 1782x812.

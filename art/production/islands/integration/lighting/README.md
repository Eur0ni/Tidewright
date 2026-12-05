# The sun from all six seats (Q22 item 5)

**Studio validation, Edit mode, 6 Dec.** This laptop's place file (a `rojo build` plus BuildWorld from 1 Dec: the
game's current greybox board, lighting and water). The camera was set by code to each seat's start view exactly as
`StrategyCamera.start` places it (focus 0.6 x the home, 52 degrees down, FOV 50, 600 studs). Studio's 3D view was
captured from the screen. Every test change was made in memory only and put back; the place was closed without saving.
**Not checked here:** the match HUD (Edit mode has none), phones, the art board (not in the game yet), Play mode.

## What the game's light really is
`Lighting:GetSunDirection()` at ClockTime 16.6, GeographicLatitude 41.733 (never set by BuildWorld; the place's value):
**the sun is 19.9 degrees up**, from the direction (-0.887, 0.340, 0.313). From above, that's the side of seat 2's
camera. The Blender board renders used a different sun (215 degrees, 48 up: a neutral readability light). That's
why the renders showed the glare at seat 1. For renders that match the game, use azimuth 199.4 and elevation 19.9 in
`matlib.neutral_day` (Blender x = Roblox x, Blender y = -Roblox z).

Sun height by ClockTime at this latitude: 14:00 55 deg, 15:00 42, 16:00 28, **16:36 20**, 17:00 14, 17:21 9, 17:48 3.

## What each seat sees now (`L1-six-seats-now.jpg`)
| Seat | Faces the sun? | What it sees |
|---|---|---|
| 2 | yes (11 degrees off) | **a white sun sheen at the top of the view** over Cutter's Cove, Ashen Shoal, Driftmouth and Bellwether; those names wash out. The one real glare. |
| 1, 3 | half | a warm haze along one side (right for seat 1, left for seat 3); everything readable |
| 4 | partly | a warm haze on the left; readable |
| 5, 6 | back to the sun | a cool, darker slate sea; islands and names read well |

## Tests on seat 2 (`L2`, `L3`)
| Test | Result |
|---|---|
| A: water Reflectance 0.20 -> 0.08 | the sheen stays: it's the sun's own highlight, not the sky reflection |
| B: Atmosphere Glare 0.5 -> 0 | the sheen stays, and the whole sea turns cold slate: the warm look is lost |
| C: ClockTime 16.6 -> 17.0 (sun 14 deg) | the sheen moves up into a thin band at the top edge; warmer, longer shadows |
| **D: water Material SmoothPlastic -> Plastic** | **the hot spot is gone**, the warm haze stays, all names read; sun, time and shadows unchanged |

## Proposal (not applied: the owners decide)
**D**, one line in `tools/BuildWorld.luau` (the water part): `Material = Enum.Material.Plastic` instead of
`SmoothPlastic`. Reflectance stays 0.2, so the sea still mirrors the sky a little. From all six seats
(`L4-six-seats-proposal-D.jpg`) no seat has a glare spot.

What remains is a mood difference, not a glare. The seats on the sun side see warm water; seats 5 and 6 see cooler,
darker water. That's the atmosphere lit by a low sun, and it's what makes the look warm and late-afternoon. Islands,
names and lanes read from every seat, so I don't count it as a seat advantage. If the owners want the seats more
alike, the next step is Atmosphere Glare 0.5 -> 0.3 (test it with the HUD on).

Not tried because the brief rules it out: changing the camera.

## Still to check in Play mode (the main laptop or Jakub, with the HUD)
1. With D, from seats 1-6: the rings, lanes, order arrows, ship silhouettes and island selection against the
   warm and the cool water.
2. The open water at the bottom of the start view with the real HUD (the whale's route runs there).
3. A phone (the DEV phone preview, then a real phone): the phone-first view's focus is 0.26 x the home, so it sees more
   of the far side, where seat 2's sheen was.

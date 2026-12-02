# Stern lanterns (Stage A geometry, awaiting review)

Six cosmetic stern lanterns after `art/TIDEWRIGHT_Art_Pack/06_Lanterns/Model_Sheets` (front, side, top) and
`Ship_Previews` (how they hang). Built by script in headless Blender, checked and photographed on the approved ship.

| Lantern | Triangles (with mount) | Size (m) | Build |
|---|---:|---|---|
| Brass Lantern | 3,844 | 0.85 x 1.22 x 1.56 | hex, clear glass, riveted bands, corner posts, strapped hex roof, vented round drum, flared cap, ring on a barrel knuckle |
| Sea Green | 4,880 | 0.90 x 1.25 x 1.54 | hex, green glass in beaded panes, deep bands with paired rivets, dome, ring |
| Harbor Red | 5,428 | 0.83 x 1.21 x 1.61 | copper body + brass trim (2nd metal), red glass, straps riveted at crossings, round copper base, stepped dome, tall bail on lugs |
| Moonlight | 4,484 | 0.70 x 1.20 x 1.73 | round, faceted frosted glass, cage of 4 bowed bars + 2 hoops, riveted cone roof, square vents, chain link + S-hook |
| Storm Lantern | 4,292 | 0.93 x 1.26 x 1.64 | heavy iron hex, guard bars in two rows, tall strapped roof, hex drum, pyramid cap, square bail with grip on hex-nut pivots |
| Twin Lanterns | 7,844 | 4.34 x 0.88 x 1.19 | iron bar bracket (backplate, faceted pointed ends, scrolls + drop strap, strap collars, two stays), two octagonal tapered brass lanterns |

All six: access door on the aft pane (hinges + latch, except Moonlight: cap lifts off), oil fount + burner + wick inside,
a `GLOW_n` empty where the flame / PointLight goes. Material slots for Stage B: Frame, Trim, Glass, Bracket, Lamp, Wick.

## Mounting
- Origin = `ATT_Lantern_Stern` (top of the 0.11 m taffrail rail at the stern centre), +Y aft, +Z up, metres.
- Five singles hang from one shared forged gooseneck: cast saddle round the rail, square post, bend, arm 0.82 m aft,
  eye 0.72 m aft. Lantern bottom 0.45 m below the rail top, in front of the transom (clear of it by 0.15+ m).
- Twin: backplate standing on the rail, bar 0.42 m aft and 0.40 m up, lanterns at x = +/-1.853 (above the existing
  Port/Starboard mounts), two diagonal stays to the rail. The sheet shows a compact bar; the ship preview hangs the
  pair at the quarters, which reads as two lights from the board. **Decision for review:** quarters (built) or compact.
- Size: sheet proportions at 1.3x a measured real size (twin 1.2x) so the cosmetic reads at game distance; still a
  plausible poop lantern for this 40 m ship. **Decision for review.**
- `check.json` per lantern: CLEAR against every LOD0 part (rigging, spars, sails, hull); only the saddle touches the rail.

## Self-review (2 correction passes)
1. Pass 1: open clamps read as a claw; no access hardware; twin scrolls read as loose hooks; lanterns hung with the
   bottom level with the transom top, so they looked like they stood on it; lanterns too small to read on the ship.
2. Fixed: solid cast saddle, door hinges + latch, thicker scrolls tied to a drop strap, 1.3x size, hang lower.
Remaining: the five singles share one bracket (deliberate, it is the ship fitting); triangle counts are close-up
counts (rivets, vent booleans): a gameplay LOD should drop rivets and vents (~1,200 tris each).

Run: `powershell -ExecutionPolicy Bypass -File run_all.ps1 [names]` (build + check + renders).

# Stern lanterns

**Status (2 Dec 2026):** the five single lanterns and the 1.3x size are approved (geometry): Stage B materials and
LODs below, provisional until the material review. The Twin Lanterns bracket was revised (v2) and is back at
geometry review; v1 is kept in `twin-v1/`.

## Stage B: materials (provisional)
- **One shared recipe per metal** in `../tools/matlib.py`: aged brass, polished brass (Twin), bronze (Sea Green),
  tarnished copper (Harbor Red body), pewter (Moonlight), storm iron (Storm), worn iron (every bracket). Each is a
  procedural graph at real size: layered tarnish at three scales, rain streaks, fine scratches, oxidation (verdigris,
  or rust on iron) gathering in joints, round rivets and on surfaces that hold water, brighter worn metal on edges.
  Roughness stays 0.45-0.9 (nothing new or shiny).
- **Glass per design:** warm clear (Brass), green (Sea Green), deep red (Harbor Red), frosted pale blue (Moonlight),
  thick clear (Storm), frosted white (Twin), all slightly greasy and sooty in patches. Shadow rays pass through
  tinted, so the flame lights the stern in the glass's colour.
- **The flame:** a small emissive teardrop plus one small warm point light (restrained).
- **Textures for Roblox (baked 2 Dec, provisional):** `bake_lanterns.py` bakes each single lantern's body (Frame,
  Trim, Lamp, Wick) from these recipes into colour, normal (OpenGL), roughness and metalness at 1024 (LOD0, the shop
  and spawn close-ups, 227-326 texels per metre) plus a 512 copy (LOD1, 114-163), on a Smart UV atlas ("Bake" UV map,
  31-53 % of the square used). LOD1 is remade from the baked LOD0 so it shares the UVs. Output: `<name>/tex/`,
  `<name>/<name>_lantern_baked.blend`; the approved `<name>_lantern.blend` is not changed. `renders_baked/` uses the
  same cameras and light as `renders_textured/` (review package Q9). The bracket keeps tiling UVs for the ship's own
  `iron` set and the glass needs no texture. A material change after review = one ~5 min re-bake per lantern. The Twin
  is not baked (geometry review). Materials are shared with the pictures through `schemes.py`.
- **Corrections (3 Dec, re-baked, provisional):** Brass and Moonlight use `matlib.metal(..., weathering="v2")`.
  - Brass floor: the blotches were in the recipe, not the UVs or the bake (they show in the unbaked render). v1 ran
    its tall rain-streak noise over flat tops, where it turns into 5 cm spots, and put standing-water verdigris on every
    upward face, even inside the glass. v2: streaks only on walls open to the sky (an AO "sky" test, 0.8 m), broad soft
    stains on open tops, soot and heat tarnish where sheltered, crevices 3 cm instead of 6.
  - Moonlight: new `aged_pewter` (darker, warmer) plus its `METAL_AGE` extras: hand-sized tarnish clouds, a tarnish
    film that dulls the metal, fine roughness variation, dark oxide in joints, faint bloom on open tops. `pewter` (v1)
    stays in the table.
  - Sea Green, Harbor Red and Storm stay on v1 (their baked sets match it) until the material review asks for a re-bake.
  - Before/after: `renders_baked/` (v1, incl. a v1 close-up `t3-detail.jpg`) against `renders_baked_v2/`, same cameras
    and light; v1 maps in Git and as `tex/<name>-maps-v1.jpg`. The v2 bake is slower (~6-8 min: the sky test is
    evaluated in every map). Jobs `lfix-*` in `tools/jobs_phase2.ps1`; sheets Q9-06..08.
- Pictures: `<name>/renders_textured/` (t1 front, t3 close-up, t4 on the ship in late-afternoon light, t5 at dusk).
  Cycles, run with `run_stageb.ps1`.

## LODs (`lods.py`, made from LOD0 every build)
| | Use | Single lanterns | Twin (v2) |
|---|---|---:|---:|
| LOD0 | shop, spawn close-up | 3,844-5,428 | 11,344 |
| LOD1 | harbor, match | 1,400 | 3,000 |
| LOD2 | strategy board | ~240 | ~400 |
LOD1 drops the faces tagged as close-up detail (rivets, hinges, latch, oil lamp), then an edge-collapse decimation to
the target; it keeps LOD0's UVs. LOD2 is a hexagonal envelope turned from LOD0's own outline plus a decimated bracket,
flat colours.

## Lighting strategy (proposal)
- Shop and spawn harbor: one PointLight per lantern only for your own ship (Brightness about 0.8, Range 8-10 studs,
  warm 255/170/100, no shadows), switched on at dusk and night.
- Other ships in the harbor and the whole strategy board: no light at all; the flame is a small Neon part that
  glows at dusk. No dynamic lights on the board.

## Twin Lanterns v2 (geometry, for review)
The v1 bar read as a straight rod with two lanterns hanging off it. v2 follows the ship preview's stern ironwork: a
backplate on the taffrail with a cast boss where the arms spring; a strap plate bolted to the transom planking below
the mouldings (four bolts; the planking leans aft 0.32 m per metre, measured with `survey_transom.py`); two tapering
swan-neck arms sweeping aft and out to the quarters, each ending in a crook that curls back under itself with the
lantern hanging from a link; curved braces from the strap plate up under each arm; flat forged scrolls between arm
and brace. Lanterns stay at x +/-1.853, 0.42 m aft. Check: CLEAR on the ship (only the saddle sits on the rail).

## Stage A geometry (approved for the five singles)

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

# The main ship in Blender

**Status (29 Nov 2026): geometry APPROVED. Textures, LODs and the technical review are done and waiting for approval.**
The existing Roblox ship and gameplay are untouched. Nothing is imported until this is approved. Figureheads (the
sperm whale too) are not approved: each one gets its own geometry review.

Review round (after the first texture checkpoint):
- **Sails:** the crimson dye was moved to the painting's burgundy (measured), and all sails got sewn cloth panels, a
  reef band, doubled edges and fading.
- **Hull:** the tarred oak is 26% darker, with more weathering.
- **Copper Bottom:** the paint line was raised from 0.25 m to 0.55 m above the water, so the copper shows. Only the
  material boundary moved; the hull surface is the approved shape.
- **Real textures:** every picture uses the files that would be uploaded for that LOD (`textures/export/`).
- **Board piece:** LOD2 is baked into 3 parts (`bake_lod2.py`).

![textured checkpoint](checkpoint-textured.jpg)

## Files
| File | What it is |
|---|---|
| `tidewright_ship.blend` | The source, in Blender 5.2. Collections `LOD0`, `LOD1`, `LOD2` hold the same approved ship at three detail levels. All materials use the textures in `textures/`, and the cosmetic variants are kept in the file. Edit it by hand like any Blender model. |
| `build_ship.py`, `shipkit.py` | Build the .blend through Blender's Python API: hull lines, UVs, LODs, materials. |
| `make_textures.py` | Makes every PBR texture in Blender (Cycles), as tileable shader-node graphs: colour, normal, roughness and metalness maps. |
| `make_lod_textures.py` | Makes the upload texture sets in `textures/export/` (sizes by what each map shows). |
| `bake_lod2.py` | Bakes the board piece into 3 parts with one atlas per hull look (collection `LOD2_Roblox`). |
| `audit_assets.py`, `audit.json` | Parts, triangles, textures and memory per LOD. |
| `phone_view_search.js`, `hud_overlay.ps1` | The phone start-view search, and the phone HUD drawn over a board render from the game's layout numbers. |
| `render_textured.py`, `render_board.py`, `render_views.py` | The checkpoint pictures: textured, board test, clay. |
| `verify_blend.py`, `verify_report.txt` | The source check: opens, LODs, slots, UVs, textures found, cosmetics, empties, edit, save, re-open. |
| `renders_textured/`, `renders_board/`, `renders/` | Pictures: textured, board test, and the approved clay geometry. |

## UVs
- **Hull planks:** they follow the strakes. U is the distance along each row from the stem, and V is the midship
  girth, the same all along a row. So the planks taper towards the bow and stern like real ones.
- **Grain:** on masts, yards and ropes it runs along their length. Turned parts (balusters, barrels, the capstan)
  carry their grain along the axis.
- **Texture density:** the UVs are in metres, divided by each material's tile size (hull 4 m, trim and spars 2 m,
  rope 0.5 m), so every material has the same detail per metre.
- **Sails:** each sail maps 0-1 across its whole cloth, upright as seen from the shop camera, so one cloth picture
  covers one sail (emblems stay whole). The jib uses the plain top band of the cloth, so no emblem is ever cut in half.

## Textures (made in Blender)
- **How they're made:** every tiling map is a shader-node graph rendered flat in Cycles. All noise is 4D noise on a
  torus, so the maps tile with no seam. Plank and plate layouts use whole numbers of rows and joints per tile.
- **Normal maps:** OpenGL tangent space (+Y up), which is what Roblox SurfaceAppearance expects.
- **Hull:** dark tarred oak planks with butt joints, treenails, caulked seams, grime streaks running down, worn upper
  edges and a grey salt bloom.
- **Bottom and trim:** a tarred bottom, black-tarred wales and rails, and a red-ochre inner bulwark.
- **Deck:** holystoned planks with black caulking and plugs.
- **Metal and rope:** iron with rust and brass with patina (both with metalness maps); laid rope in tarred and manila.
- **Spars:** pine, with checks along the grain, and black-painted yards and tops.
- **Sails:** the six designs come from the art pack's flat cloth pictures. Blender softens the printed weave (it
  read as coarse burlap over a 16 m sail), adds weather at the foot and clews, and takes the normal map from the
  cloth's own seams.
- **Look:** no gloss, glow or neon. Roughness stays between 0.4 (brass) and 0.9 (canvas). The stern lantern's glass
  is a warm colour, not a light.

## Cosmetics (material swaps; the shop ids are unchanged)
| Shop item | Swaps |
|---|---|
| Sails (6): plain, crimson, striped, night, charter, gull | The `Sail` slot gets `Sail.<id>`. |
| Hulls (6): tarred, white, green, copper, blue, ember | The `Hull_Planks`, `Hull_Bottom` and `Trim` slots get `<slot>.<id>`. Copper swaps only the bottom, to copper sheathing. |
| Never a cosmetic | `Captain_Colour` on `Captain_Pennant`: one material, tinted to the captain's colour (SurfaceAppearance.Color in Roblox). |

Cosmetics change only materials. They never change the shape, the click box or anything in the game rules.

## LODs (counted by `audit_assets.py`, see `audit.json`)
A Roblox MeshPart shows one material, so parts = material groups. No batching or instancing is assumed. Memory is the
uncompressed upper bound (RGBA with mip maps); Roblox compresses textures, so real use is lower and gets measured in
Studio.

| LOD | Use | Triangles | Parts in Roblox | Textures | Memory |
|---|---|---|---|---|---|
| LOD0 | Chandler's shop, spawn harbour | 37,830 | 19 | 45: 1024 for hull, deck and sail colour and normal; 512 for roughness, metal, rope, spars; 64 for flat maps | 96.8 MB (237 MB at all-1024) |
| LOD1 | Match, zoomed in | 9,448 | 18 | 45 at 512 / 256 / 64 | 24.3 MB |
| LOD2_Roblox | Strategy board | 2,187 | 3: hull-and-rig, sails, pennant | one baked 512 atlas per hull look, one 256 sail map | 1.7 MB per look, 10 MB with all 12 looks |

The collection `LOD2` is the board piece as modelled (11 parts); `LOD2_Roblox` is what gets imported. On it a bought
banner does not show (it is 2 pixels at board distance); it shows from LOD1 inwards.

## The strategy board (client view only; rules and server untouched)
- **One ship per island** is a rule (`src/shared/Rules.luau`), so ships never share a berth. The closest two come is
  a bounce, where the attacker turns back 55% of the way.
- **Captain ring:** a thin captain-coloured outline hugging the hull (7.4 x 2.9 studs half-size, 0.55 wide), a
  no-query, no-collision part inside the ship model, matte.
- **Small screens:** a wider "base" ring with a see-through plate, because the thin line is under half a point wide
  on a phone.
- **Phone start view:** keep 600 studs but re-centre (20% of the way to home instead of 60%, 50 studs sideways):
  18 of 21 islands clear of the HUD instead of 13 (`phone_view_search.js`). Starting closer makes it worse.
- **Not solved here:** the phone HUD leaves a strip about 170 pt tall for the board. That is a HUD task.
- **Hull items in the shop:** preview with the ship heeled 14 degrees (`render_textured.py` hulls_grid).

## Rebuild
```
blender -b --factory-startup --python make_textures.py
blender -b --factory-startup --python make_lod_textures.py
blender -b --factory-startup --python build_ship.py -- tidewright_ship.blend
blender -b tidewright_ship.blend --python bake_lod2.py
blender -b tidewright_ship.blend --factory-startup --python audit_assets.py
blender -b tidewright_ship.blend --factory-startup --python verify_blend.py
blender -b tidewright_ship.blend --factory-startup --python render_textured.py -- renders_textured all 1600
blender -b tidewright_ship.blend --factory-startup --python render_board.py -- renders_board
powershell -File hud_overlay.ps1 renders_board\board_phone_start.jpg renders_board\board_phone_start_hud.jpg 1
```
(`blender` = `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`. The sail and banner textures need
`art/TIDEWRIGHT_Art_Pack`, which is not in Git.)

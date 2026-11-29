# The main ship in Blender

**Status (29 Nov 2026): geometry APPROVED. UVs, PBR textures and LODs are done and waiting for approval.** The
existing Roblox ship and gameplay are untouched. Nothing is imported until the textured ship is approved. Figureheads
(the sperm whale too) are not approved: each one gets its own geometry review.

![textured checkpoint](checkpoint-textured.jpg)

## Files
| File | What it is |
|---|---|
| `tidewright_ship.blend` | The source, in Blender 5.2. Collections `LOD0`, `LOD1`, `LOD2` hold the same approved ship at three detail levels. All materials use the textures in `textures/`, and the cosmetic variants are kept in the file. Edit it by hand like any Blender model. |
| `build_ship.py`, `shipkit.py` | Build the .blend through Blender's Python API: hull lines, UVs, LODs, materials. |
| `make_textures.py` | Makes every PBR texture in Blender (Cycles), as tileable shader-node graphs: colour, normal, roughness and metalness maps. |
| `make_lod_textures.py` | Makes the 512 (LOD1) and 256 (LOD2) copies of the textures. |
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

## LODs (actual triangle counts)
| LOD | Use | Triangles | Textures |
|---|---|---|---|
| LOD0 | Chandler's shop, spawn harbour (one ship up close) | 37,830 | 1024 x 1024, colour + normal + roughness (+ metalness) |
| LOD1 | Match, zoomed in (a few ships) | 9,448 | 512 x 512, all maps |
| LOD2 | Strategy board (20+ ships) | 2,187 | 256 x 256, colour only |

Board proposals (game code, after approval):
- **Captain ring:** a thin captain-coloured ring hugging every ship, so ownership reads at every zoom and with every
  sail.
- **Shared berths:** ships that share a berth lie abreast instead of exactly on top of each other. Today one hides
  the other.
- **Touch screens:** start a little closer, at about 360 studs instead of 560.

## Rebuild
```
blender -b --factory-startup --python make_textures.py
blender -b --factory-startup --python make_lod_textures.py
blender -b --factory-startup --python build_ship.py -- tidewright_ship.blend
blender -b tidewright_ship.blend --factory-startup --python render_textured.py -- renders_textured all 1600
blender -b tidewright_ship.blend --factory-startup --python render_board.py -- renders_board
blender -b tidewright_ship.blend --factory-startup --python verify_blend.py
```
(`blender` = `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`. The sail and banner textures need
`art/TIDEWRIGHT_Art_Pack`, which is not in Git.)

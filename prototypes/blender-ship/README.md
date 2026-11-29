# The main ship in Blender: Phase 2 geometry checkpoint

**Status: waiting for Jakub's OK on the shape.** Untextured geometry only. Nothing here is in the game, and nothing in
Roblox has changed. Texturing, export and the swap in Roblox come only after the geometry is approved.

![all views](checkpoint-sheet.jpg)

## What is in this folder
| File | What it is |
|---|---|
| `tidewright_ship.blend` | The Blender file (Blender 5.2): the ship as 12 named objects, 18 materials, 5 attachment points. Open it and edit it by hand like any Blender model. |
| `build_ship.py` | The script that builds the .blend (hull lines, decks, masts, sails, rigging, fittings). |
| `shipkit.py` | Small mesh helpers used by the script (beveled timbers, tubes, turned parts, lofted surfaces). |
| `render_views.py` | Renders the checkpoint pictures in `renders/` (clay in EEVEE, wireframes in Workbench). |
| `renders/` | Front, side, rear, top, three-quarter, sails hidden, three wireframes, attachment points, close-ups of bow, stern and deck. |

**How it was made, honestly:** I can't drag a mouse in Blender, so I modelled through Blender's own Python commands. Every
part is real mesh geometry built to a ship's plan:
- **The hull** is lofted from proper ship lines: a curved stem, a rising sheer, round bilges, tumblehome, a narrow
  sternpost with a counter and a flat transom.
- **The decks** are stepped: forecastle, main deck and quarterdeck.
- **The masts** each have a lower mast, a topmast and a topgallant, with tops, crosstrees and caps.

The result is saved as a normal .blend (no Roblox Parts, no box kit). The script exists so the ship can be rebuilt
exactly after a change; the .blend is the source.

## The ship
- **Type:** a three-masted merchant ship, matching the art pack's canonical crimson ship (`shop_big_picture_template_crimson`).
- **Sails:** fore and main masts each carry a course, a topsail and a topgallant; the mizzen carries a course and a topsail.
- **Size:** about 27 m on deck, 40 m including the jib-boom, 7.2 m beam, mainmast truck 31 m above the water.
- **Units and origin:** metres, waterline at z = 0, bow towards -Y, origin at midship on the waterline. At export it is
  scaled to the game's ship size.
- **Detail:** wales, a cap rail, channels with deadeyes and chainplates, catheads with anchors, hawse holes, the knee of
  the head with head rails, four stern windows with mouldings, a name board, an arched taffrail, a rudder with pintles.
- **On deck:** a quarterdeck balustrade with turned balusters, ladders, fife rails and pinrails, a grated hatch, a
  capstan, a skylight, the binnacle and wheel, barrels and crates, four swivel guns, and the ship's boat on crutches.
- **Rigging:** shrouds with ratlines, futtock shrouds, stays, backstays, lifts, braces, footropes, sheets and tacks.

## One ship for every cosmetic (same proportions, same attachment points)
| Cosmetic | How it swaps |
|---|---|
| Sails (6) | All sails are one object with one `Sail` material: change the texture. |
| Hull (6) | `Hull_Planks` (topsides), `Hull_Bottom` (below the paint line, for the copper bottom), `Trim` (wales and rails, for blue & brass, green, white). |
| Figurehead (6) | `ATT_Figurehead` at the tip of the knee of the head, facing forward. Phase 3 models them. |
| Lanterns (6) | `ATT_Lantern_Stern` on the taffrail (the default brass lantern sits here); `ATT_Lantern_Port` / `_Starboard` for twin lanterns. |
| Banner (6) | `ATT_Banner` at the main truck; the default plain pennant streams forward with the wind. |

## Triangles (LOD0, the close-up version)
| Object | Tris |
|---|---|
| Hull | 5,334 |
| Hull_Trim | 5,312 |
| Hull_Inner | 1,892 |
| Windows | 72 |
| Spars | 3,552 |
| Rigging | 6,150 |
| Ironwork | 1,096 |
| Fittings | 8,116 |
| Boat | 1,568 |
| Sails | 2,064 |
| Cosmetic_Lantern | 250 |
| Cosmetic_Banner | 48 |
| **Total** | **35,454** |

Every object is under Roblox's 20k-per-mesh limit. 35k is for close views (the spawn harbour, the shop preview).

The plan for the export step, after approval:
- **Close version:** trim to about 25k (turned parts and pins have room).
- **LOD1:** about 8k (no ratlines or small fittings).
- **LOD2, the board piece:** about 2.5k, for the strategy camera, where up to 20+ ships can be on screen on phones and
  Xbox.

## Not done yet (on purpose, after approval)
- UV unwrapping and textures:
  - Aged oak, tarred bottom, worn brass and sailcloth.
  - The six hull and six sail looks from `art/TIDEWRIGHT_Art_Pack/03_Sails` and `04_Hulls`.
- The trimmed close version and the LODs.
- FBX/GLB export and a reversible swap in Roblox: the new ship goes in next to the old one, behind a switch, keeping
  the same click targets and lanes.
- Figureheads and whales (Phase 3).

## Rebuild
```
blender -b --factory-startup --python build_ship.py -- tidewright_ship.blend
blender -b tidewright_ship.blend --factory-startup --python render_views.py -- renders all 1600
```
(`blender` = `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`.) Headless: no Blender window opens.

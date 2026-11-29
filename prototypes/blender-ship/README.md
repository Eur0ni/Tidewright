# The main ship in Blender: Phase 2 geometry checkpoint (round 2)

**Status: waiting for approval of the geometry.**
- **Round 1 (29 Nov):** changes requested by Jakub and ChatGPT, all done below.
- **Rules:** untextured geometry only. Nothing here is in the game, and the Roblox ship and gameplay are untouched.
- **After approval:** UVs, PBR textures, LODs, export, and a reversible swap in Roblox.
- **Figureheads (the sperm whale included):** each one gets its own geometry review later, separate from this ship.

![all views](checkpoint-sheet.jpg)

## Round 2 changes (the review's five points)
1. **The triangular headsail (jib).**
   - **Where it sits:** on the inner jib stay, from the fore topmast head to the jib-boom.
   - **Shape:** the luff runs along the stay, the foot rounds down, the leech is hollowed and the canvas bellies to port.
   - **Rigging:** the clew is sheeted back to the port forecastle rail, with a slack lee sheet to starboard.
2. **Heavier canvas on the square sails.**
   - **Belly:** deeper.
   - **Edges:** the leeches bow forward and curve in, and the foot rounds up.
   - **Bolt ropes:** every sail has a rope along its free edges, for a firm outline.
   - **Bracing:** the yards are braced 11-15° (port yardarms forward, a little more aloft), as in the reference. The
     sails twist slightly from course to topgallant, and the shop camera sees their full faces.
3. **Captain identification, separate from cosmetics.**
   - **The pennant:** a new object, `Captain_Pennant`: a large swallow-tailed pennant at the fore truck, 7.6 m long.
   - **Its material:** reserved, `Captain_Colour`. In Roblox it is tinted to the captain's colour and no shop item
     can change it.
   - **Attachment point:** it has its own empty, `ATT_CaptainPennant`.
   - **Kept apart:** the cosmetic banner stays at the main truck, so the two never share a mast.
   - **On the board** (`board-preview.jpg`, at true screen sizes): at the default zoom the ship is about 35 px long,
     and the pennant is only 1-2 px there.
   - **So the proposal:** at board distance the captain-coloured selection ring (the board already draws rings)
     identifies the ship, even with crimson or black sails. The pennant identifies it at closer zooms.
4. **The source is usable.** See `verify_report.txt` (all checks pass):
   - **What `verify_blend.py` does:** opens the .blend and checks all 13 objects with their material slots and all
     6 attachment empties.
   - **Edits:** it enters Edit Mode on the hull, moves a vertex, subdivides an edge and rewrites the sails mesh.
   - **Saving:** it saves a copy and re-opens it.
   - **In a real window:** `renders/blender_ui.jpg` shows the file open in Blender 5.2.3, with the Outliner.
5. **One updated checkpoint** (`renders/`):
   - Three-quarter with all sails.
   - Side.
   - Bow close-up with the jib.
   - The reference angle next to the ORIGINAL crimson reference (`reference_crimson.png`).
   - The strategy-board preview.
   - Front, rear, top, sails hidden, wireframes, close-ups and attachment points.

## Files
| File | What it is |
|---|---|
| `tidewright_ship.blend` | The source (Blender 5.2): 13 named objects, 19 materials, 6 attachment points. Edit it by hand like any Blender model. |
| `build_ship.py`, `shipkit.py` | The script that builds the .blend through Blender's Python API (hull lines, decks, masts, sails, rigging, fittings), and its mesh helpers. Kept as source next to the .blend. |
| `render_views.py` | The checkpoint pictures: clay in EEVEE (all grey except the captain pennant), wireframes and attachment points in Workbench, the board tiles. |
| `verify_blend.py`, `verify_report.txt` | The usability check and its latest result. |
| `checkpoint-sheet.jpg`, `board-preview.jpg`, `renders/` | Review pictures. |

## The ship
- **Type:** a three-masted merchant ship following the canonical crimson ship.
- **Sails:** fore and main carry a course, a topsail and a topgallant; the mizzen carries a course and a topsail; plus
  the jib.
- **Size:** about 27 m on deck, 40 m with the jib-boom, 7.2 m beam, main truck 31 m above the water. Metres,
  waterline z = 0, bow -Y, origin midship on the waterline.
- **Hull:** lofted from ship lines: a curved stem, a rising sheer, round bilges, tumblehome, a narrow sternpost under
  a counter, and a flat transom with four windows, a name board and an arched taffrail.
- **Hull detail:** wales, cap rail, channels with deadeyes and chainplates, catheads with anchors, the knee of the
  head with head rails.
- **On deck:** balustrade, ladders, fife and pin rails, hatch grating, capstan, skylight, binnacle, wheel, barrels,
  crates, swivel guns, and the boat on crutches.
- **Rigging:** shrouds with ratlines, futtocks, stays, backstays, lifts, braces, footropes, sheets and tacks.

## Cosmetics (one set of proportions)
| Shop item | How it swaps |
|---|---|
| Sails (6) | All 9 sails are one object with one `Sail` material. |
| Hull (6) | `Hull_Planks` (topsides), `Hull_Bottom` (below the paint line: copper bottom), `Trim` (wales and rails). |
| Figurehead (6) | `ATT_Figurehead` at the tip of the knee of the head. Each figurehead gets its own review in Phase 3. |
| Lanterns (6) | `ATT_Lantern_Stern` (the default brass lantern sits there), plus `_Port` and `_Starboard` for the twin lanterns. |
| Banner (6) | `ATT_Banner` at the main truck. |
| Never a cosmetic | `Captain_Pennant` / `Captain_Colour` at the fore truck, and the board's selection ring. |

## Triangles (LOD0, the close-up version)
| Object | Tris |
|---|---|
| Hull | 5,334 |
| Hull_Trim | 5,312 |
| Hull_Inner | 1,892 |
| Windows | 72 |
| Spars | 3,552 |
| Rigging (with bolt ropes and jib sheets) | 8,136 |
| Ironwork | 1,096 |
| Fittings | 8,116 |
| Boat | 1,568 |
| Sails | 3,006 |
| Cosmetic_Lantern | 250 |
| Cosmetic_Banner | 56 |
| Captain_Pennant | 72 |
| **Total** | **38,462** |

Every object is under 10k. The plan at export (after approval):
- **Close version:** trim to about 25k.
- **LOD1:** about 8k.
- **LOD2, the board piece:** about 2.5k. It keeps the sail silhouette, and the captain pennant may be scaled up there.

## Rebuild
```
blender -b --factory-startup --python build_ship.py -- tidewright_ship.blend
blender -b tidewright_ship.blend --factory-startup --python render_views.py -- renders all 1600
blender -b tidewright_ship.blend --factory-startup --python verify_blend.py
```
(`blender` = `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`.) Headless, so no window opens.

# Harbor architecture, infrastructure, props and the assembled spawn harbor (Stage A greybox, awaiting review)

References: `art/TIDEWRIGHT_Art_Pack/02_Spawn_Harbor` (eye level, overhead plan, prop sheet) and today's prototype
`prototypes/spawn-harbor/town.py`. Units: metres; a Roblox player (5 studs) = 1.75 m, so 1 m = 2.86 studs.

## Files
- `harborkit.py` - construction rules: solid stone mass with real recessed openings (exact boolean), window frames +
  glazing bars + glass at the back of the reveal, lintels, sills, plank shutters on strap hinges, arched doors with
  voussoirs and jamb stones, steps, quoins, plinth, string courses, gable roofs with thickness, overhangs, fascia,
  rafter tails, barge boards, ridge, gutters, downpipe, chimneys with caps and pots, dormers, a 1.75 m scale figure.
- `build_buildings.py` - nine buildings (below). `build_kit.py` - quay, pier and props (`harbor_kit.blend`).
- `assemble_harbor.py` - the assembled spawn harbor (`assembled/spawn_harbor_greybox.blend`) with the approved ship.
- `render_arch.py`, `render_kit.py`, `render_harbor.py` - the review renders (Workbench clay with shadows).

## Buildings
| Building | Size (m) | Triangles | What makes it different |
|---|---|---:|---|
| Harbor house (benchmark) | 7.4 x 7.2, eave 6.2, ridge 9.5 | 5,432 | 2 bays, arched door up 3 steps, shutters, flower boxes, string course, dormer, end stacks |
| Narrow townhouse | 5.8 x 7.0, 3 storeys | 5,756 | tall and narrow, 45 deg roof, one stack, no dormer |
| Wide townhouse | 9.2 x 7.4 | 6,922 | 3 bays, central door, two dormers, 38 deg roof |
| Merchant house | 11.0 x 9.0, 3 storeys | 7,986 | banded (rusticated) ground floor, tall first-floor windows, 4 steps, 2 dormers |
| Fisherman's cottage | 8.2 x 5.6, 1 storey + attic | 4,604 | low eaves, small windows, timber lean-to net store |
| Tavern | 9.6 x 8.2 | 7,084 | timber porch with gabled hood, hanging sign on an iron bracket |
| Chandler's shop | 8.0 x 7.4 | 5,456 | projecting timber shopfront, display glass, fascia sign board, canvas awning, hanging sign |
| Warehouse | 11.0 x 12-14, eave 7.6 | 4,938 | gable to the quay, big plank doors, loading door + ledge, hoist beam with pulley, rope, hook, buttresses, slit vents, oculus |
| Lighthouse | 6.8 base, 17 m | 3,780 | tapered tower, arched door, windows, corbelled gallery, railing, glazed lantern room, lens, vane |

## 3 Dec: materials v2, window joinery, LODs, export
- `texture_harbor.py ... recipe=v2`: rubble walls (`matlib.rubble_wall`), chalky paint with grain (`painted_wood(style="v2")`),
  windows with rooms (`matlib.window_glass`); new close-up shot `nwin`. v1 stays the default. Renders in
  `harbor-house/renders_textured_v2/` and `<building>/renders_textured/` (the other approved buildings, palettes).
- `harborkit.window`: frame, uprights and cross bars no longer share a face plane where they overlap (black squares at
  every joint in Cycles, z-fighting in Roblox). Stiles run between the rails; bars stop at the frame and sit 4 mm and
  7 mm back. The five approved buildings were rebuilt; `tools/geomprint.py` proved only WinFrame triangles moved.
- `harborkit.detail()`: close-up pieces are tagged while building (face attribute "lod" = 1, as on the lanterns):
  window-box plants, shutter ledges, straps and pins, door strips, straps and ring, rafter tails, gutter brackets.
  Tagging adds no geometry. `build_lods.py` makes LOD1 (tagged detail and faces buried in the stone dropped, same UVs,
  no decimation) from the approved LOD0, with clay comparisons through the game camera in `<building>/renders_lods/`.
  No LOD2 for buildings. LOD1 (plants as one small shell each, 3 Dec evening): house 3,191, narrow 3,422, wide 3,861,
  cottage 2,483, lighthouse 3,552 (Q10 notes).
- Hidden construction faces that lay in a visible plane (z-fighting, black in Cycles) were corrected: sills and door
  jamb stones now start at the wall face; the roof slabs meet in a vertical mitre at the ridge (45 degree roofs).
  Fingerprints: only Dressed and Roof triangles moved, same counts, same bounding box.
- `../tools/export_glb.py`: the reusable Roblox export (one mesh per material, names, scale, pivot, checks, read-back).

## 3 Dec evening: stone, footing, character, the whole harbor
- `harbor_materials.py`: the palettes, the slot -> matlib recipe table and the plinth finder, shared by
  `texture_harbor.py` (one building) and `dress_layout.py` (a whole layout), so the two can never differ.
- `matlib.dressed_stone(style="v2", footing=...)`: mineral dressed stone (no tooling stripes) and, on the plinth course,
  larger footing blocks with fine joints. `find_footing` picks the level with the most upward dressed-stone area.
  `_tri_rubble`: the sunken-mortar test now uses each stone's centre (no more shards). Palettes add a stone tint,
  slate shade, timber wear, curtain colour and foundation damp per house.
- `dress_layout.py`: a composed layout with materials (needs `compose_harbor.py` from 3 Dec: pieces carry
  `tw_group`, `tw_building`, `tw_base`). Each building is moved to an origin at its own foot first. Renders in
  `composed/B/renders_materials/` (jobs `layoutlook`, preview `layoutlook-preview`). Sheets Q11.
- `../tools/harbor_cost.js`: triangles (LOD0, LOD1, mixed), MeshParts and texture memory for layouts A and B ->
  `composed/harbor-cost.json`. Estimates only, not measured in Roblox.
- `../tools/gpu_check.py` and `../MAIN-LAPTOP.md`: run the same jobs on the main laptop's GPU, if Jakub wants.

## Kit (triangles)
quay wall 6 m 600, corner 372, landing steps 488, slipway 36, pier bay 1,184, pier head 1,236, barrel 752, half
barrel 336, crate cluster 1,616, rope coil ~1,100, timber bollard ~1,200, lamp post 342, bench 340, captain chair 332,
captains' table + 6 chairs 3,568, meeting canopy 1,762, Chandler's stall ~4,000, fish stall 820, dinghy 562,
basket 364, spawn rose 448, bunting 204. Gameplay sizes kept from today: table top 1.5 m radius at 1.05 m
(8.6 x 3 studs), six chairs on the 2.2 m (6.3 stud) ring, canopy posts +/-3.2 x +/-3.0 m.

## Assembled spawn harbor
Today's plan at the same fractions (seen from the sea): spawn rose 0.4 from the back, table 0.64, fish market left
and Chandler right of the spawn, ship along the left quay, pier from the right edge round to the lighthouse, steps and
dinghy at the front, the tavern at the left end of the row. Added: the warehouse at the berth (hoist over the
quay edge), the merchant house on a terrace behind the row, the cottage in the back lane, the island rising behind.
About 153k triangles in view including the ship (37.8k); buildings 52k, quay 20k, props 30k.

## Decisions for review
1. **True scale.** Today's quay is 72 x 48 studs with half-scale houses (8-9 studs to the eaves for a 5-stud player).
   At true scale the same plan needs ~55 x 30 m (157 x 86 studs). Built that way here as a proposal; nothing in the
   game is changed. If the footprint must stay, the alternative is fewer, narrower houses.
2. The spawn is 4 m (11 studs, as today) in front of the houses: Roblox's default camera ends up at the facades.
   Proposal: 6-7 m.
3. Warehouse at the berth and merchant house on a terrace behind the row: new buildings in the plan.

## Self-review (scores 1-5; ChatGPT has the final word)
| | Benchmark house | Building kit | Quay / pier / props | Assembled harbor |
|---|---|---|---|---|
| Concept fidelity | 4 | 4 | 4 | 4 (layout kept) |
| Artistic quality | 3 (clean, no weathering yet) | 3 | 3 | 3 |
| Proportions / silhouette | 4 (after pass 1) | 4 | 4 | 4 |
| Structural believability | 4 | 4 | 4 | 4 |
| Tidewright consistency | 4 | 4 | 4 | 4 |
| Gameplay readability | 4 | 4 | 4 | unverified in Roblox |
| Technical quality | 4 | 4 | 4 | 4 |
| Optimization | 3 (5-8k per building) | 3 | 3 (rope coils heavy) | 3 |
| Ready for next stage | 4 | 4 | 4 | 3 |

Corrections made: house too narrow (read as a tower) -> 7.4 m wide; dormer roof poked out past the main roof ->
sunk to where the roof rises above it; merchant house banding ran over its windows -> banding stops at openings;
chairs faced away from the table -> fixed; harbor pass 1: cottage over water, warehouse overlapping the tavern,
house overhanging the quay, empty plaza, camera inside a figure -> all fixed; paving stripes read as a car park ->
removed (paving pattern belongs to the texture).
Remaining: no weathering, sag or irregular stonework yet (Stage B); roofs are plain slabs; all houses share one
palette until materials; canopy cloth is single-sided; the island slope behind is a placeholder.

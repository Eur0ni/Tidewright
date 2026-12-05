# Island kit and the 21-island board greybox (Stage A, awaiting review)

Units are studs (the board's own scale). Data from the game, unchanged: `src/shared/Config/Map.luau` (21 islands,
45 lanes: homes and coves on r 300, reefs r 170, great ports r 60) and `tools/BuildWorld.luau` (radius home 22 /
great 19 / cove 14 / reef 13, height 9 / 8 / 6 / 4). Camera from the game: 52 deg down, vertical FOV 50, start 600,
closest 140 studs. Reference: `art/TIDEWRIGHT_Art_Pack/08_Board/bay_overview_concept.png`.

- `islandkit.py`: eroded island bases (irregular multi-frequency outline, plateau, cliffs broken into strata,
  beach sector, harbor inlet, underwater shelf), coastal pines (mature / small / wind-shaped, ~60-110 tris), board
  houses (~40 tris), storehouses, a watchtower with a pyramid roof (no battlements), a small lighthouse, a five-bastion
  star fort with a keep and flag, docks.
- `build_board.py` -> `board/board_greybox.blend`: every island has its own seeded base (no two alike), dressed by
  kind; forts on G2, C3, R5 as a demo; rings in seat colours on each seat's home and reef, neutral elsewhere; dashed
  lanes; the approved ship's board LOD at each home. Islands total ~65.6k triangles (avg 3.1k); ship 2,187 each.
- `render_board.py` -> `board/renders` (v1- = pass 1).

## Self-review
Pass 1: island faces all came out rock-grey (the polar grid's faces pointed down, so no face counted as flat ->
fixed by turning them up); cliffs read soft and melted (-> stronger strata, sharper shading); bare shorelines (->
boulders at the waterline); G2's fort lost among houses and the great port's houses intersected (-> forts take the
high ground and the town gives way; more spacing).

| | Island kit | Board |
|---|---|---|
| Concept fidelity | 4 | 4 |
| Artistic quality | 3 (home/great cliffs still smooth) | 3 |
| Proportions / silhouette | 4 | 4 |
| Believability | 4 | 4 |
| Consistency | 4 | 4 |
| Gameplay readability | 4 (rings and ships clear of the dressing) | 4 at 140-300; at 600 islands are small (as today) |
| Technical | 4 | 4 |
| Optimization | 3 (~3k per island; board LOD needed) | 3 |
| Ready for next stage | 3 | 3 |

Decisions / notes: the forts here are a visual proposal for the Fort action (no rule changes); island dressing uses
only height already in BuildWorld; a board LOD (islands < 1k tris at 600 studs) comes after approval; the painted
sea and sea life stay in `prototypes/board-look`.

## Kit v4 (5-6 Dec 2026, Package 18): four benchmark islands as real landforms

- `landform_v4.py`: a hill landscape (summit on the weather side, valleys to the harbor or a beach) cut by the coast
  (ellipse lobes minus cuts, noise, gullies), so cliff heights change all round; tilted ledges on steep ground; beaches;
  sea stacks; quays (flat, vertical wall, dredged water) and breakwaters; building pads cut into the slope. A pad's sloping
  edge never builds land over the sea.
- `settle_v4.py`: buildings (seven kinds, gable / hip / half-hip roofs, roof and wall mix), retaining walls, the bastioned
  fort, watchtower, lighthouse, harbor light, windmill, beacon, piers, boats, net racks, wreck, paths, boulders. Faces are
  oriented from each piece's centre (Roblox culls back faces).
- `build_kit_v4.py` -> `kit_v4/kit_v4.blend` (collections LOD0, LODB, Rings) and `kit_v4/kit-v4-facts.json` (radius vs
  ring, coast heights, counts, triangles, the town planner's rejection counts). The planner: waterfront row first
  (warehouses, custom house behind the quay), then plots up the slope, closest to the quay first.
- `board_materials_v4.py`: the v3 materials plus the moodier sea, coursed rubble masonry, wet rock, paths, more roofs.
- `render_kit_v4.py` (one shot per job, `kit4-*` in tools/jobs_phase2.ps1) -> `kit_v4/renders`; `diag_kit_v4.py` is a
  read-only planner check.
- Not on the board yet: the board pass (priority 6) places these kinds on the 21 islands with topology, lanes, rings
  and the camera unchanged.

## Kit v5, kit v6, board v4 and board v5 (6 Dec 2026, Packages 19-20)
- `settle_v5.py` + `build_kit_v5.py` + `render_kit_v5.py`: the great port as the commercial centre, three LODs (Q19).
- `settle_v6.py` + `build_kit_v6.py` + `render_kit_v6.py`: forts only when built (a fort site on every kind, the fort
  on a foundation that follows the ground, its own object per LOD); `fort_sites.py` measures candidate sites (Q20).
- `build_board_v4.py` / `render_board_v4.py`: the kit on the 21-island board, harbors facing the middle (Q19).
- `build_board_v5.py` / `render_board_v5.py`: islands turned for the gameplay camera, ships at their harbors, fort
  points and art berths in `board/board-v5-manifest.json`, LOD picked per island by camera distance (Q20).
- `integration/`: development-only preparation (not in `src/`): `IslandLod.luau` (300-stud switch with
  hysteresis) with its spec and offline test, and the integration plan (`integration/README.md`).

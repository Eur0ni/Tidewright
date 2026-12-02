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

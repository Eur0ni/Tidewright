# Tidewright art production tracker

One row per asset. **Stages:** Not started > Modeling > Geometry review ready > Geometry approved > Texturing >
Material review ready > Export ready.
- Each asset lives in its own folder here, with its .blend, build script, references, renders and a README.
- Visual references: `art/TIDEWRIGHT_Art_Pack` (not in Git, 182 MB).
- The approved ship (`prototypes/blender-ship`) is the quality bar and is never rebuilt.
- **Q29 (17 Dec), Studio Play, behind switches:** `INTEGRATION-AUDIT.md` section 12. Sea variant C (blue-green, not
  black; `assets/BoardQ29`), wildlife and legends refined, 21 islands inspected, the close-up ship banner box fixed, the
  close-up load fallback, the merge plan (`Q29-INTEGRATION.md`) and the main-laptop checklist (`Q29-HANDOFF.md`).
  Pictures and clips: `Media/q29/` and `Reviews/Tidewright-Q29-review.zip` (not in Git).
- **Q24 (6 Dec), Studio Play and device emulation, prototypes behind switches:** `INTEGRATION-AUDIT.md` section 8.
  The harbor no longer shows from the board (confirmed, 0 parts in all six seats); vertex-colour sea with coastal
  shelves (`assets/BoardQ24`, about 1 ms cheaper GPU); thinner lanes by zoom; selection v3 (arcs, dotted rings, no
  disc); names by zoom; the Phase B camera to 30 studs (`PHASE-B-CAMERA.md`). Pictures and the demo video:
  `Reviews/q24/` (not in Git). Gap: islands have no close-up LOD0.
- **Q23 forensic review (6 Dec), checked in Studio Play:** `INTEGRATION-AUDIT.md`. Textured islands, the blue-green sea
  with shallows and foam, dashed lanes and torus rings imported (Creator Eur0ni) and seen at all six seats, 600 / 300 /
  140 and in phone emulation; fort badge, harbor names and the whale clock tested; the sea's swell layer dropped after a
  cost split (1.25 ms GPU). **Owner:** the selection (`prototypes/selection-v2`) and the dash width. Pictures:
  `Media/q23-audit/after` (not in Git).
- **Roblox integration (5 Dec):** stages A-D are in the development build on branch `dev/integration` behind
  switches, Stage E checked in Studio; status, results and the owner checklist in `INTEGRATION-PLAN.md`.

| Asset | Folder | Stage | Triangles | Notes / decisions needed |
|---|---|---|---:|---|
| Ambient sperm whale | `ambient-whale/` | **Skin, LODs, rig approach and controller approved** (Q17/Q21, consolidated 6 Dec); **Q22: stronger swim, refined dive, water effects, synced controller (in review)** | 4,820 / 1,500 / 599 | Board 1.5x, 10.2 studs. Q22: swim 1.3x, rounder dive hump and higher flukes (`rig_whale.py`, clips re-exported); `controller/` WhaleBrain (frame-rate independent, `atTime` for late joiners: one whale per match from the match seed and time), WhaleFx (spout, foam, wake, splash; `fx/` textures), WhaleRoblox; 13 offline tests. **In the dev build (5 Dec):** imported (assets/WhaleV2), clips and effect pictures uploaded under Eur0ni, seen surfacing, swimming and diving in Studio Play (`DevWhale`). |
| Figurehead: Plain Bow | `figureheads/plain-bow/` | **Geometry approved** (4 Dec); **Stage B baked 5 Dec** (self-review only) | 3,016 / 1,200 / 260 | Swept scroll on the stem head; rigging clear, seated. Next: aged carved timber, restrained brass. |
| Figurehead: The Gull | `figureheads/gull/` | **Approved with minor corrections** (4 Dec); pass 5 corrections and **Stage B baked 5 Dec** (self-review only) | 5,004 / 1,499 / 300 | Three rows of layered carved feathers; coiled scroll. To do before Stage B: longer, finer beak; less bulbous head; a clearer gull silhouette (it read a little like a pigeon). Keep the layered wing feathers and the mount. |
| Figurehead: Sea Serpent | `figureheads/sea-serpent/` | Conditional approval (Q16); **pass 3 + Stage B baked (Q22, in review)** | 11,168 / 1,799 / 360 | Neck taper, tighter coil, tail spiral (it replaced the right-hand wave scroll: the old curl sat under the bobstay line). Sea-green paint worn to oak, scales in the baked normal, pale belly band (`bake_belly` attribute, stripped after the bake). `renders_pass3/`, `renders_stageb/`, `tex/`. |
| Figurehead: The Whale | `figureheads/whale/` | **Approved with minor corrections** (4 Dec); pass 3 corrections and **Stage B baked 5 Dec** (self-review only) | 6,296 / 1,600 / 320 | Matched to its sheet: squared head, short jaw, small even teeth, corbel with wave scrolls. To do before Stage B: forehead transitions, the carved eye, the ornamental scrolls closer to the art pack. Keep the shape, mount and proportions. |
| Figurehead: Lady of the Lantern | `figureheads/lady-of-the-lantern/` | Pose, mount, lantern approved; **sculpture pass 3 for final geometry approval (Q22)** | 13,380 (pass 2: 12,504) | Face, eyes, nose, lips, hair, fingers round the lantern ring, gown folds, flowing cloak (`renders_pass3/`). After approval: gameplay LODs, then materials. Known weak points: a slightly mask-like face, the back of the lantern hand. |
| Figurehead: The Kraken | `figureheads/kraken/` | Conditional approval (Q16); **pass 3 + Stage B baked (Q22, in review)** | 9,800 / 1,800 / 360 | Carved brow in a scowl, eyes forward, thicker arm roots, open fiddlehead curls with cup suckers, the sheet's arrangement. Dark weathered oak. `renders_pass3/`, `renders_stageb/`, `tex/`. |
| Lanterns: five singles | `lanterns/` | **Geometry approved** (+1.3x); final materials need their latest visual evidence (Q1, Q9 sheets) | LOD0 3,844-5,428 / LOD1 1,400 / LOD2 ~240 | Shared metal recipes; baked 1024 + 512 sets (Q9). 3 Dec: Brass floor and Moonlight pewter corrected (weathering v2) and re-baked. Sheets `Q1-*`, `Q9-*` |
| Twin Lanterns | `lanterns/twin/` (v1 in `twin-v1/`) | **Bracket correction: approval still open** (evidence Q1-06, Q1-07, in the Q22 appendix); **baked game textures done (Q22)** | 11,344 / 3,000 / 402 | Stern ironwork; CLEAR. Q22: `bake_lanterns.py twin lod1=3000` (1024 + 512, 285 texels per metre), `twin_lantern_baked.blend`, `renders_baked/`. |
| Banners (6) | `banners/` | **Geometry approved; the three wind states and the script-driven prototype approved** (4 Dec); final materials need their latest visual evidence (Q2 sheets) | 1,568 each | Baked colour/normal/roughness, 7-bone wind loop (2 s), hoist fixed. v2 (3 Dec): own wave per banner, stretch 1.1-2.5%, canvas without mirror seams, baked material really on the cloth. Sheets `Q2-*`. Q14 wind v3: Calm, Breeze, Fresh on all six. Q21 (6 Dec): the client wind prototype done as development-only code (`banners/wind-script/`: continuous phase, smooth changes, distance detail, cleanup; Calm drape as a 3% sag, 2% on the gull-and-wave); not run in Studio yet. The clip FBXs stay as the fallback. |
| Harbor buildings: benchmark, townhouses, cottage, lighthouse | `harbor/` | **Approved: geometry, materials, LODs, export approach and the baked game textures** (Q12/Q13 sheets reviewed 4 Dec) | 3,780-6,922 | 3 Dec: library v2 (rubble walls, chalky paint with grain, windows with rooms) on all five; 3 Dec evening: dressed stone v2 (mineral, no wood-grain stripes), footing stones on the plinth, mortar shards fixed, limewash fixed, each house its own stone/slate/timber/curtain/damp character; all five re-rendered at full quality; hidden construction faces corrected (window joinery, sill and jamb-stone tails, 45 degree ridge; fingerprinted, nothing visible moved); LOD1 2,483-3,861 from tagged detail, plants as one small shell each (`build_lods.py`); export check clean (`tools/export_glb.py`). Sheets `Q3-*`, `Q10-*`. 3 Dec evening: baked onto the shared sets (`harbor/bake/`: 7 repeating sets + TRIM strips + one detail atlas per palette), `<b>/<b>_baked.blend` LOD0+LOD1, 6-9 parts each, export check clean (`review/export-baked/`). Sheets `Q12-01, Q12-02`. No more material work unless a real issue is found. |
| Landmarks: merchant house, tavern, Chandler, warehouse | `harbor/<name>-v2/` | **Final geometry approved** (4 Dec); LOD1 and baked materials done 5 Dec | 12,984-17,956 | `build_landmarks.py`; v1 kept. Sheets `Q4-*`. 3 Dec evening, Q4 weaknesses fixed: tavern inn gable, Chandler sail-loft lucam, warehouse loft dormer + roof lights, merchant gable window surrounds (`renders_q12/`, sheets `Q12-06, Q12-07`). LOD1 after approval. 5 Dec: LOD1 (`build_lods.py`) and the shared sets (`apply_bakes.py`), plus PAINTED / GLASS / CANVAS / COBBLES for pieces bigger than the house atlases. `<name>/<name>_baked.blend`, renders `renders_baked/`. |
| Captains' meeting canopy v2 | `harbor/build_kit.py` (`meeting_canopy_v2`) | **Fabric correction needs its latest visual evidence** (Q5 sheets) | 8,882 | Seats unchanged; hem 2.82 m clears the seated camera. Sheets `Q5-*` |
| Quay, pier, props kit | `harbor/harbor_kit.blend` | **Approved for continued production** (quay, pier, standard props, captains' furniture) | 36-4,000 | Captains' table keeps the game's seat ring. Sheet `P3-01` |
| Assembled spawn harbor | `harbor/assembled/` | Superseded by the two proposals below | ~153k in view | Sheets `P4-*` |
| Harbor layouts A and B | `harbor/composed/A, B` | **B approved**; water and sky approved as the artistic target; harbor vegetation **closed at 31.9k** (Q14) | ~176k loaded | A 179 x 70 studs, B 141 x 56 (recommended); spawn 17/20 studs; walks in layout-facts.json. Sheets `Q6-*`. 3 Dec: B with the material library (look-dev, `dress_layout.py`), sheets `Q11-*`; whole-harbor cost estimate in `composed/harbor-cost.json` (Q10). 3 Dec evening (`dress_layout.py` look=v2, default): baked buildings, the ship's own materials, coastal water with foam, camera sky, close-up pines, gorse, bedded rock, roughened hill; ground group 7.6k -> 64.4k tris (LOD proposal in Q12 notes). Renders `composed/B/renders_v2/`, sheets `Q12-03..05` |

| Island terrain benchmarks + pines | `islands/terrain.py`, `flora.py`, `dressing.py`, `benchmarks/`; **kit v4** `landform_v4.py`, `settle_v4.py`, `kit_v4/` | Q7 geometry review ready (4 passes); **kit v4 in review (Q18, 6 Dec)** | 8-10k close / ~1k board LOD | Home, great port, cove, reef. Sheets `Q7-*`. 3 Dec evening: `flora.pine_hq` (close-up pine, 700-2,000 tris) and `flora.shrub`, used in the spawn harbor; the island benchmarks still use `pine` |
| 21-island board v2 | `islands/board/board_v2.blend` | Superseded by **board v3: colour direction approved as the foundation** (4 Dec), not final quality | 200k close / 20.9k board LODs | Same data and lanes, new terrain. Sheets `Q8-*`; performance plan in `PERFORMANCE.md`. Next pass: natural island shapes (four distinct benchmark types), settlements and forts, moodier blue-green water, restrained foam, rocks off the rings, ship berths checked against selection and lanes, phone framing with the HUD (camera changes only as a proposal). |


## Package 22 (6 Dec 2026): the consolidated Q16-Q21 brief, review ready
PDF `review/Tidewright-Q22-final-production-stage.pdf` (19 sheets + 7 existing evidence sheets), notes `review_sheets/Q22-notes.html`.
- Reef fort lower on its rocks; fort flags 2x at LOD2 (a dot at 600 studs, said honestly). Serpent and Kraken pass 3 +
  Stage B; Lady pass 3 (geometry approval); whale motion, effects and sync (offline code).
- **Studio:** the sun from all six seats (`islands/integration/lighting/`): the glare is at seat 2; proposal D (sea
  material Plastic) removes it; not applied.
- Berths and arrows: `islands/integration/ArtBerths*`, the patch `artberths-boardview.patch` (not applied).
- Twin Lanterns baked. Integration plan: `INTEGRATION-PLAN.md` (Stages A-E).
- Waiting on: Lady approval (then her LODs and materials), proposal D, the integration authorization.

## Bow reference for the figureheads
`prototypes/figureheads/bow-reference/` (PR #12): the bare v2 bow with a 1 m grid and the `ATT_Figurehead` mount
(25 deg). Measured room under the bowsprit: about 1 m tall and 2 m long.


## Overnight review package (3 Dec)
PDFs: `powershell -ExecutionPolicy Bypass -File tools\review_pdfs.ps1` -> `review\Tidewright-P1..P6-*.pdf` (git-ignored). Individual sheets: `review_sheets\P*.jpg`; package notes `review_sheets\P*-notes.html`.

## Phase 2 review package (2 Dec)
PDFs: `powershell -ExecutionPolicy Bypass -File tools\review_pdfs_phase2.ps1` -> `review\Tidewright-Q1..Q8-*.pdf`; sheets `review_sheets\Q*.jpg` (`tools\make_sheets_phase2.ps1`); notes `review_sheets\Q*-notes.html`. Blender jobs run through `tools\blendrun.ps1 -Jobs tools\jobs_phase2.ps1` (one at a time, memory-guarded, resumable; ledger in `review\render-ledger.csv`).

## Package 14 (4 Dec 2026): review ready
- Q13 corrections and the foliage approach approved (geometry default, hybrid nearest, LOD1/LOD2), ~30.5k accepted.
- **Vegetation, three weaknesses:** broadleaf-looking crowns fixed (geometry pines on the near bank, LOD1 plate crowns);
  rock faces above the lighthouse back (the cause was the hill material's threshold, not the mesh: Q13 notes
  corrected; `nature_materials.hillside_v2(strata=True)`); the planter pine in the street camera's corner is a
  smaller needle tuft (`pines2` brush pads), still in the corner (moving the tree is a layout change, not made).
  `composed/B/harbor_B_vegopt2.blend`, `renders_v4`. Nature 31.9k (+1.4k for the approved geometry dressing).
- **Banner wind v3** (`banners/banner_anim_v3.py`, `render_banner_v3.py`): **Prototype review ready.** Calm / Breeze /
  Fresh loops for all six banners, loop errors 0, stretch <= 3%, hoist still; FBX model + clips and `_wind.json`
  (code route recommended) in `banners/<name>/export/`. Not imported into Studio.
- **Board v3 in colour** (`islands/build_board_v3.py`, `kit_v3.py`, `board_materials.py`, `render_board_v3.py`):
  **Look-dev review ready.** Island kit v3 houses, approved board pine (28.7k), cliff rock, sea shallows, ships berthed clear of rings and lanes; topology
  unchanged. Renders `islands/board/renders_v3`.
- Waiting: figurehead and whale geometry approval (G1-G9 sheets sent as files). Aerial harbor render still deferred.
- Package: `review/Tidewright-Q14-vegetation-banners-board.pdf`, notes `review_sheets/Q14-notes.html`; hub seq 11.

## Package 13 (4 Dec 2026): review ready
- Wall-tile checker fixed (DRESSED, LIMEWASH, RUBBLE, PLASTER colour maps; Fourier flatten in `bake_sets.py`; drift 0.026-0.041
  down to 0.002-0.006, mean brightness unchanged). Sheets Q13-01..03.
- Landmarks: one final-geometry sheet each (Q13-04..07), no redesign. Waiting for final geometry approval.
- **Pine optimisation prototype** (`vegetation/`, README there): **Prototype review ready.** Cards / geometry / hybrid /
  LOD1 / LOD2 with overdraw measured (Q13-08..16, 19). Geometry style recommended (alpha cards 4.6x the fill cost);
  LOD2 only on the board. Benchmark `flora.pine_hq` unchanged.
- Harbor B v3 (`composed/B/harbor_B_vegopt.blend`, `renders_v3`): ground group 64.4k -> 32.5k, not yet 20k (next steps
  in PERFORMANCE.md). Sheets Q13-17, 18.
- Figureheads and the ambient whale: still waiting for a geometry approval before Stage B (Q13-20).
- Package: `review/Tidewright-Q13-tiles-landmarks-vegetation.pdf`, notes `review_sheets/Q13-notes.html`; hub seq 10.
- Still deferred: the full-quality aerial harbor render (memory). Not started this pass: board island kit / island
  terrain pass, ship cosmetics, banner animation changes (banners v2 is waiting for review anyway).

## Package 19 (6 Dec 2026): stronger great port, three island LODs, board v4 assembly (previews)
After the Q17/Q18 production direction of 6 Dec.
- Kit v5 (`islands/settle_v5.py`, `build_kit_v5.py`, `render_kit_v5.py`, jobs `kit5-*`): the great port as the
  commercial and strategic centre (gable-fronted warehouses and the custom house on a wider quay, harbor crane, cargo,
  bollards, lighters, covered building slip, terrace rows, coastal battery, stronger fort). Three LODs per island:
  LOD1 4,732 / 4,978 / 2,398 / 1,935, LOD2 1,424 / 1,475 / 864 / 640 (home, great, cove, reef).
- Board v4 (`islands/build_board_v4.py`, `render_board_v4.py`, jobs `board-v4*`): the kit on the 21-island board,
  Map.luau positions, 45 lanes, rings, ships, board v3 cameras unchanged; own seed and town per island, every second
  mirrored; checks per island (all 21 pass); fort walls separate from the keep (forts are a gameplay piece);
  `board/board-v4-manifest.json` for a later integration. LOD1 66.5k, LOD2 21.6k triangles for all 21.
- Package `review/Tidewright-Q19-great-port-lods-board.pdf`, sheets `review_sheets/Q19-*`, notes
  `review_sheets/Q19-notes.html`; hub v15. Preview renders only (8 samples, half size).
- Waiting for memory (free memory stayed 1.7-2.1 GB; start condition 2.4 GB free and 3.5 GB commit, one at a time,
  watchdog StopFreeMB 600): the four missing Q18 renders (`kit4-reef`, `kit4-fort`, `kit4-overhead`,
  `kit4-board-600`), then the Q18 sheets and PDF, then the full Q19 set (`kit5-*`, `board-v4-*`).
- Decisions needed: the fort split and fort sites on the other kinds; LOD targets and switch distance; harbors facing
  the board centre.

## Package 21 (6 Dec 2026): script-driven banner wind and the living whale controller (development-only)
- **Banner wind script** (`banners/wind-script/`, README there): `BannerWind.luau` (the approved formula, continuous
  phase, 1.5 s smooth changes, Calm drape), `BannerWindDriver.luau` (distance tiers 200/400/650 studs, 12 banners a
  frame, cleanup), `BannerWindData.luau` (generated by `make_data.js`), `BannerWindRoblox.luau` (adapter, not run).
  Blender check `banners/wind_script_check.py` (jobs `banner-wind-check-<banner>`): the formula matches the approved
  clips within 0.00025 rad on all six banners; a bend of the bones stretched the cloth 3.6% for a 5% drop, so the
  drape is a sag: 3% of the length (2.1-2.4% stretch; gull-and-wave 2%). 8 offline tests, type-check clean.
- **Whale controller** (`ambient-whale/controller/`, README there): `WhaleBrain.luau` (route, clips, random surfacing
  30-75 s, spout 4 s into Surface, waits for a clear place), `WhalePath.luau` (generated by `make_path.js`: about 380
  studs out, 46+ from rings, 43+ from berths, 71+ from lanes, through the bottom of every start view),
  `WhaleRoblox.luau` (adapter, not run: needs the rig and clips uploaded). 7 offline tests, type-check clean.
- Offline tools: `islands/integration/test_offline.js [folder]` and `analyze_offline.js [folder]`.
- Package `review/Tidewright-Q21-banner-wind-whale-controller.pdf` (3 sheets), notes `review_sheets/Q21-notes.html`;
  hub v17 (Q1 sheets now PDF only, for the 512-file limit).
- **Still open (priority 6):** Serpent, Kraken and Lady materials wait for their Q16 geometry approval; lantern and
  banner cosmetics; Studio tests of both adapters, the whale rig and clip upload (the person's clicks), spout and foam
  particles.

## Package 20 (6 Dec 2026): consolidated review after the owner's Q19 decisions (A, B, A, A)
- **Q18 completed:** the four missing renders (`kit4-reef`, `kit4-fort`, `kit4-overhead`, `kit4-board-600`), one at a time,
  each started at 2.4 GB+ free (commit 7.8 GB), watchdog 600 MB; nothing completed was rendered again. `k12` was
  re-rendered once: its test sea (1,200 studs) showed its edges at 600 studs, now 4,800. Sheets `Q18-*`, PDF.
- **Forts only when built (A):** kit v6 (`islands/settle_v6.py` built_fort, `build_kit_v6.py`, `render_kit_v6.py`,
  jobs `kit6-*`): no permanent fort or keep; a fort site on every kind (home north hill, great NE hilltop, cove west
  arm tip, reef main rock), natural ground until built; one architecture, sized to the island, foundation that
  follows the ground (sea forts get a water gate and a landing); owner's flag material "FortFlag". The great port's gun
  battery became a watchtower; the home watchtower moved to the east headland. Fort 1.2k / 1.1k / 0.25k triangles.
  `islands/fort_sites.py` measures candidate sites.
- **Islands turned for the gameplay camera (B):** board v5 (`islands/build_board_v5.py`, `render_board_v5.py`, jobs
  `board-v5*`): harbors toward the cameras of the nearest seats plus a per-island offset; camera score 0.27 -> 0.73;
  ships at the harbor mouths (25 degrees+ off lanes); fort points and art berths in `board/board-v5-manifest.json`.
  Centres, sizes, 45 lanes, rings, camera unchanged; all 21 pass the checks first try.
- **LODs (C):** counts approved; LOD1 within 300 studs, LOD2 beyond, hysteresis 275/325:
  `islands/integration/IslandLod.luau` + spec, 6 offline tests (`node art/production/islands/integration/test_offline.js`).
  Integration plan (berths, arrows, fort models, sun from all seats, whale controller): `islands/integration/README.md`.
- Package `review/Tidewright-Q20-consolidated-forts-orientation-board.pdf` (Q18 + Q19 + Q20, 15 sheets), notes
  `review_sheets/Q20-notes.html`; hub v16 (P1-P6 now PDF only, for the 512-file limit). All Q20 renders full quality.
- **Next (priority 6 list):** landmark materials and LODs, remaining figurehead corrections and materials, lantern and
  banner cosmetics, the script-driven banner wind prototype, the whale animation controller, integration planning.

## Package 18 (6 Dec 2026): island environment kit v4; renders 10 of 10 (the last four on 6 Dec, in Package 20)
- Priority 5 of the consolidated review. Four benchmark islands rebuilt as real landforms (`islands/landform_v4.py`:
  hills cut by the coast, uneven cliffs, tilted ledges, inlets, beaches, stacks, quays, breakwater), towns on terraces with
  retaining walls and a waterfront row (`settle_v4.py`, `build_kit_v4.py`), a bastioned fort in coursed rubble, watchtower,
  lighthouse, windmill, beacon, wreck, piers, boats; moodier sea (`board_materials_v4.py`). `kit_v4/kit_v4.blend`, facts
  `kit_v4/kit-v4-facts.json`, renders `kit_v4/renders` (`render_kit_v4.py`, jobs `kit4-*`).
- LOD0 13.6k / 10.2k / 5.5k / 4.6k (home, great, cove, reef); board LOD 2.0k / 1.8k / 1.2k / 0.9k. A middle LOD (~4k) and
  cheaper board towns are needed before the board pass. Not on the board yet; not in Roblox.
- Full renders done: k01 lineup 300, k02 home 140, k03 great 140, k06 home, k07 great, k08 cove. The run was stopped by
  the system for low memory before k09 reef, k10 fort, k11 overhead, k12 board LOD 600; restart only when Jakub says
  (`blendrun -Only kit4-reef, kit4-fort, kit4-overhead, kit4-board-600`). Then run the Q18 sheets, PDF and hub (entries are
  already in make_sheets_phase2.ps1, review_pdfs_phase2.ps1 and build_hub.ps1); notes `review_sheets/Q18-notes.html` are written.
- Next: (6) board pass with the four kinds, (7) cosmetics, (8) banner wind script, (9) integration plan.

## Package 17 (5 Dec 2026, late): the living whale, review ready
- **Direction (6 Dec):** technical approach, three LODs and the 10-bone skeleton provisionally accepted. For the game:
  the uploaded skeletal clips (swim, surface, dive) played by a light client-side controller (movement, transitions,
  random surfacing intervals, spout particles in sync); no script-driven bones unless it shows a real advantage. The
  whale stays decorative: never in the way of ship selection, movement, ownership rings or readability; keep the 1.5x
  board scale. (For the integration plan, priority 9.)
- Priority 4 of the consolidated review. Skin: `tools/matlib.py` `whale_skin` (object-space mottling, paler belly,
  prune wrinkles behind the head, sparse straight scars and sucker rings on the head, cream lips, wet roughness),
  classified by the model's part groups (`fig_schemes.py` `by_group`), baked by `figureheads/stage_b.py` (which now
  makes a UV layer when a mesh has none). LOD1 1,500 / LOD2 599. Renders `render_whale_b.py` -> `renders_stageb/`.
- Motion: `rig_whale.py` (rig, weights for LOD0-2, Swim 120 f loop with a clean loop check, Surface 300 f, Dive 240 f,
  FBX per action with roblox-brain animkit) and `render_whale_anim.py` (Workbench video + contact sheets in `anim/`).
  Clips are in place; the game moves the whale along its path.
- Package `review/Tidewright-Q17-living-whale.pdf`, sheets `review_sheets/Q17-*`, notes `review_sheets/Q17-notes.html`;
  hub seq 14 (with the preview video). Roblox import not tested: uploaded animations or bones driven by a script is a
  decision for the integration plan.
- Next: (5) island kit, (6) board pass, (7) cosmetics, (8) banner wind script, (9) integration plan.

## Package 16 (5 Dec 2026, later): figurehead geometry, review ready
- Priority 3 of the consolidated review. Sea Serpent pass 2 (`build_serpent_fig.py`, `renders_pass2`), The Kraken
  pass 2 (`build_kraken_fig.py`), Lady of the Lantern full sculpture (`build_lady_fig.py`, with the new optional
  close-up shot `detail=x,y,z,size` in `render_fig.py`). All rigging CLEAR. Each has `checkpoint-geometry-pass2.jpg`;
  pass 1 builders and blends are only in git history. The Lady's pieces carry Stage B part tags (Wood, Robe, Cloak,
  Skin, Hair, Sash, Brass, Glass); the serpent (Body, Belly, Fin, Eye) and kraken (Body, Sucker, Eye) too.
- Package `review/Tidewright-Q16-figurehead-geometry.pdf`, sheets `review_sheets/Q16-*`, notes
  `review_sheets/Q16-notes.html`; hub seq 13. Stage B for these three waits for the geometry approval.
- Weaknesses in the notes: serpent neck an even column from the front, thin belly plates, pass 1 coil; kraken face
  stern rather than menacing, even arm curls; Lady's face simple, mitten fists, straighter than the sheet's drapery,
  12,504 triangles (the heaviest figurehead).
- Next: (4) living whale materials and animation, (5) island kit, (6) board pass, (7) cosmetics, (8) banner wind
  script, (9) integration plan.

## Package 15 (5 Dec 2026): review ready
- Landmark final materials and LOD1; The Gull pass 5 and The Whale pass 3; Stage B for the Plain Bow, The Gull and The
  Whale (all six shots each). Package `review/Tidewright-Q15-landmarks-figureheads-stageb.pdf`, sheets
  `review_sheets/Q15-*`, notes `review_sheets/Q15-notes.html`; hub seq 12 (statuses brought in line with the
  4 Dec consolidated review). Sent as files.
- Self-review weaknesses flagged in the notes: landmark LOD1 only 17-27% lighter; the Gull's body more level than the
  sheet; the Whale's volutes flat from dead ahead, its head smoother than the sheet's faceted carving, its paint a
  little dark; tool marks faint at 1024.

## 5 Dec 2026: production after the consolidated review (Package 15 done; next: Serpent, Kraken, Lady)
- **Landmarks (priority 1): done, waiting for the Q15 sheets.** LOD1 + shared baked sets for all four
  (LOD0 / LOD1: tavern 12,984 / 10,133, Chandler 15,436 / 12,798, warehouse 17,508 / 12,831, merchant 17,956 / 14,950;
  LOD1 = tagged detail removed, so only 17-27% lighter). New shared sets PAINTED, GLASS, CANVAS, COBBLES for pieces
  bigger than the house atlases (`harbor/bake/`). Full renders in `harbor/<name>-v2/renders_baked/` (pct 80; tavern
  n34/a34 at 100%). Canvas tinted to a faded sailcloth cream (the Chandler's awning glared white); Chandler and warehouse
  re-rendered. Export check OK (`review/export-baked/`). Not in Studio.
- **Figureheads (priority 2):** The Gull pass 5 (longer, deeper hooked beak; smaller narrow head held higher on a longer
  neck; small set-in eyes) and The Whale pass 3 (one head block, no forehead ledge; almond eye with lids and brow; banded
  volutes and leaf ribs), both rigging CLEAR (`renders_pass5`, `renders_pass3`). Stage B (`stage_b.py`,
  `fig_schemes.py`, `render_fig_b.py` on `lanterns/bow_scene.blend`): Plain Bow carved oak + worn brass border; Gull
  weathered white paint, grey wings, ochre beak; Whale slate blue-grey worn to pale oak along the grain. One 1024 set
  (+512 copy) each, LOD1/LOD2 by decimation. Only the iso34 full shots are rendered (`renders_stageb/`).
- **Next, in order:** (1) the other Stage B full shots (`figbr-<key>-{isoside,isofront,bow,bowfar,lods}`), self-review
  (whale paint maybe a touch lighter grey-blue; the carving tool marks are faint at 1024); (2) Q15 sheets
  (`toolsmake_sheets_phase2.ps1 -Only Q15`, already defined), `review_sheets/Q15-notes.html`, add Q15 to
  `review_pdfs_phase2.ps1`, PDF, hub, send the PDF and sheets as files; PERFORMANCE.md Q15 section; (3) Sea Serpent,
  Kraken and Lady geometry; (4) living whale materials and animation; (5) island kit; (6) board pass; (7) lantern and
  banner cosmetics evidence; (8) banner wind script prototype; (9) integration plan. Brain lessons at the end (extra
  sets for oversized landmark pieces, tar.exe with forward slashes, shop glass instead of curtain tiles, bmesh joins
  keep material_index so parts can be tagged, `//` texture paths break when a scene is saved elsewhere, wear noise in
  the grain's coordinates makes specks).

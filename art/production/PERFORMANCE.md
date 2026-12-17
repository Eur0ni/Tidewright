# Performance strategy and proposed budgets (Stage B, proposal)

All numbers here are **Blender measurements of greybox and Stage B models**, not Roblox results. Nothing has been
measured in Studio or on a phone. Triangle counts are exact (counted from the meshes); texture memory is the
uncompressed upper bound (RGBA with mip maps), as in `prototypes/blender-ship/audit.json`; Roblox compresses
textures, so real use is lower and must be measured in Studio (MicroProfiler, Stats, the Developer Console memory
tab) before anything is called final.

## Baseline of the integrated development build (5 Dec 2026, Studio Play) - the starting point for the roadmap
Measured with `test/studio/StageEProbe.client.luau` (client frame times every 5 s, sent to the test's server script) on
the second laptop, Studio Play, PC window, `Builds/Tidewright-dev.rbxl` on `dev/integration`. Full numbers and how:
`INTEGRATION-PLAN.md`, "Stage E results".

| Run | Median frame | 95th percentile | Spikes | Texture memory | Parts |
|---|---|---|---|---|---|
| Whole AI match, all Q22 switches on | 16.7 ms (the 60 fps cap) | 17.8-18.8 ms | 25-60 ms, one 410 ms | 69-71 MB | 1,900-2,200 |
| Camera path, switches on | 16.7 ms | 17.9-18.6 ms | 25-59 ms | 71 MB | 1,900-2,200 |
| Same camera path, switches off | 16.7 ms | 17.9-18.6 ms | 25-40 ms | 77 MB | 1,040-1,160 |

**What it says:** at Studio's 60 fps cap this laptop shows no frame-time difference between the art on and off, and the
art did not raise texture memory. **What it doesn't say:** headroom under the cap, GPU time, draw calls (the
MicroProfiler needs a person: owner checklist), or anything about phones. The living-world roadmap's "about 5 %"
budget needs an uncapped measure (the MicroProfiler, or a phone with the Developer Console) before the first new system.

## Q23 on / off with render times (6 Dec 2026, Studio Play) - the first uncapped numbers
Measured with the probe's `ProbePerf` (render CPU and GPU time per frame, median and p95) on the same laptop (Intel HD
520), the seat-4 start view with the HUD, 15 s per row. Full tables: `INTEGRATION-AUDIT.md`, section 6.

| What | Render GPU (median) | Notes |
|---|---|---|
| Q22 build (Q23 switches off) | 4.1-4.4 ms | the reference |
| Dashed lanes, torus rings, textured islands | no measurable change | about 650 fewer parts, 630 fewer primitives |
| Sea swell layer | +1.25 ms | **dropped** (no visible change) |
| Sea mottle layer | +1.37 ms | kept for now; measure on a phone |
| Shallows and foam (42 decals) | +0.20 ms | 64 instances, 21 parts |
| Q23 on now (swell off) | about 6.2 ms | about +1.8 ms over the Q22 build |

Texture memory with Q23 on: 102 MB (5 Dec: 69-77 MB). Render CPU moved by up to 0.6 ms between identical rows, so
smaller CPU differences are noise. Still not measured: a phone, draw calls (MicroProfiler).

## Where we are (measured in Blender)
| Asset | Close-up | Gameplay | Board / far | Notes |
|---|---:|---:|---:|---|
| Approved ship | 37,830 tris, 19 parts, 96.8 MB tex | LOD1 9,448 tris | LOD2_Roblox 2,187 tris, 3 parts, 1.7 MB | the benchmark |
| Single lantern | 3,844-5,428 | LOD1 1,400 | LOD2 ~240 | LOD1 drops rivets, hinges, latch, lamp, then decimates |
| Twin Lanterns (v2) | 11,344 | LOD1 3,000 | LOD2 ~400 | the bracket ironwork is the cost |
| Banner | 1,568 (cloth 896) | same mesh, 7 bones | not shown (2 px) | skinned, one looping clip |
| Harbor building | 3,780-7,986 | LOD1 2,483-3,861 (5 approved) | - | LOD1 keeps glazing bars, shutter ledges, flower boxes; plants as one 12-triangle shell each (Q10) |
| Assembled harbor (overnight) | ~153,000 in view incl. the ship | - | - | buildings 52k, quay 20k, props 30k |
| Layout B, whole (3 Dec estimate) | 176,928 all LOD0 | 161,531 (LOD0 within 20 m of the spawn) | - | 133,149 with the ship at LOD1; 108 building MeshParts now, ~54 with atlases; `tools/harbor_cost.js`, not measured in Roblox |
| Board islands (overnight) | ~3,100 avg, 65,600 total | - | target < 1,000 each | see islands/README.md for the new terrain |

## Proposed budgets
**Spawn harbor, default camera (the heaviest view):** about **90,000 triangles** in view, including one ship at
LOD0 (38k) and any other ships at LOD1 (9.4k each).
- Buildings: about 3,500 triangles each at harbor distance (LOD1), up to 8,000 only for the close-up LOD0 of the
  benchmark and landmark buildings. LOD1 removes rafter tails, gutter brackets, glazing bars and strap hinges; their
  look moves into the normal maps (baked from LOD0).
- Quay and pier: modular pieces reused many times (one wall segment, one corner, one pier bay). Roblox draws
  identical MeshParts with the same material together, so reuse costs memory once.
- Props: under 1,000 triangles each at harbor distance; small clutter (baskets, bottles, rope coils) merged into a
  few cluster meshes per area instead of dozens of parts.
- Lanterns: LOD1 everywhere except the shop close-up and your own ship in the spawn harbor.

**Match (zoomed in, 140-300 studs):** islands up to ~4,000 triangles each, ships LOD1 or LOD2, pines merged into
one mesh per island.

**Strategy board (start view, 600 studs):** islands **under 1,000 triangles each** (21,000 for the board), ships
LOD2 (2,187 each), lanes and rings as before: about **35,000 triangles** total.

## How to get there
1. **Shared tile sets, not unique textures.** One harbor library (coastal stone, dressed stone, slate, structural
   timber, painted wood, cobbles, quay masonry, dock timber, canvas, rope) as tiling SurfaceAppearance sets with UVs
   in metres (the ship already works this way). The lanterns' bracket and the ships' iron and brass use the ship's own
   iron and brass sets, so they cost nothing extra.
2. **Few material slots per model.** A MeshPart shows one material, so every slot is a part. Target five parts per
   building: masonry (stone + dressed on one atlas), roof, painted wood (doors, shutters, frames: palette variants as
   atlas regions), metal (iron + brass), glass. Today the buildings use up to 11 slots.
3. **Unique bakes only where they earn it.** Lantern bodies (crevice oxidation and worn edges): one 512 set per
   lantern, shared by its LOD0 and LOD1 (same UVs). Banners: one colour map each (1024 x 512) with small normal and
   roughness maps (512 x 256). Signs (tavern, Chandler): 256-512.
4. **LODs from the source models**, never redrawn: tag close-up detail when building, drop it for LOD1, decimate for
   LOD2 (lanterns already do this; buildings and islands next). Roblox has no built-in switching between our own
   LOD meshes: a small client script swaps them by camera distance (to write after approval).
5. **Transparency only where it shows.** Building windows are opaque dark glass with reflections; lantern glass is
   transparent only on LOD0 and LOD1; banners are solid cloth (the shape is geometry, no alpha cut-outs).
6. **Light budget.** Spawn harbor at dusk: at most 8 PointLights, no shadows (the meeting-canopy lantern, the lamp
   posts nearest the spawn, your own ship's stern lantern). Every other lantern glows with a small Neon flame and no
   light. Strategy board: no dynamic lights at all.

## What has to happen in Studio (not done)
Import one building, one lantern and one island at each LOD; read triangles, draw calls and texture memory in the
MicroProfiler and the Developer Console; check a mid-range phone; adjust these budgets from the real numbers.

## Baked building texture sets and the harbor v2 (3 Dec evening, Q12) - estimates, not measured in Studio
- **Shared sets** (`harbor/bake/sets/`): RUBBLE, LIMEWASH, PLASTER, DRESSED, SLATE, TIMBER, TRIM at 1024 px x 3 maps,
  METAL at 512 px x 4 maps, DETAIL_<palette> x 4 at 1024 px x 3 maps = 33 maps at 1024 + 4 at 512, shared by every
  house (and later the landmarks and props). About 190 MB uncompressed with mips; about 25-45 MB if Roblox
  GPU-compresses them as usual. To measure: Developer Console > Memory > GraphicsTexture with the harbor loaded.
- **Per house:** 6-9 MeshPart/SurfaceAppearance parts (one per set used), LOD0 3,780-6,950 tris, LOD1 2,513-3,889.
  Tints per set in SurfaceAppearance.Color (to verify that Roblox multiplies it as Blender does).
- **Harbor v2 ground group** (hill, pines, gorse, rock): 64.4k tris (was 7.6k). Close-up pine 700-2,000 each.
  Proposal: close-up pine only for the ~8 trees nearest the street, the board pine (~100) as their far LOD and for
  the trees higher up; the hill as Roblox Terrain or a coarser mesh with baked materials; rock LODs. With that the
  ground group lands near 20k.
- Water and sky in the renders are Blender look-dev: in Roblox, Terrain water (or a textured mesh with a foam strip
  along the quay) and Sky/Atmosphere settings matched to the renders.

## Landmark materials and LODs, figurehead Stage B (5 Dec, Q15) - Blender counts, not Studio
- **Landmarks** (LOD0 / LOD1 triangles): tavern 12,984 / 10,133, Chandler 15,436 / 12,798, warehouse 17,508 / 12,831,
  merchant house 17,956 / 14,950. LOD1 removes only tagged small detail (the approved house method), so it is 17-27%
  lighter; their LOD0 is above the 8,000 close-up figure in the proposed budget because the approved landmark shapes
  carry the triangles. A decimated LOD2 beyond ~45 m is the lever if the harbor view needs it (owner's decision).
- **Landmark parts:** 12-13 MeshPart/SurfaceAppearance pieces each (one per texture set used; the houses have 6-9).
  New shared sets: PAINTED 1024 x 3 maps, COBBLES 1024 x 3, GLASS 512 x 3, CANVAS 512 x 3 (about +25 MB uncompressed
  with mips for the whole harbor, shared by all four).
- **Figureheads** (LOD0 / LOD1 / LOD2): Plain Bow 3,016 / 1,200 / 260, The Gull 5,004 / 1,499 / 300, The Whale 6,296 /
  1,599 / 320. One SurfaceAppearance each: 4 maps at 1024 for LOD0 (shop and harbor close-ups) and a 512 copy for
  LOD1/LOD2 (about 214-240 / 107-120 texels per metre). Only one figurehead per ship, so in a match view it is
  ships x LOD1 (1.2-1.6k each).
- To measure in Studio: texture memory with several figureheads loaded, how SurfaceAppearance.Color tints match
  Blender for the PAINTED set, and whether LOD1 holds up at the harbor camera.

## Island kit v6 and board v5 (6 Dec, Q20) - Blender counts, not Studio
Forts are separate objects now (shown only when built), so base islands are lighter than the approved Q19 counts:
| Island | Base LOD0 / LOD1 / LOD2 | Fort LOD0 / LOD1 / LOD2 |
|---|---|---|
| Home harbor | 11,462 / 4,139 / 1,332 | 1,159 / 1,109 / 249 |
| Great port | 9,697 / 3,724 / 1,246 | 1,159 / 1,109 / 249 |
| Cove | 5,607 / 2,444 / 864 | 1,171 / 1,121 / 269 |
| Reef | 4,627 / 1,935 / 640 | 1,171 / 1,121 / 269 |
Board v5, 21 islands: LOD1 63,388 (max 4,490), LOD2 20,535 (max 1,380); each built fort adds up to 1,121 / 269.
LOD switch (decision C): LOD1 within 300 studs of the camera, LOD2 beyond, hysteresis 275/325
(`islands/integration/IslandLod.luau`). In the renders: start view 0 islands at LOD1, 300 view 1, closest view 4.
Not measured in Roblox yet.

## Island kit v5 and board v4 (6 Dec, Q19) - Blender counts, not Studio
| Island | LOD0 showcase | LOD1 closest zoom (target 3-5k) | LOD2 full board (target 600-1,500) |
|---|---|---|---|
| Home harbor | 13,552 | 4,732 | 1,424 |
| Great port | 10,951 | 4,978 | 1,475 |
| Cove | 5,511 | 2,398 | 864 |
| Reef | 4,627 | 1,935 | 640 |
Board v4, all 21 islands: LOD1 66.5k (max 4,844 one island), LOD2 21.6k (max 1,532); great-port fort walls are
separate objects on top. The LOD switch distance (LOD1 up to about the 300-stud view) is a proposal: not measured in
Roblox. Nothing here has been tested in Studio.

## Island kit v4 (6 Dec, Q18) - Blender counts, not Studio
- Four benchmark islands, LOD0 (close look): home 13,552 (terrain 7,000, built 1,546, pines 5,006), great port 10,175,
  cove 5,511, reef 4,627. Board LOD: 2,049 / 1,814 / 1,181 / 911.
- Against the plan above: LOD0 is over the ~4k match budget (a middle LOD is needed: terrain ~2.5k, buildings ~1k,
  fewer pines) and the home and great port board LODs are over 1k (merge each town into a few blocks). To do in the
  board pass; nothing measured in Roblox.

## Vegetation corrections, banner wind v3, board v3 (4 Dec, Q14) - Blender counts, not Studio
- **Harbor nature** (Q13 definition): 31.9k = pines 21.7k (geometry 13.1k within 17 m of the street + LOD1 8.6k), hill
  4.6k, gorse 5.6k. +1.4k over the accepted 30.5k, all from the approved geometry dressing (no alpha cards: overdraw
  0.99 against the hybrid's 2.5). Planter pines 3.8k -> 4.6k (brush tufts). Harbor total 205.4k -> 207.7k.
- **Hill slope check:** the Q13 hill grid (4,608 tris) and the Q12 grid (11,520) have the same steep share (12.9% /
  13.1% below normal-z 0.62), so the coarser mesh did not lose the rock; the material threshold did.
- **Banners:** 1,568 tris each (unchanged); bones 7; clips 30 fps, 45-90 frames. Model FBX ~1.1 MB (embedded
  texture), clips 80-100 KB. Code route: per frame, 6 bones x 3 sines per banner on the client.
- **Board v3:** islands 168.8k full / 20.8k board LOD; pines 28.7k (LOD2, ~100 each); ships 2.2k each.

## Pine optimisation prototype and the harbor v3 (4 Dec, Q13) - Blender measurements, not Studio
- **Per pine (stone / maritime):** benchmark 1,680 / 2,033; cards 1,214 / 1,208; geometry 1,448 / 1,676; hybrid 1,318 / 1,408;
  LOD1 about 470-500; LOD2 about 100-140 (board). Facts: `vegetation/renders/facts/`.
- **Overdraw (shaded layers per covered pixel after the depth test):** cards 4.6 / 4.2, hybrid 2.5 / 2.5, geometry 0.99,
  benchmark 0.99. Alpha cards are the most expensive per pixel even with the fewest triangles. Default proposal: geometry;
  hybrid only for the few trees nearest the street; LOD1 for the hill from the sea; LOD2 only on the board.
- **Harbor B ground group:** 64.4k -> 32.5k (streets, plaza, shore and lanes unchanged). Nature only: 61.4k -> 30.5k
  (pines 40.5k -> 20.3k: hybrid 11.7k near the street + LOD1 8.6k; hill grid 11.5k -> 4.6k; gorse 9.3k -> 5.6k).
  Harbor total 239.6k -> 205.4k. To reach ~20k: LOD1 for the upper-hill trees seen only from far, the geometry
  style instead of the hybrid, fewer and larger gorse clumps, the hill as Terrain.
- **Textures added:** one 1024 RGBA needle atlas (+ normal, roughness) and one 512 core tile set, shared by every pine.
- To measure in Studio: alpha sorting and shadows of the cards, the GPU cost on a phone (MicroProfiler), custom
  normals after import, how mip levels thin the cards.

## Figureheads, Twin Lanterns, whale effects (6 Dec, Q22) - Blender counts and offline code, not Studio
- Sea Serpent 11,168 / 1,799 / 360; Kraken 9,800 / 1,800 / 360 (LOD0 over the 8,000 close-up figure: they are shop and
  spawn close-ups only; the match uses LOD1, the board LOD2). Lady pass 3: 13,380 (LOD0; LODs after approval).
- Twin Lanterns 11,344 / 3,000 / 402 on one 1024 set (512 for LOD1).
- Reef fort 1,341 / 1,191 / 279; the board's forts at LOD1 1,211, LOD2 289.
- Whale effects: at most about 150 particles alive at once (computers), half on phones; only around a surfacing or a dive.

## Q24 board atmosphere and camera (6 Dec, Q24) - Studio Play on this laptop (Intel HD 520), not a phone
Studio caps at 60 fps, so the frame time sits at 16.7 ms either way; compare render CPU / GPU time from Stats
(medians of 10-12 s samples, same camera, switches flipped live).

| Sample | Render GPU ms | Render CPU ms |
|---|---:|---:|
| Seat 1, Q23 look | 5.42 / 5.65 | 5.89 / 5.21 |
| Seat 1, Q24 | 4.41 / 4.56 | 5.02 / 4.84 |
| Seat 2, Q23 look | 5.49 / 5.62 | - |
| Seat 2, Q24 | 4.50 / 4.44 | - |

- The first Q24 run was ~0.3 ms **more** GPU (home at 60: 6.19 vs 5.87): the tiles drew over the old water part. With
  that part hidden locally under the tiles Q24 is about 1 ms cheaper.
- Memory about 2,050 MB in Studio either way (textures 75 MB). Close ship LOD0: +0.37 ms render CPU, no GPU change,
  +5 MB, one 28 ms spike the first time it is built. A selection adds 160 parts (one 30 ms CPU spike on the first one).
- Zoom sweep 600 to 30: p95 frame 18.3 ms, one single 30.8 ms spike.
- Not measured: draw calls and triangles (MicroProfiler), a phone.

## Q26 close-inspection H1 (6 Dec, Q26) - Studio Play on this laptop (Intel HD 520), not a phone
Seat 1, camera held on H1, DevIslandLod0 flipped live, medians of 8 s samples (Studio caps at 60 fps).

| Sample | Render CPU ms (med / p95) | Render GPU ms (med / p95) | Parts in Workspace |
|---|---:|---:|---:|
| 140 studs, close-up on (not shown at 140: it starts at 90) | 4.08 / 6.44 | 2.63 / 4.24 | 830 |
| 140 studs, close-up off | 4.25 / 6.83 | 2.63 / 2.92 | 830 |
| 30 studs, close-up on | 5.09 / 7.03 | 3.70 / 4.06 | 950 |
| 30 studs, close-up off | 4.48 / 6.38 | 2.86 / 4.51 | 836 |

- Cost of the close-up island at 30 studs: about **+0.6 ms render CPU and +0.8 ms GPU**, +114 parts, ~110k
  triangles. Memory 1,954-1,988 MB either way (noise is bigger than the difference); textures 80-81 MB: the buildings
  reuse the harbor's uploaded textures, the ground adds two 1024 images.
- Not measured: a phone (the close-up is limited to one island there), draw calls (MicroProfiler).

## Q27 living world (7 Dec, Q27) - Studio Play on this laptop (Intel HD 520), Blender closed, not a phone
One playtest, seat 1, `visforts` scenario, close-up islands on, each sample 8 s after a 3 s settle
(`ProbePerf`). Studio caps at 60 fps, so the frame time sits at ~16.7 ms whatever runs: the render CPU / GPU times
and the ambient script's own time (`AmbientLive` measures its whole update with `os.clock`) are the useful numbers.
The ambient time is reset at each report, so every sample also holds the last ~5 s of the state before it.

| Sample | Alive | Render CPU med / p95 | Render GPU med / p95 | Ambient update avg / max (ms) |
|---|---|---:|---:|---:|
| H1 at 40, ambient off | - | 13.31 / 20.29 | 4.44 / 7.99 | (since match start) |
| H1 at 40, all on | 3 gulls, smoke 7, lamp, boat, a natural shark visit | 13.03 / 22.20 | 4.44 / 9.13 | 0.81 / 9.4 |
| H1 at 40, gulls only | 1 colony, 3 gulls | 12.30 / 21.07 | 4.49 / 8.57 | 0.35 / 7.3 |
| H1 at 40, fish only | (no school in view) | 12.39 / 21.17 | 4.43 / 8.87 | 0.18 / 9.9 |
| H1 at 40, harbor only | smoke 7, lamp, boat | 12.80 / 57.99 | 4.57 / 8.93 | 0.25 / 12.8 |
| Whole bay at 600, off | - | 9.95 / 18.62 | 3.07 / 6.34 | 0.24 / 0.8 |
| Whole bay at 600, all on | a shark visit | 13.80 / 29.86 | 3.31 / 8.49 | 0.37 / 2.6 |
| Open sea at 45, off | - | 9.65 / 20.06 | 2.46 / 6.04 | 0.30 / 1.2 |
| Open sea at 45, dolphins | a pod of 4, followed | 8.46 / 26.43 | 2.47 / 7.10 | 0.44 / 11.4 |
| Bay edge at 48, humpback | blow, back roll | 11.63 / 27.68 | 2.70 / 7.99 | 0.37 / 7.5 |
| Bay edge at 48, Kraken (dev only) | rising, arms swaying | 6.64 / 11.86 | 2.30 / 3.64 | 0.34 / 4.6 |

- **The ambient script costs 0.2-0.8 ms a frame on average** (1-5 % of a 16.7 ms frame). The worst case is all
  systems near a harbor: 0.81 ms, right at the 5 % target. Render-time medians with and without it are within noise.
- **Spikes:** single frames of 5-13 ms when a pooled rig is placed or a close-up copy is decorated (smoke emitters,
  the boat clone). Earlier, with Blender running, a fresh copy reached 50-72 ms; with Blender closed, 12.8 ms. Worth
  spreading over frames later (decorate one chimney per frame).
- **Unexplained:** the bay-at-600 "all on" sample shows +3.9 ms render CPU against "off" with only one shark alive
  and 0.37 ms of script. The camera had just jumped from 40 to 600 studs (islands leaving close-up), so this is most
  likely the LOD change landing in that window, not the ambient life. Re-measure with a longer settle.
- The harbor-only p95 (58 ms) is the frame where switching DevHarbor back on re-decorated the island, not a
  steady cost.
- Memory 2,555-2,573 MB in all samples (Studio's own total; the difference on/off is below the noise). Textures
  118-124 MB.
- **Not measured:** a phone or tablet (none was tested; the device emulator is not a device measurement), two
  clients at once (sync of encounters is by design, from the match number and server time, but not tested with two
  players), draw calls (MicroProfiler).

## Q28 forensic re-measure (8 Dec, Q28) - Studio Play on this laptop (Intel HD 520), Blender closed, not a phone
One playtest, seat 1, `visforts` scenario, close-up islands on, `ProbePerf` (every frame for the sample's length).
Studio caps at 60 fps, so `dt` and frame time sit at ~16.7 ms whatever runs; **the uncapped numbers are the render
CPU / GPU times and the ambient script's own time** (`AmbientLive`, `os.clock` round its whole update). "Off" is
`DevAmbient=false` on the client; everything else identical. Each bay sample waited 25 s after the switch (the Q27 one
waited 3 s after a camera jump), the H1 samples 15 s.

| Sample | Alive | Render CPU med / p95 / max | Render GPU med / p95 | Ambient script avg / max (ms) |
|---|---|---:|---:|---:|
| Whole bay at 600, off (A) | - | 4.87 / 6.55 / 8.84 | 4.77 / 7.41 | 0.13 / 0.41 |
| Whole bay at 600, on (A) | nothing in view | 4.37 / 5.91 / 8.31 | 5.13 / 7.36 | 0.13 / 0.38 |
| Whole bay at 600, off (B) | - | 5.00 / 7.98 / 10.17 | 4.59 / 7.37 | 0.12 / 0.22 |
| Whole bay at 600, on (B) | nothing in view | 4.39 / 5.97 / 8.42 | 4.87 / 7.43 | 0.13 / 0.35 |
| H1 at 40, off | - | 4.63 / 6.54 / 8.60 | 6.65 / 10.75 | 0.13 / 0.20 |
| H1 at 40, on | 3 gulls, 7 smokes, lamp, boat, 3 folk | 6.34 / 8.31 / 10.67 | 6.47 / 8.64 | 0.25 / 2.73 |
| Jump 600 -> H1 at 30 (first 6 s) | the close-up copy appears | 6.85 / 14.86 / 37.33 | 6.33 / 8.71 | 0.12 / 10.66 |
| H1 at 30, settled | as above | 6.64 / 9.42 / 11.39 | 6.19 / 6.73 | 0.34 / 20.07 (once, see below) |
| Jump H1 at 30 -> 600 (first 6 s) | the copy leaves | 4.49 / 6.90 / 10.83 | 6.80 / 7.54 | 0.10 / 0.40 |

- **The Q27 "+3.9 ms at the whole bay" is not real.** With identical settings and a 25 s settle, "on" was 0.5-0.6 ms
  *lower* than "off" in both rounds (noise), GPU +0.3 ms. Q27's sample started 3 s after the camera jumped from 40 to
  600, so the close-up copies leaving landed in it.
- **Ordinary cost:** the ambient script is 0.13 ms a frame at the bay (0.8 % of a 16.7 ms frame) and 0.25-0.34 ms at a
  harbor (1.5-2 %): inside the 5 % target. What it puts on screen costs render time: +1.7 ms render CPU at H1 (smoke
  particles, the lamp, the boat, gulls), GPU unchanged.
- **Transition cost:** one 58 ms frame (render CPU 37 ms) when the camera jumps 600 -> 30 and the close-up island
  appears; the ambient part of that window was 10.7 ms. Jumping out is cheap (10.8 ms worst render frame).
- **Cumulative:** whole bay 4.4-5.0 ms render CPU; one close-up harbor with everything alive 6.3-6.9 ms. Memory
  2,436-2,472 MB (Studio's total), textures 108 MB, close-up meshes +8 MB.
- **Spikes after the Q28 fixes** (5 jumps 600 -> 30 on H1, G1, C2, R4, H3, ambient timers read every second): the
  slowest ambient frames were 6.0 ms (H1: the harbor folk being made, 4.5 ms), 5.3 ms (G1: the gull colony, 5.1 ms),
  4.6 ms (H3: folk 3.3 ms), all others under 3 ms. Before: 5-13 ms, once 88 ms. The single 20 ms ambient frame in the
  settled H1 sample did not come back in those 5 jumps (cause not found; likely a one-off such as garbage collection).
  Next step if wanted: make each island's folk over two frames instead of one.
- **Runs with Blender in the background are not used:** 24-60 ms frames then landed in systems with nothing to do
  (the operating system taking the CPU from Studio).
- The RAM watchdog stays (`IslandArt` keeps at most the close-up copies its budget allows; `lod0 copies 1`).
- **Not measured:** a phone or tablet (the emulator is not a device measurement), two clients at once, draw calls.

## Q29 controlled runs (17 Dec, Q29) - Studio Play on this laptop (Intel HD 520), NOT comparable with Q28
**Read this first:** during every Q29 run the owner's OBS had its "Projector - Preview" window open (started 18:21,
before the first run) and used about **2 of the laptop's 4 CPU threads** on its own (measured: obs64 2.02 cores,
Studio 2.18, CPU load 82 %). OBS was not closed or touched (standing rule). So the **absolute** render numbers below are
inflated (whole bay 11.5-11.8 ms render CPU against Q28's 4.4-5.0 ms with nothing in the background) and are not a
regression of the game. What the runs can show is **relative**: pairs taken back to back in the same session, with the
living world on and off. Blender was closed. Studio caps at 60 fps (dt ~16.7 ms), so the uncapped numbers are render
CPU / GPU and the ambient script's own time (`AmbientLive.lastMs`, new in Q29: every frame, so p95/p99 are real
percentiles, not per-second maxima). Probe: `test/studio/AuditProbe.client.luau` `ProbePerf` (every frame for the
sample's length; median / p95 / p99 / max).

| Sample (seat 1, `visforts`) | Frames | Render CPU med / p95 / p99 / max | Render GPU med / p95 / p99 | Ambient script med / p95 / p99 / max (ms) |
|---|---:|---:|---:|---:|
| Whole bay 600, on (1st) | 697 | 11.82 / 21.58 / 32.85 / 49.83 | 4.70 / 7.13 / 10.14 | 0.35 / 0.76 / 1.27 / 4.81 |
| Whole bay 600, off (2nd) | 706 | 11.54 / 20.26 / 28.19 / 49.16 | 4.62 / 7.03 / 7.58 | - |
| Whole bay 600, on (3rd) | 700 | 11.68 / 19.94 / 32.52 / 54.91 | 4.64 / 6.99 / 8.49 | 0.27 / 0.57 / 0.92 / 1.15 |
| Whole bay 600, off (4th) | 709 | 11.53 / 18.12 / 31.93 / 48.88 | 4.62 / 7.01 / 7.84 | - |
| Jump 600 -> H1 at 30, on (7 s) | 320 | 14.95 / 36.07 / 45.78 / 67.84 | 7.25 / 11.11 / 36.39 | 0.79 / 2.02 / 3.17 / 9.05 |
| Jump 600 -> H1 at 30, **off** | 318 | 15.34 / 40.34 / 51.40 / 82.05 | 7.04 / 11.77 / 29.66 | - |
| Jump 600 -> H3 at 30, on | 330 | 14.56 / 29.28 / 43.23 / 48.43 | 6.99 / 10.74 / 18.35 | 0.70 / 1.92 / 3.77 / 16.11 |
| Jump 600 -> H3 at 30, **off** | 356 | 14.47 / 29.50 / 44.23 / 60.28 | 6.71 / 10.79 / 28.53 | - |
| Jump 600 -> G1 at 30, on | 310 | 14.74 / 32.41 / 50.99 / 114.48 | 6.77 / 11.14 / 33.76 | 1.15 / 3.10 / 5.45 / 8.24 |
| Jump 600 -> C2 at 30, on | 364 | 13.47 / 24.64 / 42.38 / 69.87 | 6.07 / 8.65 / 14.27 | 1.00 / 2.24 / 4.08 / 22.16 |
| Jump 600 -> R4 at 30, on | 358 | 13.54 / 26.66 / 43.37 / 49.09 | 6.13 / 9.95 / 17.88 | 0.86 / 2.08 / 3.76 / 17.88 |
| Continuous zoom 600 -> 30 on H4 in 10 s (12 s sample) | 619 | 11.69 / 26.16 / 38.86 / 71.83 | 4.87 / 9.54 / 14.73 | 0.16 / 1.42 / 2.86 / 8.25 |
| Kraken at 60, followed (20 s, dev only) | 1143 | 9.90 / 21.22 / 31.68 / 42.31 | 4.01 / 6.56 / 8.69 | 0.55 / 1.32 / 1.86 / 10.67 |

**What this shows (the Q28 questions):**
- **The living world's own cost is small.** Whole bay: on vs off +0.2 ms render CPU median, +0.05 ms GPU (two pairs,
  alternating order); the script itself 0.27-0.35 ms median. At a harbor (jump samples) the script is 0.7-1.15 ms
  median, p95 under 3.1 ms, p99 under 5.5 ms. The Q28 "+1.7 ms at H1" did not show again: H1 on vs off differ by
  -0.4 ms render CPU and +0.2 ms GPU, inside the noise.
- **The 58 ms frame / 37 ms render CPU is the close-up island arriving, not the animals.** The same jump with the
  living world **off** has the same or worse spikes (H1 off: render p99 51 ms, max 82 ms; on: 46 / 68). What happens in
  that window: the close-up copy is cloned over ~8 frames (2.5 ms budget each), its 100+ meshes are drawn for the first
  time and the board model leaves. Draw-call counts were not measured (MicroProfiler: main-laptop checklist).
- **The ambient spikes (Q28: 10.66 and 20.07 ms).** Per-section timers read every second after each jump
  (`ProbeAmbient`): the typical worst second is folk 1.0-3.5 ms (harbor folk made one figure per frame since Q29;
  Q28: 4.5 ms in one frame), gulls 1.0-3.5 ms (one bird added per frame since Q29; Q28: 5.1 ms), harbor 1.0-4.0 ms. Single
  frames of 12-22 ms appeared in **different** sections each time (dolphins 15.6 / 16.9, gulls 12.5 / 21.6, folk 11.8)
  with nothing new happening in them, and their size clusters at one Windows scheduler slice (15.6 ms): the signature
  of Studio's thread being paused by the OS while OBS used the other cores. In Q28's run without OBS the same jumps
  peaked at 6 ms. **Not proven**: re-measure with OBS closed (main-laptop checklist).
- **Parked rigs:** dolphins far from the camera (past 300 studs) are parked and skipped; their section is 0.1-0.3 ms
  without a visible pod (the 1.5-3 ms seconds at G1 coincide with the visitor and gull spikes above).
- **Memory:** 2,096-2,133 MB Studio total, textures 103-113 MB, close-up meshes 30-38 MB, one close-up copy kept.
- **Slow or failed assets (new in Q29, `IslandArt`):** a close-up copy whose meshes failed to load is never shown; the
  board island stays and the copy is retried after 30 s. Studio test switch `DevAssetFault`: "fail" on H1 -> "H1 failed:
  100 of 100 meshes did not load, the board island stays", no close-up shown, no holes; "slow:5" on G1 -> the board
  island for 5.06 s, then one swap; H1 again after the retry time -> ready in 0.04 s. Pictures:
  `Media/q29/sheets/asset_fault_fallback.jpg`.
- **Not measured:** a phone or tablet (the simulator is not a device), two clients, draw calls, and any run without
  OBS's projector in the background.

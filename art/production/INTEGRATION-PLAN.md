# Tidewright: from Blender art to a playable development build (Q22 item 12)

A plan, prepared 6 Dec. **Nothing here is applied.** Integration starts only when the owners authorize it, stage by
stage. Goal: a development build we can see and play, with every new piece behind a switch that is off by default.

Words used below:
- **Switch:** a Workspace attribute (`Dev...`), read only in Studio or the private test copy (`TestBuild.devSwitches()`).
  Off by default, so the live game never changes by accident.
- **Assets folder:** `ReplicatedStorage.Assets.<Stage>`, filled by an import tool in `tools/` (like `ShipV2Import`).
- **Validation levels:** Blender (renders, counts), offline code (Luau tests on this laptop), Studio (in Roblox Studio),
  physical device (a real phone, tablet or console). Each result below says which one it is.

## Before any stage: decisions for the owners (once)
1. **Who owns the uploads.** Meshes, images and animations must belong to the account or group that will publish the
   game: the Eur0ni account or the ZAZR group. **Animations only play in a game owned by the same account or group**:
   uploaded under another account, they fail to load. Decide this first and upload everything there.
2. **One person imports at a time.** Imported models are saved into `.rbxm` files in `assets/`, and only one person
   edits them at once (shared rules).
3. **Uploading costs nothing.** No Robux or money: meshes, images and animations upload free through Studio's 3D
   Importer, the Animation Editor and the Asset Manager. Stop if any screen asks for payment.

## Dependency order
```
A  Spawn harbor ────────────────┐
   (approved ship already in    │
    behind DevShipArt)          ├──> C Cosmetics ──> D Environmental animation ──> E Validation (after every stage too)
B  Strategy board ──────────────┘    (needs the ship     (banner wind needs C's banners;
   (islands, forts, LOD, berths)      and its mounts)     the whale needs B's board)
```
A and B don't depend on each other and can go in either order. C needs the v2 ship with its attachments (Figurehead,
LanternStern, LanternPort, LanternStarboard, Banner), which `ShipV2Import` already makes. D needs C's banner meshes
and B's board. A short E pass follows every stage, and a full E pass comes at the end.

## Stage A: spawn harbor
| What | Source (Blender, approved) | Into the game |
|---|---|---|
| Layout B | `harbor/composed/B/` (`dress_layout.py look=v2`, layout-facts.json: walks, spawn 17/20 studs) | a new builder `tools/HarborV2.luau` that places the imported pieces by the layout data |
| Nine buildings (5 houses, 4 landmarks) | `harbor/<b>/<b>_baked.blend` (LOD0 + LOD1 on the shared sets) | MeshParts plus SurfaceAppearance, one model per building |
| Quay, pier, props | `harbor/harbor_kit.blend`; `tools/HarborKitImport.luau` exists for the kit | the existing import tool, extended |
| Terrain, vegetation | `harbor/composed/B` ground and pines (`flora.pine_hq`, LOD1 shells) | meshes; the vegetation decorative (CanCollide off) |
| Water and sky | the approved look (layout B v2) | Studio settings in the builder, not meshes |
| Approved ship | `prototypes/blender-ship` | already imported (`ShipV2Import`, `DevShipArt = "v2"`) |

- **Owner uploads:** run `tools/export_glb.py` per building (the export check is already clean), then File > Import 3D
  in Studio for each `.glb`. Choose the owner from step 1 and keep the textures (the importer makes the
  SurfaceAppearance). Then run the import tool and save to `assets/HarborV2.rbxm`.
- **Switch:** `DevHarborV2 = true` builds layout B instead of today's dock (BuildWorld keeps today's version as the default).
- **Check:** walk every path and stair; spawn; nothing to get stuck on; collisions only on ground, quay and walls.
  The budget is about 90k triangles in the default view (`PERFORMANCE.md`).
- **Rollback:** switch off (instant); then revert the stage's pull request. Uploaded assets can stay (unused).

## Stage B: strategy board
| What | Source | Into the game |
|---|---|---|
| 21 islands, LOD1 + LOD2 | `islands/board/board_v5.blend`, `board-v5-manifest.json` | one model per island (`<id>_LOD1`, `<id>_LOD2`), placed at Map.luau's centres |
| Fort visuals | the separate `<id>_Fort_lod1/2` objects; `fort.point_roblox` per island | `syncForts` shows the island's fort model where a fort stands; flag MeshPart "FortFlag" tinted the owner's colour |
| LOD switching | `islands/integration/IslandLod.luau` (offline tests pass) | a small client controller calls `IslandLod.update` every few frames; 300 nominal, 275/325 |
| Harbor berths | `islands/integration/ArtBerths.luau` + `ArtBerthData.luau` (8 offline tests) | copy both to `src/client/Match/`; apply `artberths-boardview.patch` |
| Order arrows | the same module (`ArtBerths.arrow`) | in the same patch: ring edge to ring edge along the lane |
| Rings and lanes | unchanged | unchanged (the art ring radius is in the manifest) |

- **Owner uploads:** export the 42 island objects plus 42 fort objects as `.glb` (one export script, the next step
  after authorization), then Import 3D under the owner. Board pieces are colour only (no textures at LOD2).
- **Switches:** `DevIslandArt = true` (art islands and LOD controller), `DevArtBerths = true` (berths and arrows).
  The patch: `git apply art/production/islands/integration/artberths-boardview.patch` (check first with `--check`).
  To remove it: `git apply -R` on the same file.
- **Check in Studio:** selection (tap a ship, tap an island), two ships meeting at one island during a Tide, departures,
  arrivals, bounces, blockades, contested ownership (ring colours), fort built and burnt (flag colour changes with
  the owner), the LOD switch (no flicker), the start view and phone view from all six seats.
- **Rollback:** switches off; `git apply -R` of the patch; revert the stage's pull request.

## Stage C: cosmetics
| What | Status (6 Dec) | Into the game |
|---|---|---|
| Sails and hulls | in the v2 ship's Looks (`ShipV2Import`: SurfaceAppearance per look) | already behind `DevShipLooks` |
| Figureheads | Plain Bow, Gull, Whale, Sea Serpent, Kraken: baked (Stage B), LOD0/1/2. Lady: waits for geometry approval | `ATT_Figurehead` on the ship; one model per figurehead per LOD |
| Lanterns | five singles baked (1024 + 512), LOD0/1/2; Twin baked 6 Dec (its bracket approval still open) | `LanternStern` / `LanternPort` / `LanternStarboard` |
| Banners | six, baked colour/normal/roughness, 7-bone wind rig, clips | the `Banner` attachment |
| Chandler shop previews | `src/client/Ui/ShipPreview.luau` shows the ship today | the preview shows the chosen figurehead, lantern and banner at LOD0 |

- **Owner uploads:** Import 3D each figurehead, lantern and banner `.glb` (with its textures) under the owner. The
  banners need their rig, so they come in as skinned meshes (Avatar > Import 3D keeps the bones).
- **Switch:** `DevCosmeticArt = true` swaps the shop and ship cosmetics to the new models (the current ones stay as
  the fallback).
- **Check:** each cosmetic on the ship at the harbor (LOD0), in the match (LOD1) and on the board (LOD2); the shop
  preview; texture memory with all six figureheads loaded.
- **Rollback:** switch off; revert the pull request.

## Stage D: environmental animation
| What | Prepared (offline code validation only) | Owner actions |
|---|---|---|
| Script-driven banner wind | `banners/wind-script/` (Calm/Breeze/Fresh, 1.5 s changes, 3% / 2% drape, distance budgets) | none beyond Stage C's banners; the clip FBXs stay as the fallback |
| Living whale | `ambient-whale/controller/` (WhaleBrain, WhaleFx, WhaleRoblox; 13 tests), clips in `ambient-whale/anim/` | import the rig (`whale_rig.fbx`), **upload the three clips under the owner** (Animation Editor > Import), upload the four effect textures (`ambient-whale/fx/`), put the ids in `CLIP_IDS` and `WhaleFx.TEXTURES` |
| Water effects | the whale's spout, foam, wake, splash (WhaleFx) | the textures above |
| Ambient details | gulls, harbor smoke, lantern flicker: not made yet | a later list |

- **Server side (the rules owner's files):** the match sets two attributes the clients read, the whale seed and
  the match start time (`workspace:GetServerTimeNow()`), so one whale is the same on every screen, for late joiners too.
- **Switches:** `DevBannerWind = "script"` or `"clips"`; `DevWhale = true`.
- **Animation permissions:** the clips must be owned by the game's owner (decision 1). If a clip shows in the
  Animation Editor but not in a test, check its owner first.
- **Rollback:** switches off; revert the pull request. Clips can stay uploaded.

## Stage E: validation
| Check | How | Where |
|---|---|---|
| Studio screenshots | Edit mode: this laptop (camera by code, screen capture, as for the six-seat light check); Play mode with the HUD: the main laptop | Studio |
| A whole match | `startMatch 6`, play 12 turns with `autoplay` on other seats; then one by hand | Studio |
| PC performance | MicroProfiler (Ctrl+F6) and the Developer Console (F9): frame time, draw calls, triangles in the start view | Studio, then the private test copy |
| Phone (landscape) | the DEV phone preview first, then a real mid-range phone in the private test copy | physical device |
| Controller | an Xbox pad on PC: menus, board, shop | physical device |
| Texture memory | Developer Console > Memory > GraphicsTexture, with every cosmetic loaded | Studio + device |
| Draw calls, geometry | the budgets in `PERFORMANCE.md` against the MicroProfiler numbers | Studio |
| Collision, navigation | walk the harbor; every stair, door and path; nothing stuck | Studio |
| Rejoin | leave and rejoin mid-match: board, ships, whale state | Studio (2 clients), then live test copy |
| Regressions | `runTests` (rules and 40 AI matches) before every pull request; compare screenshots before/after | Studio |

## Lighting (from the six-seat check, `islands/integration/lighting/README.md`)
In the game the glare is at seat 2, not seat 1: the sun is 19.9 degrees up, not 48 as in the renders. Proposal D
(the sea part's Material Plastic instead of SmoothPlastic) removed it from all six seats in Studio, with the warm look,
sun and camera unchanged. It's one line in `tools/BuildWorld.luau`, for the owners to approve. The checks with the
HUD and on a phone are in Stage E.

## Rollback in one place
1. Switch off (Workspace attribute removed or false): back to today's game at once, no code change.
2. `git apply -R <patch>` for prepared patches (only the berth patch so far).
3. Revert the stage's pull request (`git revert <merge commit>` on a branch, then a pull request).
4. Uploaded assets stay in the owner's inventory; unused, they cost nothing.

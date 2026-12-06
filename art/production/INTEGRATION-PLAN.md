# Tidewright: from Blender art to a playable development build (Q22 item 12)

A plan, prepared 6 Dec. **Nothing here is applied.** Integration starts only when the owners authorize it, stage by
stage. Goal: a development build we can see and play, with every new piece behind a switch that is off by default.

Words used below:
- **Switch:** a Workspace attribute (`Dev...`), read only in Studio or the private test copy (`TestBuild.devSwitches()`).
  Off by default, so the live game never changes by accident.
- **Assets folder:** `ReplicatedStorage.Assets.<Stage>`, filled by an import tool in `tools/` (like `ShipV2Import`).
- **Validation levels:** Blender (renders, counts), offline code (Luau tests on this laptop), Studio (in Roblox Studio),
  physical device (a real phone, tablet or console). Each result below says which one it is.

## Status (5 Dec 2026): integrated on branch `dev/integration`, worktree `Worktrees/dev-integration`
The owner authorized isolated local integration (Q22 item 8). Not merged, not published, the production build and
draft PR #14 (`art/blender-production`) untouched. The development place is `Builds/Tidewright-dev.rbxl` (built with
`rojo build`, switches on with `require(game.ServerStorage.Tools.DevBuild:Clone()).on()`; `.off()` is the rollback).

| Stage | Switch | In | Checked at which level |
|---|---|---|---|
| Glare fix (proposal D) | in `tools/BuildWorld` (dev build) | sea Plastic | Studio, all six seats |
| A spawn harbor | `DevHarborV2` | Layout B, nine buildings, quay, piers, canopy, props, approved ship | Studio (Edit and Play) |
| B strategy board | `DevIslandArt`, `DevArtBerths` | 21 islands, LOD1/LOD2, owner rings, built forts, harbor-mouth berths, lane arrows | Studio Play, 600 / 300 / 140 studs |
| C cosmetics | `DevCosmeticArt`, `DevShipArt = v2`, `DevShipLooks = mix` | 6 figureheads, 6 lanterns, 6 banners, sails and hulls on the v2 ship | Studio Play (harbor, shop preview, board) |
| D banner wind | `DevBannerWind` | the Q21 script wind on close-up ships' banners (harbor ship) | Studio Play: moves; cleanup checked (below) |
| D living whale | `DevWhale` | one whale per match, three uploaded clips, spout / foam / wake / splash | Studio Play: surfaces, swims, dives; tests 13 / 13 |
| Fort flag colour | (B) | follows every owner change | Studio Play (R1: seats 1, 4, 2, none) |
| Fort defence badge | `DevFortDefence` | tower + "+1" over defending forts and in the island panel (approved for the dev build, Q23) | Studio Play: a whole AI match, matched the rule every turn |
| Q23 board dress | `DevIslandTex`, `DevSeaV2`, `DevLinesV2` | textured islands, blue-green sea with shallows and foam, dashed lanes, torus rings | Studio Play: six seats, 600 / 300 / 140; phone landscape in device emulation (`INTEGRATION-AUDIT.md` 6) |

### Stage E results (5 Dec, Studio on the second laptop, PC window unless said)
- **A whole match:** `startMatch 6` (1 human seat played by the AI with `autoplay`, 5 AI captains), 12 turns to the end
  (Old Brannoch won with 6 islands; forts built by five seats, fog turns, captures, pacts). No client error; the server
  printed a PactService error (DESIGN.md, Notes for Claude). Recording: `Media/q22-play/stage-e-match/match-recording.mp4`
  (and `.html` with captions).
- **Rules:** `runTests` 94 / 94 pass (rules, 40 AI matches, fog audit, rejoin rules, economy).
- **Frame time and memory (Studio Play, PC window, all switches on):** a steady 60 fps (Studio's cap) through the whole
  match: median 16.7 ms, 95th percentile 17.8-18.8 ms, single spikes 25-60 ms (one 410 ms during a Tide, once).
  Texture memory 69-71 MB, mesh memory 9 MB, particles 16 MB, animation 7-8 MB, about 1,900-2,200 parts.
- **On / off, same camera path (whale spot, 600, 300, 140, 45 studs):** with the art on: median 16.7, p95 17.9-18.6 ms;
  off: median 16.7, p95 17.9-18.6 ms. No difference visible at Studio's 60 fps cap on this laptop. The art adds about
  900 parts; texture memory did not grow (71 MB on, 77 MB off). Studio numbers include the editor: they compare builds,
  they are not phone numbers.
- **Whale:** 1 whale with 4 emitters during a match, 0 after the match ends, rebuilt for the next match (`startMatch`
  again). LOD by camera distance; quality 0.5 and never LOD0 on touch screens (code; no phone measured).
- **Banner wind cleanup:** the harbor ship's banner is the only one moving in the lobby and during matches (board ships
  use LOD1/LOD2, which have no wind: the Q21 distance limits). 18 banner swaps in the shop preview left 1 waiting (the
  shown one) and 0 after closing it. The preview draws in a ViewportFrame, so its banner does not move.
- **Phone-sized screen:** the Studio window shrunk to a phone-shaped game view (about 1000 x 430) with the game's phone
  preview (`Device.setPreview`): the match HUD takes its phone arrangement, the board reads at 140 studs. This is a
  **Studio preview, not Studio's device emulator and not a phone.** Seen: in the harbor the welcome line overlaps the
  chart table's floating island names (also on PC).
- **Not done (needs the owner or hardware):** a real phone, a controller, two players, a real rejoin, the
  MicroProfiler's draw calls and GPU time (Ctrl+F6 needs a person at the screen).

### Owner checklist (one list, nothing here blocks the integration work)
1. **Who publishes the game.** All 1,078 assets the dev place uses (664 meshes, 411 images, 3 animations) belong to the
   **Eur0ni account** (`ASSET-IDS.md`). If the game is published by Eur0ni: nothing to do. If by the ZAZR group: the
   three whale animations must be uploaded again under the group (Studio > right-click the KeyframeSequence > Save to
   Roblox > Creator: ZAZR), and the meshes and pictures tested in a group-owned private copy first.
2. **A real phone (landscape) and a controller.** Publish the private test copy (`docs/TESTS-WHEN-UNLOCKED.md`), turn
   the switches on (`DevBuild.on()` before publishing it), play one match on a mid-range phone and one with an Xbox pad;
   note the frame rate (Ctrl+F7 / the Developer Console, F9 > Memory).
3. **Two players and a rejoin.** Studio: Test > Clients and Servers > 2 players; one leaves mid-match and comes back.
4. **The MicroProfiler numbers.** In the dev place: Play, Ctrl+F6, read frame time, draw calls and triangles in the start
   view (the budgets are in `PERFORMANCE.md`).
5. **The selection and the dashes** (`INTEGRATION-AUDIT.md` section 6; pictures b01, b02, s01-s03, t08): keep today's
   gold disc, take `prototypes/selection-v2`, or ask for a stronger pass; and whether the dashes are re-exported
   thinner. (The defence indicator was approved for the dev build in Q23 and is in, `DevFortDefence`.) **Decided in
   Q24:** the gold disc is rejected and thinner lanes approved; selection v3 and the thinner lanes are in (item 7).
6. **Zrzy69: nothing left.** The whale runs on the server clock without a server change (Q23), and the PactService
   error came from our own test calls (DESIGN.md, Notes for Claude).
7. **Q24 (6 Dec), check with your own hands** (`INTEGRATION-AUDIT.md` section 8, `Reviews/q24/`): pinch zoom and the
   two-finger turn on a real phone, the controller (right stick turns below 200 studs, R3 goes back to the bay), and
   whether the new sea, lanes, selection v3, names by zoom and the closer camera go further. The phone-first HUD is on
   in the dev build only.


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

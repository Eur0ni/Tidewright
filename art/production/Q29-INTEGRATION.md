# Q29: getting `dev/integration` ready to merge into `main` (nothing merged)

Written 17 Dec 2026 on the second laptop. **No merge, no publish, no change to live defaults, PR #14 untouched.**
This page is the plan for the day the owners say "merge"; until then everything stays on `dev/integration`.

## 1. Where things stand
| | |
|---|---|
| Branch | `dev/integration` (worktree `Worktrees/dev-integration`), pushed to GitHub |
| Commits over `main` | 97 (`git log origin/main..origin/dev/integration`); `main` has **0** commits the branch lacks (merge base = `main` = f2cc11b8) |
| Checkpoint before Q29 | tag `q29-start-checkpoint` = 5513a91 (pushed) |
| Draft PR #14 | `art/blender-production` (52 commits, the Blender art production up to 5 Dec). **All 52 are already inside `dev/integration`** (it was merged in at c1abb64). Merging `dev/integration` therefore also brings PR #14's content. |
| Other open work | `laptop2/handover-1dec` (3 commits, docs, draft PR #12) and `laptop2/ambient-whale` (1 commit, PR #13 closed): both superseded by `dev/integration`; no `gameplay/*` branch has anything `main` lacks |
| Size | 71 game files changed (src, tools, assets, test; +10,351 / -43 lines), the rest is art sources and review material |

## 2. What the branch adds (all client-side and decorative unless noted)
| System | Code | Switch (Workspace attribute) | Players today |
|---|---|---|---|
| Approved ship v2 and its looks | `Match/ShipArt`, `Ui/ShipPreview`, `assets/ShipsV2` | `DevShipArt`, `DevShipLooks` | off |
| Spawn harbor layout B | `tools/HarborV2*`, `tools/BuildWorld` | `DevHarborV2` (read by BuildWorld) | off (today's dock is built) |
| Board islands, LOD1/LOD2, art forts, textures | `Match/IslandArt`, `Match/IslandLod`, `assets/BoardArt*`, `assets/Islands` | `DevIslandArt`, `DevIslandTex` | off |
| 21 close-up islands (LOD0), forts, harbor folk spots | `Match/IslandLod0`, `tools/IslandCloseup*`, `assets/BoardCloseup` | `DevIslandLod0` | off |
| Sea, foam, lanes, rings | `Match/BoardDress*`, `assets/BoardDress`, `BoardQ24`, `BoardQ29` | `DevSeaV2`, `DevLinesV2`, `DevSeaQ24`, `DevLanesQ24`, `DevSeaQ29` | off |
| Selection v3, names by zoom | `Match/SelectionMarks`, `Match/BoardLabels` | `DevSelectionV3`, `DevLabelsV2` | off |
| Phase B camera | `Match/StrategyCamera` (changed) | `DevCameraV2` | off |
| Art berths and order arrows | `Match/ArtBerths*`, `Match/HarborMarker` (changed) | `DevArtBerths` | off |
| Cosmetics (figureheads, lanterns, banners) and banner wind | `Match/CosmeticArt`, `Match/BannerWindLive`, `Match/Wind/*`, `assets/CosmeticsV2` | `DevCosmeticArt`, `DevBannerWind` | off |
| Fort defence badge | `Match/FortDefence`, `Ui/MatchHud` (3 lines) | `DevFortDefence` | off |
| Living sperm whale | `Match/WhaleLive`, `Match/Whale/*`, `assets/WhaleV2` (3 uploaded animations) | `DevWhale` | off |
| Living world (dolphins, gulls, fish, harbor life, visitors) | `Match/Ambient/*`, `assets/Life.rbxm`, `Folk.rbxm` | `DevAmbient` + `DevDolphins`, `DevGulls`, `DevFish`, `DevHarbor`, `DevVisitors` | off |
| Legends (Kraken, Sea Serpent) | `Match/Ambient/Myth*`, `assets/Myths.rbxm` | `DevMyths` (**false even in the dev build**) | off |
| Harbor hidden while the board shows | `Match/SceneSplit` | `DevSceneSplit` | off |
| Warm sunset light | `tools/DevBuild` (sets Lighting) | `DevWarmLight` | off |
| Phone-first HUD (Layout B) | already on `main`; the dev build only turns it on | `DevPhoneFirst = "on"` | off |
| Harbor sounds (2 vetted ids) | `src/shared/SoundLevels.luau` (+3 lines) | via `DevHarbor` | not played |
| Close-up load fallback (Q29) | `Match/IslandArt`: a copy whose meshes failed is never shown, retried after 30 s | Studio test only: `DevAssetFault = "slow:<s>"` / `"fail"` | the fallback itself has no switch (it only acts on a failed load) |
| Dev visual scenarios | `src/server/Match/VisualScenarios.luau` + spec | DevTools only (Studio) | never |

`tools/DevBuild.luau` lists every switch with its dev-build value; `DevBuild.on()` sets them in a Studio place,
`DevBuild.off()` clears them. **A published place without those attributes plays exactly like `main`.** The client
spec `TestBuild.spec` checks that the real game has no switches on.

## 3. Changes in Zrzy69's files (`src/server/**`, `src/shared/**`): review needed
All are development-only paths; none changes a rule, the economy or a remote.
- `src/server/Match/MatchService.luau` (+14/-?): `start(...)` takes an optional `devScript` (fixed orders for a visual
  check); when it is nil (every real match) the old code runs unchanged.
- `src/server/Match/PactService.luau` (+4): no AI pact offers while a dev visual check asks for quiet (`devScript.quiet`).
- `src/server/Match/MatchDevTools.luau` (+10): `scenario visforts | viscontest | viscolours | vistide` (Studio DevTools).
- `src/server/Match/VisualScenarios.luau` (new, 197 lines) and `src/server/Tests/VisualScenarios.spec.luau` (new).
- `src/shared/SoundLevels.luau` (+3): the two harbor sound ids (Marina, Creak).
- `src/client/init.client.luau` (+9): starts WhaleLive, AmbientLive, FortDefence, BoardDress (each does nothing
  unless its switch is on).
Conflicts with Zrzy69's work: **none today** (`main` has not moved since the branch started). If `main` moves first,
merge `main` into `dev/integration` (worktree, Rojo stopped) and re-run all tests before the pull request.

## 4. Assets
- **Ids:** `art/production/ASSET-IDS.md` (about 1,090 rows: meshes, images, 3 animations, 2 sounds). Every upload is
  under the user **Eur0ni**, free through Studio's importer. Q29 adds 8 sea meshes (`assets/BoardQ29`).
- **In Git (`assets/`, synced by Rojo into `ReplicatedStorage.Assets`):** BoardArt (21), BoardArtV6 (21),
  BoardCloseup (22), BoardDress (11), BoardQ24 (7), BoardQ29 (8), CosmeticsV2 (19), ShipsV2 (6), Ships (4), Islands
  (5), Props (3), WhaleV2, Life, Folk, Myths: about 5 MB of `.rbxm` (references to uploaded ids, not the meshes).
- **Ownership (decide before publishing):** animations only play in a game owned by the same account or group. The
  whale's three clips are Eur0ni's: if the game is published under the ZAZR group, upload them again under the group
  and swap the ids (`WhaleV2`). Meshes and images: check them in the published place (main-laptop checklist `Q29-HANDOFF.md`, item 14).
- **Local only (not in Git, rebuilt from Git when needed):** place files (`Builds/*.rbxl`, git-ignored), the art pack
  `art/TIDEWRIGHT_Art_Pack`, the ship's textures (`prototypes/blender-ship/make_textures.py`), Blender exports in
  `art/production/roblox_export/` (Q29: `board_q29/board_q29_sea.glb`, remade by `islands/export_sea_q29_glb.py`).
  Nothing the game needs at run time is local-only: the uploaded ids plus `assets/` are enough.

## 5. Building a dev place from a fresh clone
1. `git clone https://github.com/Eur0ni/Tidewright.git` then `git checkout dev/integration`.
2. `rokit install`, then `wally install` (ProfileStore into `ServerPackages`).
3. `rojo build default.project.json -o Builds/Tidewright-dev.rbxl`, open it in Studio (Edit).
4. In the command bar: `require(game.ServerStorage.Tools.BuildWorld:Clone())` (the map; harbor layout B when the
   switch is on: run step 5 first if you want it), then `require(game.ServerStorage.Tools.DevBuild:Clone()).on()`, then
   build the close-up islands: `require(game.ServerStorage.Tools.IslandCloseup:Clone()).buildAll()`.
5. Save. Play: `game.ServerStorage.DevTools:Invoke("runTests")` must pass; a match shows the dev art.
6. Players' build (what `main` publishes): steps 1-3 and BuildWorld only, **no `DevBuild.on()`**.
The Q29 place on this laptop: `Builds/Tidewright-dev-q29.rbxl`, read-only copy in `Builds/Recovery/` (see the audit).

## 6. Rollback
1. Any one feature: remove its Workspace attribute (or set it false) in the place: that feature is gone at once.
2. Everything: `DevBuild.off()`.
3. Code: revert the merge's pull request (`git revert -m 1 <merge>` on a branch, then a pull request).
4. Q29's sea only: `DevSeaQ29 = "A"` (the Q24 tiles) or remove it.
5. Uploaded assets stay in Eur0ni's inventory; unused they cost nothing.

## 7. Merge sequence (when the owners decide)
**Critical first, each its own pull request into `main`, `runTests` and the client specs before each:**
1. **Shared plumbing:** `src/client/init.client.luau`, `Match/BoardView`, `Match/StrategyCamera`, `Match/HarborMarker`,
   `Ui/MatchHud`, `Ui/ShipPreview`, `Match/ShipArt` changes, `tools/DevBuild`, `SoundLevels`, the server dev
   scenarios (Zrzy69 reviews 3.). Everything stays switched off: players see no change.
2. **Board art (stage B) and the sea:** IslandArt, IslandLod, IslandLod0, BoardDress*, SelectionMarks, BoardLabels,
   SceneSplit, ArtBerths, FortDefence, with `assets/Board*`, `assets/Islands`, `tools/IslandCloseup*`.
3. **Spawn harbor (stage A):** `tools/HarborV2*`, `tools/BuildWorld` change.
4. **Ship and cosmetics (stage C):** `assets/ShipsV2`, `CosmeticsV2`, CosmeticArt, banner wind.

**Optional, later, one at a time:** the sperm whale (stage D; animation ownership first), the living world
(`Match/Ambient`, needs 2.), the legends (`DevMyths` stays false; they need the multiplayer sync work in section 8).
**PR #14:** close it as "merged through dev/integration" once 2.-4. are in, or merge it first if the owners want the
Blender sources in `main` separately (it only adds `art/production/**`).
Switching a feature on for players is a separate decision after the main-laptop checklist (`Q29-HANDOFF.md`).

## 8. Known dependencies and limits
- **Legends in multiplayer (not built):** a sighting is planned from the match number and server time
  (`MythPlan`), so every client computes the same plan, but nothing has been tested with two clients. Before any public
  use: (a) the server must send the match id and a common start time to late joiners (today a late joiner computes
  the same plan only if its match id and clock agree); (b) the serpent path and kraken arm choice come from the
  sighting's seed and position (deterministic), but the client clock offset must be the server's
  (`workspace:GetServerTimeNow()`); (c) a sighting must not start while a camera tween or a cutscene runs on one
  client and not another (client-only, so it cannot desync the game, only the picture). Not verified: two clients.
- **Whale and visitors:** the same plan-from-the-clock design (`WhaleSchedule`, `AmbientPlan`); also not verified
  with two clients.
- **Memory:** close-up copies are limited by `IslandArt`'s budget (one LOD0 copy at a time on this laptop).

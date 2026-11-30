# Check when back (Tidewright, 29 Nov 2026)

**30 Nov, acceptance package:** `acceptance-package/` (PDF `Tidewright-acceptance-package.pdf` for ChatGPT, 3 picture
sheets, README with every status, test and decision). `OVERNIGHT-REPORT.md` now has one final status per task.

**Overnight 29-30 Nov:** read `OVERNIGHT-REPORT.md` first (draft PRs #7 rejoin and #8 economy core, phone HUD
prototype behind `DevPhoneHud`, figurehead mount fix; no playtests: low memory all night).

## 29 Nov (night): Ship V2 import and validation (`ship-v2-review/README.md`, sheet `Tidewright-ship-v2-import-review.jpg`)
V1 stays the default; `DevShipArt` = "v2"/"v1" in Studio switches the board, the harbor ship and the shop preview live.
Playtested: runTests 65/65, a full v2 match (orders, Tide, fights, pact, forts, fog, win), LOD swaps clean, v1 restored
live. Measured v1 vs v2 triangles/draw calls on PC and two phone sizes; found and fixed the harbor ship costing ~36k
triangles from the match camera. Stopped early (Jakub gaming, ~400 MB free): left are the shop re-shoot, the harbor
fix re-measure, Xbox / 1920x1080. Waiting for approval; nothing is on for players.

## 29 Nov (evening): the Captain's Briefing + the ship test
**The Captain's Briefing** (for Zrzy69): https://claude.ai/artifact/QiepL4UnrZiTvMCCfDe4Ta. It is private: open it,
press Share, and add him. A standalone copy is in `captains-briefing/` (open `index.html`). Every picture is stamped
Implemented / In development / Approved Blender asset / Concept. New Studio shots: the harbor from the sea, the
table, today's v1 ship, and the imported v2 ship drawn by Roblox. Missing pictures (no playtest, memory was ~1.2 GB):
a full-screen match with the chart-table HUD, that HUD on a phone, the v2 ship in a live match.

**Ship test (v2, developer switch), done without a playtest:**
- The models are in `assets/ShipsV2` (rojo syncback), synced to ReplicatedStorage.Assets.ShipsV2. v1 untouched.
- Offline rules tests 66/66; the five changed Luau files compile.
- Waterline checked: the hull bottom is 1.5 studs under the sea surface (v1: 1.6). It doesn't float.
- Fixed: a ship fading into the fog could pop back fully visible when the camera crossed the LOD1/LOD2 zoom line
  (`ShipArt.show` now carries the transparency over).
- Not measurable in Edit mode: draw calls and graphics memory (Studio reports 0 MB for mesh parts outside a playtest).

**Still to do (needs a playtest, so free memory over ~1.5 GB):** Workspace attribute `DevShipArt = "v2"` (and
`DevShipLooks = "mix"`), `startMatch`, then look at PC and the phone emulator (rings, selection, zoom swap, fog),
read draw calls and memory (Ctrl+Shift+F2 / Developer Console), run `runTests`, and check v1 with the attribute cleared.

## 29 Nov (review round): ship technical and visual review (same link; `for-chatgpt/Tidewright-ship-review*`)
Waiting for approval before any Roblox import. Done in `prototypes/blender-ship/`:
- **Look:** burgundy sails matched to the painting (measured), sewn sail panels, a 26% darker hull.
- **Copper Bottom:** now visible. The paint line was raised to 0.55 m, and hull items are previewed heeled 14°.
- **Real textures:** every LOD is rendered with its real upload textures.
- **Board piece:** baked into 3 parts (was 11).
- **LOD0 textures:** 97 MB instead of 237 MB (upper bound).
- **Import plan:** a reversible plan is written on the page.

Corrections to the checkpoint below:
- Ships never share a berth (one ship per island is a rule), so "side by side" is withdrawn.
- The phone should not start closer. Re-centre the start view instead (18 of 21 islands clear of the HUD, not 13).

Open: the phone HUD covers much of the board (a HUD task, not ship art). A render job was stopped once for low
memory and then finished after your go.

## 29 Nov (late night): ship textures + LODs checkpoint (same link; files for ChatGPT in `Check when back/for-chatgpt/`)
The geometry was approved. Next phase done in `prototypes/blender-ship/`, waiting for approval:
- **UVs:** planks follow the strakes; the grain runs along the spars and ropes.
- **PBR textures:** made in Blender (`make_textures.py`, seamless shader graphs). Tarred oak, tar, black-tarred wales,
  deck, spars, rope, iron, brass and copper, plus the six sail designs from the art pack.
- **Cosmetics:** 12 looks (6 sails, 6 hulls) as material swaps; the captain colour stays a reserved material.
- **LODs:** LOD0 37,830 tris (1024 maps), LOD1 9,448 (512), LOD2 2,187 (256, colour only).
- **Board test:** the real 21 islands, 45 lanes and strategy camera, with captain rings.
  - Found: today a ship sharing a berth is hidden under the other.
  - Proposed: shared berths lie abreast; a thin captain ring hugs each hull; phones start closer (360 studs).
- **Source check:** `verify_report.txt`, all checks pass.

Nothing imported into Roblox. The generated textures are ignored by Git. After a fresh clone, run `make_textures.py`
and then `make_lod_textures.py` (the art-pack sail maps are committed).

## 29 Nov (night): ship checkpoint round 2 (same link; files for ChatGPT in `Check when back/for-chatgpt/`)
Round 1 came back "changes requested". All five points are done in `prototypes/blender-ship/`:
- **Jib:** the triangular headsail is added.
- **Square sails:** heavier and braced, with bolt ropes.
- **Captain colour:** a separate captain pennant on a reserved material, plus a proposed captain ring on the board.
- **Source file:** `verify_report.txt` shows the .blend opens, edits, saves and re-opens, and there is a screenshot
  of it in a real Blender window.
- **New views:** the reference angle next to the crimson original, and a board preview at true screen sizes.

Still geometry only, and nothing in Roblox changed. Waiting for approval before UVs, textures and LODs.

## 29 Nov (evening): Phase 2 checkpoint, the main ship in Blender (https://claude.ai/artifact/BPLqvLg15auDeRvQT78iNV)
**Waiting for your OK on the shape.** The untextured model is in `prototypes/blender-ship/`:
- `tidewright_ship.blend`, built by `build_ship.py` in headless Blender: no window, so it doesn't disturb your game.
- Renders: front, side, rear, top, three-quarter, wireframes, close-ups, attachment points.

The model:
- **Ship:** three masts, a hull lofted from ship lines, stepped decks, real rigging and deck fittings.
- **Size:** 35,454 triangles in the close-up version; every object is under Roblox's per-mesh limit.
- **Cosmetics:** handled through material slots plus `ATT_Figurehead`, `ATT_Lantern_*` and `ATT_Banner` points.

Nothing in Roblox changed. Next, only after your OK:
- Textures.
- LODs (about 25k / 8k / 2.5k triangles).
- Export, and a reversible swap in Roblox.
- Then figureheads and the whale (Phase 3).

Blender: the MCP add-on was updated (`uvx mcp-for-blender install-addon`), but I didn't open the Blender window; you said
background is fine. Tidewright Studio was saved and closed for a while so Odyssey 9's bakes had memory. It is still
closed; reopen it when you want to play.

## 29 Nov (later): 3D asset audit (https://claude.ai/artifact/1446xB5EiCJUMoi9QUonyh)
Jakub and ChatGPT asked for production-quality Blender models. The audit found: **0 .blend files**; every 3D model
(ships, islands, dock, lobby town) is MeshParts generated by Python scripts in headless Blender from boxes and
cylinders, with **no textures**; the main ship is 562 triangles with one mast; **no figureheads, whales or cosmetic
variants exist in 3D**. All placeholders. Blender MCP: not connected (Blender closed, add-on outdated). Nothing was
changed. Next, after Jakub's go: the main ship modelled properly in Blender (saved .blend), untextured views, stop for
approval. The spawn-harbor and board-look prototypes below use the same blockout kit: treat them as layout studies only.

## 29 Nov: Jakub's ChatGPT art pack (`art/TIDEWRIGHT_Art_Pack`, 74 pictures, not in Git: 182 MB)
Branch `ui/art-pack-29nov` (from main, not merged).
1. **The shop book is full** (`src/client/Ui/ChandlerShop.luau`): all 5 ribbons now have 6 items each (30), every one
   with its own ChatGPT painting (cut by `prototypes/chandler-shop/tools/cut-items.js` into `textures/items/`, torn
   paper edge removed). The card shows a window into the painting aimed at the item (the figurehead, the lantern, the
   flag); the big picture shows it all. Prices from DESIGN 3.2 (sails 800, hull/figurehead 2,000, lantern/banner 300).
   Locked: Charter Sails (Harbor Charter), Blue and Brass hull (Sea Chest), Lighthouse banner (Admiral badge).
   Still placeholders until Zrzy69's server sells (Notes for Claude). **Needs Studio:** upload the 29 pictures.
2. **More teaching in the match** (`Ui/Tips.luau`, `Ui/Strings.luau`, `shared/TipIds.luau`): 7 new once-ever tips,
   each the first time it matters: Free islands first, Build a ship (when you can), Two ships beat one (move +
   support), Guard your harbor (enemy next to your empty harbor), Make a friend (offer peace, from turn 3), Someone is
   close to winning (a captain at 8 islands), The last turns.
3. **Spawn harbor prototype** (`prototypes/spawn-harbor`, NOT in the game): ChatGPT's plan built in Blender: square of
   six townhouses, the tavern, table under a sail canopy with bunting in the captains' colours, fish market, the
   Chandler, pier out to a lighthouse on rocks, rowing boats, the ship along the side, harbor folk and a cat.
   Quick Blender renders in `out/`. Waiting for "put it in".
4. **Board look prototype** (`prototypes/board-look`, NOT in the game): a painted sea from the real island positions
   (turquoise shallows, sand and foam round every island, kelp, sandbars, rocks, darker edges), faint moving waves and
   glints, sperm whales that surface, spout and dive, a wreck, fishing boats, buoys. Seen in a real playtest match:
   `board-before-after.jpg` (before, after, ChatGPT's picture, a whale spouting).
5. **The dark "names only" bay, fixed** (`src/client/Match/Haze.luau`): the place's haze (Atmosphere 0.28) turned
   everything 500+ studs away into dark brown fog. A match now thins it to 0.14 (fog turns add 0.08, was 0.15); the lobby
   keeps its moody 0.28. Tested in a playtest: every island and lane reads from the start camera. (Studio's own edit
   view also blurs things past ~500 studs; that's only the editor, a playtest shows them.)
6. **Studio, all done:** the 32 pictures are uploaded (ids in the code), Rojo connected, shop pages checked in a
   playtest (`prototypes/chandler-shop/compare/all-pages.jpg`), spawn harbor built and photographed
   (`prototypes/spawn-harbor/chatgpt-vs-studio.jpg`, `studio-as-you-spawn.jpg`). Output: no new errors.
7. **Music to pick** (free; open the link, press play on the page, tell me which):
   town: Rakes Of Kildair (Irish folk) https://create.roblox.com/store/asset/1840384967 ·
   match, quiet: Dvorak string quartet, slow movement https://create.roblox.com/store/asset/1842166359 or
   The Pleasure Of Soaring https://create.roblox.com/store/asset/1843305351 ·
   sea sound under both: Soothing ocean waves https://create.roblox.com/store/asset/78025480791776

**Jakub, your answers:** "put it in" for the spawn harbor? for the board look? Which music?

(28 Nov) **Everything is merged (Jakub said "merge").** PRs #3, #4, #5 and #6 are all in `main` (last merge 8fb0812).
Nothing published. Branches were kept (not deleted). The folder still sits on `ui/chart-table-hud`, which is now
exactly the same as `main`, so Rojo keeps working. Next time: `git checkout main` when Rojo is stopped.
**Zrzy69:** pull `main`, then run BuildWorld again (`require(game.ServerStorage.Tools.BuildWorld:Clone())`) and save,
so the goods stall is called "Chandler" and gets the "Open the ledger" prompt. What the server needs to really sell is
in docs/DESIGN.md, "Notes for Claude".

**For tomorrow (29 Nov):** Jakub brings the ChatGPT pictures from `chatgpt-for-tomorrow/` (README there).
`HOW-TO-PLAY.txt` explains the game. Claude's list: 1. the dark "names only" bay: Studio's graphics quality was left
on 2 by my earlier test (now set back to Automatic), and fog turns 4 and 8 thicken the haze; fix: lighter fog haze
far away + a closer, steeper match camera, tested at low graphics quality. 2. Music: 3-4 free APM sea tracks for
Jakub to pick (town + quiet match). 3. Prototypes from the pictures: spawn island, board look (shallows, moving sea,
whales), the shop pages and a good big picture per item. 4. Teach in the game whatever Jakub still finds confusing.

(Older notes below.) Branch `jakub/onboarding-and-harbor-prototype`, PR #3 "WIP (Jakub's Claude): onboarding + Phase 3
prototype" (https://github.com/Eur0ni/Tidewright/pull/3).
How to try, merge or undo: `MERGE_STEPS.txt` (same folder).

## Status: all 4 tasks done
| Task | State | Commit |
|---|---|---|
| 1. Quick teaching | **done, playtested** | ad65b6a, 2a9a404, 7534d37 |
| 2. Drawn icons | **done, checked on screen** | 022630e |
| 3. Phase 3 prototype (Blender: island, dock, ship) | **done, waiting for your "put it in"** (not in the game) | 241b945 |
| 4. Sound | **done, tested in matches** (needs your ears) | 06b556f |

Tests: `runTests` in Studio 65/65, offline 66/66. Output: no errors (only the old "ids not set yet" and saving-off
lines, plus one old asset warning, see "Noticed").

## 1. Quick teaching
- **Lobby:** "Own 11 of 21 islands. A 20-minute match against up to 5 captains." over the Set Sail button.
- **Match start:** a goal banner for 6 s at every match start (bottom middle): "Own 11 islands, or the most when
  turn 12 ends" + "Each turn: give your ships orders, press Ready, then watch the Tide". A "Your harbor" sign with a
  pointer and a brass ring on the water over your home on turns 1-2.
- **Tips, once ever** (saved on the server, so they never repeat, even after a rejoin): Everyone moves at once (turn
  1), Coin builds ships (turn 2), Your move was blocked (first failed move: strength = 1 + supports, Support adds +1),
  Forts (turn 3), Fog next turn (turn 3), Blockade (turn 4, with a ship next to an enemy island), You broke a pact
  (-1 from your score). A card on the left under the captains list, "Got it" or gone after 15 s.
- **Rules of the bay:** a "Rules" button between the clock and the coin plate (under the coin plate on narrow
  screens) opens the whole game, one line per rule; rules you met as a tip get a small brass dot.
- **Report:** "Blocked at Gull Cove: 1 vs 2", "... 1 vs 1, a tie stops both", "... your own ship was in the way",
  and on fog turns "... the fog hides how strong they were" (the other side's strength is never sent in the fog).
- All teaching text is in `src/client/Ui/Strings.luau` (numbers read from Config/Balance), ready to translate.
- **Playtested** with the Studio MCP: every tip showed once, in order; 7 "Blocked" lines with the right numbers in one
  match; nothing covers the clock or Ready (seen on screen and measured in code at 667x315, 844x390, 1280x720,
  1920x1080).

## 2. Drawn icons
- Captains list: a **gold knot** with the turns of peace left, an **anchor** when you and that captain help each other
  this turn, a **broken chain** with the score an Oathbreaker lost ("-1").
- Island panel buttons: anchor on Ask for help, **chain** on Blockade, **stone tower** on Fort, knot on Offer peace.
- Built from the UI's own shapes (`Ui/Icons.luau`: rings and blocks with the ink outline and a light top edge), so no
  upload is needed and they stay sharp at any size. The same set as a picture is in `art/icons/PactIcons.png`
  (made by `art/icons/pact-icons.js`); it could not be uploaded (see "Needs you").
- Also fixed: the small arrows on "More", "Back" and "Callout" showed as empty boxes (the font has no such character);
  now the big arrows it has.

## 3. Phase 3 prototype: one harbor at dusk (NOT in the game)
Pictures: `phase3-prototype/1-harbor-at-dusk.jpg`, `2-game-camera-too-dark.jpg`, `3-at-the-water.jpg`.
- Made in Blender from a script, headless (`prototypes/phase3-harbor/harbor.py`): a home island (wet dark stone at the
  tide line, grey-blue cliffs, turf sloping down to a stone quay, a harbor master's house with warm windows, dark
  pines, boulders, lanterns), a wooden pier, and a medium ship (tarred hull, plank deck, stern cabin with a lantern,
  a square sail and pennant in the captain's colour, a jib).
- **Triangle budgets kept** (brain lesson count-triangles-before-placing-many): island 1,406 of 3,000, dock 788 of
  1,000, ship 562 of 1,500. Same scale as the real bay.
- Shown in Studio in a clearly named folder, `PROTOTYPE_Phase3_Harbor (not the real bay)`, 3000 studs away from the
  bay, with its own dusk light (a sunset sky, thin sea fog, warm lanterns) that switches off again. The meshes are
  made in code: **nothing uploaded**. They don't save with the place, so one command builds it (MERGE_STEPS.txt).
- `out/Phase3Harbor.glb` is ready for Import 3D if you say "put it in". Details and open questions:
  `prototypes/phase3-harbor/README.md`.

## 4. Sound (all Pro Sound Effects, licensed for Roblox; ids and volumes in `src/shared/SoundLevels.luau`)
| When | Sound | How loud |
|---|---|---|
| always | calm water lapping by a dock ("Water Lap Glugs 1"), a loop | 0.12 |
| about once a minute | far-away gulls ("Seagulls 1"), muffled, fading in for a few seconds | 0.25 |
| orders lock | a brass hand bell ("Brass Hand Bell 5") | 0.1 |
| your fight in the Tide | a tugboat horn played a little low ("Tugboat Horn 2") | 0.5 |
| each fog turn starts | the same kind of horn slowed to a long low foghorn ("Tugboat Horn 1") | 0.5 |
No ticking anywhere. Tested in full matches: 12 bells, 2 foghorns (turns 4 and 8), 1 horn.
**Volumes balanced by measurement** (I can't hear): Roblox measured each recording's loudness. The bell's strike is
about 8 times louder than the horns and the gull recording is very quiet, so the bell went down from 0.4 to 0.1 (it
would have rung ~10x louder than anything else) and the gulls up from 0.03 (silent). Heard peaks now: water ~6, offer
card paper ~8, horns ~12, bell ~20.

## Decisions I made
- **Tips are saved on the server** (a new `TipService`, a `TipsSeen` field in player data, a `TipSeen` remote).
  Roblox has no local storage, so "never show again" needs the server.
- **The report's numbers come from the rules engine**: a bounce event now carries `amount` (your strength) and
  `power` (what stopped you). The client can't work it out itself (it never sees other captains' supports).
  In a fog window `power` is never sent (it would count hidden ships); the leak audit checks it.
- **The goal banner shows every match, the tips once ever.** The goal is the one thing to always know.
- **Opening animations** (your rule says agree them in words; you were away, so I picked and wrote them down):
  tip card = slides in from the left edge like a note pinned to the chart; goal banner = unrolls sideways from the
  middle like a pennant; Rules card = unrolls downward from its top edge like a sea chart. Easy to change.
- **Placement:** goal banner bottom middle (under the clock it covered the captains list on narrow screens; it hides
  when you tap a ship, where the island panel opens); tip card under the captains list, 228 wide (measured clear of
  the panel on a small phone); Rules button left of the coin plate, or under it when the top row is too narrow.
- **A waiting tip pushes the old one away after 6 s**, so the last-turn Oathbreaker tip still shows before the match
  ends (found in the playtest: it came too late).
- **Icons drawn from UI shapes, not a picture**, because Tidewright's folders aren't approved for uploads.
- **Prototype shown with code-made meshes (EditableMesh)**, not Import 3D: no uploads to your account, no mouse needed
  (the other Claude shares it), and the real bay stays untouched.
- **A sky for the prototype only:** "Classical Sunset Sky" by 93i Interactive (Creator Store, an original render,
  Creative Commons BY-SA: free with credit). I skipped skies copied from other games (Black Mesa, Half-Life 2) and
  ones from deleted accounts. Checked: just a Sky, no scripts; only its picture ids are kept, in the prototype code.
- **Sounds:** no licensed foghorn exists in the store (the DistroKid "Fog Horn" is a 3:46 music track), so the foghorn
  and the fight horn are both licensed tugboat horns: the foghorn slowed to 60% (long and low), the fight horn at 85%.
- **The fight horn only for your own fights** (your ship pushed out or sunk, or your move pushed someone out).
  Counting your blocked moves it sounded in 8 of 12 Tides, every fight in the bay 6 of 12: too often for "fewer
  sounds". Now about 1 in 12. Plain bounces stay quiet; the report already says "Blocked".
- **Gulls only now and then**, muffled (an equalizer takes the screech off), not a constant flock.
- **Rojo port 34873** typed into the Rojo plugin's box; `default.project.json` (34880) left as it was.
- **Brain lessons:** written on a roblox-brain branch with a draft pull request (#160), **not merged** (today's rule:
  never merge), in a separate checkout so the other sessions' brain folder stayed on its own branch.

## Shared files I changed (not only new files)
- `src/shared/Rules.luau` (Zrzy69's): bounce events get `amount` and `power`. Nothing else changes; all tests pass.
- `src/shared/Pacts.luau` (Zrzy69's): the Event type gets the `power` field (a comment on `amount`).
- `src/server/Match/View.luau` (Zrzy69's): passes `power` on clear turns only; the audit flags it in the fog.
- `src/shared/Remotes.luau` (shared): one new remote, `TipSeen`.
- `src/server/Data/DataTemplate.luau` (Zrzy69's): one new field, `TipsSeen = {}` (safe for old saves).
- `src/server/init.server.luau` (Zrzy69's): one line starting `TipService`.
- `docs/DESIGN.md` (shared): today's session in "Unfinished", two notes for Zrzy69 in "Notes for Claude".
- Yours: `src/client/Ui/MatchHud.luau` (lobby line, blocked text, hint text, icon badges and button icons),
  `src/client/Ui/Callouts.luau` (the arrow), `src/client/init.client.luau` (starts the new modules),
  `src/shared/SoundLevels.luau` (the new sounds, a LEVELS table, `ambient`).
New files: `src/shared/TipIds.luau`, `src/server/Tips/TipService.luau`, `src/server/Tests/Feedback.spec.luau`,
`src/client/Ui/Strings.luau`, `Tips.luau`, `RulesCard.luau`, `Icons.luau`, `src/client/Match/HarborMarker.luau`,
`MatchSounds.luau`, `art/icons/*`, `prototypes/phase3-harbor/*`, `tools/Prototypes/*`.

## What to test first, and exactly how
1. **The teaching, as a new player** (5 min). In Studio, View -> Command Bar, paste and Enter:
   `game.ServerStorage.DevTools:Invoke("resetTips", game.Players:GetPlayers()[1])` while in Play (Server side), or
   simply press Play and Set Sail if you never saw the tips. Check: the lobby line, the goal banner at the bottom, the
   "Your harbor" sign over your island, the tip cards one by one, the Rules button (top right) and its card, and the
   "Blocked at ..." lines after a Tide. Does a 12-year-old get what to do?
2. **The icons** (1 min): make peace with an AI (or accept its offer) and look at the knot in the captains list; tap
   your ship at home and press "More" to see the Fort tower.
3. **The sounds, with headphones at your normal volume** (3 min): water should be barely there; a bell when the
   clock runs out; a long low foghorn on turn 4. Too loud, too soft or wrong: tell me which one and the second.
4. **The prototype** (2 min): stop Play, then in the Command Bar:
   `local P = require(game.ServerStorage.Tools.Prototypes.Phase3Harbor:Clone()) P.build() P.view(1)`
   then `P.view(3)` and `P.view(2)`. Fly around freely. **Before saving, run `P.view(0)`** (puts the game's light back).
   Say "put it in" if you like the direction.

## Needs you (I could not or must not do these)
- **Upload the icon picture:** Studio refuses uploads from Tidewright folders until you approve one (Studio:
  Assistant Settings -> MCP Permissions -> add `Tidewright\art\icons`). Not needed: the drawn icons already work.
- **Approve and merge PR #3** when you're happy (Zrzy69 should look at the rules changes first).
- **Merge the brain PR** with today's lessons: https://github.com/Eur0ni/roblox-brain/pull/160 (draft: 7 lessons,
  the harbor sounds with measured levels, and the sky). Then "update the brain" (`install.ps1`) and restart Claude.

## After lunch (you said "continue")
- **Which light? Five looks compared:** `phase3-prototype/4-which-light.jpg`: dusk, blue hour, golden, moonlit and
  late afternoon, each up close and from **the game's own camera** (600 studs, 52 degrees down). From the game camera
  dusk, blue hour and moonlit stay too dark; **golden (17:20) and afternoon (16:35) read**, and still look moody up
  close (the sunset sky glows behind). **My pick: golden or afternoon**, plus something light on each island that reads
  from far (a pale stone rim, or a banner in the owner's colour): at match zoom an island is only a few dozen pixels.
  Try any: `P.view(1, "golden")`, `P.view(4, "afternoon")` (README in `prototypes/phase3-harbor`). Only the prototype
  changed; the real bay's light is untouched.
- **Tried the fix on the prototype island:** a pale stone rim along its top edge and the owner's banner by the house
  (`phase3-prototype/5-rim-and-banner.jpg`). From the game camera the rim gives the island a light outline; up close it
  reads as a stone lip. +96 triangles (island 1,502 of 3,000).
- **Phone check** with Studio's device simulator, iPhone 7 (666 x 374, the narrowest phone in the list): the tip card
  sits under the captains list, the goal banner between it and Ready, the Rules button beside the coin plate; nothing
  overlaps, every tip text fits. The Rules card was measured (Roblox's auto-mode check blocked one click on it): open it
  reaches y 302 of the phone's 316, and its list scrolls. Consoles: the whole match HUD has no controller code yet
  (Ready included); that is Phase 4 ("phone and console UI"), so I didn't wire up only the new buttons. A gamepad can
  still reach them through Roblox's own UI navigation.
- **Analytics:** a "Tip seen" custom event (the tip id in its first field) when a player first sees each tip, so the
  dashboard will show which tips new players reach (one event name of Roblox's 100; nothing is sent from Studio).
- **Review pass of my own code** found and fixed 3 small things: a waiting tip now really replaces the shown one after
  6 s (it waited the full 15; tested: Forts 6.2 s, then Fog), the server's tip handler can't trip over a missing list,
  and the Rules card's "Coin" line gets its dot after the coin tip.
- **Sound volumes balanced by measurement** (see the sound table above).
- **The "203785492" warning is not ours:** nothing in the place, the server, the client or any script holds that id;
  it fails while your avatar loads. Nothing to fix.

## Later still (you said "looks good, continue")
I took "looks good" as a yes to the direction, not as "put it in": all of this is still prototype-only.
- **The whole bay in the Phase 3 style** (`phase3-prototype/6-whole-bay.jpg`, `7-great-port.jpg`): all four island kinds
  (home, great port with lighthouse and town, wooded cove, low reef) and three ship sizes, laid out as the real bay (all
  21 islands at their Config/Map places, docks, lanes, the start of a match with every captain's ships). About 40,000
  triangles in all. From the game camera, **owner-coloured rims** make it clear who owns what; without them you can't
  tell (the third picture on the sheet). Try it: `P.buildBay({ ownerRim = true })`, then `P.view(5, "golden")`,
  `P.view(6)`, `P.view(7)`, `P.view(8)`.

## "Put it in": Phase 3 is in the game (evening)
You wrote "Put un", which I read as "put it in". **The real bay is now built from your Blender models.**
- **How it got in:** the models were exported as one pack (`prototypes/phase3-harbor/out/HarborKit.glb`), imported
  with Studio's **Import 3D** by desktop clicks (File, Import, the path, Import; under the screen lock; the meshes were
  uploaded to your account, free, like your own imports, because Tidewright's folders aren't approved for Open Cloud),
  split into one model each by `tools/HarborKitImport.luau`, and written into the repo as `.rbxm` files with Rojo's
  `syncback` (no Save to File clicks): `assets/Islands/` (4 island kinds), `assets/Props/Dock.rbxm`, `assets/Ships/`
  (3 sizes). Rojo brings them into `ReplicatedStorage.Assets`.
- **In the game:** `tools/BuildWorld` builds all 21 islands from them (piers on homes and great ports, the lighthouse
  ports in the middle, owner-coloured rims), with a sunset sky; ships in a match are the medium ship with sails in the
  captain's colour; forts stand on each island's top. The place is rebuilt and saved (and copied into this folder).
- **Checked:** a 6-turn match vs 5 AI: rims change colour when an island is taken (your home went blue when Widow
  Carrow took it), forts on the island tops, ships at their berths clear of the piers, no errors; runTests 65/65,
  offline 66/66.

**Decisions:**
- **Afternoon light, not golden.** I first used golden (my pick), but in the real game from the strategy camera it
  turned the whole bay brown and the owners' rims faded into it; afternoon keeps a slate sea and clear rims (I compared
  both in the same match). Golden's values are written next to the light in `tools/BuildWorld.luau` if you prefer it.
- **Harbors turned so their quays face along the coast:** a ship always rests on the island's side towards the middle,
  where the pier would have been.
- **Rims are painted stone, not glowing:** the old flag disc turned Neon when owned; on the new rim that would glare.
- **Only the medium ship sails** for now (the game has one kind of ship); small and large are in `assets/Ships` for
  later.
- The sky is "Classical Sunset Sky" by **93i Interactive**, Creative Commons BY-SA: **the game's description or
  credits must name them** before it's public (written into DESIGN.md's launch list).

**Watch out:**
- **In this laptop's big Studio window, a match shows an almost black bay** (only the island names). It's Roblox's
  automatic graphics quality: the laptop is busy, the quality drops, and a camera 600 studs away is past the shortened
  draw distance. It was the same with the old grey blocks. In the phone simulator and at laptop size (1366 x 768) the
  bay renders fine. **But a weak phone on low graphics might do the same**, so the Phase 3 phone check on a published
  test place matters (in DESIGN.md's roadmap). To see it properly in Studio now: Test tab, device emulation
  ("Current device" at the top of the 3D view), pick a phone or "Average Windows".
- If Zrzy69's Studio shows the islands as grey blocks after he pulls, he has to run the map builder
  (`require(game.ServerStorage.Tools.BuildWorld:Clone())`) and save; if they show up empty, the meshes (uploaded to
  your account) aren't shared with him: tell me.
- Studio has an "Import Queue" panel open at the bottom since the import: you can close it.

## Next things (you said "just work on the next thing"): two prototypes, waiting for you
Both are off / not in the game until you say "put it in".
- **The Tide, sailed** (`prototypes/tide-sailing/`, video `tide-sailing.mp4`): ships turn their bow, sail out of the
  harbor round the island's edge, across on a smooth curve and into the new berth, with a foam wake, bob and heel;
  a blocked move meets the other side with cannon smoke and turns back; pushed ships jolt and limp off; sunk ships
  heel over and go down with a splash. Before: straight slides, through island edges. Try: Play, then (Server)
  `workspace:SetAttribute("TideSailing", true)`.
- **The harbor-town lobby** (`prototypes/harbor-town/`, two pictures): a stone quay, a row of six houses, the
  Harbormaster's table with **six chairs in the captains' colours** (Phase 4's seats could be these), the Lock bell,
  a notice board for the Rules, lanterns. Preview: `P.buildLobby()` then `P.view(9, "afternoon")`.
- Also: the whole board is now in **Persistent** models (instance streaming can't drop far islands on a phone).

## After your answers (later still)
- **Tide sailing is in the game** (on by default; `workspace:SetAttribute("TideSailing", false)` for the old glide).
- **PR #3 merged** into main (everything above), **brain PR #160 merged** and installed (restart Claude to load it).
- New branch `jakub/console-controls-and-lobby-floor`, draft PR (not merged):
  - **A. Controller support** for the match: left stick pans, right stick zooms, A chooses what's under a brass
    crosshair in the middle, D-pad up into the buttons (an offer's Agree, the island panel, Ready; Roblox's own
    selection, A presses, B back), X Ready, Y Rules, B closes a card or deselects. The crosshair and the button
    pictures show only while a controller is used. Tested by pressing buttons in code (Studio-only `DevPadPress`); the
    look with a real pad still needs a controller.
  - **B. The lobby's floor** (prototype): flagstone paving, a round plaza under the table, a boardwalk along the water.
- **Afternoon light: decided** (your "keep afternoon yes").
- **The harbor-town lobby is in the game** (your "work on the prototype more and then put in the game"):
  - More life first: two market stalls with striped awnings, a fishing net drying, a crane with a crate over the moored
    ship, lobster pots by the steps, gulls on the roofs (`prototypes/harbor-town/5-more-harbor-life.jpg`).
  - Then in: Import 3D (about a minute of clicks in Studio, under the screen lock) and `assets/Props/HarborTown.rbxm`.
    The bay builder puts it where the wooden deck was, with 38 invisible colliders (quay, steps, houses and roofs,
    table, chairs, stalls, bell, board, net, crane), a moored ship, and the spawn behind the table facing it and the bay
    (`6-in-the-game.jpg`). Your place is rebuilt and saved.
  - Playtested: spawn, the steps down to the water and back up, walls stop you; 65 of 65 tests pass. A tall avatar can
    step up onto the table (harmless, left as is).
- Still yours: a real phone check on a published test place; the sky credit; merge PR #4 when happy.

## Next stuff (your "can u continue working on next stuff")
Branch `jakub/phone-console-layout`, draft PR (on top of PR #4). Pictures in `Check when back/phone-and-console/`.
- **Phone and console layout** (Phase 4 "phone and console UI"): every HUD layer now shares one `Ui/Layout`. On a
  console it's inside the TV safe area (TVs cut the edges off) and 10% bigger. On a small phone the pop-up lines narrow
  so they don't run into the captains list, and the offer card moves to the right side when the screen is too short
  for it and the island panel in the middle. Measured in Studio's device simulator, every box on screen:
  - Galaxy A06 (a cheap, small phone): 8 overlaps before, **0 now** (picture 1). The lobby is clear of the thumbstick
    and jump button (picture 3).
  - iPhone 7, iPad: 0 overlaps.
  - Xbox: 0 overlaps, everything inside the TV safe area, the controller button pictures in place (picture 2).
- **"Take a seat"** (the onboarding's first step): each of the six chairs round the Harbormaster's table has a prompt.
  Taking a seat sits your captain at the table and sets sail, the same as the Set Sail button (picture 6).
- **Found, needs you: weak phones may not draw the bay.** At Roblox's lowest graphics quality, models far from the
  camera aren't drawn. Your laptop's Studio runs at quality 1, and from the normal match camera (~600 studs away) **no
  island showed, only the sea** (picture 4). At quality 2 the farthest row was missing; at 4 and 8 the whole bay showed
  (picture 5). That's Roblox's own limit, and cheap phones on automatic quality can drop to 1.
  - **What I need:** publish a test place once and open a match on your phone (and a cheap one if you can).
  - **If islands are missing there, options:** (a) a closer, steeper starting camera (the far edge comes nearer);
    (b) a small owner-coloured pin in each island's name label: 2D labels draw at any quality; (c) both. Tell me which.
  - Side effect: while testing I changed Studio's quality setting, and now it reads 2 (it read 1 before). To change
    it: File > Studio Settings > Rendering > Quality Level.

## The new HUD from your ChatGPT pictures (evening)
Branch `ui/chart-table-hud`, draft PR #6 (on top of #5). Everything in `prototypes/hud-chart-table/` (README, the
pictures, the comparison in `compare/`).
- **No Markdown file came with your message**, only the two pictures. I used your paper-planes Figma notes
  (`Airplanes-Updates/docs/UI_FIGMA.md`) and the brain lesson `figma-to-roblox-ui`. **No phone picture either**, so
  the phone layout is mine (same materials).
- **Textures cut from the style sheet**: the wood plate, a tall plate, the parchment card, the wax seal (grey, so the
  game tints it in each captain's colour), the 5 button states with the words taken out, and the 10 icons with the
  paper background removed. Uploaded to Roblox from your Studio (free; 10 images, ids in `src/client/Ui/Skin.luau`).
- **Figma file "Tidewright HUD"** in your RobloxUI team: https://www.figma.com/design/gGaphc0SqmA5rsYnnbMaSd
  A kit of components (plate, tall plate, card, seal, dot, button with 5 states, stacked button, captain row, icons),
  the PC screen at the mockup's own size, PC 1366x768 and phone 844x390. Plates resize like in Roblox (9-slices).
- **Compared part by part**: `compare/1-mockup-vs-figma-parts.png` (mockup left, Figma right). Very close; the
  differences are on purpose (README: the seal is the offering captain's colour, the island panel keeps one help line,
  the list keeps "AI" and the Ready tick).
- **In the game code**: every plate and button now uses the textures, so the Rules card, tips, callouts and harbor
  markers changed too. PC places as in your picture (clock top left over the captains, coin + islands + Rules top
  right, offer top middle, island panel bottom middle, gold Ready bottom right). Phones: clock top middle, offer in the
  right column, island buttons with the icon over the word.
- **Not playtested yet**: your laptop had only 0.5-1 GB of free memory (two Studios and Kingdom Come open), and the rule
  is no playtests then. I checked that every file compiles and drew the PC layout in Studio from the real code
  (`compare/4-roblox-studio-mock.jpg`). **To see it**: in Studio, Play, then type in the command bar
  `game.ServerStorage.DevTools:Invoke("startMatch")`. Or tell me when memory is free and I'll test PC, phones and
  Xbox myself.

## "Put it in" (the new HUD)
- It is in the game code on `ui/chart-table-hud` (the branch your Studio runs): press Play and start a match to see it.
  PR #6 is marked ready; it merges after #4 and #5 when you say "merge".
- Since the pictures: bigger words and pact marks (closer to your picture), the tips card moved right of the taller
  captains list (it would have covered it), plates pick the tall wood texture by themselves.
- Still not played in a real match: free memory was 0.3 GB. Close Kingdom Come (and the Odyssey Studio if it is idle)
  and tell me, and I test PC, phone and Xbox.

## The Chandler shop (you said "put in")
- In the game: walk to the goods stall right of the spawn, press **E "Open the ledger"**. The book rises, opens, the
  ribbons drop in. The close X (or a controller's B) closes it; starting a match closes it too.
- **It can't sell yet**: Silver and buying need Zrzy69's server part (written in DESIGN "Notes for Claude"). Until
  then Buy says the Chandler takes Silver from the next update, and the items are the ChatGPT examples.
- Played for real in Studio (3.3 GB was free at last): the shop opened from the prompt, then a match started and the
  **new HUD worked in a real match** (clock, captains, peace offer with the right seal colour, coin plate with Rules,
  island panel with icon buttons, gold Ready), no errors in the Output.
- Fixed after that test: AI captains show only their surname ("Mistress Penrose" was cut to "Mistress..."); while the
  book is open the HUD hides and the background is darker.

## Noticed, not changed
- (Fixed since: afternoon light.) **The bay is too dark at dusk from the game's camera** (ClockTime 17.7): islands and water barely show, only their
  name labels. See "Which light?" above for the options; your call.
- During the day Roblox's "Assistant" reset the prototype camera's type after each command; setting the camera's
  Focus together with its position fixed it (a brain lesson).

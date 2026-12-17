# Integration forensic review (Q23 and Q24, 5-6 Dec 2026)

The owners: "the board still looks like the old Tidewright. Do not consider Phase A artistically accepted yet." This
file says what Studio **really draws**, element by element, against the approved Blender presentation (Q20 board v5,
Q22 Stage B renders), and what Q23 changed. It does not count files in the repository or uploads as "integrated".

**Where:** branch `dev/integration`, `Builds/Tidewright-dev.rbxl` (built with `rojo build`, `DevBuild.on()`), Studio on
the second laptop. **Evidence:** `Media/q23-audit/before/` (original resolution, the Studio 3D view, 1738 x 842) and the
probe's numbers (`test/studio/AuditProbe.client.luau`, a temporary LocalScript, never saved in the place).

**Validation levels used here:** *Blender* (renders), *offline code* (Luau CLI tests), *Studio Play* (one PC client in
Studio), *Studio phone-size preview* (the game's own preview), *Studio device emulation* (Studio's phone emulator, section 6).
Nothing here was checked on a phone, a console, with two players, or in a published place.

## 1. What each element is (before Q23)
Classes: **new** = the approved asset is really drawn; **original** = still the old game's implementation; **limitation**
= drawn, but Roblox can't show it the way Blender did; **missing** = approved, not in the game; **config** = only a
setting changed; **fallback** = a stand-in for the approved thing.

| Element | Approved (Blender) | What Studio drew (5 Dec) | Class |
|---|---|---|---|
| 21 islands, geometry | board v5, LOD1 / LOD2 | all 21 present (`ClientIslandArt`), LOD1 < 300 studs from the camera, else LOD2; at the 600 start view **every island is LOD2**. Mesh ids in `ASSET-IDS.md` (e.g. H4 LOD1 126788489996517, H1 LOD2 82265050212972) | new |
| Island colour | Principled materials, smooth shading | vertex colours on Plastic, **one colour per corner**: faceted, blotchy, flat pines (no texture, no SurfaceAppearance) | limitation |
| Buildings, vegetation, coast | baked into the island mesh | in the same mesh, same per-corner colour | limitation |
| Shoreline foam, shallow water | white lace and teal shallows round every coast | **not drawn** | missing |
| Sea | moody blue-green, mottled, swell, specular 0.4 | flat dark navy Part (2048², Plastic, #2e4250, Reflectance 0.2) with dark sky-reflection streaks | original (+ config: Plastic, Q22 glare fix) |
| Lanes | 45 dashed lines (3.5 dash / 6.0), from 1.5 studs outside each ring | 45 **continuous** strips (1.6 wide, see-through 0.35) from the old island edges, running **under** the art rings | original |
| Ownership rings | a round torus (tube 0.7 owned / 0.45 free) | 32 flat pieces per island (672 parts), 1.3 wide; free rings 75 % see-through, nearly invisible | fallback |
| Selection | (not in the Blender set) | a **filled gold disc** over the island, the same gold as the yellow seat | original |
| Move targets | (not in the Blender set) | filled cream discs, 70 % see-through | original |
| Forts | Q22 fort meshes | the Q22 fort per LOD, flag in the owner's colour | new |
| Ships | v2 ship, six looks | v2 at LOD1 / LOD2 on the board, 109 parts for 12 ships | new |
| Berths, order arrows | harbor mouths | ships at the harbor mouths, arrows along the lanes | new |
| Island names | (none on the board renders) | always-on-top labels; also visible **from the harbor**, behind the welcome line | original (a defect in the harbor) |
| Spawn harbor | Layout B | 254 parts, 84 SurfaceAppearances, the approved ship | new |
| Cosmetics | figureheads, lanterns, banners | on the v2 ship, shop preview | new |
| Whale | one shared whale per match | drawn; each client used its own start time (late joiners out of step); the spout read as a white ball from the board | new, with a fallback clock |
| Lighting | Q22 values | ClockTime 16.6, Atmosphere 0.28, BayGrade, BayBloom | config |
| Old islands | - | still in `Bay/Islands`, invisible, for taps (366 parts, 315 meshes, 63 lights off) | original (kept on purpose) |

## 2. What Q23 changed (all behind development switches; `DevBuild.off()` gives today's game back)
| Item | Change | Switch | Checked |
|---|---|---|---|
| Island colour | the same geometry, **baked texture atlases** (1024 px LOD1, 512 px LOD2; underwater skirt dropped, smooth terrain, 58,956 triangles for all 42 meshes) | `DevIslandTex` | Blender (bake); **Studio Play**: all 21 imported, LOD1 and LOD2 (t01-t12) |
| Sea | dark blue-green (20, 47, 51), Reflectance 0.08, one faint seamless mottle layer (900 studs); the swell layer was dropped after the cost split (section 6); the Q22 Plastic kept | `DevSeaV2` | **Studio Play**: tuned to the board v5 render; the glare fix holds at seat 2 (t02, n01) |
| Shallows and foam | per island: a shallow tint and a foam picture computed from the island's own coast (`export_board_dress_glb.py`) | `DevSeaV2` | Blender pictures checked; **Studio Play**: all 21 coasts, aligned (R5 reef islets, t11) |
| Lanes | the approved dashes (one mesh, 813 faces), the old strips hidden on this screen only | `DevLinesV2` | **Studio Play**: all 45 connections (a13, t07); bolder than the render (section 6) |
| Rings | the approved torus, one part per island (672 parts become 21) | `DevLinesV2` | **Studio Play**: six owner colours, free rings visible (t01-t06) |
| Selection | a **prototype** (`prototypes/selection-v2/`): two thin lines outside the ring, nothing filled | none (prototype) | **Studio Play pictures** s01-s03 beside today's disc (b01, b02); waiting for the owner |
| Fort defence badge | tower + "+1" over every defending fort and in the island panel (approved for the dev build) | `DevFortDefence` | **Studio Play**, see 3 |
| Harbor names | island names only in a match | (always, client) | **Studio Play**: harbor 0 / 21, match 21 / 21 |
| Whale clock | server clock + match number (`WhaleSchedule`); no server change needed | `DevWhale` | **offline** 17 / 17 tests; **Studio Play** gap < 0.11 stud |
| Spout | the same 18 particles, narrow and upright (Squash, FacingCameraWorldUp) | `DevWhale` | **Studio Play**: an upright plume at 45 and 170 studs, not a ball (w01, w02, clip) |

## 3. Fort defence badge: what was tested (Studio Play)
The rule is the game's (`Rules.luau` fortDef: a fort, an owner, the mover isn't the owner, and the owner's ship on the
island at the start of the turn; `FORT_DEFENCE = 1`, `FORT_EMPTY_DEFENDS = false`). The badge reads the same board.
- **A whole AI match, 11 turns** (`startMatch` with a real player, autoplay, short timers): 12 forts built by five seats.
  Every turn the badge's state matched the rule; tags showed in Orders and Report, not in the Tide.
  - Construction: the tag appeared the turn after each `fort` event (H1 t4, C3/G2 t5, R2/H6 t6, ...).
  - Departure: R2 (t9) and C3 (t10) went to "idle" (no tag) when the owner's ship left.
  - Attacks: every attack into a defended fort bounced with the fort counted (t6, t7: strength 1 against power 2 at H1;
    t11: strength 1 against power 2 at R2).
  - Fog (t8): forts out of this seat's sight became "unknown", with no board tag (it would reveal hidden ships).
- **Capture and ownership** (helpfort scenario board, resolved by the real `Rules.resolve` on the client):
  3 against 1 + fort: seat 1 takes G1, the rules **raze the fort**, the badge goes away. 2 against 1 + fort: a bounce,
  2 against 2. Owner's ship gone: "idle" (+0), and a lone attacker takes the island. A capture in a live match was not
  seen in this run (no fort island fell in 11 turns).
- **The panel:** G1 shows the tag (+1) beside the title; H1 (no fort) shows none. Tag texts: active "+1", idle "+0",
  unknown "+1?".
- Defence mechanics: **unchanged** (no rule, config or server file touched).

## 4. PactService error
Cause found: our own Studio test calls passed text where `DevTools:Invoke` expects the player (details and an optional
hardening in `docs/DESIGN.md`, Notes for Claude). With a real player: 0 errors in 11 turns; with text: 4 in 40 s.
This does not replace a multiplayer, reconnect or controller test.

## 5. Performance (before Q23)
Studio Play, all switches on, PC window: memory about 2,176 MB (the editor included), textures 77 MB, meshes 10 MB,
1,900 primitives. The ~900 extra parts: **672 ring pieces** (Q23: 21 torus parts), the harbor v2 (254 parts vs the old
dock), 109 ship parts, 5 whale parts. The 366 invisible old-island parts stay (taps); a later step can swap them for 21
invisible tap discs. Frame time at Studio's 60 fps cap says nothing about headroom: the on/off comparison with render
CPU and GPU time (median, p95) is in section 6.

## 6. After Q23 (6 Dec, Studio Play on this laptop, PC window unless said)
Shots in `Media/q23-audit/after/` at the original resolution (1738 x 842, the same crop as `before/`). The board dress
and the textured islands were imported once each (Import 3D, Creator Eur0ni) into `assets/BoardDress` and
`assets/BoardArtV6`.

**Confirmed (Studio Play):**
- Textured islands on all 21, LOD1 and LOD2; collision, taps and the forts as before (t01-t12, a05-a08).
- The sea: dark blue-green, calm, soft mottling, no sky blotches; the Q22 glare fix holds at seat 2 (t02, n01). Without
  the swell layer it looks the same (n01-n03 against t01, t02).
- Shallows and foam round every coast, on the island (t09-t12; the R5 reef islets, t11).
- Dashed lanes on all 45 connections, starting outside the rings (a13, t07, t08).
- Torus rings in the six owner colours; free rings visible, no longer 75 % see-through (t01-t06).
- All six seats at 600 (t01-t06), 300 (t07) and 140 (t08-t12).
- The harbor: no island names over the harbor (h01-h06); the Chandler (h04).
- The fort badge "+1" on the board and in the panel (f01, f02).
- The whale on the server clock, two full cycles timed in one client: Surface 10.2 s, Swim 12.0 s, Dive 7.8 s, under
  51.9 s, then Surface again (the brain's ranges: 10, 8-16, 8, 30-75 s). The spout is a narrow upright plume at 45
  studs (w01) and a small upright wisp at 170 studs (w02), not a ball. Clip: `whale-clip-2x.mp4` (two frames a
  second played at double speed, 30 s: a close surfacing, then one from board distance).
- Phone landscape in **Studio device emulation** (iPhone 17 Pro, at the emulator's own size): the HUD fits the screen;
  the island panel and the offer card show in full (p01-p03).

**Defects and notes:**
1. **The dashes are too bold:** wider and brighter than the approved render, most of all at 140 (t08, n03). It is the
   exported geometry (dash width), not a setting: the fix is a thinner re-export in Blender (not done here).
2. **The selection still confuses:** the live selection is the old filled gold disc, the same gold as the yellow seat
   (b01, b02, n01). The prototype (s01-s03) keeps the island visible but is quiet at 300, and its contested rust ring is
   hard to see on the dark sea. It needs the owner's choice or a stronger pass.
3. **The board is crowded on a phone:** at the start view the island names overlap each other and the HUD panels; the
   player list, the offer card, the island panel and Ready cover about half the board (p01, p02). UI, not changed
   here: the starting picture for the Phase B camera design.
4. The new sea also colours the harbor water (the same Water part); h01-h06 were taken before the sea was tuned.
5. Up close the whale reads as a dark shape with a wake (w01), from 170 as a short streak (w02); the flukes only show
   in the dive. Fine for a rare ambient animal; a note for Phase B.
6. The test tool, not the game: the probe's "art only" mode (HUD hidden) does not survive the match HUD rebuilding,
   so n03 and the whale frames show the HUD.

**Performance on / off.** Studio Play, Intel HD 520, the seat-4 start view with the HUD, 15 s (about 900 frames) per
row. Every row sits on Studio's 60 fps cap (frame time median 16.6 ms), so the frame time says nothing; the render CPU
and GPU times do. Times in ms, median / p95.

| Run | Setting | Render CPU | Render GPU | Workspace instances / parts / primitives |
|---|---|---|---|---|
| 1 | Q23 on (first, untuned sea) | 5.84 / 8.75 | 6.94 / 9.15 | 2,429 / 1,128 / 1,661 |
| 1 | Q23 switches off (the Q22 build) | 4.98 / 7.22 | 4.12 / 6.63 | 3,013 / 1,757 / 2,290 |
| 1 | every switch off (today's game) | 5.30 / 7.11 | 3.99 / 6.41 | 2,034 / 989 / 1,522 |
| 1 | Q23 on again | 5.66 / 9.48 | 6.85 / 9.05 | |
| 2 | Q23 on (tuned sea) | 6.45 / 10.45 | 7.15 / 9.37 | |
| 2 | Q23 switches off | 5.86 / 9.42 | 4.37 / 6.70 | |
| 2 | only the sea (`DevSeaV2`) off | 6.50 / 10.85 | 4.11 / 6.10 | 2,364 / 1,107 / 1,640 |
| 2 | Q23 on again | 6.27 / 10.60 | 7.17 / 9.44 | |

Run 3, the sea split: all Q23 on, then one sea piece removed after another on the client (each removal stays).

| Setting | Render CPU | Render GPU | GPU saved |
|---|---|---|---|
| all on | 7.28 / 11.00 | 7.41 / 9.76 | |
| without the swell layer | 7.26 / 11.37 | 6.16 / 8.53 | 1.25 ms |
| also without the mottle layer | 6.65 / 11.58 | 4.79 / 7.05 | 1.37 ms |
| also without shallows and foam | 6.88 / 11.14 | 4.59 / 7.04 | 0.20 ms (64 instances, 21 parts) |

Memory in run 3 (the same in every row): Studio total 2,285 MB (the editor included, noisy), textures 102 MB (5 Dec,
before Q23: 69-77 MB), meshes 9 MB.

**What it says:**
- Lanes, rings and textured islands cost no measurable render time and remove about 650 parts and 630 primitives
  (672 ring pieces became 21 tori).
- The sea layers were the whole extra GPU cost (+3 ms, about +70 % on this GPU): each see-through Texture on the
  2048-stud sea part draws most of the screen once more.
- **Done:** the swell layer is off (`BoardDress.SWELL = nil`): 1.25 ms back with no visible change (it had to sit at
  94 % see-through to stop streaking). Q23 on now costs about +1.8 ms GPU over the Q22 build on this laptop.
- Left: the mottle layer, 1.4 ms here. It is what makes the sea read as water rather than flat paint; keep it until a
  phone measures it (owner checklist).
- Texture memory is up by about 25-30 MB (island atlases and sea pictures): fine on a PC, to check on a phone.
- Render CPU varies by up to 0.6 ms between identical rows (the "on again" rows): smaller CPU differences are noise.

**Untested:**
- Two players at once and a rejoin (the whale sync and everything else). Studio's Clients and Servers needs three
  Studio windows, too much for this laptop's 7.9 GB. The sync is checked offline (17 / 17 tests) and in one client
  against the server schedule (gap under 0.11 stud).
- A real phone, a controller, a published place; the MicroProfiler (draw calls, triangles).
- The selection prototype in a real match flow (it only ran through the test probe).

## 7. Still open
- For the owner: the selection (today's disc, the prototype or a stronger pass), the dash width (a thinner re-export),
  the mottle layer on a phone.
- The owner checklist in `INTEGRATION-PLAN.md`: two players and a rejoin, a real phone and a controller, the
  MicroProfiler.
- Phase B camera design (`PHASE-B-CAMERA.md`): start from p01-p03 (the crowded phone board). No new wildlife first.

## 8. Q24 (6 Dec): harbor fix, board atmosphere, selection v3, labels, Phase B camera
All behind development switches in `tools/DevBuild.luau` (all on in the dev build; `DevBuild.off()` gives today's
game back): `DevSceneSplit`, `DevSeaQ24`, `DevLanesQ24`, `DevSelectionV3`, `DevLabelsV2`, `DevCameraV2`, and
`DevPhoneFirst = "on"` (the phone-first HUD in the dev build only; `PhoneFirst.DEFAULT` stays "off" for players).
Pictures: `Reviews/q24/` (five sheets and `q24-camera-demo.mp4`), frames in `Media/q24/` (not in Git).

| Item | What changed | Level | Status |
|---|---|---|---|
| Harbor intrusion | `Match/SceneSplit`: during a match the client hides `Dock`, `MooredShipV2` and the characters (LocalTransparencyModifier and Enabled, originals saved and put back; collisions and the server untouched) | Studio Play | **Confirmed**: probe counts 0 harbor parts in all six seats, at 760 and at 140 by the harbor edge (Q23 with the split off: Dock ~230 parts, the character 22, the moored ship 4). After the match the harbor draws again with the same counts. |
| Sea | Four vertex-colour tiles (`assets/BoardQ24`, deep / coastal shelf / shallows from `export_board_q24_glb.py`); the mottle layer is off and the old water part hidden locally under the tiles | Studio Play | **Prototype**. No stripes or tiling seen at the grazing seat 2; tint 182 to keep it off turquoise. |
| Lanes | Three thinner, quieter meshes (far / mid / near) swapped by camera distance with a 25-stud dead band; all 45 connections | Studio Play, device emulation | **Prototype**; legible at 600 / 300 / 140 on PC and at 667x315 and 844x390. |
| Selection v3 | `Match/SelectionMarks`: ivory arcs with a dark edge (selected), dotted rings (may sail there), four ticks (mouse hover), rust zigzag (contested). No glow, no disc; the home's brass disc is hidden | Studio Play; offline colour-vision filter | **Prototype**. Reads over the yellow player's ring. Under simulated deuteranopia, protanopia and tritanopia the shapes still separate the three states (sheet 5). The contested zigzag is **untested** (needs a bounce in a Tide). |
| Names by zoom | `Match/BoardLabels`: homes always; great ports and coves under 380; reefs under 160; the selected island and its targets first; never under the HUD, never over another name or a board sign (the "Your harbor" sign, fort badges) | Studio Play, device emulation | **Prototype**. PC 600: 6 homes. 667x315 old phone HUD: 3 at 600, **0 at 300 and 120** (the old HUD covers the bay); phone-first HUD: 3 at 600, 4 at 300. 844x390 phone-first: 4 at 600, 6 with the home selected; at 120 / 60 the selected island's name hides because the tutorial card covers that spot (by design: never under the HUD). |
| Fort indicator | Kept as approved (`DevFortDefence`); names now avoid the badges | Code only for Q24 | Badge itself confirmed in Q23; **untested** next to the Q24 names (no fort was built in these runs). |
| Phase B camera | `Match/StrategyCamera` V2: 600 to 30 studs, toward the cursor or pinch, leans in below 140, turns below 200 (Q/E, right drag, two-finger turn, right stick), focus (F, double tap), back to the bay (button, Backspace, Home, R3); the eye stays out of islands, ships and forts | Studio Play (PC mouse and keys) | **Prototype**. Pinch, two-finger turn and the controller are **untested** (no touch screen or pad here). |
| Close ships | `ShipArt`: the close-up ship (LOD0) for at most two ships within 60 studs (back out at 80); never on phones | Studio Play | **Prototype**. Count goes 1, 0, 1 with the dead band. |
| Islands up close | No island LOD0 exists; at 30 studs they show LOD1 | Studio Play | **Gap to report**: faceted but sound, no holes found. Never all 21 at LOD0 (there is none). |
| Whale | One continuous wake trail, tapered dive foam (`WhaleFx`), same particle budget | Studio Play | **Prototype**. The dark silhouette against the sea is **not fixed**; tail and splash timing not tuned. |
| Phone HUD | Phone-first HUD in the dev build; "Whole bay" sits in the free bay's bottom-left corner on it | Device emulation (not a phone) | **Prototype**; no label-on-label or label-under-HUD seen at 667x315 and 844x390. |

**Tests:** runTests 94 / 94 in Studio (6 Dec, after all Q24 changes).

**Untested:** a real phone, a controller, pinch, two players and a rejoin, the MicroProfiler, a published place.

## 9. Q26 (6 Dec): close-inspection benchmark H1

| What | State | How checked | Verdict |
|---|---|---|---|
| Why close zoom showed blocks | Board houses are settle_v4 boxes; kit v6 LOD0 is the same boxes; no board island ever had the harbor architecture | Read the kit and the manifests | Root cause |
| H1 close-up | Approved harbor buildings (LOD1, miniature 0.075-0.115) on the same plots, new Blender quay, pier, lanes, walls, rocks, pines; ~110k triangles | Blender checks (plan = board, no overlap, nothing floating, on the terrain); Studio Play at 140/60/30, matching Blender renders (Reviews/Q26) | **Prototype, waiting for the owners** |
| Switching | IslandLod0: within 90 studs, gone past 120, max 2 (1 on phones); at 140 the normal strategy island stays | Studio Play, DevIslandLod0 on/off | Works |
| Rings and lanes up close | Ring fades 110 to 35 studs (keeps 30%), near lanes 100 to 30 (keep 35%) | Studio shots at 30 | Works; ring still a faint band at 30 |
| Cost | +0.6 ms render CPU, +0.8 ms GPU at 30 studs | ProbePerf, see PERFORMANCE.md | Acceptable on this laptop |

**Untested:** a phone, the other 20 islands (not built until the owners accept H1), the repeat-model rule (two
repeats), MicroProfiler.

## 10. Q27 (6-7 Dec, overnight): islands, living world, wildlife, harbors, legends

All of it is client only and decorative: nothing touches movement, combat, ownership, coin, orders or results. Every
system has its own switch under the dev switches (`DevAmbient`, then `DevDolphins`, `DevGulls`, `DevFish`,
`DevHarbor`, `DevVisitors`; `DevMyths` must be true and is false by default).

| What | State | How checked | Verdict |
|---|---|---|---|
| 21 close-up islands | Rebuilt in Blender with centres, footprints, berths, fort sites and rings kept; re-imported (4 batches), `buildAll` | Studio Play tour at 32 studs, both sides of every island (`Media/q27/tour21_pick`) | **Built; waiting for the owners** |
| Dolphins, gulls, fish | Pooled code-driven rigs, LOD by camera range, deterministic from match + server time | Studio Play, follow cameras, bursts | Works |
| Sperm whale | Refined earlier in Q27 (`Match/Whale`) | Studio Play | Works |
| Humpback, basking shark | One visitor at most per 10 min (35 %); humpback blows, rolls, breaches in 2 of 5 visits | Studio Play with `DevVisitorNow`; breach and blow seen | Works; shark only from the top |
| Harbor life | Chimney smoke, lighthouse lamp, one boat per close-up island on its quiet side (away from every lane) | Studio Play, probe counts | Works; workers and sounds not done |
| Kraken, Sea Serpent | Original models, at the bay's edge, ≤1 per match (12 %), 45 studs from lanes and islands, waits for ships, turns 3-10, no camera, no text | MythPlan tests 5/5; Studio Play with `DevMythNow` | **Dev only, prototype** (`prototypes/legends/`) |
| Cost | Ambient script 0.2-0.8 ms a frame on average; spikes 5-13 ms on rig placement and decoration | `ProbePerf`, PERFORMANCE.md "Q27" | Within the 5 % target |

**Untested:** a phone or tablet, two clients at once (encounters are designed to match, but only one client was run),
cormorants (not started: priority 3), harbor workers and sounds, windmill sail motion, MicroProfiler. **Excluded on
purpose:** seals, Crimson Leviathan, Phantom Ray, Ancient Turtle.

## 11. Q28 (7-8 Dec): forensic corrections and the living world

### 11.1 Disappearing island terrain: cause and fix
- **Cause (reproduced in Studio, not guessed):** the close-up copy was parented the moment the LOD picked it, while most
  of its meshes had not been requested yet (H1: 72 of 115). The light model (LOD1) left in the same frame, so the town,
  fort and lighthouse stood on empty water until the ground mesh arrived, and then the ground came in grey before its
  texture. Not streaming (StreamingEnabled is off), not a visibility flag, not the dev config.
- **Fix (`IslandArt`, commit c6a2d32 and 2e81d21):** the copy is built off screen in slices of at most 2.5 ms per frame
  (groups with more than 6 children are copied child by child), then `ContentProvider:PreloadAsync` loads every mesh and
  texture, and only then is the swap one step: LOD0 in, LOD1 out, forts moved. Until that moment the island keeps the
  level it has. The nearest close-up island inside 150 studs is prepared ahead and is never released while it is the
  nearest, so most arrivals swap at once.
- **Measured (Studio Play, seat 1, camera at 40, tour H1 > R4 > G1 > R1 > C2 > R4 > H3, 7 s each):** no island without
  ground, no building over water, no double model seen in `ProbeLodWatch`. Copy cost: H1 19.7 ms spread over 8 frames
  (was 197 ms over 6 frames: one frame of ~120 ms), G1 13.1 ms / 6, H3 16.0 ms / 7, C2 4.4 ms / 2, reefs under 1 ms.
  Load to swap 0.35-0.55 s for a first visit, 0.02 s for a repeat visit (R4).

### 11.2 The "16-stud" file names
The Q27 files `H1-16a/b/c` were taken with the Studio-only attribute `DevCameraDistance = 16`. That attribute is
clamped to **20** studs (`StrategyCamera`, Studio only, for recordings), so those pictures are really at 20 studs. The
player's closest zoom stays **30** (`StrategyCamera.V2.MIN`, development switch `DevCameraV2`). Nothing in the game
camera was changed or widened. Q28 evidence states its camera distance: the stills and most clips are at 30 studs
or more; the settlement clips (22-24 studs), clip 11 (20 studs) and the close-up wildlife test camera are closer than
a player can zoom, and their file names or titles say so.

### 11.3 The 5-13 ms activation spikes: causes and fixes
`AmbientLive.stats()` now names the slowest part of each frame (`slow=`), and the dolphins time their own body changes.
Found in Studio Play (the tour above, rapid jumps, four dolphin pods, a humpback):

| Cause | Worst frame before | Fix | After |
|---|---:|---|---:|
| Adding or removing a skinned animal body in the world (~2.5 ms each, Roblox's own work): a pod coming into view, a pod ending, a gull colony | 5.3 / 4.9 / 7.4-12.2 ms (one 88 ms frame once) | Bodies enter the world once while the match loads; a body not in use is parked 2000 studs under the sea instead of removed; at most 2 dolphin bodies change per frame | under 1 ms |
| Decorating a fresh close-up copy all at once (smoke, lamp, boat clone) | 32.5 ms during rapid camera jumps | Queued, at most 0.8 ms of it per frame (`HarborLife.WORK_MS`) | 2.5 ms |
| Gull rigs made during play when a big port had more gulls than made ahead | 9.7 ms | 14 gulls made ahead instead of 10 | - |
| Copying a close-up island in one go | ~120 ms (H1) | 2.5 ms slices, groups copied child by child | 2-8 ms per frame |

After the fixes the slowest ambient frame in a full run (pods, 6 islands, a humpback visit) was **3.3 ms**, average
0.5-1.1 ms. One copy (G3) had appeared with 14 picture-frame meshes still loading for 0.3 s (another copy had asked for
them first): the copy now also waits until every one of its meshes reports loaded (at most 2 s). In the run after that
fix every copy appeared with all meshes loaded.

Later the same night the new harbor folk (Townsfolk) showed the same two patterns: a newly shown copy got all its
figures in one frame after a search through the whole copy, and the cormorant swapped its wings-out pose by taking a
model in and out of the world. Now the spots are read from the island's terrain part only, at most one copy gets its
figures per frame, and the pose not shown waits under the map (commit 47f59b9). Folk then showed on reefs (3), homes (3)
and coves (2) with no errors.

**Measurements taken while Blender rendered in the background are not used.** In those runs 24-60 ms frames landed in
systems that had nothing to do ("visitor 60 ms" with no visitor, "dolphins 48 ms" with no pod): the operating system
taking the CPU from Studio, not the game. The numbers in `PERFORMANCE.md` "Q28" are from runs with Blender closed.

### 11.4 Forts: detail, construction, capture, LOD
- **Look (`art/production/islands/closeup/build_forts_close.py`, `assets/BoardCloseup/Forts.rbxm`):** coursed stone,
  parapets with battlements, recessed openings, a sentry tower with a roof, weathering, a skirt that grounds each fort
  on its own site, and the owner's flag on a pole. One body and one flag per island kind (home, great port, cove, reef:
  4 bodies, 4 flags, 21 skirts, 95 KB); every close-up copy points at the same meshes. The cove and reef forts lost
  their stair (it hung over the rock): 2955 triangles each.
- **Untouched:** the light strategic forts, where forts stand, how they are built, and the +1 defence rule. No rules or
  server file was changed for forts.
- **Construction and capture (Studio Play, 6 seats, AI on every seat, fast timers, to turn 12):** 12 forts built; H4
  and H6 were razed when captured on turn 12; every flag had its owner's seat colour.
- **Shown = board (test-only probe `ProbeFortVis`, 1 s after every phase change):** the `Fort` models in each island's
  art are compared with `board.forts`, and each flag's colour with `Seats.color(owner)`. **0 mismatches in every
  Report and Orders phase.** During the Tide the shown forts are the board from before the Tide, on purpose
  (`BoardView.playTide` paints the old board while the ships sail, then the new one): not a bug. Run again on 8 Dec
  19:50 with the `visforts` scenario: all 21 islands `ok`, `bad=[]`.
- **LOD:** forts seen at LOD0 (close-up copy), LOD1 and LOD2 in one tour; they move with the island swap (11.1).
- **Pictures:** `Reviews/Q28/01-forts-badge-rings-contested.jpg` (H1, G1, C2, R4 at 30 studs).

### 11.5 Rings, fort badge, contested mark
- Rings are thinner and fade at close zoom (commit 91a370c); at 30 studs they read as a thin line (sheet 01).
- **Fort badge** (`visforts`): shows next to H1's name at 140 studs; not on C1 (owned, no fort).
- **Contested mark** (`viscontest`, turn 2): the zigzag is on C1 and C4 (both bounces) and not on C3 (taken by seat 3),
  at 140 and at 40 studs. It now stays through the whole orders phase (`SelectionMarks.remember`, commit 76c3bf6,
  with a client spec).

### 11.6 Ocean and light
The Q24 water is kept. The warm late light (ClockTime 17.2, Atmosphere density 0.28, commit 2e81d21) gives a warm sky
and sun glints without glare. **Finding, not changed:** away from the islands' lit shallows, and most at the bay's
edge, the sea reads as near-black teal rather than deep blue-green (see the dolphin and shark clips). Animals were not
brightened. Whether the open sea should be lighter is the owners' call; it would change every view.

### 11.7 Legends (development only)
- **Kraken, v4 (commit 2f6aa04):** an original giant cephalopod (mantle, 8 arms, 2 long tentacles; thick roots that
  taper, curves that differ arm to arm, suckers on the oral side), muted reddish-brown with slate on the arms. In
  Studio the Q28 v3 still read as a spider: the rest pose already curves the arm roots up by about 24 degrees, and the
  old -58 degree lift on top made them nearly vertical, around a mantle hump. Now the arm angles make low, heavy
  arches, the mantle stays under water, and only 4 arms surface, mostly on one side, never in a ring. Real-time
  capture: separate low arcs only (sheet 03, clip 01).
- **Sea Serpent, v3:** a head with a lower jaw, a neck, a body that swells and then tapers, a sail-shaped first dorsal
  fin and 4 smaller ones of different sizes, bronze-green, no glowing eyes, no spikes in a row. It swims in short
  humps that break the surface (clip 02).
- **Size against a ship (measured in Studio):** Serpent 30 studs long, a standard ship 18.8 (large 25.4, small 13.2),
  so about 1.6 ship lengths; Kraken 26 studs across with most of it under water. Clips 12 and 13 show each legend and
  the nearest ship together (small at that distance).
- **Rules (code and specs):** `DevMyths` is false, even in `DevBuild.on()`; at most one sighting a match, roughly one
  match in eight (`MythPlan.spec`); far from lanes and islands; no attacks, rewards, camera moves, bosses, effects on
  the game or UI (no camera, remote or reward code in `Myths`/`MythPlan`). Studio's `DevMythNow` is the way to see one.

### 11.8 Wildlife and settlements (real-time clips)
All clips are real-time captures of Studio Play (see 11.11), played back at the speed they were captured.
- **Settlements (22-24 studs, closer than a player can zoom):** H1 home harbor (folk, a boat, lamps), C2 cove (the
  windmill sails turn), G1 great port (waterfront, crane, folk). The ambient probe counted folk on H1 (3), C2 (2) and G1 (6) during the clips.
- **Gulls:** visible gliding off the harbor up close.
- **Dolphins (2.7 studs long after their x1.6 scale):** they spend most of the time under the dark water, so at a
  player's zoom (30 studs) a pod mostly shows as small dashes; their leaps and splash rings read well up close
  (clip 07). Clip 11 (20 studs, still closer than a player) shows how little of a pod is seen from above.
- **Basking shark (5.1 studs):** two fin tips above the water, dorsal and tail, as a real one shows.
- **Humpback (8.4 studs):** its fin, the breach with a splash ring, and the blow, up close and at a player zoom
  (clips 09 and 10).
- **Fish schools:** one school beside each cove and reef, just off the shore, shown when the camera is within 90
  studs and its focus within 45 studs of the school. The 8 Dec run filmed at the home harbor H1, which has none.
  Filmed on 12 Dec at C3 and R2 (clip 14, sheet 07): loose silver schools that turn along the shore. That run had
  only 0.5 GB of memory free, and its one 87 ms frame is not used as a measurement.
- **Sound (checked in the code, not by ear: the captures have no audio):** `HarborSounds` plays one looped marina
  ambience (rigging, soft creaks, far gulls) at volume 0.1 at each shown home, great port or cove harbor, and a
  single soft timber creak about every 38 s at 0.07; both fade out between 40 and 135 studs from the camera (silent
  past that). Reefs are quiet and the legends make no sound. All are Pro Sound Effects ids from `SoundLevels`
  (licensed for Roblox games), so nothing is copied from another game. No ticks or knocks.
- The close-up shots use a test-only camera in `test/studio/AuditProbe.client.luau` (`ProbeCloseCam`, `ProbeFollow`,
  `ProbePair`); the game itself never moves the camera toward an animal.

### 11.9 Performance
See `PERFORMANCE.md` "Q28 forensic re-measure". In the clip runs the slowest ambient frame was 1.1-6.1 ms (6.1 ms
once as a dolphin pod started near a harbor; 1.2-2.6 ms with a legend out).

### 11.10 Tests and the saved dev place
- Studio `runTests`: **100 run, 100 passed** (6.3 s, Blender closed). Offline rules: 101/101. Client specs: 56/56.
- The dev place `Builds/Tidewright-dev-q28.rbxl` was made by `rojo build` at this branch, `BuildWorld`,
  `DevBuild.on()`, the Q28 imports (forts, legends v4, great ports) and `IslandCloseup.buildAll()`, then saved in Studio
  on 8 Dec 20:05 with the test probe removed. **Its code was checked against commit 8700a57:** all 137 scripts have the
  same length and checksum as the files (0 differ, 0 missing). Read-only copy:
  `Builds/Recovery/Tidewright-dev-q28-at-8700a57.rbxl`.

### 11.11 How the clips were made
`LocalTools/cap/bgclip.ps1` grabs the Studio window with `PrintWindow` without bringing it to the front, about
9-11 frames a second, and writes the wall-clock time of its first frame; `cut_clips.js` cuts by the times the play
script printed, and Blender's FFmpeg makes the MP4s. One capture taken while Blender was encoding ran at 6 fps with
late frames: it was thrown away and the run was repeated.

### 11.12 Not verified
A phone or tablet, two clients at once (nothing about synchronisation is claimed), draw-call counts, MicroProfiler,
sound by ear. Two clients at once need three Studio windows and more memory than this laptop has free: a job for
the main laptop.

### 11.13 Memory
Twice the laptop ran so short of memory that Claude Code stopped the background jobs (7.9 GB RAM). With Studio and
other heavy apps closed during Blender work, everything finished.

## 12. Q29 (17 Dec): final environmental direction, living-world refinement, performance, integration prep
Second laptop, branch `dev/integration` from the checkpoint tag `q29-start-checkpoint` (5513a91). Nothing merged,
nothing published, no live default changed, no rule or economy change, draft PR #14 untouched. Every Q29 change is
behind the existing dev switches (`Q29-INTEGRATION.md` section 2). Evidence: `Media/q29/` and the Q29 review ZIP.
Labels used below: **confirmed** (seen in Studio Play), **automated** (a test or a probe's numbers), **prototype**
(dev switch, not for players), **unresolved**, **needs a real device / two clients** (not done here).

### 12.1 Ocean (highest priority) - confirmed in Studio Play
- Three sea variants behind `DevSeaQ29`: **A** (the Q24 tiles, the old near-black sea), **B** (lighter), **C** (deeper
  colour with more cloud reflection and variation, 8 new vertex-coloured tiles in `assets/BoardQ29`). **C is chosen**
  (dev build value); A and B stay one attribute away.
- Measured on screen (average RGB of open-water boxes, Studio Play): A about (24, 30, 29); C open sea (12-35, 43-57,
  57-68), shelves at 30 studs (20-37, 76-77, 77-78). Near the targets (#16404D open, #24605E shelf) under the warm
  light; no black voids, no uniform turquoise, no bands or tile repetition seen.
- Compared at all six seats x 600 / 300 / 140 / 60 / 30 (`ocean_seat1-6.jpg`), in device emulation iPhone 7 and
  iPhone 14 landscape (`ocean_phone_iphone7/14.jpg`: emulation, not a phone), and against the art-pack concept and the
  approved Blender board v5 renders, labelled as references (`ocean_vs_references.jpg`). Lanes, rings, names and the
  HUD stay readable on the lighter sea.

### 12.2 Wildlife - confirmed in Studio Play (real time, about 5 fps capture)
- **Dolphins:** shallower swimming, back and fin through the surface, a dark shape under the water, faint restrained
  fin wakes, varied leaps, wider uneven spacing. Recognisable at 30 studs as a pod; at 60 as dark shapes with wakes.
- **Humpback:** the breach splash now follows the body (every body point crossing the surface emits, asymmetric,
  tilted to the side the body falls), no white ring; the blow is an upright plume from the blowhole. A stale white
  oval and a "cotton" look were removed. Rechecked after the last change: correct (`humpback_q29_final.jpg`).
- **Sperm whale:** not changed (protected).
- **Basking shark:** a fainter, finer fin wake (one puff every ~0.3 s, the tail every third); reads as cruising.
- **Fish:** schools follow the coast and turn back, change spread and depth, a soft dark shoal shadow under them, silver
  glints only within 75 studs.
- **Gulls:** checked, one bird added per frame (no spike when a colony appears).
- **Cormorants (unresolved by design):** 0.33 studs tall, already about twice true scale beside the miniature houses;
  at the legal 30 studs they are a dark speck (about 5 pixels in a 960-pixel frame). A labelled **diagnostic** close-up
  at 2.2 studs (test probe, not a player view) shows them upright on the reef rocks by the lighthouse, dark, not
  floating (`cormorants_q29.jpg`). Making them readable at 30 studs would need a larger, out-of-scale bird: owner call.
- Animals avoid islands, taps and the camera: no change to that code in Q29; no animal moved the camera.

### 12.3 Kraken (dev only, staged) - confirmed in Studio Play
A disturbance travels in under the surface (wakes), a dim soft-edged mass appears (a mist decal, no hard oval), one
heavy arm arches out, then secondary arms (a lower arch, a curling tip, a second lower arch), a weighty retreat, foam
lingers in faint uneven patches and settles. The body lies along the bay's edge so the arches are seen in profile, not
end-on as spikes. Mantle under water, no glow, no camera movement. The end foam was softened twice and rechecked
(`kraken_q29_final.jpg`, `kraken_q29_foam_recheck.jpg`).

### 12.4 Sea serpent (dev only) - confirmed in Studio Play
Head-led: the body follows the head's delayed path (precomputed from the sighting seed), variable amplitude, depth
changes and banking, one or two humps at times, no rigid sine. Wakes de-duplicated (no white dot pile-up).

### 12.5 Legends' rules - automated
`DevMyths` stays false by default, also in the dev build. **One roll per match, about 5 % combined** for either legend,
then which one (`MythPlan.CHANCE = 0.05`, not 5 % each), deterministic from the match number and server time, no
gameplay effect. Client spec `MythPlan.spec` 5/5. **Multiplayer sync is not built or verified** (`Q29-INTEGRATION.md`
section 8: the late-joiner and clock-offset work); no Crimson Leviathan, Phantom Ray, Ancient Turtle, seals or other
legend added.

### 12.6 The 21 close-up islands - confirmed in Studio Play
Every island at 34 studs from three sides 120 degrees apart (`islands_1_homes.jpg`, `islands_2_ports_coves.jpg`,
`islands_3_coves_reefs.jpg`): ground present, no building over water, no floating rocks or holes seen. **One defect
found and fixed:** every close-up ship wearing a cosmetic banner showed a grey box on its mast: the skinned banner's
helper `RootPart` (2 x 2 x 1, invisible in the asset) was made visible by the board's ship fade, which sets every
part's transparency. `CosmeticArt.dress` now marks parts that arrive invisible as always hidden. Rechecked: the box is
gone, the banner and pennant remain. Island centres, footprints, the 45 lanes, berths, rings, fort sites and config
were not touched.

### 12.7 Forts and readability on the new sea - confirmed in Studio Play (PC)
Six owner colours (`viscolours`) at 600 / 300 / 140 / 30, fort badges on G1 (`visforts`) at 600 / 300 / 140 / 30, the
contested zigzag on C1 after a real bounce (`viscontest`) at 600 / 140 / 30, the yellow player's island selected
(white arcs over the yellow ring) (`readability_q29.jpg`, `selection_yellow_q29.jpg`). All readable on sea C. Notes:
at 600 the contested zigzag is small (as before); at 140 it is pale and closest in tone to the white owner's ring,
but its zigzag shape tells it apart. The close-up ship's blue base (the captain ring) is not disruptive: unchanged.
Fort construction / capture / destruction, fog and order arrows: code unchanged since Q28's checks; not re-filmed.
Phone HUD: emulation sheets in 12.1.

### 12.8 Performance - automated, with a caveat
`PERFORMANCE.md` "Q29 controlled runs". The owner's OBS projector used about 2 of 4 CPU threads during every run, so
absolute numbers are inflated; on/off pairs show the living world adds about 0.2 ms render CPU at the whole bay and
nothing measurable at a harbor; the 58 ms frame comes with the close-up island arriving (same with the living world
off). Townsfolk and gull activation are spread over frames; parked dolphins are skipped. **New:** a slow or failed
close-up load never shows a half-loaded island (`IslandArt`, Studio test switch `DevAssetFault`, tested:
`asset_fault_fallback.jpg`). A continuous zoom 600 -> 30 -> 600 was recorded.

### 12.9 Sound - not recorded
No gameplay audio was recorded: the capture tool on this laptop records the picture only, and the one recorder with
sound here is the owner's OBS, which this session may not use or change. Q29 added no sound. The two harbor sounds
(Q28) are still checked in code only.

### 12.10 Integration prep (no merge)
`Q29-INTEGRATION.md` (commits, systems, assets and ids, ownership, switches, Zrzy69's files, local-only assets, PR
#14, fresh-clone build, rollback, merge sequence) and the main-laptop checklist `Q29-HANDOFF.md` (two clients,
rejoin, late join, legends' sync, a real phone, controller, MicroProfiler and draw calls, asset permissions, a
re-measure without OBS). Nothing there is claimed as done.

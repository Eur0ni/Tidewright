# Integration forensic review (Q23, 5-6 Dec 2026)

The owners: "the board still looks like the old Tidewright. Do not consider Phase A artistically accepted yet." This
file says what Studio **really draws**, element by element, against the approved Blender presentation (Q20 board v5,
Q22 Stage B renders), and what Q23 changed. It does not count files in the repository or uploads as "integrated".

**Where:** branch `dev/integration`, `Builds/Tidewright-dev.rbxl` (built with `rojo build`, `DevBuild.on()`), Studio on
the second laptop. **Evidence:** `Media/q23-audit/before/` (original resolution, the Studio 3D view, 1738 x 842) and the
probe's numbers (`test/studio/AuditProbe.client.luau`, a temporary LocalScript, never saved in the place).

**Validation levels used here:** *Blender* (renders), *offline code* (Luau CLI tests), *Studio Play* (one PC client in
Studio), *Studio phone-size preview* (the game's own preview, not the device emulator). Nothing here was checked on a
phone, a console, with two players, or in a published place.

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
| Island colour | the same geometry, **baked texture atlases** (1024 px LOD1, 512 px LOD2; underwater skirt dropped, smooth terrain, 58,956 triangles for all 42 meshes) | `DevIslandTex` | Blender (bake); **Studio: not yet** (import waits for the screen) |
| Sea | blue-green, Reflectance 0.08, two faint seamless layers (mottle 512 studs, swell 128), the Q22 Plastic kept | `DevSeaV2` | code; **Studio: not yet** (pictures not uploaded) |
| Shallows and foam | per island: a shallow tint and a foam picture computed from the island's own coast (`export_board_dress_glb.py`) | `DevSeaV2` | Blender pictures checked; **Studio: not yet** |
| Lanes | the approved dashes (one mesh, 813 faces), the old strips hidden on this screen only | `DevLinesV2` | code; **Studio: not yet** |
| Rings | the approved torus, one part per island (672 parts become 21) | `DevLinesV2` | code; **Studio: not yet** |
| Selection | a **prototype** (`prototypes/selection-v2/`): two thin lines outside the ring, nothing filled | none (prototype) | written; **pictures not yet** |
| Fort defence badge | tower + "+1" over every defending fort and in the island panel (approved for the dev build) | `DevFortDefence` | **Studio Play**, see 3 |
| Harbor names | island names only in a match | (always, client) | **Studio Play**: harbor 0 / 21, match 21 / 21 |
| Whale clock | server clock + match number (`WhaleSchedule`); no server change needed | `DevWhale` | **offline** 17 / 17 tests; **Studio Play** gap < 0.11 stud |
| Spout | the same 18 particles, narrow and upright (Squash, FacingCameraWorldUp) | `DevWhale` | code; **Studio pictures: not yet** |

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
CPU and GPU time (median, p95) is in `PERFORMANCE.md` once measured.

## 6. Still open (needs the screen, the owner or hardware)
- The Import 3D of `board_islands_v6.glb` and `board_dress.glb` (one upload each, Creator Eur0ni), then the after shots
  at the same angles as `Media/q23-audit/before`, all six seats, 600 / 300 / 140.
- Performance on / off with render CPU / GPU time (the probe's `ProbePerf`), Studio in the foreground.
- Phone landscape in Studio's device emulator, the harbor and Chandler shots, the whale surfacing / diving, a short
  recording.
- Two players and a rejoin (Studio: Test > Clients and Servers), a real phone, a controller: owner checklist.

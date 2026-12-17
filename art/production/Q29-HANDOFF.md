# Q29: checks for the main laptop (what this laptop could not do)

The second laptop (2 cores, 8 GB, Intel HD 520) can run one Studio client. Everything below needs two clients, a real
phone, a controller, a published place or a machine with nothing heavy in the background (item 15: the Q29 runs had
the owner's OBS projector using half the CPU), so **none of it has been done**; nothing here is claimed as verified.
Use the dev place built as in `Q29-INTEGRATION.md` section 5 (`DevBuild.on()`), or a **private** test copy.
Do not publish the main game, do not switch anything on for players, do not spend Robux.

How to start two clients in Studio: Test tab, "Clients and Servers", 2 players, Start. Each client is its own window
(close them all afterwards). For a late join: start with 1 player, then "Add player" in the same panel.

| # | Check | How | Expected | It fails if |
|---|---|---|---|---|
| 1 | Two clients, same match | 2 players, `startMatch 4`, play 3 turns | Both see the same islands, owners, ships, forts and fort badges after every resolution | any island, owner, ship or badge differs between the windows after a turn |
| 2 | Rejoin | in a 2-player match, close client 2, rejoin within the grace time | Client 2 gets its seat back (`DESIGN 4.2`), the board redraws with the dev art, no duplicate islands, no missing ground | seat lost, a second copy of an island, grey or missing island ground, errors in Output |
| 3 | Late join | start with 1 player, add a second during turn 2 | The newcomer sees the current board; the ambient life starts without errors | errors, an empty sea, a frozen whale |
| 4 | Whale consistency | `DevWhale` on, both clients, watch 2 minutes at the same spot | The whale surfaces at the same place and time on both (shared clock) within about 1 s | more than ~2 s apart, or on one client only |
| 5 | Visitors and dolphins | `DevVisitorNow = "humpback"` / `DevDolphinsNow = true` on the **server** attribute | Both clients see the visit and the pod at the same place | different places or only one client |
| 6 | Legends (dev only) | `DevMyths = true` on a private copy, `DevMythNow = "kraken"` then `"serpent"` | Same spot, same arms rising in the same order, the serpent on the same path on both | a different arm, spot or path; any effect on orders, camera or HUD |
| 7 | Fort sync | build, capture and destroy a fort (`scenario visforts`) | Fort models, flags in the owner's colour and the defence badge change on both clients in the same resolution | a stale fort, a wrong colour, a badge on one client only |
| 8 | Camera isolation | client 1 zooms to 30 studs on an island, client 2 stays at the bay | Each camera is its own; client 2's close-up islands do not load because client 1 zoomed | one camera moves the other, or close-ups load on both |
| 9 | Consecutive matches | 3 matches in a row without leaving | Memory (Stats panel) returns to about the same level after each match; no growing count of `AmbientLife` or `ClientIslandArt` children | memory climbs every match by more than ~50 MB, or children pile up |
| 10 | Real phone | private test copy on a mid-range phone (the Roblox app) | Phone-first HUD, the board readable at 600 and 140, 30+ fps in the Roblox frame-rate overlay (Settings > Performance Stats) with the living world on | under ~25 fps for more than a few seconds, HUD overlaps, heat warnings |
| 11 | Pinch and rotate | on the phone: pinch to zoom 600 to 30 and back, two-finger turn | Smooth zoom, close-up islands swap in without holes, taps still select islands | taps lost after zooming, the camera stuck, an island blinking |
| 12 | Controller | Xbox pad on the PC: move the cursor, select, zoom, orders | Every order can be given with the pad; the TV-safe HUD | anything only possible with a mouse |
| 13 | MicroProfiler and draw calls | Ctrl+F6 (MicroProfiler) and Ctrl+Shift+F2 (render stats) at the bay 600, a harbor at 30, a breach, a legend | Render under ~8 ms on the GTX 1650 laptop; draw calls at a harbor below ~1,500; no single frame over 50 ms after the first second of a zoom | repeated frames over 33 ms, draw calls over ~2,500 |
| 14 | Asset permissions | in the published private copy (not Studio), look at every dev feature once | Meshes, textures, whale animations, the two harbor sounds load (no grey boxes, no silent harbor) | any "failed to load" in the developer console (F9): then the asset belongs to an account the game's owner cannot use; re-upload under the owner (`Q29-INTEGRATION.md` 4) |
| 15 | Clean re-measure | close OBS, Blender and browsers first; Studio Play, `ProbePerf` samples as in `PERFORMANCE.md` "Q29 controlled runs" (bay on/off pairs, jumps to H1, H3, G1, C2, R4) | Whole bay render CPU back near Q28's 4.4-5.0 ms on this laptop class; ambient script max under ~6 ms per frame after a jump | ambient frames over 10 ms that repeat in the same section (then it is the code, not the OS) |

Write the results (pass / fail, numbers, the device) into `INTEGRATION-AUDIT.md` under a new section.

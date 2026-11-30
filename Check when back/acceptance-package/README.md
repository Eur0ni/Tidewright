# TIDEWRIGHT — Overnight acceptance package (30 Nov 2026)

For Jakub and ChatGPT. Upload `Tidewright-acceptance-package.pdf` (everything in one file) or the three sheets.
**Every picture is a real Roblox Studio playtest screenshot, except one marked BLENDER RENDER.** No mockups.
Nothing is merged, nothing is published, and all three new features are off for players.

## 1. One status per task
| Task | Built | Automated tests | Studio playtest | Still untested | Status |
|---|---|---|---|---|---|
| Ship V2 (board, harbor, shop, rings, LODs, looks) | yes | rules unaffected: 65/65 Studio, 66/66 offline | yes (PC, 2 phone sizes, Xbox device) | real phone, real gamepad | **Waiting for approval** |
| V1/V2 switch | yes | - | yes, both ways, live | - | **Done, V1 default** |
| Slim phone HUD (`DevPhoneHud`) | yes | - | yes, 844x390, 667x315; PC unchanged | real phone | **Waiting for "put it in"** |
| First-match coach (`DevTutorial`) | yes | - | yes, PC, end to end | phone, first-match-only rule | **Waiting for "put it in"** |
| Rejoin (draft PR #7) | yes | 3 tests, offline 69/69 | no (needs 2 clients) | 2-client test | **Waiting for Zrzy69** |
| Economy core (draft PR #8) | pure code only | 5 tests, offline 71/71 | no (not wired) | everything server side | **Waiting for Zrzy69 + design** |
| Figurehead mount (25 deg turn kept) | yes | - | yes (checked in Studio) | - | **Done** |

## 2. Ship V2 (`sheet-1-ship-v2.jpg`)
Real Studio screenshots: harbor V2 / V1 (same view), shop Crimson and Copper Bottom (copper strip shows, upright),
hull and sail close-ups with the captain pennant, populated board at turn 7 in V2 and V1 (same view), captain rings
close, three captains in a fog turn, Xbox One device. One Blender render for comparison (labelled).

**Switch:** `ShipArt.DEFAULT = "v1"` (`src/client/Match/ShipArt.luau`), read from the code in Studio today. Players
always get it; only Studio's Workspace attribute `DevShipArt` can show V2. Live switching proven both ways (12/12 ships,
the harbor ship and the shop preview follow).

**Measured (Studio's own counters, same match and camera, 12 ships, mixed looks):**
| View | V1 tris / draw calls | V2 tris / draw calls |
|---|---|---|
| PC 1782x812, start (600 studs) | 38,786 / 88 | 61,562 / 93 |
| PC 1782x812, closest (140) | 6,240 / 61 | 33,374 / 75 |
| Phone 844x390, start | 61,074 / 135 | 85,227 / 131 |
| Phone 667x315, closest | 11,082 / 87 | 30,148 / 100 |
All far below Roblox's ~600 draw-call reference for 60 FPS. Studio FPS on this laptop is too noisy to compare (not
reported). Texture memory: no measurable difference. LOD counts (verified on import): LOD0 37,830 tris / 19 parts,
LOD1 9,448 / 18, LOD2 2,187 / 3 (body+rigging atlas, sails, captain pennant).

**Checks passed:** clicking a V2 ship selects its island; move, hold, launch, peace, Ready, the Tide, a fight and a full
AI match to turn 12 with V2 on, no errors; LOD swap on all ships: no move, turn, size, look or captain-colour change;
hysteresis 2 swaps in a sweep (no flicker); rings matte, no collision, ignored by taps, wider on touch screens.

## 3. Phone HUD (`sheet-2-phone-hud.jpg`)
Current vs proposed at 844x390 and 667x315 with the full match HUD: captains list/strip, clock, coin plate, the
selected island's panel with order buttons, Ready, and the offer card. The proposed view uses the re-centred camera
(normal distance).

**Islands clear of the permanent plates at the start view (measured in Studio for each captain's home):**
| Screen | Seat 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 844x390 current | 9 | 9 | 9 | 9 | 9 | 9 |
| 844x390 proposed | 16 | 16 | 16 | 16 | 16 | 16 |
| 667x315 current | 8 | 8 | 8 | 8 | 8 | 8 |
| 667x315 proposed | 15 | 15 | 15 | 15 | 15 | 15 |
(The board is six-fold symmetric, so all six homes give the same count; measured, not assumed.)
Also: the toasts no longer run under Ready; PC with the switch on is unchanged (checked). **Open:** at 667x315 the
order panel's top edge touches the toast column (measured overlap) and the offer card sits in the same column; a
real phone has not been tried.

## 4. Tutorial (`sheet-3-tutorial.jpg`)
Each card moves on when the player really does the thing; nothing is scripted or faked: the match is a normal one.
| Card | What the player does in the real game | Works |
|---|---|---|
| 1 Your harbor | taps their home island (the HUD's island panel opens) | yes |
| 2 Give an order | taps a glowing neighbour: a real move order goes to the server (arrow drawn) | yes |
| 3 Press Ready | presses the real Ready; the server locks the orders | yes |
| 4 The Tide | watches the real Tide resolve every captain's orders | yes |
| 5 What happened | reads their real result, taken from the Tide's events: "You took Gull Cove..." (seen) or "Your ship was blocked..." (seen); Got it | yes |
| 6 Trust | the first real peace offer or help request from an AI captain; explains peace, +1 coin, Oathbreaker -1 | yes (peace seen; help text written, not seen) |
The once-ever tips wait while a coach card is up. **Needs a mobile test:** the card's width and place under the clock
on a phone, and its touch target for Got it.

## 5. Silver and the shop
**Draft PR #7 (rejoin, branch `gameplay/rejoin-seat`, 08288bd):** a captain who leaves mid-match gets their seat back
when they return (ships, islands, coin and pacts kept; back as not ready). New pure module `Rejoin.luau`, two hooks
in `MatchService`, 3 tests. Nothing about Silver.
**Draft PR #8 (economy core, branch `gameplay/silver-economy`, b80cd0a):** `Config/Cosmetics` (30 items, slots,
Silver prices from DESIGN 3.2, unlocks) and `Shop/Economy` (Silver per match, owns, canBuy, buy, equip, equipped) as
pure tested functions. **Not connected to anything.** No Robux pouch work, no disputed rules applied.
Neither is merged into Zrzy69's work; both wait for his review.

**What the Chandler's shop still needs to really work:**
1. Design answers: Silver Pouch for Robux yes/no; which pacts count as kept; Silver for a captain who leaves.
2. Server: award Silver at the end of a match (MatchService "over"), saved in ProfileStore.
3. Server: `BuyCosmetic` and `Equip` remotes (checked, rate-limited) using Economy; the player's Silver and owned ids
   sent to the client (attribute or remote).
4. Client: the Ledger reads real Silver, owned and locked states and shows the stamp on a real sale (`markOwned`).
5. Ships wear each captain's equipped sail and hull (board, harbor, shop) - needs Ship V2 approved.
6. Unlock checks for Harbor Charter, Sea Chest and the Admiral badge (pass ids not set yet: Monetization config).
7. Controller navigation between the Ledger's cards (today B only closes it).

## 6. Decisions needed
1. Ship V2 for players: approve, or changes?
2. Slim phone HUD: "put it in" as the phone default, or changes?
3. Coach: "put it in" (for a player's first match only), or changes?
4. Silver Pouch for Robux: keep or drop?  5. Kept pacts and early leavers: what counts?

## 7. Tests run on the final code (30 Nov)
- Studio `runTests`: **65 run, 65 passed** (rules, pacts, Oathbreaker, forts, blockade, fog, AI, 40 AI matches).
- Offline Luau CLI: 66/66 (art branch), 69/69 (PR #7), 71/71 (PR #8).
- Studio playtests (by mouse, simulated controller and MCP): listed in sections 2-4. Output: no errors from new code.

## 8. Branches and files
- `ui/art-pack-29nov` (Rojo serves it, not merged): 72894e8 V2 import, cf4f1f7 harbor + shop + switch, f67c89e
  phone HUD, caf5558 figurehead mount, 4cd8a2c checks + preview fix, e245f38 coach, plus report commits.
- Files: `src/client/Match/ShipArt.luau`, `Match/BoardView.luau`, `Match/StrategyCamera.luau`, `Lobby/HarborShip.luau`,
  `Ui/ShipPreview.luau`, `Ui/ChandlerShop.luau` (one hook), `Ui/MatchHud.luau` (slim), `Ui/Tips.luau`, `Ui/Coach.luau`,
  `assets/ShipsV2/*`, `tools/ShipV2Import.luau`.
- Draft PR #7 `gameplay/rejoin-seat`, draft PR #8 `gameplay/silver-economy` (both from main, for Zrzy69).

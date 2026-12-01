# Tests to run at the PC (Tidewright, written 30 Nov 2026)

Everything needed is in this file; no earlier chat is needed. Write each result (pass / fail and what you saw) in
the "Result" line, then commit this file.

## Before any test
- **Free memory:** Task Manager > Performance > Memory: at least 2.5 GB free before Studio, 1.5 GB before Play.
  Close games (Kingdom Come) and big browser tabs first. Only one heavy Studio at a time (Odyssey 9 waits).
  The second laptop (8 GB) only has that much with the browsers, Discord and OBS closed; two-client tests (4, 5)
  need three Studio processes and are safer on the main laptop.
- **Branch:** since 1 Dec everything is on `main` (PRs #7-#11 merged: art pack, rejoin, Silver core). Run
  `git switch main` and `git pull` with Rojo stopped; `git status` should be clean.
- **Rojo:** in the Tidewright folder, `rojo serve` (port 34880). In Studio: Plugins tab > Rojo > the port box says
  34880 > Connect (Accept if it asks).
- **Switches:** every switch is a Workspace attribute, set during Play in the command bar (View > Command Bar), and
  works only in Studio:
  - `workspace:SetAttribute("DevPhoneFirst", "on")`: Layout B
  - `workspace:SetAttribute("DevTutorial", "on")`: the coach; `"replay"` replays it every match
  - `workspace:SetAttribute("DevShipArt", "v2")`: Ship V2

  The player defaults in the code are `PhoneFirst.DEFAULT = "off"`, `ShipArt.DEFAULT = "v1"`, and the coach is
  Studio-only.
- **DevTools** (command bar during Play; `p` is you):
  - `local p = game.Players:GetPlayers()[1]; local D = game.ServerStorage.DevTools`
  - `D:Invoke("startMatch", p, 6)`, `D:Invoke("timers", p, 900, 8, 6)`, `D:Invoke("botOffer", p, 2, "peace")`
  - `D:Invoke("pacts", p)`, `D:Invoke("matchInfo", p)`, `D:Invoke("runTests", p)`, `D:Invoke("resetTips", p)`
- **Phones in Studio:** Test tab > Device > "Tidewright phone 844x390" or "Tidewright phone 667x315" (custom devices,
  already saved in Studio), landscape. No device = PC size.

## 1. Layout B in Studio (the blocked test)
1. Phone 844x390, Play, `startMatch`. **No switch set:** the OLD phone HUD shows (turn plate at the top, captains
   list). Result: **PASS** (30 Nov, Claude via MCP): PhoneHud off; old HUD pieces Clock, Mine, Captains, Hint,
   Ready shown; no coach.
2. `DevPhoneFirst = "on"`: the Ship's Log on the right, Ready at the bottom right, Captains / Pacts / Rules at the
   bottom left. Result: **PASS** (30 Nov): PhoneHud on, old plates hidden (only the invisible turn banner left).
3. Tap your harbor, then a glowing island: orders appear in the log, two buttons per row, all at least thumb-sized.
   Ready, then the Tide plays. Result: **half done** (30 Nov): harbor orders Hold / Support / Launch 4 / Callout,
   each 66x44, two per row; the server got "ship 1: move C1". **PASS** (second session): Ready, then Tide >
   report > turn 2 with a fresh 15:00 clock and Ready reset.
4. `botOffer` (peace): the offer card slides in from the left. Open Captains, then tap Pacts: the offer card shows
   (fixed 30 Nov). Tap Agree twice fast: `pacts` shows ONE new pact. Result: **half done** (30 Nov): Captains open,
   then Pacts: the ledger closed and the offer card showed ("A call for help") = PASS. Double tap on Agree (80 ms):
   **FAILED first**: the second tap agreed to the NEXT offer, whose card opened under the finger (two pacts). Fixed
   (`af4faff`, AnswerGuard.card: the next card waits 0.6 s, a new card ignores taps for 0.6 s). **Re-test PASS**:
   one pact; the next offer opened about 1 s later and stayed unanswered.
5. `DevTutorial = "on"`, start a new match: the lessons and the brass ring on harbor / island / Ready; `botOffer`
   gives the trust lesson with the ring on Agree. Close the offer card (tap Pacts): the ring moves to the Pacts seal.
   Result: **PASS** (30 Nov): lessons 1-5 in order, ring on harbor / island / exactly on Ready; trust ring on Agree,
   then on the Pacts seal when the card closed.
6. Open Captains, let the match end (`skipPhase` until over, or `startMatch` again): in the next match the coach
   still shows (fixed 30 Nov). Result: **PASS**: the match ended with the ledger open; the next match (`"replay"`)
   showed lesson 1.
7. `DevPhoneFirst = "off"` mid-match: the old HUD comes straight back. Back `"on"` while an offer is up: only one
   offer card. Result: **PASS**: off = Clock, Mine, Captains, Hint, Ready and its own offer card; on = the phone card
   only.
8. Repeat steps 2-4 on 667x315 (the log's top folds to one line while orders are open). Result: **PASS**: "T 1/12"
   header 34 tall; 4 orders + hint, then 5 orders without the hint; all 66x44; nothing off screen.
9. No device (PC size) with `DevPhoneFirst = "on"`: the PC HUD is unchanged. Result: **PASS** (1782x812: PC HUD,
   phone HUD off).
10. `runTests`: everything passes. Output window: no red errors. Result: **PASS**: 65/65; Output only the usual
    notes (no DataStores in Studio, pass ids not set, one old avatar asset warning). Again 1 Dec on the second
    laptop (a fresh place from `rojo build` + BuildWorld, `main` with PRs #7-#11): **94/94** in Studio.

## The private test copy (for tests 2, 3, 6.3 and 7)
Jakub said yes (30 Nov). The code side is done (`67ea1d3`): the Dev* switches also work in a place whose Workspace
has the attribute `TestBuild = true`, and that place shows a small "TEST BUILD · not the real game" tag. The real
game's place never gets that attribute.
**1 Dec: not published yet.** The Creator Dashboard (Eur0ni and the ZAZR group) has no Tidewright experience at all.
`Tidewright-PhoneTest.rbxl` is only on the main laptop; on the second laptop it can be made from a fresh
`Tidewright.rbxl` (step 2).
1. **The file:** `Tidewright-PhoneTest.rbxl` in the Tidewright folder (a copy of `Tidewright.rbxl`; git-ignored).
   Never publish `Tidewright.rbxl` itself for this.
2. **Make it (Claude, needs Studio):** open the copy, connect Rojo 34880 and Accept (so it has the latest code). In
   the command bar (Edit mode), set `workspace:SetAttribute(...)` for `"TestBuild", true`, `"DevPhoneFirst", "on"`,
   `"DevTutorial", "on"` and `"DevShipArt", "v2"`. Then File > Save.
3. **Publish it (Jakub only):** in that Studio window, File > Publish to Roblox As... > **Create new experience**,
   name "Tidewright Phone Test", owner your account. New experiences start **private**: leave it that way. Then Home
   > Game Settings > Basic Info > Devices: Phone and Tablet ticked. Never publish over the real game.
4. **Join on the phone:** Creations page > Tidewright Phone Test > Play (only you can join a private experience).
   The "TEST BUILD" tag at the top proves you're in the right place.
5. For test 7's v1 comparison: in the copy set `"DevShipArt", "v1"`, save, File > Publish to Roblox (same place),
   test, then set it back to `"v2"`.

## 2. Real phone: speed and touch
Run in the private test copy (above): Layout B, the coach and Ship V2 are on there.
1. Join on the phone, play two full turns with a 6-captain match. Every button hits on the first tap; nothing is
   under a thumb, the notch or the home bar; text reads at arm's length. Result:
2. Speed: type `/console` in chat (Developer Console) > Memory, and watch the FPS during a Tide. Write down FPS and
   client memory. Result:

## 3. Safe areas
1. Studio Device: a notched phone (the newest iPhone preset), landscape left and then landscape right, with Layout B
   on: nothing under the notch or the home bar; the log's header doesn't touch Roblox's top-bar icons. Result:
2. On the real phone (test 2): the same check, with chat opened and closed. Result:

## 4. Two players: "Orders sealed, waiting"
1. Test tab > Clients and Servers > 2 players > Start. Both sit at the Harbormaster's table (lobby) for one match.
2. Player 1 gives an order and presses Ready: their HUD shows Ready ✓ (green) and "Orders sealed. Tap Ready to change
   them." The turn waits for Player 2 (no Tide yet). Result:
3. Player 1 taps Ready again: back to not ready. Then both Ready: the Tide plays. Result:
4. Repeat with `DevPhoneFirst = "on"` set from the server window. Result:

## 5. Rejoin with two clients (PR #7 + review PR #9)
PR #7 and #9 are merged into `main` (1 Dec), so this runs on `main`; no test branch is needed any more.
1. On `main` with Rojo serving (port 34880) and connected in Studio.
2. Clients and Servers, 2 players, one match. Close Player 2's window during the orders phase: their seat says
   "(AI)", and the AI plays it. Result:
3. In the server window, add a player again. If it comes back as Player 2 (the same UserId), their seat, ships,
   islands, coin and pacts come back and they are "not ready". If Studio gives a new UserId, this step needs the
   private test copy and a real account. Result:
4. Close Player 2 during a Tide, rejoin during the next orders phase. Result:

## 6. Tutorial: first match only
Studio can't save (no DataStores for an unpublished place), so only one session can be tested here:
1. `DevTutorial = "on"`, match 1: finish all five lessons and the trust card. Match 2 (same Play session): no coach.
   Result: **PASS** (30 Nov): TipsSeen got coach_harbor ... coach_result, then coach_trust; the next match showed no
   coach.
2. `D:Invoke("resetTips", p)`, then a new match: the coach is back from lesson 1. `DevTutorial = "replay"`: it
   replays every match. Result: **PASS**: both showed lesson 1.
3. Rejoin and real saving: only on the private test copy (test 2): finish lessons 1-3, leave, rejoin: it carries on
   at lesson 4 (in a Tide). Leave after finishing, rejoin: no coach. Result:

## 7. Ship V2 on a real phone
On the private test copy built with `ShipArt.DEFAULT = "v2"` (test 2):
1. A 6-captain match, all ships on the board, during the Tide: FPS and client memory (Developer Console), compared
   with the same match on v1. Result:
2. Zoom out fully and in fully: no popping or missing parts; the harbor ship at the quay looks right. Result:
3. Earlier Studio numbers to compare with: `Check when back/ship-v2-review/README.md`.

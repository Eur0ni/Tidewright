# Check when back (Tidewright, 28 Nov 2026)

Branch `jakub/onboarding-and-harbor-prototype`, draft PR #3 "WIP (Jakub's Claude): onboarding + Phase 3 prototype"
(https://github.com/Eur0ni/Tidewright/pull/3). Kept up to date during the day, so another session can carry on.

## Status
| Task | State |
|---|---|
| 1. Quick teaching | **done, playtested** (see below) |
| 2. Drawn icons | in progress: icons drawn (`art/icons/PactIcons.png`), not in the HUD yet |
| 3. Phase 3 prototype (Blender: island, ship, dock) | not started |
| 4. Sound | not started |

## 1. Quick teaching (done)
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
- **Playtested with the Studio MCP** (Tidewright place, Rojo on 34873): full matches vs 5 AI; every tip showed once
  in order (ready, coin, blocked, fort, fog, blockade; oath with `scenario oath`); 7 "Blocked" lines with the right
  numbers; nothing covers the clock or Ready (seen on screen and measured in code at 667x315, 844x390, 1280x720,
  1920x1080); Output: no errors (only the known "ids not set yet" and saving-off lines). Offline tests: 66 passed.

## Decisions I made
- **Tips are saved on the server** (a new `TipService`, a `TipsSeen` field in player data, a `TipSeen` remote).
  Roblox has no local storage, so "never show again" needs the server. Small and separate; listed below.
- **The report's numbers come from the rules engine**: a bounce event now carries `amount` (your strength) and
  `power` (what stopped you). The client can't work it out itself (it never sees other captains' supports).
  In a fog window `power` is never sent (it would count hidden ships); the leak audit checks it.
- **The goal banner shows every match, the tips once ever.** The goal is the one thing to always know.
- **Opening animations** (your rule: agreed in words; you were away, so I picked and wrote them down):
  tip card = slides in from the left edge like a note pinned to the chart; goal banner = unrolls sideways from the
  middle like a pennant; Rules card = unrolls downward from its top edge like a sea chart. Easy to change.
- **Placement:** goal banner bottom middle (under the clock it covered the captains list on narrow screens); tip card
  under the captains list; Rules button left of the coin plate, or under it when the top row is too narrow.
- **Wording for 9-15:** short sentences, no jargon ("Strength = 1 + supports" is the one formula, it's on the card).

## Shared files I changed (not only new files)
- `src/shared/Rules.luau` (Zrzy69's): bounce events get `amount` and `power`. Nothing else changes; all tests pass.
- `src/shared/Pacts.luau` (Zrzy69's): the Event type gets the `power` field (a comment on `amount`).
- `src/server/Match/View.luau` (Zrzy69's): passes `power` on clear turns only; the audit flags it in the fog.
- `src/shared/Remotes.luau` (shared): one new remote, `TipSeen`.
- `src/server/Data/DataTemplate.luau` (Zrzy69's): one new field, `TipsSeen = {}` (safe for old saves).
- `src/server/init.server.luau` (Zrzy69's): one line starting `TipService`.
- `src/client/Ui/MatchHud.luau`, `src/client/init.client.luau` (yours): the lobby line, the blocked text, the hint
  text from Strings, a wider lobby banner; starting the new modules.
New files: `src/shared/TipIds.luau`, `src/server/Tips/TipService.luau`, `src/server/Tests/Feedback.spec.luau`,
`src/client/Ui/Strings.luau`, `Tips.luau`, `RulesCard.luau`, `src/client/Match/HarborMarker.luau`, `art/icons/*`.

## Noticed, not changed
- **The bay is nearly black at the current dusk light** (ClockTime 17.7, exposure 0.5): in Studio the islands and
  the water barely show, only their name labels. That's the Phase 3 look; the prototype (task 3) is where to fix it.

## What to test first, and exactly how
(filled in at the end)

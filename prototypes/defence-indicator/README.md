# Defence indicator for forts (prototype, Q22 item 3)

**Status: a proposal, waiting for Jakub's answer.** Nothing here is in `src/`. "Put it in" moves it into the game.

## The question from the brief
At the widest board view (600 studs) the fort on a reef is only a few pixels, and the brief says not to make the fort
bigger. Can the island interface show the fort's +1 defence with a small, clear indicator?

## What the game shows today (checked in the dev build, 5 Dec)
- The fort model and its flag in the owner's colour. The flag colour follows every change of owner: checked in Studio
  Play on Low Reef (R1) for seat 1 orange, seat 4 green, seat 2 blue and no owner (pictures in
  `Media/q22-play/fort-flag/`).
- The island panel adds the word "fort" to its info line ("Reef · fort · pays 2 coin a turn"). That line is hidden
  as soon as a ship is selected or another captain's ship is there, because the hint takes its place.
- Nothing says **+1**, and nothing says whether the fort counts right now. By the rules (Rules `fortDef`,
  `Balance.FORT_DEFENCE = 1`, `FORT_EMPTY_DEFENDS = false`) the +1 only counts while one of the owner's ships started
  the turn on the island. A fort whose ship sailed away adds nothing, but looks exactly the same.

So the answer is: **not yet**. The word is easy to miss, and the most useful fact (does it count this turn?) is missing.

## The proposal: one small tag, used in two places
The tag: a small wood plate with a brass edge and the darker lip under it (the HUD's own depth recipe), the tower
icon (Ui/Icons "tower") and **+1** in cream. 44 x 24 points, about the size of the word "Reef".

1. **On the board, over the fort, only when the fort counts** (fort + the owner's ship there). It stays 44 x 24 at
   every zoom, so it can be read at 600 studs where the fort is a few pixels. A fort that does not count shows no tag
   on the board, so the board only shows what changes a move.
2. **In the island panel, at the right of the title, for every fort.** Counting: +1 with the brass edge. Not
   counting: the same tag in grey with **+0**. The panel is where a player looks before choosing a move.

Opening and closing (agreed in words first, per Jakub's rule): the tag grows from 60 % to full size with a small
overshoot in 0.2 s when it appears (a fort is built, or its ship comes back at the tide), and fades out in 0.15 s.

Not changed: the fort's size, its fixed building spot, the rule, the panel's buttons. It sends nothing to the server.

## The pictures (Studio Play, PC window, 5 Dec)
The "Help into a fort" scenario: seat 3 (Captain Fenn) holds Old Light (G1) with a fort and a ship, so its fort counts.
- `board-and-panel.jpg`: the board at 600, 300 and 140 studs; the panel for Old Light (+1); the panel for Bellwether
  (G3) shown as a fort without its ship (+0; a demo switch, because the scenario has no such fort).
- `board-tag-zoom.jpg`: the board tag up close. It reads at all three distances, also at 600 studs where the fort
  itself is a smudge.
- `panel-tag-zoom.jpg`: the panel tag. It works, but at this PC size it is small next to the 26-point title: the real
  version should grow with the panel (MatchHud's px() scale), about 1.3x.

Not checked yet: the phone (667 x 315) and TV sizes, and a controller. That comes with "put it in".

## How to look at it again
1. In the dev place (Edit mode), add `DefencePreview.client.luau` as a LocalScript named DefencePreview in
   StarterPlayer > StarterPlayerScripts (the MCP: fetch it from a local file server and set Source).
2. Play, then in the server: `game.ServerStorage.DevTools:Invoke("scenario", nil, "helpfort")`.
3. Workspace attributes: `DefenceDemoSelect = "G1"` selects Old Light; `DefenceDemoIdle = "G3"` shows Bellwether as a
   fort without its ship.
4. Remove the LocalScript before saving the place.

## If Jakub says "put it in"
- Board tags: a small client module next to `Match/IslandArt` (it already repaints forts on every board change).
- Panel tag: in `Ui/MatchHud` `refreshPanel`, beside `panelTitle`; phones use the same size (it is 24 points high,
  above the 14-point minimum).
- Both read the rule from `Balance.FORT_DEFENCE` / `FORT_EMPTY_DEFENDS`; no server change is needed.

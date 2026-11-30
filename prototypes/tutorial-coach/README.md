# First-match coach (PROTOTYPE, not on for players)

A first take on docs/DESIGN.md 6 "Onboarding": it teaches through the real first turn, one short card at a time, and
moves on when the player does the thing. It never gives orders or changes a rule: the match is an ordinary one.

## Switch
Studio only: Workspace attribute `DevTutorial` = `"on"` (live). Code: `src/client/Ui/Coach.luau` (+ one line in
`init.client.luau`; `Ui/Tips` holds its once-ever tips while a coach card is up, so only one teaching card shows).

## The lessons (all checked in a playtest, 30 Nov; pictures in `shots/`)
1. **Your harbor**: "Saltmere, the island with the gold ring, is yours. It pays 3 coin every turn. Tap it."
   Done when the harbor is tapped.
2. **Give an order**: "Your ship is moored there. The glowing islands are one sea lane away: tap one."
   Done when a move order is given.
3. **Press Ready**: "Orders are secret. When every captain is ready, all ships move at once."
4. **The Tide**: shown while the ships sail.
5. **What happened**: what really happened to your ship, read during the Tide: "You took Gull Cove. It pays you
   every turn..." or "Your ship was blocked. Equal strength stops both ships...". Got it.
6. **Trust**, whenever the first offer is up after the lessons: a peace offer (3 turns, +1 coin each, an Oathbreaker
   loses 1 from their score and AI captains stop trusting them) or a call for help (two ships beat one, keep your word).

Card place: top middle (PC), under the clock (phone), below an offer card while one is up; sized to its words.

## Not decided (for Jakub)
- When it runs for real: the first match of a new player only (a saved flag like TipsSeen), and whether that first
  match should be the guided 6-turn match against 2 Easy AI captains from DESIGN 6 (Easy AI doesn't exist yet).
- An opening animation for the card (now a short slide and fade-in; each menu gets its own, agreed in words first).
- Not checked on a phone yet (the card is narrower there; the slim phone HUD prototype makes room).
- Analytics funnel steps for each lesson (Analytics' onboarding list: only add at the end, never reorder).

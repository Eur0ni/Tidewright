# Tidewright Phase 2: pacts, Oathbreaker, forts, blockade, fog turns, talk

Status: **being built** (2026-11-26; Jakub said "continue" while away, so the spec's small choices are Claude's, listed
for him in the report). Cut for now: AI personalities (6.9) and private pair channels (5.2, Roblox's `/whisper` stays). Branch `gameplay/pacts`, on top of Phase 1
(`src/shared/Rules.luau`, `src/server/Match/MatchService.luau`, `BotCaptain.luau`, `src/client/Match/*`,
`src/client/Ui/MatchHud.luau`). Section 10.4 lists the changes to `docs/DESIGN.md`, so they can go in as one commit
once this is approved.

Deadline: a playable Phase 2 for the Incubator video, Fri 5 Dec 2026. The build is about 3 days (Thu 27 to Sat 29 Nov).
Sun 30 Nov to Thu 4 Dec is buffer and the feel test.

---

## Why these choices

**The base is Design 3 (engineer).** It scored highest across the three judges: fun 5.5 + integrity 8 + feasibility 7 =
20.5, against Design 2 at 8 + 5 + 6 = 19 and Design 1 at 6 + 7 + 4 = 17. Its skeleton stays: one allowlist payload
builder plus an audit, the visibility check made before `Rules.checkOrder`, help switched off in fog, a `Rules -> Pacts`
module graph with no cycle, strict remote validators, `fuzzRemotes`, delayed bot actions that re-check the match, and a
build order that is playable without fog at the end of day 2.

| Idea | From | Why |
|---|---|---|
| Allowlist `View.payload`, `View.audit` on every fog phase, the visibility check before `checkOrder`, `HELP_IN_FOG = false`, `int()`/`islandId()`, `fuzzRemotes`, re-checking delayed closures, the per-turn invariant test, the same-seed replay | D3 | Strongest integrity design (integrity judge 8/10) |
| Day-2 checkpoint "playable Phase 2 without fog"; fog as a one-line switch | D3 | Keeps the 5 Dec video safe |
| Talk built on Roblox's checked rules: pact cards are game actions; no custom chat wheel; pair channels only on request | D3 (+ D2 for the on-request shape) | Preset rules checked on create.roblox.com today (5.3) |
| 64 px buttons (46 pt on a small phone); drawn world-material icons instead of emoji | D3 | Rulebook: tap targets and the "AI slop" check |
| Staged concept budget: pacts on turn 1, forts on turn 3, "Fog next turn" on turn 3, fog and blockade on turn 4 | D2 | A new player meets one new thing per turn |
| One peace card: always 3 turns, renewable in its last turn, +1 coin each a turn (the trade route is folded into peace) | D2 | One card instead of six near-identical ones. Letting a peace run out is the honest exit, so no notice rule is needed |
| "Ask Marrow for help" right after you order a move; accepting fills in the helper's support order | D2 (+ D3) | Two taps. Keeping your word is the default |
| The server refuses a breaking order without `confirm = true`; D2's card text ("even if it bounces") | D2 + D3 | Nobody breaks a pact by accident |
| On accept, both sides' conflicting pending orders are reset to hold, with a Notify line | D2 + D3 | No accidental stab on the turn a pact is signed |
| Fog is keyed to the board's turn (`isFogTurn(board.turn) and not over`), not to the phase name | D2 | No phase can slip past the filter |
| Fairness rule: in fog you always see every ship that could hit your islands | D2 | Fog hides chances, not threats |
| AI voice: offers 6-20 s into orders, replies after 1.5-4 s, one card at a time, victim and breaker lines | D2 | Feels like people, without spam |
| `scenario helpfort` DevTools board | D2 | A 60-second video and a fixed proof that pacts change who wins |
| Support of another captain's ship names a place (`to`) | D1 | Closes D2's "accept, then redirect the move" exploit |
| A support into your partner's island breaks the peace | D1 | Closes the "my partner helped take my island and isn't marked" hole |
| Pushes never land on a partner's island or on another captain's fort | D1 | Closes free captures of a partner's island by a push |
| Fort check on the first verdict line (`strength <= f -> fail`) | D1 | Settles rings with no extra loop |
| Score = islands - broken pacts, with an over screen that shows the count line by line | D1 | A break has a real cost against humans too |
| Fog hides **ships only**: flags, forts, coin, ship counts and pacts always show | D1 | One simple mental model, and no stale-board bugs |
| Fog Tide feel: ships fade at their berth, fade back in before the moves, mist discs, this client's Atmosphere only | D1 + D2 | Gives no direction away |
| Gang-up line against a runaway leader; all-in betrayals; AI lines never state board facts | D1 | Drama with clear reasons |
| Causal metrics (seat-split A/B, a noise baseline) instead of "winner differs" | D1 + D3, judges | "Winner differs" measures noise: in the probe, one extra dice roll alone changes 33% of winners |
| **Re-read `state.board` at the lock** | judges (all three designs missed it) | Otherwise pacts accepted during orders are never judged and then erased |
| Blockade events name the blockader's island, so the fog filter covers them | judges | Closes a hidden-ship leak present in all three designs |
| The bay-tap entry point for captain actions | judges | A 28 px captains row is 20 pt on a phone, too small to tap |
| Three balance changes that **none** of the designs had, from a probe (below) | this synthesis | Forts everywhere froze the bay; blockade never fired; peace made the bay passive |

**Cut from all three, and why.** The grudge +1 strength bonus: it isn't visible where the fight happens, and stacked
with the -1 penalty humans would never stab. Notice: the fixed 3-turn peace already has an honest exit. A separate trade
route: it is now folded into peace. Auto-keep: fill-in on accept replaces it. Stacked promises, ship-id tokens, stale
owner snapshots, shared fog sight, fort sight, help in fog, three bot levels (Normal only; Easy comes in Phase 4), AI
reactions to quick lines, and D1's `lock` phase: the race it guards against does not exist, and the fog rule no longer
depends on the phase.

### The balance probe behind the numbers
The judges' scratch probe showed that forts on every island froze the bay (late captures fell from 5.6 to 1.3), that
peace with 2 partners per AI killed it (8 captures a match), and that D1's blockade rule fired 0.2-0.5 times a match.
So this synthesis extended that probe. It is a patched copy of Rules and BotCaptain in the scratchpad, not in the repo
(`...\scratchpad\synth\Synth.spec.luau`, run with `node pack.js`). The patched copy has forts, 3-turn peace with
renewal, help promises between captains, blockade (no pay, no launch, no fort), the gang-up on the leader, AI betrayals
and the -1 final count. **200 seeds** per variant:

| Measure, per match | Phase 1 | Forts on every island, no pacts (judges, 40 seeds) | **This spec** | This spec, diplomacy off |
|---|---:|---:|---:|---:|
| Captures (turns 7-12) | 18.6 (5.6) | 14.1 (1.2) | **16.0 (6.2)** | 16.1 (3.3) |
| Launches / pushed + sunk | 12.3 / 7.6 | 9.8 / 4.0 | 10.0 / 4.6 | 10.2 / 5.0 |
| Forts built / razed | 0 | 20.6 / 0.3 | 15.8 / 0.5 | 15.3 / 0.3 |
| Effective blockades | 0 | 0 | 41 | 62 |
| Median end coin per seat (90th percentile) | 63 (87) | 33 (48) | **32 (47)** | 22 (32) |
| Peace made / renewed / pairs at peace per turn | - | - | 6.7 / 2.7 / 2.2 | - |
| Breaks / matches with at least one break | - | - | 0.5 / 52% | - |
| Help promises kept / kept rate / helped attacks that won | - | - | 1.8 / 90% / 1.7 | - |
| Turn-8 leader wins (noise: about ±5 points) | 75% | 65% | 63% | 65% |
| Pact-using seats win (4 seat splits, 800 matches, 50% = no effect) | - | - | **57%** | - |

The three changes that made the difference:
1. **A fort only counts while one of its owner's ships started the turn there** (`FORT_EMPTY_DEFENDS = false`), and the
   AI only forts islands where its ship stays. Coin is still soaked up, and late captures stay as lively as in Phase 1.
2. **The AI blockades with every ship it leaves on hold** next to another captain's island. A blockading ship defends
   exactly like a holding one, so this costs the AI nothing. Blockades become the second coin sink.
3. **AI peace is rarer.** An AI keeps at most one peace, proposes with 0.35 a turn only when it touches 2+ captains, and
   renews with 0.4. With up to 2 peaces each (as in D2 and D3), captures fell to 8.3.

The probe is an approximation (section 11, risk 1). Day 1 re-measures everything with the real code and tunes only
`Balance.AI` once.

---

## 0. What a player learns, and when (the "Rules of the bay" card)

Each rule is one sentence. It is shown the first time it matters, and the card collects them all.

| First seen | Rule | The sentence |
|---|---|---|
| Turn 1 (an AI may offer it) | Peace | "Peace lasts 3 turns: neither of you sails into, blockades or helps an attack on the other's islands, and you each get +1 coin a turn." |
| Turn 1-2 | Help | "Ask a captain to support your move. If they agree, their ship's order is set for them; a promise not kept is a broken pact." |
| First break | Oathbreaker | "Break a pact and you're marked for the match: your score is your islands minus your broken pacts." |
| Turn 3 (the button appears) | Fort | "A fort adds 1 to your ship defending that island. It costs 6, plus 3 for each fort you already have, and burns if the island is taken." |
| Turn 3 (clock subtitle) | Fog next turn | "Fog next turn: you'll only see ships next to your islands." |
| Turn 4 | Fog | "On turns 4 and 8 you only see ships next to your islands. Flags, forts, coin and ship counts always show." |
| Turn 4 (only next to an enemy island) | Blockade | "A ship can blockade a neighbouring island of another captain: it pays nothing and launches nothing this turn, unless someone attacks the blockading ship." |
| Supporting another captain's ship | Support place | "To support another captain's ship, pick the island it is going to." |

Why this creates Diplomacy-style tension:
- Orders are simultaneous, and pacts are judged from orders. So every pact is a bet on what the other captain types this
  turn.
- One break covers every attack on that partner in that turn ("if you stab, stab big"): a real all-in decision.
- A held fort needs strength 3 to crack. That is usually your own support plus an ally's promise, so pacts decide the
  big fights.
- The -1 makes even a last-turn stab cost something. It only pays if it gains 2+ islands or stops the leader.
- Fog turns remove the help card. You have to trust a peace you can't check.

---

## 1. Rules engine changes

### 1.1 Files and module graph (all pure: no Instances, no services, no clock)
| File | Status | Contents |
|---|---|---|
| `src/shared/Rules.luau` | changed (528 -> about 760 lines) | Board fields, support `to`, blockade, forts, pushes, raze, builds, income and trade, score and standings, `addPact`. Calls `Pacts.judge` / `Pacts.expire` inside `resolve` |
| `src/shared/Pacts.luau` | new (about 260) | Pact types, `checkPeace`, `checkHelp`, `insert`, `hostile`, `keeps`, `judge`, `expire`, `newBreach`, `helperShip`, `helpCandidates`, `partners`, `admit` |
| `src/server/Match/View.luau` | new (about 220) | Fog sight, **the only client payload builder** (allowlist), the event filter, `botBoard`, `audit`, `FOG_TURNS` validation |
| `src/server/Match/BotDiplomat.luau` | new (about 220) | AI offers, answers, betrayals, target bonuses, leader and gang-up |
| `src/shared/Config/Lines.luau` | new (about 60) | Fixed AI lines and the 5 callout presets |

Graph: `Rules -> Pacts -> {Map, Balance}`. Pacts never requires Rules. It needs no `checkOrder`: it is only given
orders that step 1 of `resolve` (or the server) has already validated, and it checks adjacency with `Map` itself. This
fixes D1's require cycle with no injection. `Rules.addPact(board, offer)` = `Pacts.insert(Rules.copy(board), offer)`: the
only way a pact enters a board outside `resolve`. The client requires `Rules` and `Pacts` (for previews and the confirm
card). Neither holds secrets.

### 1.2 Types
```lua
-- Pacts.luau
export type Pact = {
	id: number,
	kind: string, -- "peace" | "help"
	a: number, -- peace: the lower seat; help: the asker (whose ship moves)
	b: number, -- peace: the higher seat; help: the helper
	from: number, -- first turn it covers (the turn it was agreed)
	untilTurn: number, -- last turn it covers, inclusive (help: = from)
	ship: number?, -- help: the asker's ship
	island: string?, -- help: the island that ship sails to
}
export type Break = { turn: number, breaker: number, victim: number, what: string } -- what = "peace" | "help"
export type Offer = { id: number, kind: string, from: number, to: number, turn: number, ship: number?, island: string? }

-- Rules.luau: new Board fields (Phase 1 fields unchanged)
export type Board = {
	turn: number, seats: number, owners: { [string]: number }, ships: { [number]: Ship }, nextShip: number,
	coin: { number }, over: boolean, winner: number,
	forts: { [string]: boolean }, -- island -> has a fort (it belongs to whoever owns the island)
	pacts: { Pacts.Pact }, -- active pacts, sorted by id
	nextPact: number,
	breaks: { Pacts.Break }, -- every broken pact this match, in order (public record)
}
export type Order = {
	kind: string, -- "move" | "hold" | "support" | "blockade"
	to: string?, -- move / blockade: the island; support: where the helped ship goes or stays (see 1.3)
	ship: number?, -- support: the ship being helped
}
export type Orders = {
	moves: { [number]: Order },
	builds: { [number]: { string } }, -- seat -> islands to launch a ship at (unchanged)
	forts: { [number]: { string } }?, -- seat -> islands to build a fort on, in order (nil = none)
}
-- Event gains: pact: number?, what: string? ("peace" | "help")
```
- `newBoard`: `forts = {}`, `pacts = {}`, `nextPact = 1`, `breaks = {}`.
- `copyBoard`: clones `forts`, copies every pact and break table, keeps `nextPact`. `resolve` stays non-mutating (a test
  checks it, new fields included).
- Derived and never stored: `Rules.breaksBy(board, seat)` = the number of `breaks` entries with `breaker == seat`;
  "Oathbreaker" = `breaksBy > 0`; "wronged" (AI memory) = an entry with `victim == me`. Everything the AI remembers lives
  on the board, so it is deterministic, replays offline, and survives a seat takeover.
- `Rules.toWire` / `fromWire` stay the **full** serializer, for tests and DevTools. `forts` becomes a sorted island list;
  `pacts` and `breaks` are arrays. `fromWire` defaults any missing new field. **The server never sends `Rules.toWire`
  to a client**: only `View.payload` builds client data (4.3).

The Phase 1 invariant everything leans on (checked after every turn of every bot match, 9.3): **at the start of every
turn, every ship stands on an island its owner owns.** It holds because captures (step 8) give each ship the island it
ends on, launches only happen on your own islands, and pushes only land on islands that step 8 then captures.

### 1.3 Validation and query functions
`Rules.checkOrder(board, seat, shipId, order)`: Phase 1 behaviour, plus:
- **support** (changed):
  - The target ship exists and is not this ship (Phase 1).
  - If `order.to` is given: it is a real island, `to ~= ship.at`, `Map.adjacent(ship.at, to)`, and
    (`to == target.at` or `Map.adjacent(target.at, to)`). Otherwise: "Can't help there".
  - If `order.to` is nil: allowed only when `target.owner == seat`. Your own ship works as in Phase 1: the place follows
    its order, one tap.
  - Another captain's ship without `to`: `false, "Pick where that ship is going"`.
  - The Phase 1 reach rule still applies.
- **blockade** (new): `Balance.BLOCKADE` is on and `board.turn >= BLOCKADE_FROM_TURN` ("No blockades yet");
  `to` is a real island and `Map.adjacent(ship.at, to)` ("Blockade an island next to your ship");
  `board.owners[to]` is neither 0 nor `seat` ("Blockade another captain's island").

New functions:
```lua
Rules.fortsOwned(board, seat): number -- forts on islands this seat owns
Rules.fortCost(board, seat, k: number): number -- FORT_COST + FORT_STEP * (fortsOwned + k); k = forts already planned this turn
Rules.planCost(board, seat, shipCount: number, forts: { string }): number
	-- SHIP_COST * shipCount + sum of fortCost(board, seat, k) for k = 0 .. #forts - 1
Rules.checkBuild(board, seat, island, planned, plannedForts: { string }?): (boolean, string?)
	-- Phase 1 checks; the coin line becomes planCost(board, seat, #planned + 1, plannedForts or {}) <= coin
Rules.checkFort(board, seat, island, plannedForts: { string }, plannedShips: { string }): (boolean, string?)
	-- not over; turn >= FORT_FROM_TURN ("Forts from turn 3"); a real island; owners[island] == seat ("Not your island");
	-- no fort there ("Already has a fort"); not already planned; planCost(#plannedShips, plannedForts + island) <= coin
	-- ("A fort costs N coin", N = fortCost(board, seat, #plannedForts))
Rules.breaksBy(board, seat): number
Rules.score(board, seat): number -- islandCount - BREAK_PENALTY * breaksBy
Rules.standings(board): { number } -- CHANGED: score, then coin, then ships, then the lower seat
Rules.addPact(board, offer): Board -- a copy with the pact added (asserts Pacts.checkPeace / checkHelp)
```
Coin never drops between planning and resolution. Income comes last; razed forts only make the next fort cheaper; you
never gain a fort by capture, because capture burns it. So a plan that was affordable stays affordable at resolve
(ships are paid first).

The standings change from "islands" to "score" is one word. With no breaks, score = islands, so the Phase 1 tests
"eleven islands win at once" and "after the last turn the most islands win" pass unchanged.

### 1.4 `Rules.resolve`: the exact steps, in order
`t = b.turn`; `start = table.clone(b.owners)` (owners at the start of the turn). A **standing peace** is a peace with
`from <= t <= untilTurn` that is still in `b.pacts`. **New** and **changed** steps are marked.

0. `assert(not board.over)`; `b = copyBoard(board)`; `events = {}`; `ids = sorted ship ids`.
1. **Orders.** Every ship's order goes through `checkOrder` (now covering blockade and support `to`). Invalid or
   missing orders hold.
2. **Pact verdicts (new, `Pacts.judge(b, order, start, events)`)**, in pact-id order, judged **only from the step-1
   orders and `start`**, never from results:
   - **Peace (a, b), standing:** side x breaks it if any ship of x has an order for which
     `Pacts.hostile(b, start, ship, order) == other side`. `hostile` returns:
     - for a `move` or `blockade`: `start[o.to]` when it is neither 0 nor `ship.owner`;
     - for a `support` of **another** captain's ship with `o.to`: `start[o.to]` when it is neither 0, `ship.owner`, nor
       the helped ship's owner;
     - otherwise nil (holds, supports of your own ships: your own ship's move is judged by itself).
     Both sides can break the same peace in one turn (two entries, both marked). The first offending order (by ship id)
     gives the event its `island`.
   - **Help (asker a, helper b, ship s, island X), with `from == t`:** it is **void** (no event, nobody marked) if ship
     s is gone, isn't a's, or its order isn't `move` with `to == X`. Otherwise it is **kept** if some ship of b has an
     order with `Pacts.keeps(order, pact)`: `kind == "support"`, `ship == s` and `to == X`. A cut support still counts
     as kept, and so does a failed attack. Otherwise it is **broken by b**.
   - On a break: append `{turn = t, breaker, victim, what}` to `b.breaks`; record
     `{kind = "broken", seat = breaker, by = victim, pact = id, what, island}`; remove the pact. A kept help records
     `{kind = "kept", seat = b, by = a, pact = id, what = "help", island = X}`. These events come first in the list.
3. **Supports (changed).** As in Phase 1 (place = the helped ship's move target, or its island if it stays; a blockade
   counts as staying). New: if `o.to` is set and `place ~= o.to`, the support doesn't apply. Named places from step 2
   are already judged, whether or not they apply.
4. **Cuts (changed).** Support cuts are unchanged. **Blockade cut (new):** any `move` order by another seat into the
   blockader's island cuts the blockade. This includes a move from the blockaded island itself, and it doesn't matter
   whether that move wins or bounces. Record `{kind = "cut", ship, seat, island}` and mark `blockadeCut[id]`.
5. **Moves (changed verdict, same loop and ring rule).** The fort value, using Phase 1's `occupant` table (the ship
   that started the turn on each island):
   ```lua
   local function fortDef(to: string, mover: Ship): number
   	local owner = start[to]
   	if not b.forts[to] or owner == 0 or owner == mover.owner then return 0 end
   	if not Balance.FORT_EMPTY_DEFENDS and not occupant[to] then return 0 end -- occupant = who started there (Phase 1 table)
   	return Balance.FORT_DEFENCE
   end
   -- in the existing `while progress` loop:
   local f = fortDef(to, ship)
   if strength <= strongestOther(to, id) or strength <= f then verdict = "fail" -- forts stop weak moves, rings included
   elseif not occ then verdict = "ok"
   elseif not moveTo[occ] then -- the ship there stays (hold, support, blockade)
   	verdict = if own then "fail" elseif strength > holdStrength(occ) + f then "ok" else "fail"
   elseif moveTo[occ] == ship.at then -- head to head
   	verdict = if own then "fail" elseif strength > moveStrength(occ) + f then "ok" else "fail"
   elseif status[occ] == "ok" then verdict = "ok" -- it left; the first line already beat the fort
   elseif status[occ] == "fail" then
   	verdict = if own then "fail" elseif strength > 1 + f then "ok" else "fail"
   end
   ```
   `f` depends only on the start of the turn, never on other ships' status. So the first pass decides every
   fort-blocked move, and the Phase 1 "a ring all goes" fallback is untouched and stays correct. With no forts, `f = 0`
   and the verdicts are exactly Phase 1's, so the 22 old tests pass unchanged. A move that fails because of the fort is
   a normal bounce (`bounced[to] = true`, `bounce` event). Because `f` is read from the start of the turn, a fort still
   defends on the turn its ship sails out.
6. **Move and bounce events, new positions** (unchanged).
7. **Pushes (changed).** The candidate filter adds two exclusions. An island owned by a seat that has a standing peace
   with the pushed ship's owner (peaces as they stand after step 2). An island with a fort that another seat owns.
   Ranking is unchanged (own 0, nobody's 1, anyone else's 2). With no candidate the ship sinks. A push never breaks a
   pact.
8. **Captures (changed).** As in Phase 1. If the captured island had a fort: `b.forts[island] = nil` and
   `{kind = "razed", island, seat = taker, by = old owner}`.
9. **Blockades (new).** For each blockade order (ships in id order) that isn't cut and whose target is now owned (after
   step 8) by a seat other than 0 and the blockader: `blockaded[to] = true` (the first one counts; more change nothing).
   Record `{kind = "blockade", ship, seat = blockader, from = ship.at, island = to, by = owner, amount = island income}`.
   An uncut blockader was never attacked, so it was never dislodged.
10. **Launches (changed).** As in Phase 1, but blockaded islands launch nothing. Ships are paid before forts.
11. **Forts (new).** For seat 1..n, in each seat's list order: `turn >= FORT_FROM_TURN`, the seat owns the island
    (after step 8), it isn't blockaded, it has no fort, and `coin >= fortCost(b, seat, 0)` (forts built a moment ago
    count as owned). Then pay, set `b.forts[island] = true`, and record `{kind = "fort", seat, island, amount = cost}`.
    A fort that can't be built costs nothing. A new fort defends from the next turn.
12. **Income (changed).** Every island that isn't blockaded pays its owner (`income` event: the amount actually paid,
    only if above 0). Then **trade:** every standing peace (not broken in step 2, including one that ends this turn)
    pays `TRADE_COIN` to each side, with one `{kind = "trade", seat, by = partner, amount}` event per side.
13. **Expiry (new, `Pacts.expire`).** A peace with `untilTurn <= t` is removed with
    `{kind = "expired", seat = a, by = b, pact = id, what = "peace"}`. Help pacts with `from == t` are removed silently;
    their kept or broken events were already recorded.
14. **Win (changed).** `standings = Rules.standings(b)`. If `score(standings[1]) >= WIN_ISLANDS`, or `t >= MAX_TURNS`,
    then `over = true`, `winner = standings[1]`, and a `win` event. Otherwise `turn += 1`. There is one number
    everywhere: the score. An Oathbreaker with 11 islands and 1 break has score 10, so it doesn't win yet.

### 1.5 How each new rule meets the Phase 1 rules
| | Support | Cut | Bounce | Push / sink | Capture | Income / launch | Win |
|---|---|---|---|---|---|---|---|
| **Support `to`** | Applies only if the helped ship's order matches the place | Unchanged | A support of a move that bounces still applied (it simply lost) | Unchanged | Unchanged | - | - |
| **Blockade** | The blockading ship can get hold supports | Any foreign move into its island cuts it, even from the blockaded island | It defends exactly like a hold | If beaten, it is pushed or sinks (it was attacked, so it was cut first) | The blockaded island can still be captured | That island pays nothing, launches nothing and gets no fort this turn | - |
| **Fort** | Stacks: a supported hold on a fort island = 3 | - | A weak move into it bounces | Pushed ships never retreat onto another captain's fort | Capture burns it (`razed`) | Built at step 11; defends from the next turn | - |
| **Peace** | A support of another captain's ship named into your partner's island breaks it | Your move into a partner's island to cut a support **is** a break | A bounced attack on a partner still breaks it | Pushed ships never retreat onto a partner's island | Racing a partner for a neutral island is allowed (a bounce, no break) | +1 coin each at step 12 | - |
| **Help** | Kept by a support with the named ship and place | A cut support still counts as kept | Void if the asker's ship doesn't sail to X | - | - | - | - |
| **Oathbreaker** | - | - | - | - | - | - | Score = islands - broken pacts, for both the 11-island win and turn 12 |

### 1.6 Events (complete list)
| kind | Fields | When |
|---|---|---|
| move, bounce, pushed, sunk, capture, build, income, win | as in Phase 1 | as in Phase 1 |
| cut | `ship, seat, island` (also used for blockades) | step 4 |
| `broken` (new) | `seat` = breaker, `by` = victim, `pact`, `what`, `island` | step 2 |
| `kept` (new) | `seat` = helper, `by` = asker, `pact`, `what = "help"`, `island` | step 2 |
| `razed` (new) | `seat` = taker, `by` = old owner, `island` | step 8 |
| `blockade` (new) | `ship, seat, from, island, by, amount` | step 9 |
| `fort` (new) | `seat, island, amount` | step 11 |
| `trade` (new) | `seat, by, amount` (one per side) | step 12 |
| `expired` (new) | `seat = a, by = b, pact, what = "peace"` | step 13 |

---

## 2. Pacts

### 2.1 Kinds and numbers
| Kind | Who | Lasts | Gives | Limits |
|---|---|---|---|---|
| **Peace** | any two captains | the turn it is agreed plus the next 2 (`untilTurn = min(t + 2, MAX_TURNS)`). **Renewal:** offered and accepted in its last turn (`untilTurn == t`, `t < MAX_TURNS`), it sets `untilTurn = min(t + 3, MAX_TURNS)` on the same pact | Neither side may move into, blockade, or name a foreign support into the other's islands. +1 coin each a turn (`TRADE_COIN`) | at most `MAX_PEACE = 2` per captain at once (AI policy: 1, see 6.3) |
| **Help** | the asker's ship S will sail to X; one ship of the helper will support it | this turn only | the +1 comes from the support order itself | one help pact per asker ship per turn; never during a fog window (`HELP_IN_FOG = false`) |

The DESIGN's "support promise" is the help pact, asked by the captain who moves. The trade route is folded into peace
(10.4).

### 2.2 Offer flow (server state, `PactService`, orders phase only)
```
ProposePact -> checks (7.1) -> Offer{id, kind, from, to, turn, ship?, island?} in PactService.offers
   to a human: the card appears for them (payload.offers)  |  to an AI: answer after ANSWER_DELAY (re-checked when it fires)
AnswerPact(accept) -> recheck Pacts.checkPeace / checkHelp on the CURRENT board -> state.board = Rules.addPact(state.board, offer)
AnswerPact(decline) -> offer closed; that sender can't send that kind to that captain again this turn
Lock (orders phase ends) -> every open offer closes silently; the proposer of a human offer gets "Marrow didn't answer in time"
Becomes invalid -> closed (the asker's ship changed its move, a seat left, the peace limit was reached)
```
Side effects of accepting:
- **Peace:** both humans' pending orders that `Pacts.hostile` says attack the new partner are reset to hold. Each gets a
  Notify, e.g. "Peace made: your ship at Tar Rock now holds." Everyone gets the toast "Marrow and Red made peace."
  Analytics `First pact` fires for each human in it.
- **Renewal:** `untilTurn` is extended and both get a toast. A renewal doesn't count against `MAX_PEACE` (2.4).
- **Help:** the server picks the helper's ship with `Pacts.helperShip(board, helper, S, X, pending)`: the lowest-id
  ship of the helper with `at ~= X` and `Map.adjacent(at, X)`, preferring ships whose pending order is none or hold. For
  a **human** helper it sets `pending.moves[ship] = support {ship = S, to = X}`; the card said which ship and that its
  order changes. An **AI** helper reserves it at its plan (6.4). Any ship of the helper with that same support keeps
  the promise, so a human can later give the support to another ship with no break and no confirm. The help pact is
  private: only those two seats see it (4.3).
- **The asker changes ship S's move** after acceptance: no confirm is needed. The pact will be void at resolve, and the
  asker gets "Your help from Marrow is off: that ship no longer sails to Gull Cove." The helper's named support then
  doesn't apply, and that ship simply stays.
- A pact accepted during turn t's orders **counts for turn t's resolution**. MatchService **re-reads `state.board` at
  the lock** (7.2), otherwise the pact would be lost.

Limits (`Pacts.admit(open, offer, sentThisTurn, declined, now)`; pure, with the server clock passed in): one open offer
per pair (either direction); at most `OFFERS_PER_TURN = 3` sent per captain per turn; `OFFER_COOLDOWN = 10` s between
one captain's offers; no repeat of a declined kind to the same captain this turn; at most 2 open offers addressed to
one human at once (any further AI offers to that human are skipped that turn).

### 2.3 Exactly what breaks a pact (deterministic, from orders only)
| Pact | Broken by seat S when, judged on the turn's validated orders and start-of-turn owners... | Not a break |
|---|---|---|
| Peace (A, B) | S is A or B, and any ship of S orders a `move` into, a `blockade` of, or a `support` of a third captain's ship named into an island the other owned at the start of the turn, **even if it bounces or is cut** | Sailing for a free island the other also wants (a bounce); holding; supporting your partner; attacking a third captain; being pushed (pushes never land on partner islands); an invalid order (it became hold) |
| Help (A asks, B helps) | A's ship S orders `move` to X, and no ship of B orders `support {ship = S, to = X}` | S didn't sail to X (void); B's support was cut; the attack still failed |

Because of the invariant in 1.2, "an island the other owned at the start of the turn" includes every island where a
ship of theirs stands. The predicate is one shared function, `Pacts.hostile`. Resolve (step 2), the confirm card
(`Pacts.newBreach`) and the server's GiveOrder check all call it. A property test checks that the prediction agrees
with resolve (9.2).

### 2.4 `Pacts.checkPeace` and `Pacts.checkHelp`
`Pacts.checkPeace(board, from, to) -> (ok, reason, renewal: Pact?)`, in this order:
1. Not over; `to` is another seat in `1..seats` ("Pick another captain").
2. If a peace exists between them: allowed **only** as a renewal when `untilTurn == board.turn` and
   `board.turn < MAX_TURNS` (it returns that pact). A renewal skips the count checks. Otherwise "You're already at
   peace".
3. `peaceCount(from) < MAX_PEACE` ("You can have peace with 2 captains at a time").
4. `peaceCount(to) < MAX_PEACE` ("They already have peace with 2 captains").
5. No help pact this turn in which one of them promised help into the other's island ("You promised help against them
   this turn"). This keeps a fill-in support from ever turning into a break.

`Pacts.checkHelp(board, asker, shipId, island, helper) -> (ok, reason)`:
1. Not over, and the board's turn isn't a fog turn ("No help in the fog").
2. The ship exists and is the asker's; `island ~= ship.at` and `Map.adjacent(ship.at, island)`.
3. `helper ~= asker`, and `owners[island]` is neither `asker` ("That's your own island") nor `helper` ("They won't help
   take their own island").
4. `owners[island]` (if not 0) has no standing peace with `helper` ("They're at peace with that captain").
5. No help pact for this ship this turn yet ("That ship already asked for help").
6. `Pacts.helperShip(board, helper, shipId, island) ~= nil` ("No ship of theirs can reach"). This is safe: it is only
   ever called in clear turns, where every ship is public.

`Pacts.helpCandidates(board, asker, shipId, island)`: the seats passing `checkHelp`, sorted by seat. It feeds the "Ask
for help" button.

### 2.5 No accidental betrayal (deliberate betrayal stays possible)
1. **Confirm card.** The client runs `Pacts.newBreach(board, seat, pendingMoves, shipId, newOrder)` before sending. It
   returns the pact this one change would newly break: for a peace, `hostile(...) == partner`; for a help pact where I'm
   the helper, no remaining pending order of mine keeps it. If it returns a pact, the card asks before anything is sent.
2. **The server requires it.** GiveOrder recomputes `newBreach`. If it returns a pact and `confirm ~= true`, the order
   is refused ("That breaks your peace with Marrow"). A mis-tap can't break a pact.
3. **Accepting resets conflicts** (2.2). Signing a peace can't instantly make you an Oathbreaker.
4. The break only happens at the lock. Change the order back before the lock, and nothing was broken.

### 2.6 Oathbreaker effects
| Effect | Where | Number |
|---|---|---|
| Public mark (broken chain) on the captains list row and the over screen, for the whole match | `breaksBy(seat) > 0` | - |
| Score: islands minus broken pacts, for both the 11-island win and turn 12 | `Rules.score` | -1 per broken pact (`BREAK_PENALTY`) |
| The broken pact ends; other pacts with other captains stay | resolve step 2 | - |
| AI distrust: an AI declines all help from or to an Oathbreaker; it accepts peace from one with 0.2, and never from one who broke a pact with **it**; it never offers them peace | BotDiplomat | `PEACE_ACCEPT_OATH = 0.2` |
| AI revenge: the wronged AI targets the breaker's islands (+2), and an AI betraying goes all-in (+4) | BotDiplomat | `WRONGED_BONUS`, `BETRAY_BONUS` |
| No "pact kept" Silver (Phase 4); `PactsBroken += 1` from the events | Phase 4 | - |

The judges asked for a revenge window between humans. There is none beyond the -1. That is deliberate: the grudge +1
was cut because it was invisible in the fight and stacked too many costs on a stab (fun judge). The -1 is shown
everywhere the score is shown, so the cost is always visible.

### 2.7 Pure rules or server state
| Pure (on the Board or in pure modules, tested offline) | Server only (PactService, TalkService, MatchService) |
|---|---|
| Active pacts, `breaks`, forts; judge, keep, void; trade, expiry; score and standings; `checkPeace`, `checkHelp`, `newBreach`, `helperShip`, `helpCandidates`, `admit`; fog sight, payload, event filter, audit (`View`) | Open offers and ids, the declined set, sent counts, the cooldown clock, AI timers, pending-order resets on accept, pair channels, callout rate limits, CaptainLine delivery, analytics |

---

## 3. Forts and blockade

### 3.1 Forts
- **Cost:** `6 + 3 x (forts you own + forts already planned this turn)`: 6, 9, 12, 15... One per island, on any island
  you own, from turn 3. Planned in the orders phase like a launch. The coin is set aside in the HUD and paid at
  resolve, after ships.
- **Effect:** +1 against every move into the island by another captain, **when one of the owner's ships started the
  turn on it** (`FORT_EMPTY_DEFENDS = false`). A held fort needs strength 3. A supported hold on a fort needs 4. An
  empty fort island is taken like any empty island.
- **Built** at step 11: after captures and launches, so you can't fort an island you are losing this turn. Not on a
  blockaded island. A failed build costs nothing.
- **Razed** when the island is captured (no coin back). Pushed ships never retreat onto another captain's fort.
- **Why "only with a ship":** the probe with forts that also defend empty islands, built anywhere, had late captures fall
  from 5.6 to 1.3 a match. With the switch plus the AI rule in 3.3, late captures are 6.2 and coin is still halved.
  The tuning order if needed is section 8's comments.

### 3.2 Blockade
- An order for one ship, from turn 4: pick a neighbouring island owned by **another** captain. The ship stays: it
  defends exactly like a hold and can get hold supports.
- If no other captain orders a move into the blockader's island this turn, the target pays its owner nothing, launches
  no ship and gets no fort. The blockader gets nothing. Denial soaks coin up; giving the coin to the blockader
  would only move the pile around (feasibility judge).
- It is cut by any move order into the blockader's island, even a bouncing one, even from the target. The owner's
  answer is "attack the blockader."
- Blockading a peace partner breaks the peace.
- **Why it's in:** late in a match ships sit idle (about 4 bounces a turn). The blockade is the siege action: it costs an
  island its 1-3 coin and stops a home or great port launching. It is the second coin sink. It also gives a reason for
  more moves into enemy islands (to cut blockades), which keeps fights going.
- **The visible reward** (fun judge's worry about D3): a chain mark on the target island, and a toast for both sides
  ("Wrackport paid nothing and launched nothing", "Your blockade of Wrackport held").

### 3.3 How this fixes the coin pile-up (Phase 1: 60-90 coin unspent late)
Measured in the probe (200 seeds): median end coin per seat **63 -> 32** (90th percentile 87 -> 47). About 16 forts a
match (6 + 9 + 12 = 27 coin for a captain's 3 forts), about 41 effective blockades (1-3 coin each), and peace trade adds
about +4. Coin stays a real choice: "fort now, or a ship next turn?" Tuning knob: `FORT_STEP` (step 4 measured the same
coin, with slightly fewer captures; keep 3).

### 3.4 AI use (BotCaptain, after its moves are chosen)
- **Forts:** from turn 3. Candidates are own islands with no fort, not blockaded, where an own ship stands and its
  order this turn is not a move. Priority: home 4, great port 3, threatened (a non-partner enemy ship next to it) 2,
  other 1 (only with coin >= `FORT_RICH` = 25). Ties go to the lower island id. At most `FORTS_PER_TURN` = 1 a turn (2
  with coin >= 25), always keeping `SHIP_COST` back after planned launches.
- **Blockade:** from turn 4, every ship whose final order is `hold` blockades its best adjacent island owned by a
  non-partner other captain. Value = island income + target bonus (6.6); ties go to the first in `Map.neighbours`
  order. Supports and moves are never turned into blockades.
- **Attacking forts:** the defence estimate is `1 + fort` for a held foreign island (the fort counts only with a ship
  there), and 0 for an empty one. An attack that would fail by exactly 1 asks for help (6.4).

---

## 4. Fog turns

### 4.1 Which turns, and the fog window
`Balance.FOG_TURNS = { 4, 8 }`. At load, `View` asserts the list is sorted, every turn is in `2..MAX_TURNS`, and no two
are next to each other. `{}` turns fog off (the cut switch).

A fog turn T is a turn you plan without seeing far ships. Turn T's start board is the result of Tide(T-1), so the
hiding has to start there. **The one server rule:** a payload is fogged when
`View.fogged(state.board) = not board.over and table.find(FOG_TURNS, board.turn) ~= nil`. It is keyed to the board,
never to the phase name.

| Phase | Orders(T-1) | **Tide(T-1), Report(T-1)** | **Orders(T), lock(T) until resolve returns** | Tide(T) "the fog lifts", Report(T), Orders(T+1) |
|---|---|---|---|---|
| `state.board.turn` | T-1 | T | T | T+1 |
| Fogged? | no | **yes** | **yes** | no (T+1 is never a fog turn) |
| `before` sent | - | B(T-1) in full: everyone saw it | - | B(T) in full: its orders are locked |

Any send during the lock (PlayerAdded, PlayerRemoving) is still filtered, because the board is still B(T). If the match
ends during a fogged Tide, `over` is true and everything is sent.

### 4.2 Sight: `View.sight(board, seat)`
- `sight = (islands the seat owns on this board) ∪ (their lane neighbours)`. Seat 0 (onlookers, the lobby) sees
  nothing. That means no hidden information can reach a player through a friend watching.
- Your own ships stand on your islands (the invariant), so they are always in sight. Example: seat 1 at the start sees
  H1, R1, C1, C6, G1, R2, R6 (7 of 21); in mid-match about 9-12.
- **Fairness, guaranteed:** a ship can only attack your island X, or support an attack on it, from an island next to X.
  Every such island is in your sight, so **in fog you always see every ship that can hit you.** Fog hides who might
  defend the islands you attack. A property test checks it (9.2).
- **No shared sight** with peace partners: it widens the leak surface, and peace is short.
- **Hidden:** ship positions outside sight. **Public, and written into the rules sentence:** flags (owners), forts, coin,
  each captain's ship count, standings, peace pacts, `breaks`. Accepted leaks: a new flag shows that a ship took it,
  and a coin or ship-count change shows that a captain launched somewhere. Ship ids are not secret.

### 4.3 What the server sends: `View.payload(snapshot, seat)` (pure, the only builder)
It is built **from scratch, field by field**. It never clones server state and deletes parts. `MatchService.payload`
becomes `View.payload({phase, endsAt, serial, match, board, before, events, seats, pending, offers}, seatOf(player) or 0)`,
and nothing else may call `FireClient` with board data.

| Field | Clear turn | Fog window, for seat k |
|---|---|---|
| `serial, match, phase, endsAt, mySeat` | yes | yes |
| `seats` | `{kind, name, userId, ready}` per seat | same |
| `board.turn, seats, owners, coin, over, winner, forts` (sorted list), `breaks` | true | true (public) |
| `board.ships` | all, as `{id, owner, at}` | k's own, plus ships whose `at` is in `sight(board, k)` |
| `board.pacts` | every peace; help pacts only if k is `a` or `b` | same |
| `nextShip`, `nextPact` | **never sent** | never sent |
| `shipCounts`, `standings` | from the full board | from the full board (the HUD never counts from the filtered board) |
| `before` | tide/report/over only: the board before the last Tide, through the same builder (sight = nil) | same; in a fog window it is B(T-1), a clear board |
| `events` | tide/report/over only, `View.events(events, k, nil)` (privacy rules) | `View.events(events, k, sight)` |
| `fog` | nil | `{ sight = { island ids } }` (k's own sight, not secret) |
| `fogNext` | `isFogTurn(board.turn + 1)` | same |
| `mine` | orders phase: k's pending `moves` (`{ship, kind, to, target}`), `builds`, `forts` | same |
| `offers`, `sent` | open offers to k / from k: `{id, kind, from, to, ship?, island?}` | same (no help offers exist in fog) |

`View.botBoard(board, seat)` builds what an AI plans on: in a fog window, ships outside its sight are removed, and
other pairs' help pacts are always removed. Bots plan, offer and answer from it, so an AI can't react to anything its
seat couldn't see.

### 4.4 Event filter: `View.events(events, k, sight?)`
**Privacy, every turn:** `kept` goes only to its two seats. For a `broken` event with `what = "help"`, `island` is
removed except for its two seats. `income` and `trade` go only to their own seat (coin is public anyway; this is
noise control).

**Fog, only when `sight` is given** (computed on B(T), the board being shown). An event with `seat == k` is always
sent in full: it is about k's own ships, which stand in sight. For all other events:

| kind | Sent when | Fields removed when out of sight |
|---|---|---|
| move, pushed | `to` in sight | - |
| bounce | `from` and `to` in sight | - |
| cut, sunk, build | `island` in sight | - |
| blockade | `from` (the blockader's island) in sight; this is always true when k owns the target | - |
| capture | always (flags are public) | `ship`, unless `island` is in sight |
| broken, kept | always (after privacy) | `island`, unless in sight |
| fort, razed, expired, win | always | - |
| income, trade | own seat only (privacy) | - |

This fixes the leak all three designs had: a blockade event now names its `from` island, so it is only sent when the
blockading ship is visible anyway.

### 4.5 Leak checklist (each line has a test or a code-review line)
1. Board ships are filtered (`View.payload`; audit).
2. Events are filtered (`View.events`; audit).
3. `before` in a fog window is always B(T-1), a clear board (audit: `before.turn == board.turn - 1` and not a fog turn).
4. **GiveOrder support in a fog window:** the visibility check runs **before** `Rules.checkOrder`. A target ship that
   isn't in k's view, and a ship id that doesn't exist, both get exactly "Pick a ship you can see". `checkOrder`'s
   "Too far away to help" would show that a hidden ship exists. Note that a support target can be 2 lanes away, so
   sight alone doesn't cover it (D3's claim corrected).
5. Move, blockade, launch and fort checks only use islands next to your ships, and public owners, so they reveal
   nothing.
6. Help offers are refused in fog windows with a reason that doesn't depend on ships ("No help in the fog").
7. Bots plan, offer and answer on `View.botBoard`. AI lines only name captains, and the island of a pact the two share.
8. `nextShip`, `nextPact` and other pairs' help pacts are never in any payload.
9. Server Instances: ships stay client-only (`Workspace.ClientShips`). No per-ship parts, attributes or leaderstats are
   made on the server, because replication would skip the filter.
10. DevTools stays Studio-only and owner-only.

### 4.6 Client: the Tide and the HUD with hidden ships
- **Fog rolls in (Tide(T-1)):** `before` is complete and the board is filtered. Ships in `before` that aren't in the new
  board, and have no visible `sunk` event, fade to transparent **at their berth** (start at 0.3 s, over 1.2 s, no
  movement, so no direction is given away). Visible events play as usual. The final `syncShips(board)` removes the
  faded models. The banner reads "Fog rolls in". `Atmosphere.Density` tweens up by about 0.2 over 2 s, on this client
  only (still thin enough for the bay to read: lesson `far-objects-in-fog`). A pale mist disc (an anchored client part,
  Transparency 0.35, CanQuery off) covers each island not in `fog.sight`, in `Workspace.ClientFog`. Flags stay drawn
  above the mist. One distant foghorn: the only new sound besides the card's paper rustle.
- **Fog orders:** only visible ships are drawn and can be tapped (the board is filtered, so this is automatic). You can
  still order moves into the mist. The clock subtitle reads "Turn 4 of 12 · Fog". The captains list uses `shipCounts`
  and `standings` from the payload.
- **The fog lifts (Tide(T)):** the full `before` arrives. Ships the client hasn't drawn are created transparent at
  their berth and fade in over 0.6 s. The moves start 0.6 s later (0.6 + 3 + 1.5 = 5.1 s, inside the 8 s Tide). The
  mist fades, the density tweens back, and the banner reads "The fog lifts".
- Turn 3 and turn 7: the clock subtitle reads "Fog next turn". No ticking, ever.

---

## 5. Talk

Checked today on create.roblox.com (preset system guidelines and the TextChatService / TextChannel reference). Preset
systems need: **no end marks** (no "?", "!" or "."), **`TextService:FilterStringAsync()` on every preset**, **10 s per
send**, **12 presets or fewer per universe**, a **"system preset" label** when shown in chat, and a look **distinct from
Roblox chat**. Allowed: tactical and cooperative commands ("Attack", "Hold position", "Ready", "Thanks"). Banned:
greetings, questions, Q&A pairs, social pressure, simulated free chat. Systems limited to in-game actions may be used
regardless of age. Roblox's own **Quick Words** already comply.

### 5.1 The table channel
`RBXGeneral` in Roblox's default chat window. Through Phase 4 there is one table per server, so the server's channel is
the table's channel. No code. Phase 5 adds a per-table `TextChannel`.

### 5.2 Private pairs, on request (`TalkService`, server)
- Remote `OpenTalk(seat)`: both must be humans seated at this table.
- `TextChatService:CanUsersDirectChatAsync(requester.UserId, { other.UserId })` runs in a pcall and must return the
  other's id; otherwise the reply is "Private talk isn't available with that captain".
- The server creates `TextChannel "TW_<lowUserId>_<highUserId>"`, sets its properties, parents it to `TextChatService`,
  calls `channel:SetDirectChatRequester(requester)` (in the reference, as the whisper sample uses it), then
  `AddUserAsync` for both, in `task.spawn` with pcall. **Never inside the lock window.**
- The client points `ChatInputBarConfiguration.TargetTextChannel` at it. Typed text goes through `TextChannel:SendAsync`,
  which Roblox filters.
- Destroyed when a member leaves and at match end.
- Studio test users (negative UserIds) can make the pcall fail; then it is allowed in Studio only (`RunService:IsStudio()`).
- Before coding, check with the `rbx-docs-search` skill how channel tabs (`ChannelTabsConfiguration`) behave under
  platform-integrated chat (`TextChatService.PlatformIntegratedChat`). If tabs aren't available, the pair channel is
  only reached through "Talk privately". Fallback and cut: Roblox's own `/whisper` (no code; Roblox runs the same checks).
- No custom chat window, and no `PrefixText` or `OnIncomingMessage` tricks.

### 5.3 Callouts: the phone quick lines (a compliant preset system)
Five fixed presets in `Config/Lines.luau`. Each is pinned to an island on the map. The island is game data (a pennant),
**not text**, so every preset is a fixed string with no slots:

| id | Text | Meaning |
|---|---|---|
| `sail` | "Sailing here" | intent, can be a bluff |
| `stay` | "Stay out" | a claim |
| `help` | "Need help here" | cooperative |
| `hold` | "Holding here" | intent |
| `attack` | "Attack here" | tactical |

- Sent with `Callout(lineId, island)` to **the whole table**, a public ping. Any phase of a running match, seated
  captains only. At most one per `CALLOUT_SECONDS = 10` s per player.
- The server filters each send: `TextService:FilterStringAsync(text, sender.UserId, Enum.TextFilterContext.PublicChat)`,
  then `GetNonChatStringForUserAsync(receiver.UserId)` per receiver, in pcall. If filtering fails, nothing is sent. Then
  `CalloutShown(fromSeat, lineId, island, text)` goes to everyone in the server.
- **Shown outside the chat window**, distinct from chat: a pennant in the sender's colour on the island for 6 s, and a
  one-line parchment strip under the sender's captains-list row ("Sailing here" + a small map pin; tap it to centre
  the camera). The strip carries a small "system preset" tag.
- 5 presets, well under 12. No greetings, questions, emotional or social lines. Pact answers are card buttons, not
  presets.
- AI captains don't send or react to callouts in Phase 2.
- Quick Words for typed-chat players: set up in Creator Hub at the first publish (Phase 5). They can't appear in a
  Studio-only video.

### 5.4 AI captains' lines (`CaptainLine`, fixed developer text, moderation-safe, no "!")
These are game characters speaking, not player presets. `CaptainLine(seat, key, args)` goes S->C. `args` are only seat
numbers and island ids; the client builds the text from `Config/Lines.luau`. It shows as a 5 s strip under the AI's
row and as `RBXGeneral:DisplaySystemMessage(...)` (local to that client): `Captain Marrow (AI): ...`.

| key | Text | When | To |
|---|---|---|---|
| `offer_peace` | "Peace for three turns, {to}?" | with a peace card | private |
| `renew` | "Our peace ends this turn. Keep it?" | with a renewal card | private |
| `accept_peace` | "Agreed. Three turns of peace." | accepting | private |
| `decline` | "Not this tide." | declining | private |
| `decline_oath` | "You broke your word once. No pacts." | declining an Oathbreaker | private |
| `ask_help` | "Help me take {island}?" | with a help card | private |
| `accept_help` | "My ship will be there." | accepting help | private |
| `decline_help` | "I can't spare a ship." | declining help | private |
| `thanks_kept` | "Good sailing, {to}." | a human kept a promise to it | private |
| `betrayed` | "{captain} broke their word to me." | after a break against it | public |
| `broke_peace` | "Nothing personal. The tide turns." | after it broke a peace | public |
| `broke_help` | "Sorry. I needed that ship at home." | after it broke a help promise | private |
| `leader` | "{captain} grows too strong. Who sails with me?" | the gang-up starts (at most once every 3 turns) | public |
| `fog` | "Fog's rolling in. Mind your harbors." | the first Tide of a fog window, one AI | public |

Rate: at most `LINES_PER_TURN = 4` AI lines a turn in total, and at most 1 unprompted line per AI. Lines come 1.5-4 s
after their trigger. AI lines never state board facts (the leader comes from public standings). Lies only happen
through actions, which the marks then show.

---

## 6. AI captains with pacts

### 6.1 Modules and flow (pure, so offline tests play whole matches)
```lua
BotCaptain.plan(view, seat, rng, ctx?): Plan -- Plan adds `forts: { string }`
-- ctx = { partners: {[seat]: true}, betray: number?, bonus: {[seat]: number},
--         asked: { Pact } (help I asked for), given: { Pact } (help I promised), noPacts: boolean? }
BotDiplomat.offers(view, seat, rng, ctx): { Offer } -- at most 1 peace (or renewal) and 1 help ask a turn
BotDiplomat.answer(view, seat, offer, rng, ctx): (boolean, string) -- accept?, line key
BotDiplomat.betrayal(view, seat, rng, ctx): number? -- the partner it betrays this turn
BotDiplomat.targets(view, seat, betray: number?): { [number]: number } -- target bonus per seat
BotDiplomat.leader(view): (number, boolean) -- the leader by score, and whether the gang-up is on
BotDiplomat.context(view, seat, rng): ctx -- at the lock: partners, betrayal(...), targets(...), and the help pacts
	-- the seat asked for / promised (read from view.pacts, which keeps the seat's own help pacts)
```
- **Two random streams:** `rngPlan` (the existing `rng`, for moves) and `rngTalk` (diplomacy). Nothing claims they stay
  aligned when pacts change a choice: they don't (BotCaptain draws conditionally). Causal claims come from seat
  splits instead (9.3).
- **A turn, live and in Bots.spec alike:**
  1. At orders start each AI makes a draft plan,
     `plan(view, seat, Random.new(rngTalk:NextInteger(1, 2^30)), ctx)`, with a throwaway generator so the real plan's
     dice are untouched.
  2. `offers(...)` builds at most one peace or renewal offer and at most one help ask from that draft.
  3. Offers go out (live: after `OFFER_DELAY` 6-20 s, staggered per AI). AI-to-AI offers are answered at once.
  4. At the lock: `betrayal(...)`, then `targets(...)`, then the final `plan(view, seat, rngPlan, ctx)`.
  5. After the Tide: lines.
- An AI that takes over a human's seat inherits its pacts and promises (they're on the board and in `pending`).

### 6.2 Leader, gang-up, targets
- `leader = standings[1]` by score; the gang-up is on when `turn >= GANG_FROM_TURN` (6) and
  `score(leader) - score(second) >= GANG_MARGIN` (2).
- Target bonus for moves into seat o's islands, added to the move score: +`GANG_BONUS` (3) if o is the ganged-on leader
  (and I'm not), +`WRONGED_BONUS` (2) if o broke a pact with me, +`BETRAY_BONUS` (4) if o is my betrayal target this
  turn. Moves into a partner's islands score -1000 unless that partner is `ctx.betray`.
- **Peace frees ships:** `threat()` ignores partners' ships (unless they are Oathbreakers who wronged me), so fewer ships
  stand guard on a peaceful border.
- The gang-up starts with one public `leader` line, from the first AI that sees it, at most once every 3 turns. AIs make
  no new peace with the leader and don't renew one with it.

### 6.3 Peace: propose, accept, renew
- **Propose** (`PEACE_OFFER` = 0.35 a turn): only when the AI has no peace (AI policy `MAX_PEACE` = 1) and touches 2+
  other captains ("touching" = a lane between an island of mine and one of theirs). The target is the touching captain
  with the most ships next to my islands (ties: lower seat). It must have room under its limit, must not be an
  Oathbreaker or have wronged me, and must not be the ganged-on leader. On turns 1-2 a human neighbour is offered peace
  with `PEACE_OFFER_EARLY_HUMAN` = 0.5, so a new player usually gets a card early (DESIGN onboarding).
- **Accept:** 0.85. It is 0.2 if the proposer leads me by 2+, 0.2 if the proposer is an Oathbreaker, and 0 if they
  wronged me. It is 0 if I already have my one peace or my draft plan has a winning move into the proposer's islands.
- **Renew:** in a peace's last turn, the AI offers renewal with `PEACE_RENEW` = 0.4, unless the partner is the ganged-on
  leader or an Oathbreaker. It accepts a renewal like a new peace.

### 6.4 Help: ask, answer, keep
- **Ask** (clear turns only, at most 1 a turn): from the draft plan, take the first attack whose own strength `s` (1 +
  own supports) is `<= defence` but `s + 1 > defence`, where defence = `1 + fort` for a held foreign island and 0 for an
  empty one. Ask the first seat from `helpCandidates` (partners first, then by seat). The AI never asks while it is an
  Oathbreaker.
- **Answer:** `HELP_ACCEPT` = 0.7. +`HELP_PARTNER` 0.15 if the asker is my partner; +`HELP_VS_LEADER` 0.2 if the target
  island's owner is the ganged-on leader. Always decline if the asker is an Oathbreaker, if the target owner is my
  partner, or if my helper ship's island is threatened by a non-partner ship other than the target island's own.
- **Keep (helper):** with `HELP_KEEP` = 0.92, `plan` reserves `Pacts.helperShip` for `support {ship = S, to = X}` before
  anything else. Otherwise (it breaks only when its home or great port faces non-partner threat 2+) that ship defends
  and the AI says `broke_help`.
- **Asked (asker):** +10 on the helped ship's move to X, and the "call off an unsupported attack" step doesn't cancel
  it, so the promise isn't void.

### 6.5 Betrayal (decided at the lock, once per partner per turn)
From turn `BREAK_FROM_TURN` (5), never on the turn the peace was agreed (`pact.from < t`), at most one partner a turn.
It needs at least one move into the partner's islands that wins on paper (from its view), and then the largest of:
- (a) the partner is the leader and leads me by 2+: `BREAK_LEADER` = 0.6;
- (b) a free capture of the partner's home or great port (next to my ship, empty): `BREAK_PORT` = 0.35;
- (c) last turn, and `myScore + gains - 1 > the best other score`: `BREAK_LAST` = 0.8.

When it betrays, it goes all-in (`BETRAY_BONUS` +4 on every move into that partner's islands): one break covers every
attack that turn.

### 6.6 Forts and blockades: section 3.4.

### 6.7 Why pacts change who wins (the mechanism, and what the probe measured)
- A held fort needs strength 3, and the AI rarely has two free supporters of its own. **Help promises are the main
  lever:** about 1.7 helped attacks win per match. When pact users and loners sit interleaved (odd seats vs even
  seats), pact users win 64% of 400 matches. Over all four seat splits it is 57% of 800, where 50% means no effect.
- Betrayals mostly hit leaders (trigger a). With the gang-up, diplomacy also doubles late captures (6.2 vs 3.3 a match
  with diplomacy off).
- The -1 decides close final counts. It changes the winner in 6 of the 103 matches that had a break (3% of all
  matches); Oathbreakers win 11% of the matches that have a break.
- Peace alone is roughly neutral for the AI that uses it. That's fine: for a human it buys a quiet flank and coin.
- Honest limit: the turn-8 leader's win rate with diplomacy on (63%) vs off (65%) is within noise. The "done when"
  proof therefore rests on the fixed scenario tests (9.1) and the seat-split A/B, not on that number.

### 6.8 Live timing (`PactService`, server only)
AI offers go out `OFFER_DELAY` = 6-20 s into the orders phase, drawn per AI from `rngTalk`, so the player reads the
board first. Answers to humans come after `ANSWER_DELAY` = 1.5-4 s, or at once if under 3 s are left. **Every
`task.delay` closure re-checks** `state.match`, `state.phase == "orders"` and `board.turn` before acting (lesson
`bots-follow-the-old-world`). An offer that arrives after a human pressed Ready simply shows; Ready isn't undone.

### 6.9 Personalities (buffer only, not in the 3-day plan)
Steady (break chances x0.5, `HELP_KEEP` +0.05), Shrewd (break x1.5, peace accept -0.1), Warm (peace offer +0.15, help
accept +0.1). One per AI per match from `rngTalk`, never shown. They are **not** in the measured numbers. Add them only
after the 9.3 bands pass, then re-measure.

---

## 7. Remotes and client UI

### 7.1 Remotes (`src/shared/Remotes.luau`, `EVENT_NAMES`)
Helpers: `int(v, lo, hi)` = `type(v) == "number" and v == v and v % 1 == 0 and lo <= v and v <= hi` (rejects NaN and
inf). `islandId(v)` = `type(v) == "string" and #v <= 4 and Map.get(v) ~= nil`. Limiters: `orders` = the existing
`RateLimit.new(10, 25)`; `pacts = RateLimit.new(0.5, 3)` plus `OFFER_COOLDOWN` for proposals; `talk = RateLimit.new(0.1, 1)`
(one per 10 s). Every handler checks, in order: its limiter, the argument types, then the seat and phase. The handlers
are named local functions, also kept on `MatchService._handlers` for the Studio fuzz command.

| Remote | Direction, args | Server checks |
|---|---|---|
| `GiveOrder` (changed) | C->S `(shipId, kind, target, place, confirm)`; kind is move / hold / support / blockade / clear | `orders` limiter; seated and phase orders; `int(shipId)`; kind known; move/blockade: `islandId(target)`; support: `int(target)` and `place` nil or `islandId`; `confirm` boolean or nil. **Fog window + support: the target must be in my view, else "Pick a ship you can see" (the same text as for a missing id), before anything else.** Then `Rules.checkOrder`. Then `Pacts.newBreach(board, seat, pending, shipId, order or hold)`: a pact and `confirm ~= true` -> Notify "That breaks your peace with X" and refuse. If the ship is the asker of an open help offer and the new order isn't a move to the same island -> withdraw the offer; of an accepted help pact -> Notify "Your help from X is off". Store; `send(player)` |
| `PlanBuild` (changed) | C->S `(island, on)` | as Phase 1; `checkBuild(..., pending.forts)` |
| `PlanFort` (new) | C->S `(island: string, on: boolean)` | `orders` limiter; `islandId`, boolean; on: `Rules.checkFort(board, seat, island, pending.forts, pending.builds)` and append; off: remove; echo |
| `Ready` | unchanged | unchanged |
| `ProposePact` (new) | C->S `(toSeat: number, kind: string, shipId: number?)` | `pacts` limiter + cooldown; `int(toSeat, 1, #seats)` and not mine; kind is peace or help. Peace: `Pacts.checkPeace`. Help: not a fog window ("No help in the fog"); `int(shipId)`, my ship, with a pending move (the island is read from it: the client never sends it); `Pacts.checkHelp`. Then `Pacts.admit`. On failure, Notify the reason. If the target is an AI: answer after `ANSWER_DELAY` (re-checked) |
| `AnswerPact` (new) | C->S `(offerId: number, accept: boolean)` | `pacts` limiter; `int(offerId)`; the offer exists, is open, is addressed to me, same turn; accept: re-check on the current board, `state.board = Rules.addPact(state.board, offer)`, side effects (2.2); decline: mark it declined. Send to both seats (a peace: broadcast) |
| `OpenTalk` (new) | C->S `(seat: number)` | `pacts` limiter; 5.2 |
| `Callout` (new) | C->S `(lineId: string, island: string)` | `talk` limiter; seated in a running match; `lineId` in `Lines.CALLOUTS`; `islandId(island)`; 5.3 |
| `MatchState` (changed) | S->C `View.payload(...)` per seat | - |
| `Notify` | S->C `(text)` | unchanged |
| `CaptainLine` (new) | S->C `(seat: number, key: string, args: { number or string })` | fixed keys only |
| `CalloutShown` (new) | S->C `(fromSeat: number, lineId: string, island: string, text: string)` | text already filtered for this receiver |

### 7.2 MatchService changes (keep it small)
- State: `pending[i] = { moves, builds, forts = {} }`; `state.before` holds the **Board** (not the wire); `rngTalk`.
  Offers live in PactService.
- Orders start: `PactService.turnStart(match, turn)` (clears offers, schedules AI offers).
- **The lock, with no yields until `setPhase("tide")`** (a comment in the code says so):
  ```lua
  if not waitPhase(match, allHumansReady) then return end
  board = state.board :: Rules.Board -- RE-READ: AnswerPact replaced the board during orders
  PactService.lock() -- closes every open offer, cancels AI timers
  for i, seat in state.seats do -- bots on their own view
  	if seat.kind == "bot" or autoplay then
  		local view = View.botBoard(board, i)
  		local ctx = BotDiplomat.context(view, i, rngTalk) -- betrayal, targets, partners, promises
  		local plan = BotCaptain.plan(view, i, rng, ctx)
  		pending = { moves = plan.moves, builds = plan.builds, forts = plan.forts }
  	end
  	... orders.moves, orders.builds[i], orders.forts[i] = pending.forts
  end
  state.before = board
  local after, events = Rules.resolve(board, orders)
  state.board, state.events = after, events
  PactService.afterResolve(events) -- AI lines for broken / kept, Analytics
  ```
- `payload(player)` = `View.payload(snapshot, seatOf(player) or 0)`.
- `PlayerRemoving`: `PactService.onSeatLeft(seat)` cancels that seat's open offers; its pacts stay; the AI inherits them.

### 7.3 Client UI, ranked (phone first; Style: wood, brass, parchment; `roblox-brain/ui/README.md`)
All new buttons are **64 px tall** (46 pt at the 0.72 phone scale). Phase 1's 46 px Hold / Support / Launch buttons are
raised to 64 px too. Icons are drawn, not emoji: a gold knot = peace (with turns left), a broken chain = Oathbreaker
(with "-1"), an anchor = help this turn (private), a stone tower = fort, a chain = blockade. They are filled and shaded
with the UI's outline and light from the top left, so the "AI slop" checks #4 and #10 pass.

1. **Clock + Ready** (unchanged). The subtitle adds "· Fog" or "· Fog next turn".
2. **Island panel** (bottom middle, 420 x 150 px = 302 x 108 pt): one row of up to 4 buttons. **The bay is the entry
   point to everything** (tap an island), because the 28 px captains rows are too small to be the main way in on a
   phone. What the row shows depends on what you tapped:
   - **Your ship's island:** Hold, Support, then the first that apply of: **Ask for help** (this ship has a move with
     help candidates; clear turns; in fog it shows grey + lock "No help in the fog"), **Blockade** (turn 4+, a
     non-partner foreign neighbour), **Build ▸** (Launch / Fort here). If more than 4 apply, slot 4 becomes **More ▸**
     with the rest. Rows swap in place (slide 0.15 s), with a ◂ Back button.
   - **Your island with no ship of yours:** Launch 4, Fort N (the live escalating price; grey + lock when you can't
     afford it, and the price flashes red), Callout ▸.
   - **Another captain's island:** Offer peace (or "Keep the peace" in its last turn, or grey "At peace · 2 turns", or
     grey + lock "Peace limit"), Talk privately (humans, when allowed), Callout ▸. The title reads
     "Gull Cove · Captain Marrow (AI)" with the knot or chain and "-1" when it applies.
   - **Nobody's island:** Callout ▸.
   - **Support flow:** tap Support, then a ship. Your own ship: done. Another captain's ship: the islands it could go to
     (or stay on) that you can reach glow; tap one (2nd tap). Hint: "Pick the island it is going to".
   - **Ask-for-help flow:** after you order a move, the ship stays selected for 4 s. With one candidate the button reads
     "Ask Marrow for help" (1 tap); with several it opens a row of captain crests (2 taps). After you ask, the button
     reads "Asked Marrow…"; once agreed, "Marrow will help" and a dashed arrow in Marrow's colour.
   - **Helper side:** the panel of the promised ship reads "Promised to Red: supporting into Gull Cove".
3. **Offer card** (top middle under the clock, at y = 88 px, 320 x 120 px): parchment with a wax seal in the proposer's
   colour. One card at a time; "1 more" as plain text, never a badge. **Agree** (green, right) and **No** (wood). It
   ends at the lock. Peace: "Marrow offers peace · 3 turns · +1 coin each a turn · neither of you sails into the
   other's islands." Help: "Red asks for help taking Gull Cove. Your ship at Tar Rock would support it (its order
   changes)." Agree is grey + lock with the reason when it can't be accepted ("No ship of yours can reach"). It slides
   down from under the clock with a small paper flutter (0.2 s, small overshoot). Cards only exist in the orders phase;
   the banner (y = 92) is only used in the lobby and over phases, so they never overlap.
4. **Confirm-break card** (rises out of the panel, 0.15 s, replaces it while open): "Break your peace with Marrow?
   Sending a ship into their island breaks it, even if it bounces. You'll be marked Oathbreaker: -1 from your score
   for the rest of the match." **Keep peace** (green, the default) and **Break it** (dark wood, red-brown text). Help:
   "Break your promise to Red? You'll be marked Oathbreaker: -1 from your score."
5. **Captains list** (left, 210 px, rows stay 28 px; it is information only on phones, and rows are also clickable on
   PC): crest swatch, name and an "AI" tag, the knot with turns left on the row of a captain at peace with you, small
   partner-colour dots for other pairs at peace, the chain with "-1", ship count (`shipCounts`), score, Ready tick, and
   for 5 s the callout or AI line strip under the row. Sorted by `payload.standings` (never `Rules.standings` on the
   filtered board).
6. **Score plate** (top right): coin minus what is set aside for ships and forts; "7/11" islands, or "Score 6/11 · 7
   islands -1" when marked.
7. **Toasts** (right side; on phones moved to y = 210 px so they never meet the offer card): "Marrow broke the peace
   with you", "Marrow kept their word", "Peace with Holloway ended", "Your fort at Kelp Bank burned", "Wrackport paid
   nothing and launched nothing", "Your blockade of X was broken", "+7 coin (+1 trade)".
8. **Callout grid** (Callout ▸): the panel turns into a 2 x 3 grid (5 presets + ◂ Back), which unrolls upward like a
   chart (0.18 s) and closes on send.
- **Over screen:** the final count line by line: "Marrow: 8 islands - 1 broken pact = 7".
- **BoardView:** a stone tower part on forted islands (`Workspace.ClientForts`); a gold square ring for a planned fort;
  a short chain arrow to the blockaded island's edge, and a chain ring pulse on a `blockade` event; a white ribbon on
  your partners' flags; the dashed help arrow; support arrows use `order.to`; fog mist and fades (4.6).
- **Opening animations** (Jakub's rule: agree them in words first): offer card = a note sliding down from under the
  clock with a paper flutter; confirm card = rises out of the panel like a wax seal settling (scale 1.08 -> 1); More /
  Build rows = slide sideways like turning a ledger page; callout grid = unrolls upward like a chart. Sounds: a soft
  paper rustle for an offer card, and one foghorn when fog rolls in. Nothing else new; no ticks, no thuds.
- **Phone check:** at 667 x 315 and 844 x 390, measure overlaps in code (lesson `measure-ui-overlaps-in-code`): the
  panel, offer card, confirm card, toasts, captains list, Ready and the callout grid. The bottom corners stay free.

Client files. Changed: `MatchState.luau` (fog, fogNext, offers, sent, standings, shipCounts, forts), `Orders.luau`
(foreign support place, blockade mode, ask-for-help, fort toggle, the confirm flow), `BoardView.luau`, `MatchHud.luau`.
New: `src/client/Ui/PactCards.luau` (offer and confirm cards), `src/client/Match/FogView.luau` (mist, density, fades,
banners), `src/client/Ui/Callouts.luau` (grid, pennants, row strips), `src/client/Match/Talk.luau` (pair channel
targeting, CaptainLine display). Rojo needs a restart for new files (lesson `rojo-new-files-need-restart`). Owner split
(CLAUDE.md): rules, server and config are Zrzy69's; the client is Jakub's; `Remotes.luau` and DESIGN.md are shared.

### 7.4 DevTools (Studio only)
- `pacts`: all pacts, offers and breaks.
- `botOffer <seat> <peace|help>`: that AI offers to you now.
- `fogTurns [n...]`: override `FOG_TURNS` (e.g. `fogTurns 2`).
- `fogAudit`: runs `View.audit` on what every player and an onlooker would get now.
- `payload [seat]`: prints the ship ids and islands sent, and how many are hidden.
- `fuzzRemotes`: calls every handler with nil, NaN, inf, -1, 1e9, a 5,000-character string, a table, another seat's
  ship, a hidden ship in fog, and the wrong phase. It checks that nothing errors, that the board, pending orders and
  offers are unchanged, and that hidden and missing ships get the same Notify text.
- `scenario helpfort` and `scenario oath`: load the boards of tests 9.1 #12 and #13, for the video.
- `coin <n>`.

---

## 8. `Balance.luau` additions
```lua
-- Phase 2: forts (docs/DESIGN.md 3.1). The coin sink: each fort you own makes the next cost FORT_STEP more.
Balance.FORT_COST = 6 -- your first fort
Balance.FORT_STEP = 3 -- 6, 9, 12, 15...
Balance.FORT_DEFENCE = 1 -- added against every move into the island by another captain...
Balance.FORT_EMPTY_DEFENDS = false -- ...only while one of the owner's ships started the turn there (true froze the bay)
Balance.FORT_FROM_TURN = 3

-- Phase 2: blockade (4.1). false turns the order off everywhere (a cut switch; the rules and tests stay).
Balance.BLOCKADE = true
Balance.BLOCKADE_FROM_TURN = 4

-- Phase 2: pacts (4.4)
Balance.PEACE_TURNS = 3 -- the turn it's agreed and the next two; renewing in its last turn adds 3
Balance.MAX_PEACE = 2 -- per captain at once (AI policy: 1, Balance.AI.MAX_PEACE)
Balance.TRADE_COIN = 1 -- each side of a standing peace, every turn
Balance.BREAK_PENALTY = 1 -- score = islands - this per broken pact
Balance.HELP_IN_FOG = false
Balance.OFFERS_PER_TURN = 3
Balance.OFFER_COOLDOWN = 10 -- seconds between one captain's offers (server)

-- Phase 2: fog (2.2). Sorted, 2..MAX_TURNS, never two in a row (checked at load). {} switches fog off.
Balance.FOG_TURNS = { 4, 8 }

-- Phase 2: talk (4.4)
Balance.CALLOUT_SECONDS = 10 -- Roblox's preset rule: one send per 10 s

-- Phase 2: AI captains, Normal (BotDiplomat / BotCaptain). Measured in the probe; re-tune once on day 1, then lock.
Balance.AI = {
	PEACE_OFFER = 0.35, PEACE_OFFER_EARLY_HUMAN = 0.5, PEACE_ACCEPT = 0.85, PEACE_ACCEPT_LEADER = 0.2,
	PEACE_ACCEPT_OATH = 0.2, PEACE_RENEW = 0.4, MAX_PEACE = 1, PEACE_NEEDS_NEIGHBOURS = 2,
	HELP_ACCEPT = 0.7, HELP_PARTNER = 0.15, HELP_VS_LEADER = 0.2, HELP_KEEP = 0.92,
	BREAK_FROM_TURN = 5, BREAK_LEADER = 0.6, BREAK_PORT = 0.35, BREAK_LAST = 0.8, BETRAY_BONUS = 4,
	GANG_FROM_TURN = 6, GANG_MARGIN = 2, GANG_BONUS = 3, WRONGED_BONUS = 2,
	FORTS_PER_TURN = 1, FORT_RICH = 25,
	OFFER_DELAY = { 6, 20 }, ANSWER_DELAY = { 1.5, 4 }, LINES_PER_TURN = 4, -- seconds, live only
}
```
`ORDERS_SECONDS` stays 75. The 2-player Studio test measures it (9.4). If the median time to Ready is over 65 s, or
either tester runs out of time twice, it goes to 90 (one number). Tuning order if a band in 9.3 misses: `Balance.AI`
first, then `FORT_STEP`, then `FORT_EMPTY_DEFENDS`. Never change a rule to suit a test.

---

## 9. Tests

All offline (`node test/offline/run.js`) and in Studio (`runTests`). Fixed seeds, no clock, only arrays or sorted ids
in pure code. **The 22 Phase 1 tests pass unchanged.**

### 9.1 `Rules.spec` (new cases)
1. Support `to`: it applies only if the helped ship goes there; another captain's ship without `to` is refused; your
   own ship without `to` works as in Phase 1.
2. Blockade: the target pays 0, launches nothing and gets no fort (that coin is kept); any foreign move into the
   blockader's island cuts it, even from the target and even a bounce; own, neutral or far targets are refused; it is
   refused before turn 4 and when `BLOCKADE = false`.
3. A blockading ship defends like a hold, can get hold support, and is pushed when beaten.
4. Fort: a held fort stops strength 2 and falls to 3; an empty fort island falls to 1 (`FORT_EMPTY_DEFENDS = false`)
   and stops 1 when the switch is true; your own ships move in freely; a head-to-head into a held fort needs the
   other's strength + 2; a fort still defends on the turn its ship sails out.
5. A ring of moves through a foreign held fort fails, and the stop runs on round the ring.
6. Capture razes the fort (`razed`); pushes skip foreign forts and partner islands, and the ship sinks if nothing is left.
7. Fort cost 6, 9, 12; `planCost` mixes ships and forts; ships are paid first; no fort on an island lost this turn
   (no coin spent); not before turn 3; built forts defend only from the next turn.
8. Score and standings: score = islands - breaks; ties on score go to coin, then ships, then the lower seat; the
   11-island win uses the score.
9. `resolve` never changes its input (forts, pacts, breaks included); toWire/fromWire round trip; the same inputs give
   deep-equal outputs.
10. Trade: a standing peace pays +1 each, including in its last turn; not on the turn it breaks.
11. The invariant (1.2) holds after a turn with pushes, captures and launches.
12. **Pacts change who wins: help into a fort** (`scenario helpfort`). Turn 12. Seat 3 holds fortified G1 with a ship
    and leads 6-5. Seat 1 moves R1 -> G1 with its own support from G2: 2 vs 2 (1 + fort), fails, so seat 3 wins. With
    seat 2's kept promise from R2 (`support {ship, to = G1}`): 3 > 2, seat 1 takes G1 and wins 6-5. With the promise
    broken: seat 3 wins, and seat 2 has a `broken` event and score -1.
13. **Pacts change who wins: the -1** (`scenario oath`). Turn 12. Seat 1 has 7 islands and 20 coin; seat 2 has 8 islands
    and 5 coin. Seat 1, at peace with seat 3, takes an empty seat-3 island: 8 islands, 1 break, score 7, so seat 2 wins.
    The same move into a seat-4 island (no pact): score 8 vs 8, and coin decides, so seat 1 wins.

### 9.2 `Pacts.spec` and `View.spec` (new)
- Peace: a move, blockade, or foreign support named into the partner's island breaks it, even if it bounces or is cut;
  supporting your own ship's move is judged by the move; racing for a neutral island is no break; both sides attacking
  gives two breaks; the pact is removed, `breaks` gets an entry, and the `broken` event comes first.
- Peace length: made on turn t, it covers t..t+2, then `expired`; a renewal in its last turn covers t+1..t+3; renewing
  isn't possible before its last turn or on turn 12; a renewal is allowed at `MAX_PEACE`.
- `checkPeace` order and every reason; the conflict with this turn's help promises.
- Help: kept (even if the support is cut or the attack fails); void (the ship sails elsewhere); broken (no support, so
  -1); any ship of the helper may keep it; `checkHelp` reasons (reach, own island, their island, partner's island, one
  per ship, fog).
- `helperShip` prefers a ship with no order or a hold, and otherwise takes the lowest id.
- `admit`: one open offer per pair, 3 a turn, the 10 s cooldown (time injected), no repeat after a decline, at most 2
  open offers to a human.
- **`newBreach` agrees with `resolve`:** on 200 seeded random order sets on bot boards, for every peace and every
  order change, `newBreach ~= nil` exactly when resolve gives that seat a `broken` event. For help (where the asker
  did sail), a broken help is always predicted.
- View: `FOG_TURNS` validation; `sight` for seat 1 on a new board = 7 islands; an onlooker sees nothing.
- **Fairness property:** on every board from 40 bot matches, every ship that could attack or support an attack on one
  of k's islands is in k's fogged view.
- **`View.audit(payload, trueBoard, seat)`** fails if: a key is outside the allowlist; a foreign ship outside sight is
  present, or any ship is at the wrong island; `nextShip` or `nextPact` is present; a help pact or offer without k is
  present; `before` in a fog window isn't B(T-1); a non-own event breaks the 4.4 table (an event carries a `ship`
  whose current island is out of sight); `income`/`trade` for another seat, or `kept` for non-members, is present; an
  onlooker gets any ship in fog.
- The GiveOrder visibility helper (pure, in View) returns the same text for a hidden ship id and a missing one.

### 9.3 `Bots.spec` (changed: a pact-aware harness, in the same order as live)
Each turn:
1. Views: `View.botBoard` in fog windows.
2. Diplomacy, in rotating seat order: `BotDiplomat.offers` on each view; answers on the target's view;
   `Pacts.checkPeace` / `checkHelp` / `admit` asserted; `Rules.addPact`.
3. Contexts (`betrayal`, `targets`) and plans; every bot order passes `checkOrder` on the **true** board.
4. `resolve`.
5. In every fog-window phase: `View.payload` + `View.audit` for 6 seats and an onlooker.

Asserted each turn: the 1.2 invariant, one ship per island, no broken pact still standing, no AI offer to a captain
who wronged it, and no break that BotDiplomat didn't choose (accidental breaks = 0).

**100 seeds** (rngPlan = `Random.new(seed)`, rngTalk = `Random.new(seed + 7919)`), with fog on. Every number is
printed next to Phase 1's, like Phase 1's `[Bots]` line. The bands below come from the probe. On day 1 they are
re-measured with the real code, `Balance.AI` is tuned once, and then the bands are locked.

| Measure (per match unless noted) | Phase 1 | Probe | Target |
|---|---:|---:|---|
| Every match ends with a winner by turn 12; the board stays legal | yes | - | 100% |
| Captures / captures in turns 7-12 | 18.6 / 5.6 | 16.0 / 6.2 | >= 14 / >= 4.5 |
| Launches / pushed + sunk | 12.3 / 7.6 | 10.0 / 4.6 | 7-14 / >= 3.5 |
| Forts built / razed | 0 | 15.8 / 0.5 | 10-22 / >= 0.2 |
| Effective blockades | 0 | 41 | 25-60 |
| Median end coin per seat (90th percentile) | 63 (87) | 32 (47) | <= 36 (<= 55) |
| Peace made / renewed | - | 6.7 / 2.7 | 4-10 / 1-5 |
| Pairs at peace per turn (AI-only, at most 3) | - | 2.2 | <= 2.5 |
| Help promises kept / kept rate | - | 1.8 / 90% | >= 1.0 / >= 85% |
| Peace breaks / matches with at least one break | - | 0.5 / 52% | 0.25-1.5 / 35-75% |
| Oathbreakers win (of matches with a break) | - | 11% | <= 25% |
| Most wins by one seat | 20% | - | <= 30% |
| **Pact users win**: 4 seat splits (1-3 vs 4-6, swapped, odd vs even, swapped), 100 seeds each | - | 57% | >= 54% (offline only) |
| Diplomacy off (same seeds): turn-8 leader wins, late captures | 75%, 5.6 | 65%, 3.3 | printed (the noise baseline) |
| Noise baseline: one extra rngPlan draw at turn 6 | 33% of winners change | - | printed, never asserted |
| Same seed twice | - | - | identical `toWire` and events |
| Whole offline run | about 2 s | - | < 30 s |

The A/B assertions run offline only: Roblox's `Random` differs from the offline stand-in. In Studio, `runTests` plays
the base run with 40 seeds, checks only the "always" rows (legal boards, audit, invariants, determinism) and skips the
splits, so it stays quick.
"Winner differs from the no-pacts run" is **not** a target: one extra dice roll alone changes 33% of winners.

### 9.4 Studio checks (`runTests`, then by hand or through the MCP; lesson `server-and-clients-from-the-mcp`)
1. `runTests` passes everything in Studio.
2. **1 human vs 5 AI** (`timers 40 4 2`, 12 turns): an AI peace card by turn 2; Agree; the knot shows; a move into the
   partner's island opens the confirm card; Break it; the chain and "-1" show at the Tide and the AI says `betrayed`;
   ask for help against a held fort and watch it fall; build a fort; see a blockade toast; go through a fog window.
3. **2 players** (Test tab, Clients and Servers, 2 players):
   - P1 offers peace to P2, and P2 agrees in one tap: both see the knot with 3.
   - P1 orders into P2's island: the confirm card appears; Break it; Ready. At the Tide both see "broke the peace", and
     P1's row shows the chain and "-1".
   - A help promise between the two: P1 moves, Ask P2; P2 agrees, and P2's ship order is filled in; the Tide shows
     `kept`. Then P2 gives the support to another ship: still kept, no confirm.
   - Private talk: a message in P1's pair channel reaches only P2; a 3rd client (an onlooker) doesn't see it.
   - A callout reaches everyone with a pennant; a second one within 10 s is refused.
   - `fogTurns 2`, then play to turn 2: `payload 2` shows hidden ships; P2's `Workspace.ClientShips` count matches
     the payload; `fogAudit` passes; the fog lifts at the next Tide with ships fading in.
   - Timer runs out with an open offer: the card is gone and the proposer is told.
   - Lock re-read: P2 accepts P1's peace 2 s before the timer ends while P1 has an order into P2's island; at the Tide
     the peace is on the board, P1's order was reset to hold, and nobody is marked.
   - **75 s check:** both testers note their time to Ready on turns 1, 4 and 8 (8.2 rule).
   - `fuzzRemotes`: no errors in the Output. Stop with the red stop button, then set the mode back to Test.
4. Phone: DEV preview at 667 x 315 and 844 x 390; overlaps measured in code; buttons >= 44 pt; the bottom corners free.
5. **Feel** (Jakub's rule, his test): a full match against 5 AI as a player. You should see a peace offer, a help
   request, and a betrayal or a gang-up on the leader.

---

## 10. Build order (about 3 days) and what to cut

### 10.1 Day 1, Thu 27 Nov: pure rules and AI, offline only
1. (1 h) Balance; Board fields; newBoard, copy, wire; the 22 old tests green.
2. (2 h) Support `to`, blockade, forts (cost, plan, verdict, raze, build), pushes, score/standings + Rules.spec 1-11.
3. (2.5 h) `Pacts.luau` (checks, insert, hostile, keeps, judge, expire, newBreach, helperShip, admit), `Rules.addPact`,
   trade + Pacts.spec + Rules.spec 12-13.
4. (3 h) BotCaptain (partners, targets, forts, blockade, promises), `BotDiplomat`, the Bots.spec harness and bands; one
   tuning pass (cap: 1 h).

Checkpoint: the offline suite is green and prints the metrics. Commit on `gameplay/pacts` and push.

### 10.2 Day 2, Fri 28 Nov: server and UI, no fog, no talk (what the video needs)
5. (3 h) `View.luau` (allowlist payload, privacy filter, audit; fog code path present but `FOG_TURNS` overridden to {}),
   MatchService (lock re-read, fort planning, GiveOrder place/blockade/confirm), PactService (offers, AI timing,
   accept side effects), CaptainLine for the 5 core lines, DevTools `pacts`, `botOffer`, `scenario`.
6. (4 h) Client: MatchState fields, Orders (support place, blockade, ask for help, fort, confirm), PactCards (offer and
   confirm), the panel slots and 64 px buttons, captains list icons, score plate, toasts, BoardView towers, chains,
   ribbons and the help arrow.
7. (1 h) Studio: a match vs AI and the 2-player pact test.

Checkpoint: **a playable Phase 2 without fog**: pacts, Oathbreaker, forts and blockade vs AI. Push.

### 10.3 Day 3, Sat 29 Nov: fog, talk, hardening
8. (2.5 h) Fog: View sight, events, botBoard, validation + View.spec + the Bots.spec audit; the MatchService
   visibility guard; DevTools `fogTurns`, `fogAudit`, `payload`.
9. (1.5 h) Client fog: mist discs, Atmosphere, fades, banners.
10. (2 h) TalkService pair channels; Callout remote, filtering, pennants and strips; the remaining AI lines.
11. (1.5 h) `fuzzRemotes`, the 2-player fog and talk test, phone overlaps, the 75 s check.

Buffer, Sun 30 Nov to Thu 4 Dec: Jakub's feel test, fixes, personalities only if the bands still hold, DESIGN.md update,
video rehearsal with `scenario helpfort`. **Fri 5 Dec:** film it (orders, a Tide, a capture, a peace, a help promise
cracking a fort, a betrayal with the mark, the fog lifting).

**Cut first, in this order** (each cut is isolated and leaves the core alone):
1. AI personalities (already buffer-only).
2. Private pair channels (Roblox's `/whisper` stays).
3. AI lines beyond the 5 core lines (`accept_peace`, `decline`, `ask_help`, `betrayed`, `broke_peace`).
4. Peace renewal (a peace just ends; offer a new one).
5. Fog animations (keep the hard hide and the mist discs).
6. Callouts.
7. Blockade (`BLOCKADE = false`; the rules and tests stay). Measured cost: median end coin 32 -> 41, and captures
   16.0 -> 13.6 a match (blockades also give reasons to attack).
8. Fog turns altogether (`FOG_TURNS = {}`). Cut the whole feature before any of its leak-proofing: never ship fog that
   leaks.

**Never cut:** peace, help promises, the Oathbreaker -1 and the confirm card, forts, AI that makes, keeps and breaks
pacts, the allowlist payload with its audit, the lock re-read, the `scenario helpfort` board. Those are the "done when":
a match vs AI where pacts change who wins (9.1 #12-13, 9.3 seat splits), and a 2-player test in Studio (9.4 #3).

### 10.4 Changes to `docs/DESIGN.md` (write them in once this is approved)
- 3.1: Fort becomes "6 coin + 3 per fort you own; +1 against moves into it while your ship started there; burns on
  capture; from turn 3". The trade route is folded into peace (+1 coin each a turn while it holds).
- 4.1: Support of another captain's ship names the island. Blockade: no pay, no launch, no fort; cut by any attack on
  the blockader; from turn 4. Win: score = islands - broken pacts, for both the 11-island win and turn 12; ties go to
  coin, then ships.
- 4.4: Pacts = Peace (3 turns, renewable, max 2) and Help (this turn). What breaks each (2.3). The Oathbreaker effects
  (2.6). Offers end at the lock. Talk = RBXGeneral + pair channels on request + 5 callout presets + Quick Words at
  publish (no custom quick-line wheel: Roblox's preset rules).
- 2.2: The fog window runs from the Tide before a fog turn until that turn's lock. Fog hides ships only.
- 8: New modules `Pacts`, `View`, `PactService`, `TalkService`, `BotDiplomat`, `Config/Lines`; the new remotes from 7.1.
- 4.6 (slow mode): pacts and breaks live in the Board, so they save with it. Offers last one 24 h orders phase.
- 9: Roadmap row 2 "done when" points to 9.1 #12-13 and 9.4 #3.

---

## 11. Risks
| # | Risk | Effect | Mitigation | Status |
|---|---|---|---|---|
| 1 | The probe is a patched copy (help asked inside the plan, blockade applied outside resolve, a simpler fort AI), so the real code may land elsewhere | Bands miss | Re-measure on day 1; tune `Balance.AI` once (1 h cap); the bands have margins | open until day 1 |
| 2 | Diplomacy barely moves the turn-8 leader's win rate (63% vs 65% with it off: within noise) | "Pacts change who wins" looks weak in AI-only numbers | The proof rests on fixed scenario tests (9.1 #12-13) and the seat-split A/B (57% of 800, about 4 standard errors above 50%), plus the 2-player test. Whether humans *feel* that pacts matter is only answered by Jakub's feel test | **not resolvable offline** |
| 3 | A fog data leak (payload, events, `before`, refusal texts, AI behaviour, onlookers) | Exploiters see hidden fleets | One allowlist builder; audit on every fog phase x 7 views offline and in Studio; generic refusals; bots on views; fog is a one-line switch | mitigated |
| 4 | AI blockades are very frequent (about 41 a match, almost every idle AI ship) | Humans may feel harassed; toasts pile up | One summary toast per turn ("2 of your islands were blockaded"); if the feel test says it's too much, set an AI cap of 1 blockade per AI per turn (a one-line `BotCaptain` change) and re-check coin | open: feel test |
| 5 | Nobody reaches 11 (probe max 8), so matches always run 12 turns | The instant win is decorative | Accepted: the 20-minute match is the design; the gang-up exists to stop runaways; revisit with human data in Phase 4 | accepted |
| 6 | AI peace is common (2.2 of a possible 3 pairs at peace a turn) | A sleepy bay | Captures stay at 16 (late 6.2); AIs keep 1 peace and refuse the leader; peace lasts 3 turns and renews at 0.4; band <= 2.5 | mitigated |
| 7 | The peace +1 coin adds about 4 coin to the median | A slightly weaker coin sink | Accepted for the visible reward of peace; the measured median 32 includes it | accepted |
| 8 | TextChatService details: `SetDirectChatRequester` and `CanUsersDirectChatAsync` are in the reference; channel tabs under platform-integrated chat are not checked | Pair-talk bugs | Check with `rbx-docs-search` before coding; pcall everything; `/whisper` fallback; cut item 2 | open, small |
| 9 | Roblox may still review the callouts (island pennants as preset context) and ask for changes | A rework | Fixed strings, 5 presets, filtered, 10 s, labelled, outside chat; cut item 6 | open, small |
| 10 | Phone crowding: the 4-slot panel, More ▸, offer card, toasts | Mis-taps | 64 px buttons; overlaps measured in code at 667 x 315; toasts moved | mitigated |
| 11 | Mid-turn pacts lost at the lock (all three designs) | Pacts silently vanish | Lock re-read; a PactService Studio check: a pact accepted 2 s before the lock is in the resolved board | fixed |
| 12 | Stale delayed bot actions after a phase or match change | Ghost offers | Every `task.delay` re-checks match, phase and turn | mitigated |
| 13 | "It bounced, why am I marked?" | Feels unfair | The card says "even if it bounces"; the server requires `confirm` | mitigated |
| 14 | Supporting another captain's ship now needs a 2nd tap | A habit change | Own ships stay one tap; help cards fill the place in automatically; glowing islands and a hint line | accepted |
| 15 | 75 s isn't enough for cards and orders | Rushed turns | Planned measurement in 9.4 #3; one number (90) | open: 2-player test |
| 16 | Scope (about 25 h in 3 days) | No Phase 2 in the video | A day-2 checkpoint that is already playable; the cut list; pure modules first | mitigated |
| 17 | Rojo or a Studio crash mid-edit on Jakub's laptop | Lost work | Push at each checkpoint; one edit at a time per file; bigger edits through Node script files | mitigated |

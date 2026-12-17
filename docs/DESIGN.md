# Tidewright: Design

Status: **draft for approval**. Nothing is built until the owner approves this document.

A strategy game for older players (15+ and adults) about a foggy harbor bay. 4-6 captains each start with one harbor
and two ships, then race to own 11 of the bay's 21 islands. Every turn everyone gives their orders at the same time,
then the ships move together: so the fun is in guessing what the others will do, making pacts, and deciding when to
break one. A live match takes about 20 minutes; later, the same game can be played slowly over a week, one turn a day.

Pick #5 from `../../roblox-brain/genres/what-to-build-late-2026.md`. Decisions from Jakub (2026-11-26): moody
realistic harbor look, a live 20-minute match first (slow "one turn a day" games come later), built with Zrzy69.

---

## 1. Research
Searched 2026-11-26. Rival numbers read with `roblox-brain/tools/rival-stats` the same day (players online is one
moment, US morning).

| Finding | What we do with it |
|---|---|
| Strategy is 1.8% and puzzle 0.6% of top-100 players (Oct 2026); Roblox's Standout Games row asks for them and calls them "heavily underrepresented despite strong demand from older age groups" (research file, sources 5, 6) | Few rivals, and Roblox wants this kind of game. But the genre is **small**: see the next rows |
| The strategy games we checked are tiny right now: Manage Your Own Country 2 (19.8M visits, 20 players a server) had 7 players online; Frontline Dominion (RTS, 4-player servers, made Jul 2026) 3; Chess Islands 4. One guide says RoFront peaked 11K-35K in Oct 2026 (trackers disagree) | **Never wait for humans to fill a table.** AI captains fill every empty seat from the first build, so 1 player can always start a match. Matchmaking across servers later |
| Chess Islands' badges: 49% of players win a first game, only 4.5% play enough for a "stable rating" | The first win must come in match one (a short guided match against easy AI). The rating ladder is a long-term goal, not the hook |
| RoFront (real-time world conquest): alliances matter early, and "breaking an alliance has a clear cost and asks you to confirm" (allthings.how guide) | Pacts are real game objects. Breaking one is allowed, but asks to confirm and marks you as an **Oathbreaker** for the match |
| Manage Your Own Country 2 sells 2x Production, Auto Recruit, +1 Training Slot (pay-to-win), 20 passes. Frontline Dominion sells Income / Firepower VIP | The obvious money route in this genre is pay-to-win. We don't: an older audience hates it and it breaks the ladder. Cosmetics, leagues and a subscription only (section 5) |
| Online Diplomacy: a missed deadline traditionally means all your units hold; serial lateness slows the whole game; dropouts need replacements; online play resolves everyone's orders on a timer (diplom.org, LessWrong threads) | Turn timer in live mode (orders lock when time runs out; ships with no order hold). In slow mode later: 24 h turns, the turn ends early when everyone has moved, 2 missed turns = an AI captain takes over the seat until you come back |
| Roblox is adding turn alerts for turn-based games: Studio beta October, full release by end of 2026; push notifications to opted-in players, one per day, reset when they visit (RDC 2026, Creator Roadmap Sept 2026). A search on 2026-11-26 found no release post yet | Slow mode waits for these tools (Phase 6). Live mode doesn't need them, so we build and launch it first |
| Robux subscriptions: from 49 R$, creator keeps 70% of the first month and every renewal, price change once every 60 days (DevForum, Roblox docs) | One subscription, "Harbor Charter", for cosmetics and private leagues (section 5) |
| Home ranks on come-back days up to day 28, playtime and **days played with friends** (platform/discovery-and-launch.md) | Private tables for friend groups, a weekly league table, and a daily "Morning Tide" match bonus |
| Roblox's 18+ Incubator, second cohort: applications close **7 Dec 2026**, starts 11 Jan 2027, every team member must be 18+, the first 3-month sprint is about proving the core loop (PocketGamer.biz, GamesBeat) | An option, not a plan: only if Jakub and Zrzy69 are both 18+ by 11 Jan. A Phase 1 video + this design would be the pitch. Open question 1 |
| US adults spend 50%+ more and since 8 Jun 2026 their Robux pays out 42% more in R15-only games (research file) | Avatars are R15 only (lobby, victory dock). No under-13 tricks in the UI or offers |

### Rival numbers (2026-11-26)
| Game | Made | Online now | Visits | Likes | Server | Funnel from badges (past day) | Passes |
|---|---|---:|---:|---:|---:|---|---|
| Manage Your Own Country 2 | 2023-05 | 7 | 19.8M | 71% | 20 | badges too new to read | 20 passes, 79-499 R$, many pay-to-win |
| [RTS] Frontline Dominion | 2026-07 | 3 | 299K | 61% | 4 | 15% capture the centre | Starter Pack 49 R$, three 100 R$ "VIP" boosts, skins 299/1000 R$ |
| Chess Islands | 2025-12 | 4 | 1.36M | 68% | 100 | 40% first win, 1.8% stable rating | VIP 400 R$ |

**Our bar for the first 15 minutes:** 60%+ of new players finish their first match (it is ~15 min), 50%+ win it (the
guided match), 25%+ start a second match.

## 2. Concept
- **Genre and vibe:** turn-based harbor strategy, like a board game you watch from above. Moody and realistic: fog,
  dark water, wet stone quays, lanterns, creaking ships. Calm, not scary.
- **Players per server:** 6 (one table). Empty seats are AI captains.
- **The core loop (one turn, ~90 s):** look at the bay → talk and make pacts → give each ship one order (move, hold,
  support, blockade) → orders lock → all ships move at once in a short animated "tide" → see who won each fight.
- **The medium loop (one match, ~20 min):** 12 turns. Grow from 1 harbor to as many islands as you can, build more
  ships with the coin your islands make, form and break pacts. Win by owning **11 of 21 islands**, or by having the
  most islands when turn 12 ends.
- **The long loop (days):** earn Silver every match (more for winning, for kept pacts) and spend it on cosmetics (sails,
  hull paint, figureheads, lantern colours, harbor banners). A **Renown** rating and a weekly league table. Friend
  groups make a private league. Later: slow matches, one turn a day, several at once.
- **What makes it different:** on Roblox, strategy is either real-time clicking (RoFront, Frontline Dominion) or chess.
  Tidewright is a short, readable, social "Diplomacy-like" game: everyone moves at once, so reading people matters more
  than clicking fast. Phones work as well as PCs, because nothing is fast.

### 2.1 World layout
- **The harbor town (lobby):** a small foggy quay at night. Players spawn on the dock next to the **Harbormaster's
  table** (start a match), the **Chandler** (cosmetics shop for Silver), the **Notice board** (league table, daily
  bonus) and a **Dry dock** where your own ship stands in its current paint. R15 avatars walk around here.
- **The bay (match):** 21 islands joined by 45 sea lanes (`src/shared/Config/Map.luau`), seen from a tilted strategy
  camera you can pan and zoom, your home at the bottom. 6 home harbors on the edge (3 coin a turn), a **reef** in front
  of each (1 coin, yours from the start), 6 **coves** between neighbouring homes (1 coin, shared, so the first fights
  come early), 3 **great ports** in the middle (2 coin, launch ships like a home).
  The bay is a real 3D place (terrain water, rocks, lighthouses), not a flat board.
- **Victory dock:** after a match, the winner's avatar stands on their flagship's bow, others on the quay (a short
  scene, 6 s, skippable).

### 2.2 Look and feel (art style, lighting, sound)
- Realistic but simple shapes: dark grey-blue stone, weathered wood, sails in each captain's colour (6 strong,
  colour-blind-safe colours, also shown as a crest shape so colour isn't the only sign).
- **Light decided (Jakub, 2026-11-28): the "afternoon" look**, ClockTime 16.6, a thin sea fog, a sunset sky (values in
  `tools/BuildWorld.luau`). Dusk at 17.7 left the bay dark from the strategy camera; golden (17.35) turned it brown.
- Lighting: `Future`, dusk to night (ClockTime ~17.7, see lesson `clocktime-dusk-goes-black`), Atmosphere fog thin
  enough that the whole bay reads from the strategy camera (lesson `far-objects-in-fog`), warm lantern lights on harbors.
  **Fog turns** (turns 4 and 8) thicken the fog and hide enemy ships beyond your own islands.
- Models: Jakub in Blender (islands, ships in 3 sizes, lighthouse, harbor buildings), prototype first.
- Sound: water lapping, gulls far away, rope creaks, a bell at the turn lock, a low horn for a fight. No ticking
  countdown (Jakub's rule: no ticks). Quiet music from `APMOfficial` only.

## 3. Economy

### 3.1 In a match (resets every match)
- **Coin:** every turn each island pays its owner: home harbor 3, great port 2, small island 1.
- **Ships:** a ship costs 4 coin and is built at your home harbor or a great port you own (at most one new ship per
  harbor per turn). **Supply limit:** you can have at most (islands owned + 1) ships, so you can't just hoard coin.
- **Fort:** 6 coin, on an island you own: +1 defence. One per island.
- **Trade route:** a pact between two captains whose islands touch: both get +1 coin a turn while it holds.
- Start: home harbor and its reef, a ship on each, 4 coin. Pacing target: first new ship on turn 1-2.
- Measured in Phase 1 (40 AI-only matches, 2026-11-26): per match 19 captures, 12 launches, 7 ships pushed or sunk,
  4 bounces a turn; nobody reached 11 islands, so matches end at turn 12. Late in a match captains sit on 60-90 coin
  with nothing to spend it on: forts (Phase 2) must soak it up.

### 3.2 Between matches (saved)
- **Silver** (soft currency, never sold for Robux): finish a match 40, each island owned at the end +5, win +60, each
  pact kept to the end +10, first match of the day ("Morning Tide") x2. Typical match: 70-150 Silver.
- **Cosmetic prices:** small item (lantern colour, banner) 300 Silver = ~3 matches; sail pattern 800 = ~7 matches; hull
  and figurehead sets 2,000 = ~18 matches (about 6 hours). A new player should afford something after their first
  evening.
- **Renown:** a rating (starts 1000, Elo-style, against the other humans at the table only, AI seats don't count).
  Shown as ranks with names (Deckhand, Bosun, Mate, Captain, Commodore, Admiral). Weekly league table resets Monday 00:00 UTC.

## 4. Systems

### 4.1 Rules engine (`Rules`, pure Luau, no Roblox calls)
One module that takes the board and everyone's orders and returns the new board plus a list of events (who moved,
who fought, who captured). Pure so it can be tested offline with the Luau CLI (lesson
`test-a-module-offline-with-the-luau-cli`) and in `runTests`.
- **Orders**, one per ship: **Move** to a lane-neighbour, **Hold**, **Support** another ship's move or hold (your own or
  another captain's), **Blockade** (stops that island paying its owner this turn).
- **Fights:** strength = 1 + supports (+1 fort if defending). Higher strength wins and the loser is pushed back (or
  sinks if it has nowhere to go). A tie means nobody moves. Same as Diplomacy's base rules, kept that simple.
- **Capture:** a ship that ends the turn on an island nobody else holds takes it.
- **Win:** 11 islands at the end of any turn, or most islands after turn 12 (tie: most coin, then most ships).
- Server checks every order: the ship is yours, the target is a real neighbour, one order per ship, only during the
  orders phase.

### 4.2 Turns and timer (`MatchService`)
- Phases: **Talk and orders** (75 s, ends early when everyone has pressed Ready) → **Lock** (bell) → **Tide** (8 s
  animation of all moves and fights) → **Report** (5 s: captures and sinks listed). 12 turns ≈ 18-20 min.
- A ship with no order holds. A player who leaves: an AI captain takes the seat (and gives it back if they rejoin).

### 4.3 AI captains (`BotCaptain`)
Fill empty seats so a match always starts. Three levels: Easy (guided first match), Normal, Sharp. They accept and
propose pacts, keep them most of the time, and sometimes break them when it wins them an island. Their names are made
up harbor names ("Captain Marrow"), always marked AI.

### 4.4 Pacts and talk (`PactService`)
- Pact kinds: **Peace** (no attacking each other for N turns, 2-6), **Trade route** (+1 coin each), **Support** (I will
  support your move to X this turn; shows as a promise, not forced).
- A pact proposal is a card the other captain accepts or declines. Breaking a pact (attacking, or not giving a promised
  support) is allowed, but the game asks "Break your pact with Marrow?" and the breaker gets the **Oathbreaker** mark for
  the rest of the match (shown on their banner; AI captains won't trust them; no "pact kept" Silver).
- Talk: the match's own TextChatService channel plus private whisper channels per pair, filtered by Roblox. Quick lines
  for phones ("Peace?", "Help me take X", "Don't trust Y").

### 4.5 Lobby and seats (Phase 1-4: one match per server)
A server holds the lobby and one 6-seat table. Start rules: a match starts when someone presses Set Sail and either 4
humans are seated or 30 s pass (AI fills the rest). Cross-server matchmaking and private tables in Phase 5.

### 4.6 Slow mode (Phase 6, after Roblox's turn alerts are out)
Board state in a DataStore per match (not in player profiles), one turn every 24 h or when everyone has moved, up to
3 slow matches at once free (8 with Harbor Charter: more of the same game, not an advantage), a turn alert when the
turn resolves.

## 5. Monetization
Fair and adult: nothing in a match can be bought. Prices are read from Roblox at runtime, never typed in code.

| Item | Kind | Price (first guess) | What it gives |
|---|---|---:|---|
| Harbor Charter | Subscription (Robux) | 149 R$/month | A monthly cosmetic set, +25% Silver, create private leagues, 8 slow matches instead of 3, a Charter flag in the lobby |
| Captain's Sea Chest | Game pass | 299 R$ | A hull + sail set you can't get with Silver, a second dry-dock ship |
| Figurehead sets | Game passes | 149-249 R$ each | Cosmetic only |
| Private table | Private server | 50 R$/month | Your own server for your friend group |
| Silver pouch | Developer product | 49 R$ (= 500 Silver) | Skip grinding cosmetics. Not random, not usable in matches |

Checklist for every item:
- [x] Nothing random is sold, directly or through a currency that Robux can buy.
- [x] No paid item changes random odds (there are no random odds).
- [x] Every paid advantage has a free path (there are no paid advantages: cosmetics and convenience only).
- [x] Price and contents are shown before the prompt.

## 6. Onboarding (first 2 minutes)
Rule: nothing pops up before the first order (lesson `nothing-before-the-first-core-action`).

| Time | What the player sees | Goal |
|---|---|---|
| 0-10 s | Spawns on the foggy dock facing the Harbormaster's table, which glows. One line: "Take a seat." | Find the start |
| 10-25 s | Sits; the camera rises over the bay. "Your harbor is the red one." A 3D marker on it | Understand the map |
| 25-50 s | "Tap your ship, then tap the island next to it." Arrow in 3D on the island | First order (= first core action) |
| 50-70 s | "Press Ready." The Tide plays: the ship sails and captures the island | First capture |
| 1-2 min | Turn 2: "Build a ship" (coin explained in one line), and an Easy AI captain offers a Peace pact | First build, first pact |
| 2-15 min | A 6-turn guided match vs 2 Easy captains, short tips only when a new thing first happens. Ends in a win if the player does anything sensible | First win in match one |

Funnel steps (Analytics, never reorder): Loaded, Seated, First order, First capture, First build, First pact, Turn 6,
Match finished, Second match started.

## 7. UI
Read `roblox-brain/ui/README.md` before drawing any of it. Style: wood and brass, like a captain's chart table; no
cartoon bubbles. One menu per feature.
- **In a match:** top bar (turn 3/12, phase timer, coin, islands x/10), bottom: the selected ship's order buttons (Move,
  Hold, Support, Blockade) as big icons, a Ready button, the captains list (left) with pact icons and the Oathbreaker
  mark, a talk drawer (right).
- **Phones:** the map takes the middle, orders sit above the bottom corners, the talk drawer slides over the map. Tap a
  ship, tap a target: no dragging needed.
- **Lobby:** Chandler shop (picture cards, owned = green, can buy = purple, locked = grey + lock), Notice board (league
  table), settings.
  **Chandler = "the Ledger"** (Jakub picked it, 28 Nov): a leather shop book opens on the counter (slides up, the cover
  swings open); ribbon bookmarks = categories, the left page shows the chosen item on your ship with Buy, the right
  page a grid of item cards; buying stamps a wax seal "Yours". Reference pictures: ChatGPT prompt in
  `Check when back/chandler-shop/chatgpt-prompt.txt`, then a prototype before `src/`.
- Console: controller moves a cursor between islands (DeviceLayout).

## 8. Technical plan
- **Modules copied from roblox-brain:** Remotes, RateLimit, PlayerData + DataTemplate (currency `Silver`), DevTools,
  Purchases (PassService, ReceiptProcessor), Analytics, DeviceLayout, SoundLevels, AssetLoader, PropKit. Leaderboards
  later (Renown board).
- **New game modules:**
  - `src/shared/Rules/` (Board, Orders, Resolve: pure, shared so the client can preview a move)
  - `src/shared/Config/Map.luau` (islands, lanes, positions), `Config/Balance.luau` (all numbers in section 3)
  - `src/server/Match/MatchService.luau` (phases, timer, seats), `BotCaptain.luau`, `PactService.luau`,
    `TalkService.luau`
  - `src/client/Match/` (strategy camera, island and ship view, order input, Tide playback), `src/client/Ui/`
- **Remotes and what the server checks:** `SitDown` (seat free, in lobby), `GiveOrder` (ship owned, legal target,
  orders phase, rate limit), `Ready`, `ProposePact` / `AnswerPact` (other captain at the table, one open proposal per
  pair), `Build` (coin, supply limit, harbor owned), `BuyCosmetic` (Silver, item exists). Server → client: `MatchState`
  (the board, sent each phase), `TideEvents`.
- **Saved data fields:** `Silver`, `Renown`, `MatchesPlayed`, `Wins`, `PactsKept`, `PactsBroken`, `Owned` (cosmetic ids),
  `Equipped`, `LastMorningTide` (day), `Settings`.
- **Map:** `tools/BuildWorld.luau` builds the harbor town and `tools/BuildBay.luau` the islands from `Config/Map`, so a
  map change is a config change. Props in `assets/` (`.rbxm`), one person changes it at a time.
- **Tests:** `src/server/Tests` with a spec per system, `runTests` through DevTools, plus the Rules module runs offline
  with the Luau CLI.

### Who works on what (proposal, same split as Snow Day Shovelers)
- **Zrzy69, the rules:** `src/shared/Rules/**`, `src/server/**`, `src/shared/Config/**`. Branches `gameplay/<thing>`.
- **Jakub, what you see and hear:** models (`assets/**`), map builders (`tools/**`), `src/client/**`,
  `src/shared/SoundLevels.luau`. Branches `art/`, `ui/`, `map/`.
- Shared: `src/shared/Remotes.luau`, `docs/DESIGN.md`: pull first, small separate commits.
- Two copies of the game (one place each, own `rojo serve`), Git keeps them the same. No Team Create.

## 9. Roadmap
Each phase ends **playable and testable on its own**.

**Art production (second laptop, branch `art/blender-production`, draft PR #14):** Blender greyboxes waiting for geometry review, none in the game: ambient whale, six figureheads (Lady = pose only), six lanterns, six banners, nine harbor buildings + quay/pier/props kit, the assembled spawn harbor (true-scale proposal), the island kit and the 21-island board. Status and open decisions: `art/production/TRACKER.md`. Next after approval: materials, gameplay LODs, Roblox import.
**Phase 2 (2026-12-02): review package Q1-Q8 ready, waiting for review.** Lanterns textured (Cycles previews) with LODs; Twin bracket v2; banners baked and animated (7-bone loop); harbor material library on the benchmark house; landmark buildings, canopy v2, harbor layouts A/B (B recommended), island terrain benchmarks, pines, board v2 as geometry previews; performance plan in `art/production/PERFORMANCE.md`. Next after review: bake lantern sets, materials on the other approved buildings and props, Roblox import tests (Studio memory/draw-call measurements), LOD switching script.

**Living world and extended camera (owner, 5 Dec 2026):** recorded in `docs/LIVING-WORLD-ROADMAP.md`. Phases A-H:
finish the Q22 development integration and measure it first, then the closer strategy camera, one shared ambient
system, dolphins / gulls / fish, settlement and ocean activity, more natural wildlife, and only after concept approval
two very rare legends (Kraken, Sea Serpent). Each addition is measured on and off.

| Phase | Name | Contents | Done when... |
|---:|---|---|---|
| 1 | Grey bay | Rules engine (move, hold, support, capture, fights, coin, build, win), 21 grey-block islands from `Config/Map`, strategy camera, tap-to-order, timer, Tide shown as ships sliding, 3 Normal AI captains. One human + AI, one server | **Done 2026-11-26** (branch `gameplay/rules-engine`): a full match plays in Studio, 22 tests pass in `runTests` |
| 2 | Pacts and fog | Pacts (peace, trade route, support promise), Oathbreaker, talk channels and quick lines, blockade and forts, fog turns, AI that uses pacts | A match vs AI where pacts change who wins; 2-player test in Studio (Server & Clients) |
| 3 | Moody harbor | Jakub's Blender prototype first (one island, one ship, the dock), then islands, 3 ship sizes, lighthouses, harbor town lobby, lighting, water, sounds, Tide animation with real sailing and fights | Jakub says "put it in"; phone FPS checked on a published test place |
| 4 | Captains | Lobby, seats and Set Sail, 6-player servers, guided first match (onboarding), Silver, Renown, badges (Welcome, First Win, First Pact, Kept Word, Admiral), Analytics funnel, Chandler shop, phone and console UI | A stranger on a phone finishes and wins the guided match without help |
| 5 | Open waters (launch) | Harbor Charter, passes, private tables, cross-server quick match (MemoryStore), weekly league table, thumbnails, game page, weekend test with 16+ players, then public | Postmortem checklist items all ticked; D1 and match-finish rate measured |
| 6 | Slow tides | One-turn-a-day matches with Roblox's turn alerts, AI takeover after 2 missed turns, several matches at once | Two people finish a slow match over 3+ days |
| 7 | Seasons | Monthly season (new bay map, season cosmetics), leagues for groups, a second map, tournaments | First season runs |

**Launch checklist from `postmortems/plus-one-paper-planes`** (kept for Phase 5): freeze content a few days before;
play the first 5 minutes as a stranger on a phone; measure the first five minutes before ads; weekend test first; give
badges from day 1; ship small, then add on a fixed schedule (a new map or mode every 2-3 weeks).

### Up next
- [ ] Jakub plays Phase 1 in Studio and says what feels wrong; then merge the pull request
- [ ] Phase 2 on branch `gameplay/pacts`: playable vs AI (2026-11-27); left: fog look, callout grid, icons, phone check, 2-player test
- [ ] Incubator video by Fri 5 Dec (section 10.1)

### Unfinished (written at the end of each session)
- 2026-12-17 (Claude, second laptop, branch `dev/integration`, Q29 brief): **done, tested in Studio Play and pushed**
  (nothing merged, draft PR #14 untouched, nothing public, no rule or economy change). The open sea is no longer
  near-black (variant C of three, `DevSeaQ29`); dolphins, the humpback breach and blow, the shark's wake, fish,
  cormorants checked; the Kraken as a staged encounter and the Serpent head-led (both dev only, about 5 % combined per
  match); all 21 close-up islands inspected from three sides; one defect fixed (a grey box on every close-up ship's
  mast: the banner's hidden root part shown by the ship fade); a slow or failed close-up load now keeps the board
  island (`DevAssetFault` test switch); readability on the new sea checked; performance runs (made while the owner's
  OBS projector used half the CPU, so only on/off pairs count); the dev place saved and checked against commit
  3604758 (`Builds/Recovery/Tidewright-dev-q29-at-3604758.rbxl`). Plan for the merge: `art/production/Q29-INTEGRATION.md`;
  what the main laptop must check: `art/production/Q29-HANDOFF.md`; results: `INTEGRATION-AUDIT.md` section 12,
  `PERFORMANCE.md` "Q29"; review ZIP `Reviews/Tidewright-Q29-review.zip` (local). **Not done:** two clients, a real
  phone, a controller, draw calls, a clean performance run without OBS, gameplay audio. **Owner:** cormorants are a
  speck at 30 studs (bigger would be out of scale); whether the living world and legends go further.
- 2026-12-08 night (Claude, second laptop, branch `dev/integration`, Q28 forensic brief): **done, tested in Studio
  Play and pushed** (nothing merged, draft PR #14 untouched, nothing public): the disappearing-terrain cause and fix
  (copies prepared off screen, every mesh loaded, one swap); the 5-88 ms spikes traced and fixed (slowest ambient
  frame now about 6 ms); coursed-stone close-up forts shared per island kind (built, razed on capture, flag colours and
  shown = board checked every phase, LOD0-2); thin close-zoom rings; the contested mark through the orders phase;
  harbor folk on homes, coves, reefs and the rebuilt great ports; turning cove sails; Kraken v4 (no spider: low arm
  arcs, mantle under water, muted red-brown) and Serpent v3; the Blender-closed performance re-measure (the +3.9 ms
  was not real); Studio runTests 100/100, offline 101/101, client 56/56; the dev place saved and checked against
  commit 8700a57 (`Builds/Recovery/Tidewright-dev-q28-at-8700a57.rbxl`). Audit: `art/production/INTEGRATION-AUDIT.md`
  section 11; review ZIP `Reviews/Tidewright-Q28-review.zip` (local). **Findings for the owners:** the open sea away
  from the islands reads near-black (not changed); dolphins are hard to see from a player's zoom (mostly under the dark
  water; leaps read up close). **Not done:** the harbor sounds judged by ear (checked in code only; the fish clip was added 12 Dec), a phone or tablet, two clients at once, draw calls. **Owner:** whether forts, legends and the living world go
  further.
- 2026-12-07 night (Claude, second laptop, branch `dev/integration`, Q27 overnight brief): **all 21 close-up islands
  rebuilt and in Studio; the living world in place behind dev switches** (dolphins, gulls, fish schools, the humpback
  and basking shark as rare visitors, harbor smoke, lamps and boats; the Kraken and Sea Serpent as dev-only legends,
  `DevMyths` false by default). Results and what is untested: `art/production/INTEGRATION-AUDIT.md` section 10, cost in
  `PERFORMANCE.md` "Q27", the legends in `prototypes/legends/`, review pictures `Reviews/Q27/` (local). **Not done:**
  harbor workers and sounds, windmill sails turning, cormorants, spreading the decoration spike over frames, a phone
  and a two-player test. **Owner:** whether the islands, wildlife and legends go further (nothing is public).
- 2026-12-06 evening (Claude, second laptop, branch `dev/integration`): **Q26 close-inspection benchmark (H1) built and
  tested in Studio, waiting for the owners' yes** (prototype rule: do not apply to the other 20 islands before it).
  H1 shows the approved harbor buildings at miniature scale with new Blender quay, pier, lanes, walls and pines when
  the camera is within 90 studs (switch `DevIslandLod0`); cost +0.6 ms CPU / +0.8 ms GPU at 30 studs. How it works and
  how to re-import: `art/production/islands/closeup/README.md`; review sheet `Reviews/Q26/` (local). Open: two repeated
  building models (palette swap), flat grass (shrubs), then one island kind at a time (great, cove, reef) after the yes.
  No wildlife work until the benchmark is accepted.
- 2026-12-06 later (Claude, second laptop, branch `dev/integration`): **Q24 done as prototypes behind switches**
  (`tools/DevBuild.luau`; Studio Play, device emulation at 667x315 and 844x390; runTests 94/94). The harbor is hidden
  from the board during a match (`Match/SceneSplit`, confirmed 0 parts in all six seats); the Q24 sea and thinner
  lanes (`assets/BoardQ24`, uploaded under Eur0ni); selection v3 (`Match/SelectionMarks`, the gold disc gone);
  names by zoom (`Match/BoardLabels`); the Phase B camera (`StrategyCamera` V2, 600 to 30 studs); the close-up ship
  near the camera; a smoother whale wake; `DevPhoneFirst = "on"` in the dev build only (players keep "off"). Results
  and what is untested: `art/production/INTEGRATION-AUDIT.md` section 8; pictures `Reviews/q24/`. **Not done:** the
  whale silhouette and its tail / splash timing; the contested zigzag and the fort badges next to the new names in a
  real match; a close-up island LOD0 (the camera shows LOD1 at 30 studs). **Owner:** pinch and controller on real
  devices, and whether these prototypes go further (`art/production/INTEGRATION-PLAN.md`, owner checklist 7).
- 2026-12-06 (Claude, second laptop, branch `dev/integration`): **Q23 forensic review done in Studio Play** (not on a
  phone, not with two players). Imported once each (Creator Eur0ni): the textured islands (`assets/BoardArtV6`) and the
  board dress (`assets/BoardDress`: dashed lanes, torus rings); the sea tuned to the board v5 render, its swell layer
  dropped after a cost split. After shots of all six seats at 600 / 300 / 140, the harbor, the Chandler, the fort
  badge, the whale (a 30 s clip), phone landscape in Studio's device emulation, and performance on / off with render
  CPU / GPU time: `art/production/INTEGRATION-AUDIT.md` section 6, pictures in `Media/q23-audit/after`. **Waiting for
  the owner:** the selection (today's gold disc, `prototypes/selection-v2`, or a stronger pass), a thinner dash
  re-export, the owner checklist in `art/production/INTEGRATION-PLAN.md` (two players and a rejoin, a real phone, the
  MicroProfiler). **Next for Claude:** the Phase B camera design (`art/production/PHASE-B-CAMERA.md`), starting from
  the crowded phone board (p01-p03); no new wildlife.
- 2026-12-05 (Claude, second laptop, branch `dev/integration`): **Q22 integration stages A-D are in the development
  build behind switches; Stage E done in Studio** (a whole AI match, runTests 94/94, Studio frame-time baseline, whale
  and banner cleanup, phone-sized Studio preview). Status, results and the **owner checklist** (who publishes: all
  assets are Eur0ni's; real phone, controller, two players, rejoin, MicroProfiler) in
  `art/production/INTEGRATION-PLAN.md`. Waiting for the owner: the defence indicator prototype
  (`prototypes/defence-indicator/`). Next after Phase A: the living-world roadmap's Phase B, the extended camera
  (`docs/LIVING-WORLD-ROADMAP.md`). Not merged, not published.
- 2026-11-30 night (Claude): **stopped here, "we will do this later" (Jakub).** Built: the private test copy
  `Tidewright-PhoneTest.rbxl` (git-ignored, in the Tidewright folder; Workspace `TestBuild = true` + Layout B, coach,
  Ship V2 on; "TEST BUILD" tag; checked in Studio). **Next:** Jakub publishes it as a NEW private experience
  (`docs/TESTS-WHEN-UNLOCKED.md`, "The private test copy"), then tests 2, 3, 6.3 and 7 on his phone; test 4 (two
  players) and 5 (rejoin, branch with PR #7 + #9) in Studio. Then decisions: Layout B for players
  (`PhoneFirst.DEFAULT = "on"`), the four opening animations. **Zrzy69:** draft PRs #7 / #9 (rejoin) and #8 / #10
  (Silver) wait for his review; not merged.
- 2026-11-30 later (Claude): **Layout B is the approved phone design direction, NOT the players' default** (Jakub's
  correction: a commit had briefly made it the default; reverted). `Ui/PhoneFirst.DEFAULT = "off"`: players keep the
  old phone HUD; Studio preview with `DevPhoneFirst = "on"`. Client tests: `node test/client/run.js` (33/33).
  **Studio test 1 PASSED (30 Nov evening, all 10 steps; results in `docs/TESTS-WHEN-UNLOCKED.md`)**. It found and fixed
  one bug: a double tap on Agree agreed to the next offer too (`af4faff`). The tutorial's first-match-only memory also
  passed within a Studio session (test 6.1, 6.2). **Next:** tests 2-5 and 7 (real phone via a private test copy:
  Jakub's decision; two clients; rejoin branch), then Jakub's OK to set `PhoneFirst.DEFAULT = "on"`.
- 2026-11-30 day (Claude): **Phone HUD V2** (`prototypes/phone-first-hud/README.md`). Two layouts mocked up on real
  Studio backgrounds; Layout B "Ship's Log" built behind the Studio-only switch `DevPhoneFirst = "on"` (phones and
  matches only; off for players; PC and the old phone HUD unchanged). Tested in the Device Simulator at 844x390 and
  667x315: tutorial, orders, offers, ledger, Tide, fog, six homes (21/21 islands clear), 44-point targets, PC check,
  runTests 65/65, offline 66/66. The slim phone HUD (`DevPhoneHud`) is rejected by Jakub and stays off. **Waiting for
  Jakub:** Layout B yes/no, the four opening animations in words, then a real-phone test before "put it in".
  **Not tested yet:** a real phone; the "orders sealed, waiting" state (needs 2 players); the top-right corner vs
  Roblox's top bar on a real phone.
- 2026-11-30 (Claude): see `Check when back/OVERNIGHT-REPORT.md`. Ship V2 checks done, phone HUD prototype measured
  (9 -> 16 / 8 -> 15 islands clear), tutorial coach prototype playtested. **Next, waiting for Jakub:** approve Ship V2
  for players; "put it in" (or not) for the slim phone HUD and the coach. **Zrzy69:** draft PR #7 (rejoin) and #8
  (economy core), then wire Silver and BuyCosmetic. **Then:** the coach on a phone; the offer card vs toasts at
  667x315; Easy AI for a guided first match.
- 2026-11-29 night (Claude): **Ship V2 validation pass** (`Check when back/ship-v2-review/README.md`): central switch
  `ShipArt.DEFAULT = "v1"` + live Studio override, harbor ship (`Lobby/HarborShip`, LOD0 near / LOD2 far), shop
  preview (`Ui/ShipPreview`), playtested and measured. **Next:** re-shoot the shop preview, re-measure the harbor fix,
  Xbox / 1920x1080 pass, then stop for approval. Phone HUD (Ready over the toasts at 667x315) is its own stage.
- 2026-11-29 evening (Claude), branch `ui/art-pack-29nov`: **the v2 ship (Blender) test import is in, behind the
  Studio-only switch** (Workspace attribute `DevShipArt = "v2"`; v1 stays the default; Jakub approved a reversible
  test import, not a public replacement). Models in `assets/ShipsV2` (built by `tools/ShipV2Import.luau` from
  `prototypes/blender-ship/export_roblox.py`), board code in `src/client/Match/ShipArt.luau`. Checked without a
  playtest: offline tests 66/66, waterline, a fog/zoom fade fix. **Next, in order:** 1. a playtest with the switch on
  (PC + phone emulator: rings, selection, LOD swap at 225/265 studs, fog fades), with draw calls and memory read in the
  Developer Console; 2. `runTests`; 3. v1 check with the switch off; 4. LOD0 in the shop and harbor (not wired yet);
  5. Jakub's go before any public replacement; figureheads get their own checkpoints. Also made: the Captain's
  Briefing for Zrzy69 (`Check when back/captains-briefing/`, artifact link in REPORT.md).
- 2026-11-28 night (Claude): **Chandler shop: in the game** (Jakub: "put in"; was the prototype in `prototypes/chandler-shop/`): textures cut from
  ChatGPT's parts sheet, `ChandlerShop.luau` (layout, opening animation, buy stamp), compared with the reference. Waits
  for Jakub's "put it in"; then the real data needs Silver/cosmetics/BuyCosmetic from Zrzy69 (README there).
- 2026-11-28 evening (Claude), branch `ui/chart-table-hud` (draft PR #6 on top of #5). **Done:** the HUD rebuilt from
  Jakub's ChatGPT mockups: textures (`prototypes/hud-chart-table/textures`, ids in `Ui/Skin`), Figma kit + screens
  ("Tidewright HUD", RobloxUI team), `Style.plate`/`Style.button` as 9-slices, MatchHud/PactCards/RulesCard places
  (PC from the mockup; `Layout.compact` phone arrangement, `Layout.k`, `Layout.offerOnTop`). **Not done:** a playtest
  (low memory): check PC 1366x768, Galaxy A06, iPhone, iPad, Xbox in the device simulator for overlaps (the Tips card
  bottom left vs the island panel on phones; the toasts under the coin plate), the gold Ready text size, the island
  buttons' long labels ("Ask Dunmore for help"), the confirm card. `Layout.topRowRoom` is unused now (remove).
- 2026-11-28 night (Claude), branch `jakub/phone-console-layout` (draft PR on top of PR #4). **Done:** `Ui/Layout` (one
  scale for every HUD layer, the console TV safe area + 10% bigger, the middle lines narrow between the side columns,
  the offer card in the right column on screens too short for it and the island panel); device-simulator checks with 0
  overlaps on Galaxy A06, iPhone 7, iPad 10th, Xbox (all inside TV-safe); "Take a seat" prompts on the lobby chairs
  (`Lobby/Chairs`, chairs named Chair1..6 in `tools/LobbyColliders`). **Found:** at graphics quality 1 Roblox doesn't
  draw models ~470+ studs from the camera: from the match camera (~600) no island shows, only the sea; quality 2 loses
  the far row; 4+ is fine (`Check when back/phone-and-console/`). **Next:** Jakub checks a published test place on a phone;
  if islands are missing: a closer/steeper start camera and/or owner-coloured pins in the island labels (2D, drawn at
  any quality). Phase 4 left in Jakub's files: the Chandler shop UI (prototype first), the guided match's visuals.
- 2026-11-28 late (Claude), branch `jakub/console-controls-and-lobby-floor` (draft PR): PR #3 merged (onboarding,
  icons, sounds, Phase 3 models, Tide sailing on). **Done here:** controller support for the match
  (`Ui/GamepadControls`: sticks pan/zoom, A under a crosshair, D-pad up into the buttons, X Ready, Y Rules, B back;
  tested with the Studio-only `DevPadPress`; needs a real pad for the look), and **the harbor-town lobby is in the
  game** (Jakub: "work on the prototype more and then put in the game"): stalls, a net, a crane, lobster pots and gulls
  added, then `assets/Props/HarborTown.rbxm` placed by `tools/BuildWorld` where the deck was, with 38 invisible
  colliders from `tools/LobbyColliders.luau` (written by `prototypes/harbor-town/lobby.py`), a moored ship, the spawn
  behind the table. Afternoon light decided. **Next:** the phone check on a published test place (Jakub); console TV
  safe area (the HUD doesn't use `DeviceLayout`'s safe insets yet); Phase 4: chairs as seats, the notice board.
- 2026-11-28 evening (Claude), same branch: **Phase 3 started, the models are in** (Jakub: "put it in"). The bay is
  built from Jakub's Blender models (`assets/Islands`, `assets/Props/Dock`, `assets/Ships`; source
  `prototypes/phase3-harbor/harbor.py`, split by `tools/HarborKitImport.luau`), afternoon light (golden tried: too
  brown from the strategy camera), owner-coloured stone rims, medium ships with captain-coloured sails, forts on the
  island tops. **Left in Phase 3, in order:** 1. phone FPS **and draw distance** on a published test place (measured
  28 Nov night: graphics quality 1 draws no island from the match camera, see the note above; the board is Persistent,
  so streaming can't drop islands); 2. the Tide animation: **prototype done, waiting for Jakub** (`prototypes/tide-sailing`,
  switch `Workspace.TideSailing`; later put in); 3. small/large ships if the rules ever get ship sizes; 4. the
  harbor-town lobby (in the game, see above); 5. credit "93i Interactive" (CC BY-SA sky) in the
  game description before launch.
- 2026-11-28 (Claude, Jakub away all day), branch `jakub/onboarding-and-harbor-prototype`, draft PR #3, everything
  pushed; the full report is `Check when back/REPORT.md`. **Done:** quick teaching (lobby line, goal banner, "Your
  harbor" marker, 7 once-ever tips saved by `TipService`, the Rules of the bay card, "Blocked at X: 1 vs 2" in the
  report), drawn icons (`Ui/Icons`) instead of lettered badges, the Phase 3 prototype (`prototypes/phase3-harbor`,
  waiting for "put it in"), and the bay's sounds (`Match/MatchSounds`). runTests 65/65, offline 66/66.
  **Next, in order:** 1. Jakub reads the report, plays, says "put it in" or not for the prototype. 2. The dusk is too
  dark from the strategy camera (real bay and prototype): decide the Phase 3 light. 3. Jakub judges the sounds by ear.
  4. Upload `art/icons/PactIcons.png` once its folder is approved (Studio: Assistant Settings -> MCP Permissions),
  then set `Icons.SHEET`. 5. Funnel steps for the tips (Analytics) once the guided match exists (Phase 4).
- 2026-11-27 (Claude), Phase 2 on `gameplay/pacts`, everything pushed. **Playable vs AI without the fog look**:
  pacts, Oathbreaker, forts and blockades work end to end. Done today:
  - AI stage (5e36ee0): BotCaptain with forts, blockades, partners and kept promises; `BotDiplomat` (offers,
    answers, betrayal, gang-up); `Config/Lines`; Bots.spec through `Tests/BotMatch` (100 seeds offline, 40 in
    Studio). Every 9.3 band passes; **pact users win 57% of 400 seat-split matches**. One tuning pass: AIs also ask
    for help in races for empty islands (`Balance.AI.HELP_CONTESTED`), and an AI helper only declines when its ship
    guards a threatened harbor or faces 2+ ships (the spec's "any ship next to it" declined almost every ask).
  - Server stage (34f1f9b): MatchService on `View.payload`, lock re-read, `PactService`, `TalkService` (callouts),
    `MatchDevTools` (pacts, botOffer, fogTurns, fogAudit, payload, scenario, coin, fuzzRemotes). Studio: a full AI
    match with betrayals, runTests 60/60, fuzzRemotes clean, peace and help through the remotes.
  - Client stage (3bb2d30): offer and confirm cards (`Ui/PactCards`), the island panel's new buttons, captains
    marks and score, fort towers, blockade and support arrows, new toasts, AI lines as toasts. Checked by mouse in
    Studio: offer card, Agree, the knot, the panel, the confirm card.

  Later the same day (Jakub away, "continue"), all checked by mouse in Studio:
  - Fog look (e311092): `Match/FogView` (mist round islands out of sight, thicker Atmosphere, "Fog rolls in" /
    "The fog lifts"), ships fade at their berth when they leave sight and fade in when it lifts.
  - Island panel: More ▸ / ◂ Back pages (Fort was hidden behind the 4-button limit); after a move the ship stays
    selected 4 s so Ask for help can be pressed. Callout ▸ grid and pennants (`Ui/Callouts`, 668d2ff).
  - Toasts moved beside the offer card: at 667 x 315 they covered the panel (measured; no overlaps now).
  - Checked: peace -> Break it -> "-1" on my row and "Score 2/11 · 3 -1"; fog in and out; Fort via More; a blockade
    held; an AI's help ask agreed (my support filled in); my help ask declined with the AI's line; a callout pennant.

  **Next, in order:**
  1. The 2-player test (9.4 #3, Test tab -> Clients and Servers -> 2 players): needs Jakub, or two MCP clients.
  2. Sounds: the offer card plays a soft paper rustle (Pro Sound Effects 9125722939, 2.2 s, volume 0.35; Jakub to
     judge it). No licensed foghorn was found (only fan uploads of real ships): `SoundLevels` Foghorn stays "".
  3. Drawn icons for the peace knot and the broken chain (now lettered badges: the turns left, "-1").
  4. A review pass, then DESIGN.md 10.4 (the spec's changes to this design) and a pull request for Phase 2.

  **Known issue (watch for it):** in one Studio match the orders phase ended early twice (turns 3 and 4, a 300 s
  timer, nobody pressed Ready). A listener on the Ready remote later saw one Ready per click and the phase held, so
  it didn't come back. Maybe the MCP's click left the Ready button "pressed" when it reappeared under the mouse.
  If a player ever sees a turn skip, check `Ready` calls first.
  **Feel note:** the offer card sits over the top islands (G1, G2) and blocks taps there until it is answered.
- 2026-11-26 evening (Claude), Phase 2 on `gameplay/pacts`, stopped by Jakub, everything pushed. The plan is
  `docs/PHASE2-SPEC.md` (3 designs, 3 judges, one merged spec). **Done** (offline tests 60/60):
  - the pure rules: forts, blockade, support place, score = islands - broken pacts (`Rules.luau`), `Pacts.luau`,
    `Scenarios.luau` (84b46fa);
  - fog sight, the one client payload builder and the leak audit (`src/server/Match/View.luau`, 1594f84).
  
  **Next, in order:**
  1. The AI stage: BotCaptain with forts, blockades and pacts, `BotDiplomat.luau`, `Config/Lines.luau`, the
     pact-aware `Bots.spec`.
  2. The server (MatchService on View.payload, PactService, TalkService callouts, DevTools) and the client (pact
     cards, panel, fog view, callouts), side by side.
  3. A review pass, then a Studio playtest with Rojo on port 34880.

  To continue the same build workflow, use the script
  `~/.claude/projects/C--Users-jakub/49b8af5f-efdb-462e-bb3b-e288434a73a7/workflows/scripts/tidewright-phase2-build-wf_0510e4ec-204.js`
  with resume id `wf_0510e4ec-204`. The first two stages come back from cache; the AI stage starts over.
  
  Until the server stage lands, the game in Studio is behind the rules: MatchService still sends `Rules.toWire`, and
  supporting another captain's ship is refused. Phase 1 still plays.
- 2026-11-26 (Claude): Phase 1 done and tested by code and clicks in Studio. Not checked yet: a real phone (touch
  pan and pinch), two human players at one table, and the island names on screen (they are drawn on top of the world,
  which the MCP's screenshots leave out). Rojo was not connected in this session: files were copied into Studio by a
  read-only local file server. Connect Rojo (port 34880) before the next change.

### Done lately
- 2026-11-26: Phase 1 "Grey bay": rules engine (`src/shared/Rules.luau`), AI captains, match loop with timer and
  Ready, grey bay builder, strategy camera, tap orders, HUD, the Tide animation, 22 tests (`runTests`).
- 2026-11-26: folder, Rojo, Wally, Studio MCP, design draft, modules copied from roblox-brain.

### Notes for Claude
Write ideas, bugs and things that look wrong here (with the date and your name). Claude turns
each note into a to-do above at the start of a session.
- 2026-11-28 (Jakub's Claude), for Zrzy69: **the Chandler shop is in** (`src/client/Ui/ChandlerShop.luau`, opened from the
  Chandler's stall by `src/client/Lobby/Chandler.luau`), but it can't sell yet. It needs from the server: (1) `Config/Cosmetics`
  (id, category = Sails/Hull/Figureheads/Lanterns/Banners, name, one line, price in Silver, locked reason like "Harbor
  Charter"); (2) the player's `Silver` as a player attribute (the shop reads `player:GetAttribute("Silver")`) and the
  owned ids (an attribute or a remote); (3) a `BuyCosmetic` remote (item exists, not owned, enough Silver; take the
  Silver, add to `Owned`) that answers the client, so the shop can stamp the card (`ledger.markOwned(id)`). Until then Buy
  says "The Chandler takes Silver from the next update". The items now are placeholders (`Shop.DEMO`).
- 2026-11-28 (Jakub's Claude), for Zrzy69 to review in PR #3: to show "why a move failed", the rules engine's bounce
  event now carries `amount` (the mover's strength) and `power` (the strongest thing in its way; nil = your own ship),
  in `Rules.luau` + the `Event` type in `Pacts.luau`; `View.luau` never sends `power` in a fog window and the audit
  flags it (`Tests/Feedback.spec`). Also server-side: `Tips/TipService` (+ remote `TipSeen`, field `TipsSeen` in
  `DataTemplate`, one line in `init.server.luau`). Nothing else in your files changed.
- 2026-11-28 (Jakub's Claude): Studio logs "rbxassetid://203785492 failed: Asset type does not match" 3 times at
  every Play. Checked: no instance in the place, the server or the client holds it, and no script mentions it; it
  fails while Jakub's avatar loads (accessories). Not the game's; nothing to fix.
- 2026-11-30 (Jakub's Claude), for Zrzy69 to review: **first-match-only tutorial, prepared** (still Studio-only behind
  `DevTutorial`). Each finished lesson is saved like a tip: six ids added at the END of `src/shared/TipIds.luau`
  (`coach_harbor`, `coach_order`, `coach_ready`, `coach_tide`, `coach_result`, `coach_trust`). **No change in your
  files**: TipService, PlayerData and the `TipsSeen` save format are untouched; the coach sends `TipSeen(id)` like Tips
  does (rate limit 1/s, burst 8 is enough). Side effect: Analytics gets a "Tip seen" event per finished lesson (a free
  tutorial funnel). Logic in `src/client/Ui/CoachProgress.luau` (pure, tests `test/client/CoachProgress.spec`):
  start at the first unfinished lesson, wait for its moment (Tide lessons in a Tide), never repeat finished ones,
  `Coach.replay()` restarts from lesson 1 for a session without erasing. Studio: `DevTutorial = "replay"` replays every
  match. **Not verified with real saving** (Studio has no DataStores): needs the published place, see
  `docs/TESTS-WHEN-UNLOCKED.md` test 6.

- 2026-12-05 (Jakub's Claude, Q22 Stage D), for Zrzy69: ~~the whale needs `whaleSeed` and `startedAt` in the match
  state~~ **No longer needed (Q23, 6 Dec): nothing to do in your files.** The whale now runs on the server's clock
  (`workspace:GetServerTimeNow()`) and the match number, which every client already has
  (`src/client/Match/Whale/WhaleSchedule.luau`, offline tests in `art/production/ambient-whale/controller`). Studio
  Play: the running whale and a fresh "late joiner" computation agreed within 0.1 stud at 7 checks over 2.5 minutes.

- 2026-12-05 (Jakub's Claude, Q22 Stage E), for Zrzy69: Studio Play printed "Unable to cast value to Object" several
  times (`PactService` line 110 `fire`, `remote:FireClient(player, ...)` <- line 117 `aiOffers` <- line 311).
  **Cause found (Q23, 6 Dec): our Studio test calls, not the game.** `DevTools:Invoke(command, player, ...)` takes the
  player as the second value; the earlier tests called `Invoke("startMatch", "6")` and `Invoke("scenario",
  "helpfort")`, so `MatchService.start({ "6" })` seated the text "6" as seat 1's player, and the first private AI line
  to seat 1 failed. Studio Play, same build: `Invoke("startMatch", player, 6)` with autoplay, 11 turns: **0 errors**;
  `Invoke("startMatch", "6")`: the error 4 times in 40 s (same stack). Real players reach `MatchService.start` with a
  Player, so live games don't hit it. **Suggested hardening (your file, optional):** in `Util/DevTools.luau`'s
  `OnInvoke`, refuse a second value that isn't a Player: `assert(player == nil or (typeof(player) == "Instance" and
  player:IsA("Player")), "DevTools: the second value is the player")`. Not changed by me. This does not replace a
  multiplayer, reconnect or controller test (owner checklist, `art/production/INTEGRATION-PLAN.md`).

## 10. Open questions
Answered by Jakub, 2026-11-26:
- **18+ Incubator:** both of us fit, so we **apply before 7 Dec 2026** (plan in 10.1).
- **Age:** not locked to 18+. Designed for **15+** and adults, content rated Mild (ships sink, nobody dies on screen),
  R15-only avatars (the US 18+ payout rate still applies to adult spenders).
- **Publisher:** doesn't matter. Default: Jakub's account (the repo is his); change it any time before launch.

Still open:
1. Is 12 turns / ~20 minutes the right length, or should there also be a 6-turn "quick tide" (~10 min) for phones?
2. Are the names OK: Silver, Renown, Harbor Charter, Oathbreaker, Morning Tide?

### 10.1 Incubator application (deadline Sun 7 Dec 2026)
Applied through the Creator Dashboard (Jakub). The first Incubator sprint is about proving the core loop, so the
application is strongest with something playable. Plan:
- **By Thu 4 Dec:** Phase 1 (grey bay vs AI) plays a whole match in Studio; first pacts from Phase 2 if time allows.
- **Fri 5 Dec:** a 60-90 s video of one match (orders, the Tide, a capture, a pact) filmed in Studio, plus 2-3 pictures.
- **Sat 6 Dec:** the written pitch from this design: the gap (strategy 1.8% of top-100 players, Roblox asking for it),
  the audience (15+ and adults, phone-friendly because nothing is fast), the plan (phases 1-7), no pay-to-win.
- **Sun 7 Dec:** Jakub submits. Claude never fills in payment, ID or legal parts of the form.

## Sources
- Roblox Q3 2026 letter, Standout Games docs, 18+ DevEx rate, paid random items: see
  `../../roblox-brain/genres/what-to-build-late-2026.md`, section 7
- RDC 2026 announcements (turn alerts, push notifications): https://about.roblox.com/newsroom/2026/09/rdc-2026-the-world-needs-more-play,
  https://devforum.roblox.com/t/rdc26-what-we-announced/4865880, https://create.roblox.com/updates/roadmap
- Robux subscriptions: https://devforum.roblox.com/t/let-your-players-pay-for-subscriptions-within-experiences-in-robux/4552995,
  https://create.roblox.com/docs/production/monetization/subscriptions
- 18+ Incubator cohort 2: https://www.pocketgamer.biz/roblox-opens-applications-for-second-incubator-cohort-focused-on-18-games/,
  https://create.roblox.com/docs/creator-programs/incubator
- RoFront guides: https://allthings.how/rofront-explained-the-roblox-conquest-game-built-around-80-world-control/,
  https://beatcopgame.com/rofront-beginner-guide-best-strategies-tips/
- Diplomacy deadlines and dropouts: https://diplom.org/Zine/F2013M/Quarto/late.htm,
  https://www.lesswrong.com/posts/equYzBusBbqvi5gtK/lesswrong-diplomacy-game-2015
- Rival numbers: `roblox-brain/tools/rival-stats` on places 13563451042, 96170994244873, 79220012093766 (2026-11-26)

# Silver shop backend: a proposal (30 Nov 2026, Jakub's Claude, for Zrzy69's review)

**Status (1 Dec):** merged into `main` with PR #8 and #10 (no review comments on GitHub). `Shop/Economy`, `Shop/Ledger`
and `Config/Cosmetics` are on `main`, pure and tested. Still nothing is wired: no remote, no `init.server` change, no
`DataTemplate` change. Those are Zrzy69's files and need his OK.

**Not in scope:**
- the Robux Silver Pouch
- the reward amounts (`Economy.silverFor`'s numbers are still being decided)
- pact reward rules
- prices

## What already exists
- **PR #8, `Shop/Economy`:** buy, own, equip, and what a slot shows. Pure and tested.
- **PR #8, `Config/Cosmetics`:** 30 items, 5 slots, prices, and unlock keys.
- **`DataTemplate` (main):** `Silver`, `Owned`, `Equipped`, `LastMorningTide`, saved by ProfileStore with session
  locking (one server writes a save at a time).
- **Client, `Ui/ChandlerShop`:** reads `player:GetAttribute("Silver")`, needs the owned ids, and calls
  `ledger.markOwned(id)` after a sale (docs/DESIGN.md "Notes for Claude", 28 Nov).

## New on this branch: `Shop/Ledger` (pure, server only, `Tests/Ledger.spec`, 13 tests)
| Function | What it guarantees |
|---|---|
| `Ledger.clean(v)` | Silver is always a whole, finite number, 0 or more (NaN, inf, negative and text all become 0) |
| `Ledger.repair(data)` | run once on load: a damaged save is made safe; **a purchase is never deleted**, even for an id no longer in the catalog |
| `Ledger.buy(data, id, unlocks, Economy, priceOf)` | `Economy.buy` plus guards: a broken price never sells; a sale that would leave the wallet negative or richer is undone |
| `Ledger.award(data, key, amount)` | a match pays **once**: `key = game.JobId .. ":" .. matchNumber`; the save remembers the last 20 keys |
| `Ledger.checkCatalog(items, slots)` | the catalog is sane: unique ids, known slots, clean prices, unlock items cost no Silver, one free item per slot. The real catalog passes |

## Wiring plan (Zrzy69's files; in this order, each a small commit)
1. **`DataTemplate`:** add `RewardedMatches = {} :: { string }`. Safe: Reconcile fills it for old saves.
2. **`Remotes.EVENT_NAMES`:**
   - `BuyCosmetic` (client to server: `id: string`)
   - `EquipCosmetic` (client to server: `id: string`)
   - `ShopResult` (server to client: `{ id, ok, why }`)
3. **`Shop/ShopService.luau` (server):**
   - At startup: `Ledger.checkCatalog`. If it reports problems, warn and refuse every sale.
   - When PlayerData loads: `Ledger.repair(data)`, then publish the player attributes:
     - `Silver` (number)
     - `Owned` (`"a,b,c"`)
     - `Equipped` (`"sail=sails-crimson,..."`)
   - `BuyCosmetic`, checks in this order:
     1. rate limit (`RateLimit.new(2, 4)`)
     2. `type(id) == "string"` and `#id <= 40`
     3. the data is loaded
   - Then `Ledger.buy(...)`. **No yield between the check and the change**, so two buys in one frame can't both
     pass.
   - Then publish the attributes, `ShopResult`, and an Analytics economy *sink* event (Silver spent, item id).
   - `EquipCosmetic`: the same checks, then `Economy.equip`, publish, and `ShopResult`.
   - Unlocks: game passes from `Monetization/PassService` (`sea_chest`, `harbor_charter`); the badge
     `admiral_badge` from BadgeService, read once per session and cached. The Robux checkout is not touched.
4. **End of match (`MatchService`, when the phase becomes `over`):** for each seat still human (leavers get nothing,
   as `Economy.silverFor` says):
   - work out `amount = Economy.silverFor(result)` (amounts pending the design decision)
   - `Ledger.award(data, game.JobId .. ":" .. state.match, amount)`
   - update `LastMorningTide`
   - publish the attributes
   - send an Analytics economy *source* event
5. **Client (Jakub's side):** the Chandler reads `Silver` / `Owned` / `Equipped`, sends `BuyCosmetic` /
   `EquipCosmetic`, and stamps the card on `ShopResult.ok`. The ship art reads the player's own `Equipped`, and other
   captains' looks come in the match state per seat (later).

## Why each requirement holds
- **Server-authoritative:** the client only sends an item id. Prices, Silver, ownership and unlocks are all read on
  the server.
- **No duplicate purchase:** `Economy.canBuy` refuses an owned item, and check plus change run without a yield.
- **No negative Silver:** `Ledger.clean` on load and before every sale; the price is checked; an impossible result
  is undone.
- **Ownership is checked on equip:** `Economy.equip` and `Economy.owns`; a lapsed pass falls back to the free look.
- **Rejoin keeps purchases:** they live in the session-locked profile. `Ledger.repair` never removes one, and the
  "leaving and rejoining" test round-trips a wallet.
- **No duplicate match reward:** `Ledger.award` keys every payment by server and match.

## Open decisions (not made here)
- the Silver amounts per match and the "pact kept" reward (DESIGN 3.2 numbers are in PR #8 but disputed)
- prices
- a daily cap
- whether AI-only matches pay

## How to test
`node test/offline/run.js Ledger` (the whole suite on `main`, 1 Dec: 95/95). In Studio, after the wiring: see
`docs/TESTS-WHEN-UNLOCKED.md`. Studio can't prove saving; that needs the published place.

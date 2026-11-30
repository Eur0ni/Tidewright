# TIDEWRIGHT — OVERNIGHT DEVELOPMENT REPORT (night of 29-30 Nov 2026)

## Update (morning, after Kingdom Come was closed)
- **Ship V2: every planned check is done.** The shop preview is fixed (it was nearly black: the sky gradient tinted the
  ship) and re-shot at 1920x1080 with the copper bottom visible. The harbor fix is measured (phone start view 119k ->
  85k triangles). The Xbox layout plus controller A and X were checked through Studio's simulated buttons. Details:
  `ship-v2-review/README.md`. **Waiting for your approval** before players get it.
- **Phone HUD prototype measured** (`prototypes/phone-hud`): islands clear at the start view, all six seats:
  844x390 **9 -> 16** of 21, 667x315 **8 -> 15**. Ready/toasts overlap gone, PC unchanged. Say "put it in" to make it the
  phone default.
- **Tutorial prototype** (`prototypes/tutorial-coach`, switch `DevTutorial = "on"`): a coach that teaches the first
  turn through real play (your harbor, give an order, Ready, the Tide, what really happened to your ship, then the
  first peace offer or call for help). Playtested end to end on PC, 6 pictures. Not on a phone yet.
- Rojo stopped twice (once while I was away from it, once when two quick edits hit the same file); both times
  restarted and reconnected with a desktop click under the screen lock. Everything is in Studio and pushed.
- Studio's graphics quality is back on level 1.

**In one line:** most of the night had no room for Studio playtests (Kingdom Come stayed open; free memory 340-700 MB
against the 1.5 GB rule), so I did everything that can be verified without one, and stopped early because the weekly
usage limit was close (resets Thu 3 Dec).

## 1. Completed work
| What | Where | Verified by |
|---|---|---|
| Rojo for Tidewright had stopped; restarted and reconnected (screen lock taken and released) | port 34880 | Studio has the latest code (checked Sources) |
| **Rejoin**: a captain who leaves gets their seat back from the AI when they return (DESIGN 4.2, only half existed) | branch `gameplay/rejoin-seat`, **draft PR #7** (Zrzy69's files) | 3 new tests, offline 69/69 |
| **Economy core**: the documented Silver formula, cosmetic catalog, buy / own / equip rules, pure and tested, not wired | branch `gameplay/silver-economy`, **draft PR #8** | 5 new tests, offline 71/71 |
| **Slim phone HUD prototype** behind `DevPhoneHud = "v2"` (Studio only): smaller plates, captains strip (tap for names), Ready full size, toasts kept above Ready, re-centred camera | `ui/art-pack-29nov`, `prototypes/phone-hud/README.md` | compiles; **not seen in a playtest yet** |
| **Figurehead mount fix**: its 25 deg Blender turn was lost in Roblox (positions only); export, data, import and the 3 models fixed | `ui/art-pack-29nov` | Studio: Orientation (25,0,0), parts and textures unchanged |
| Figureheads / lanterns / banner / whale technical brief | `prototypes/blender-ship/FIGUREHEADS-BRIEF.md` | measured mount data |
| Gameplay and shop audits (below) | this file | code reading + tests |

## 2. Tests
- Offline (Luau CLI): 66/66 on the art branch; 69/69 with rejoin; 71/71 with the economy core.
- Studio `runTests` and a full v2 match ran last evening (65/65, see `ship-v2-review/README.md`); not re-run tonight.
- **Gameplay audit (Priority 3)**, against tests and code: secret orders, Ready, simultaneous Tide, moves, hold,
  support, blockade, launch, forts, strength and ties, pushes and sinking, peace, help, expiry, Oathbreaker -1, income,
  fog sight, AI seats, 11-island win and the turn-12 win (with tie-breaks) are all covered by passing specs, and last
  evening's v2 match played them for real. Gaps: **Silver is never earned** (not built, Phase 4); **rejoin** was missing
  (fixed in PR #7); **two humans at one table** never tested (needs Studio's Clients and Servers test).
- **Shop audit (Priority 5)**: the Ledger is UI only. Nothing awards Silver, there is no `BuyCosmetic` remote, `Owned` /
  `Equipped` in the save data are unused, the board ships never wear equipped looks, and a controller can close the
  book (B) but has no card navigation. Prices, locked reasons (Harbor Charter, Sea Chest, Admiral badge) and the
  12 sail/hull looks match the v2 art. Cosmetics can't touch gameplay (they only swap textures; the captain colour
  is reserved). Persistence and reconnects can't be audited until the server part exists.

## 3. Visual evidence
No new screenshots tonight (no playtest possible). Last evening's set: `ship-v2-review/` (sheet
`Tidewright-ship-v2-import-review.jpg`).

## 4. Changes
- `ui/art-pack-29nov` (Rojo serves it): f67c89e phone HUD prototype; caf5558 figurehead mount fix + brief.
- `gameplay/rejoin-seat` (draft PR #7), `gameplay/silver-economy` (draft PR #8): both from `main`, for Zrzy69.
- Nothing merged, nothing published, no player-facing default changed (ships v1, HUD as before).

## 5. Performance
Nothing new measured tonight. Last evening's measured numbers are in `ship-v2-review/README.md` B. The harbor-ship
LOD fix (LOD2 beyond 320 studs) is in Studio but **not re-measured**.

## 6. Blockers
1. **Memory**: Studio playtests need about 1.5 GB free; Kingdom Come kept 0.9-2.1 GB all night. Not closed by me.
2. Still waiting for a playtest: Ship V2 shop re-shoot after its fix, harbor fix re-measure, Xbox / 1920x1080 pass,
   phone HUD prototype screenshots at 844x390 and 667x315.
3. The server half of the shop (Silver, buying, equipping) is Zrzy69's: PR #8 gives him the tested core.

## 7. Decisions needed
1. Silver Pouch for Robux: the design says Silver is never sold, but lists the pouch (and the server grants it). Keep or drop?
2. Which pacts count as "kept to the end" for Silver, and does a captain who leaves early get anything? (PR #8)
3. After the playtest pass: approve Ship V2 for players, or more changes?

## 8. Recommended next task
With Kingdom Come closed (so Studio has room): "continue the ship test" = the four Ship V2 checks, then the phone
HUD prototype screenshots and island counts in the same session. After that, Zrzy69 reviews PR #7 and PR #8 and wires
the shop's server part. Not started tonight: the tutorial prototype (Priority 4), which needs a playtest to build well.

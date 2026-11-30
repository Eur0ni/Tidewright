# TIDEWRIGHT — OVERNIGHT DEVELOPMENT REPORT (29-30 Nov 2026, final)

One status per task. Columns: **Built** = code written and committed; **Auto** = automated tests (offline Luau CLI /
Studio `runTests`); **Studio** = seen working in a real Studio playtest; **Open** = not tested yet or not done.
The review package with every screenshot: `acceptance-package/` (README, PDF, picture sheets).

| # | Task | Built | Auto | Studio | Open | Final status |
|---|---|---|---|---|---|---|
| 1 | Ship V2 import (3 LODs, 12 looks, captain colour, rings, LOD swap) | yes | rules suites unaffected (65/65, 66/66) | yes: harbor, shop, board, phone, Xbox | real phone, real gamepad | **Done, waiting for approval to give players** |
| 2 | V1/V2 switch, V1 default | yes (`ShipArt.DEFAULT = "v1"`, Studio-only override) | - | yes: live switch both ways | - | **Done** |
| 3 | Harbor ship V2 (LOD0 near, LOD2 far) | yes | - | yes, measured | - | **Done** |
| 4 | Shop preview with the real ship | yes | - | yes, 1920x1080, crimson + copper | phone size (too small to judge in Studio) | **Done, waiting for approval** |
| 5 | Figurehead mount keeps its 25 deg turn | yes | - | yes (Orientation 25,0,0 in Studio) | figureheads themselves (not modelled) | **Done** |
| 6 | Slim phone HUD prototype (`DevPhoneHud`) | yes | - | yes, 844x390 and 667x315, PC unchanged | real phone; offer card vs toasts; panel vs toasts edge | **Prototype done, waiting for "put it in"** |
| 7 | First-match coach prototype (`DevTutorial`) | yes | - | yes, PC, end to end | phone; first-match-only rule | **Prototype done, waiting for "put it in"** |
| 8 | Rejoin gives the seat back (draft PR #7) | yes | 3 new tests, offline 69/69 | no (needs 2 clients) | 2-client test | **Built, waiting for Zrzy69's review** |
| 9 | Economy core (draft PR #8) | yes, pure, not wired | 5 new tests, offline 71/71 | no (nothing wired) | remotes, saving, shop wiring | **Built, waiting for Zrzy69 + design answers** |
| 10 | Gameplay audit (20 rules) | - | covered by specs | full AI matches played (29 Nov) | Silver earning not built; 2 humans at one table | **Audit done; 2 gaps recorded** |
| 11 | Shop audit | - | - | Ledger UI checked | server side not built (see package 5) | **Audit done** |
| 12 | Figureheads / lanterns / whale brief | doc | - | - | modelling | **Done (brief only)** |
| 13 | Captain's Briefing (co-owner showcase) | page | - | - | - | **Done (29 Nov)** |

**Test results on the final code (30 Nov):** Studio `runTests` 65 run, 65 passed. Offline 66/66 (art branch); 69/69 on
PR #7; 71/71 on PR #8. No errors from the new code in the Output during the playtests.

**Blockers met and cleared:** low memory overnight (playtests only after Kingdom Come was closed); Rojo stopped three
times and Studio crashed once (restarted and reconnected each time; nothing lost, all in Git).

**Nothing merged, nothing published, every new feature off by default.**

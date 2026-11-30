# Phone HUD V2: phone-first match screen (prototype)

**Status (30 Nov 2026):** Jakub and ChatGPT approved Layout B "Ship's Log" as the phone **design direction**, not as
the players' default. **Players keep the old phone HUD** (`PhoneFirst.DEFAULT = "off"`). B is shown only in Studio
with the switch below. PC, tablets and consoles are unchanged. Turning B on for players needs Jakub's explicit OK
after the Studio and real-phone tests (`docs/TESTS-WHEN-UNLOCKED.md`).

## How to see it
Studio only, with the Device Simulator on a phone (landscape), during a match:

```lua
workspace:SetAttribute("DevPhoneFirst", "on")   -- Layout B ("off" or nil = the old phone HUD)
workspace:SetAttribute("DevTutorial", "on")     -- optional: the first-match coach on top (off for players)
```

It is used only when the screen is phone-sized (`Layout.compact()`: under about 490 points tall) and a match is running.
The switch works live, also mid-match. **When approved for players:** `PhoneFirst.DEFAULT = "on"` in
`src/client/Ui/PhoneFirst.luau` is the whole change; `"off"` again is the rollback. Tests of the switch:
`node test/client/run.js` (`test/client/PhoneFirst.spec.luau`).

## Phase A: two layouts (mockups, real Studio backgrounds)
`mockups/index.html` (viewer), `mockups/compare-844.jpg` and `compare-667.jpg` (A on the left, B on the right, one row
per state: normal map, island selected, offer open, captains open, tutorial, Ready). Labelled MOCKUP.

- **A, "Deck Tray":** turn/coin plaque top right, a rail of round buttons on the left (Captains, Pacts, Rules), orders
  in a tray that slides up from the bottom. The camera has to push the chosen island up above the tray, and on the
  small phone the far third of the bay goes off screen while orders are open.
- **B, "Ship's Log" (chosen):** a 150-point column on the right holds everything for this turn, top to bottom: turn,
  clock, coin and islands; the orders for the chosen island (two buttons per row); Ready at the bottom right, under the
  right thumb. Bottom left: Captains, Pacts (a wax seal) and Rules. Offers open as a parchment card in the left column;
  the captains' ledger covers the left column. The coach's lessons and tips use a strip at the top middle.

### Why B
| What we need | A, Deck Tray | B, Ship's Log |
|---|---|---|
| Bay free while giving orders | tray covers the bottom third; camera must move | log never moves; bay stays put |
| Ready always easy | moves when the tray opens | always the same place, bottom right |
| Offer card, orders and tutorial never in one place | tray and offer card both want the bottom | 3 separate places: left, right, top middle |
| Smallest phone (667x315) | tray too tall: two stages needed | header folds to one line, orders still fit |
| Thumbs | orders in the middle of the screen | orders and Ready under the right thumb, diplomacy under the left |

## Phase B: what was built
New: `src/client/Ui/PhoneFirst.luau` (the switch, shared places), `src/client/Ui/PhoneHud.luau` (Layout B).
Small hooks (each does nothing while the switch is off): `Ui/MatchHud` (its plates step aside, `panelState` and
`pressPanel` let the log use the same orders), `Ui/PactCards` (one offer card, never two; confirm card in the free bay),
`Ui/RulesCard`, `Ui/Tips` (tips and the goal banner in the top strip), `Ui/Coach` (rings on the real control, card never
covers its target, 44-point "Got it" on phones), `Ui/Style` (`getColor`), `Match/StrategyCamera` (`keepInView`: a
chosen island under the log glides into the free bay), `init.client.luau`. No rules, server, remote or money changes.

- Orders use the existing order logic: the same buttons the old panel shows (Hold, Support, Ask for help, Blockade,
  Launch, Fort, Peace, Callout, More/Back). Buttons are 66x44 with an icon; long names shortened ("Ask Brannoch").
- Short screens (under 340 points): the log's header folds to one line ("T 1/12 · 14:17 · 4") while orders are open,
  and the hint line goes when it buys another row of buttons.
- **Opening animations (proposed in words, need your yes):** orders unfold downward from under the header like a page
  turning down (0.2 s); the offer card slides in from the left edge with the paper rustle and the Pacts seal bounces
  once; the captains' ledger rises from the bottom-left buttons (0.2 s); the coach's brass ring pulses slowly.

## Phase C: tested in Studio (30 Nov)
Device Simulator, custom phones "Tidewright phone 844x390" (viewport 843x368) and "667x315" (viewport 666x293), solo
match against 5 AI captains, Ship V2 art on. Mouse clicks stand in for taps. Screenshots in `shots/` (real Studio).

| Test | Result |
|---|---|
| Tutorial lessons 1-5 + trust lesson, 844 and 667 | ring on: your harbor, a free neighbour, Ready, Agree. Lesson 3 only after the server accepted the move. Card never over its target (checked: card vs offer card no overlap; ring centre = Agree centre). |
| Orders from the log | 844: 4 orders + hint, then 5 orders in 3 rows. 667: header folds, 4 orders + hint; 5 orders without hint. |
| Peace offer Agree (667) | server made the pact ("pact 1 peace 1-2"); the next offer waits under the seal. |
| Call for help (844) | card shows the full text; one card only, also when the switch flips mid-offer (fixed today). Help Agree made a help pact and the automatic support order (earlier run the same day, before the last fixes). |
| Captains ledger | 844 and 667: all 6 names fit (TextFits on every row), × closes it, coach card steps aside while it's open. |
| Ready, Tide, fog | Ready -> Tide -> turn 2 "Fog rolls in"; lesson 4 during the Tide, lesson 5 "What happened" after. |
| Camera nudge | island Deepmoor placed at the log's edge, tapped with a real click on the map: orders opened and the camera glided it 21 points clear of the log. |
| Six home positions | all 21 islands visible and clear of the HUD at the start view, for all 6 seats, at both sizes; at 667 also with the offer card open. With an extra 18-point safety margin, 17 of 21 are clear: 4 home islands sit close to a screen edge or HUD piece (visible and tappable). Camera model checked against the real camera (52°, 600 studs). |
| Touch targets | every visible log/left/ledger/offer button 44x44 or bigger. Coach "Got it" was 86x29 on phones and a simulated tap missed it; now 94x45 (measured at 667) and the tap works. |
| Overlaps | no two HUD pieces overlap in the normal and offer states (measured at both sizes). |
| PC regression | switch on at PC size (1782x812): PC HUD unchanged, phone HUD off. Phone with switch off: old phone HUD back, also mid-match (fixed today). |
| Automated tests | Studio `runTests`: 65 run, 65 passed. Offline (`node test/offline/run.js`): 66 run, 66 passed. |
| Output | no script errors (only the usual Studio notes: no saving in Studio, pass ids not set, one old asset warning). |

## Not tested / limits (honest list)
- **No real phone.** Everything above is the Studio Device Simulator with mouse clicks. Real thumbs, real notches and
  real phone speed are untested.
- **"Orders sealed, waiting for others" state:** in a solo test the AI captains are ready at once, so Ready goes straight
  to the Tide. Needs a 2-player test (Studio Test > 2 players, or two phones).
- Roblox's top bar: the log's header sits in the top-right corner, assuming Roblox keeps that corner free on phones.
  Check on a real phone. The left column starts below the top bar.
- Safe areas: `ScreenInsets = DeviceSafeInsets`; our custom phones have no notch.
- Console: not run on a console simulator. The switch needs `Layout.compact()` (a phone screen), so consoles keep the
  console HUD.
- A tip card that is already open when the switch flips stays where it was until the next tip (switch is dev-only).
- Portrait: the game is landscape only.

## Decisions for Jakub
1. ~~Layout B as the direction for phones?~~ Yes, as the design direction (Jakub and ChatGPT, 30 Nov).
2. The four opening animations above, in words: yes / change? (built as described; easy to change)
3. Turn B on for players (`DEFAULT = "on"`): only after the Studio and real-phone tests pass and Jakub says so.
4. First-match-only tutorial: see docs/DESIGN.md "Notes for Claude" (needs one shared tip id; can only be proven
   once the place is published, because Studio has no saving).

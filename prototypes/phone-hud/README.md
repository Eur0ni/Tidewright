# Slim phone HUD (PROTOTYPE, not on for players)

Goal: on a phone the match HUD leaves most of the bay visible, while every function stays.
Measured 29 Nov with the real HUD (today's layout): at the start camera only **9 of 21** islands are clear of the
plates at 844x390 and **8 of 21** at 667x315; at 667x315 the toasts run under Ready.

## Switch
Studio only: Workspace attribute `DevPhoneHud` = `"v2"` (live; clear it to go back). Only phones change
(`Layout.compact()`, under 600 HUD pixels tall); PC and console never see it. Players never see it (the check needs
`RunService:IsStudio()`).

## What it does (all in `src/client/Ui/MatchHud.luau`, search "slim")
- The clock, the coin plate (with Rules) and the captains list shrink to 78% with a `UIScale` each, so their own
  layouts and anchor corners stay as they are (top middle, top right, top left).
- The captains list folds into a **strip**: the colour dot, the pact marks (peace knot with turns left, help oars,
  Oathbreaker chain with its -1) and the score. One tap on it opens the full list with names; another folds it.
- **Ready** and the island order buttons keep their full size (Ready stays the biggest, brightest thing).
- The toasts stop above Ready (they clip the oldest line instead of running under the button).
- The start camera is re-centred on the free area (the same move as the ship test, `StrategyCamera.start`),
  at the game's normal distance.

## Not done / to check (needed a playtest; the laptop had ~400 MB free all night)
- Screenshots at 844x390 and 667x315, PC unchanged, with islands-clear counts for all six seats (the measuring script
  is in `Check when back/ship-v2-review/README.md` C.).
- Touch target of the Rules button at 78% (should stay >= 44 pt).
- The offer card and the tips card still use their own places (Ui/PactCards, Ui/Tips): next step is to make them
  smaller on phones or dock them in the right column.
- An opening animation for the expanded captains list (Jakub's rule: each menu its own, agreed in words first).

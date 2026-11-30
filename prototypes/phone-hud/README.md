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

- The tips card (Ui/Tips) sits right of the strip at the top, at 85%, instead of over the middle of the bay.

## Measured 30 Nov (Studio playtests, custom devices of exactly these sizes, real HUD)
Islands clear of the permanent plates (clock, coin, captains, Ready) at the start camera, every seat:

| Screen | Before (old HUD, old view) | Re-centred view only | Slim HUD + re-centred |
|---|---:|---:|---:|
| 844 x 390 | 9 / 21 | 15 / 21 | **16 / 21** |
| 667 x 315 | 8 / 21 | 12 / 21 | **15 / 21** |

All six seats gave the same count. Plate sizes at 844x390: captains 164 -> 62 points wide, clock 178x65 -> 141x50,
coin plate 272x41 -> 214x32; Ready unchanged. The toasts now end above Ready (overlap gone). PC with the switch on:
every plate full size, no strip (checked). Tapping the strip opens the named list; another tap folds it.
Pictures: `shots/` (before / after at both sizes, list open).

## Still to do
- The offer card and the toasts share the right column at 667x315 (they overlapped before this prototype too).
- Touch target of the Rules button at 78% (should stay >= 44 pt; not measured).
- An opening animation for the expanded captains list (Jakub's rule: each menu its own, agreed in words first).
- Jakub's verdict: "put it in" makes it the phone default (one line: drop the IsStudio/attribute check in slim()).

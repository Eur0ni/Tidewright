# Tidewright

A turn-based harbor strategy game for older players (15+ and adults), moody realistic look. 4-6 captains (empty seats
are AI captains) give their ships orders at the same time, then all ships move together; pacts can be made and broken.
Win by owning 11 of 21 islands, or the most after 12 turns (~20 minutes). A "one turn a day" slow mode comes later.
Pick #5 from `../roblox-brain/genres/what-to-build-late-2026.md`. Built by Jakub and Zrzy69.

The shared rules for all Roblox games are in `../CLAUDE.md` (the RobloxGames folder) and load
by themselves. This file only has what's special about this game. The design, the roadmap and
what's unfinished are in [docs/DESIGN.md](docs/DESIGN.md): read it before building a system,
keep it updated, and work in the roadmap's phase order.

**Status (2026-11-26):** design draft waiting for approval. No gameplay code until Jakub approves it.

## Folders (see default.project.json)
- `src/server` → `ServerScriptService.Server` (start script: `init.server.luau`)
- `src/client` → `StarterPlayer.StarterPlayerScripts.Client`
- `src/shared` → `ReplicatedStorage.Shared` (configs in `Shared/Config`, remotes in `Shared/Remotes`)
- `tools` → `ServerStorage.Tools`: builder scripts. Build the map in Edit mode with
  `require(game.ServerStorage.Tools.BuildWorld:Clone())`, then save the place.
- `ServerPackages` → Wally packages (ProfileStore). Run `wally install` after cloning.
- File names: `Name.server.luau` = Script, `Name.client.luau` = LocalScript, `Name.luau` =
  ModuleScript, `init.*.luau` makes the folder itself the script.
- The rules engine (`src/shared/Rules`, planned) is pure Luau with no Roblox calls, so it can be tested offline with
  the Luau CLI (`../roblox-brain/lessons/test-a-module-offline-with-the-luau-cli.md`). Keep it that way.

## Modules from roblox-brain
Copied 2026-11-26, unchanged except their config parts:
- `src/shared/Remotes.luau` (add remotes to `EVENT_NAMES`), `src/server/Util/RateLimit.luau`
- `src/server/Data/PlayerData.luau` + `DataTemplate.luau` (currency field `Silver`)
- `src/server/Util/DevTools.luau` (Studio-only test commands)
- `src/shared/Config/Monetization.luau` + `src/server/Monetization/PassService.luau`, `ReceiptProcessor.luau`
  (the real items come in Phase 5)
- `src/server/Analytics.luau` (onboarding steps: never rename or reorder, only add at the end)
- `src/client/Ui/` DeviceLayout files (phone / console HUD)
- `src/shared/SoundLevels.luau`, `src/shared/AssetLoader.luau`, `tools/PropKit.luau`

## DevTools commands (Studio only)
`game.ServerStorage.DevTools:Invoke("help")` lists them. Built in: `getData`, `setField`.
Game: `runTests [filter]` (rules and 40 AI matches; run before every pull request), `startMatch [seats]` (you +
AI captains), `timers [orders tide report]` (seconds; no numbers = normal), `autoplay [true/false]` (AI plays your seat
too), `skipPhase`, `matchInfo`, `pending` (your orders this turn).

## Who works on what (proposal, see docs/DESIGN.md 8)
- **Zrzy69, the rules:** `src/shared/Rules/**`, `src/server/**`, `src/shared/Config/**`. Branches `gameplay/<thing>`.
- **Jakub, what you see and hear:** models (`assets/**`), map builders (`tools/**`), `src/client/**`,
  `src/shared/SoundLevels.luau`. Branches `art/`, `ui/`, `map/`.
- Shared: `src/shared/Remotes.luau` and `docs/DESIGN.md`: pull first, small separate commits.
When working for one of them, stay in that person's files. If a change needs the other person's files, write it in
"Notes for Claude" in docs/DESIGN.md instead.

Two copies of the game, like Snow Day Shovelers: each person has their own place and their own `rojo serve`; Git keeps
them the same. Never Team Create. Jakub's copy: `Tidewright.rbxl` in this folder (not published yet), `rojo serve` on
port 34880 (`servePort` in default.project.json). Map: `require(game.ServerStorage.Tools.BuildWorld:Clone())`.

## Git
GitHub: https://github.com/Eur0ni/Tidewright (private, Zrzy69 invited with write access). Pull `main`, work on a branch, pull request to merge.

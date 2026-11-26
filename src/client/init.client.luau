--!strict
-- Client entry point: starts every client system (UI, effects).

local Players = game:GetService("Players")

local player = Players.LocalPlayer
print(`[Client] Hello, {player.Name}!`)

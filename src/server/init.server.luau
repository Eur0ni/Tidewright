--!strict
-- Server entry point: starts every server system. PlayerData.init() always goes last, so every
-- module has registered its callbacks before the first player loads.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

require(ReplicatedStorage.Shared.Remotes).init()

-- Game systems: require(script.Folder.Module).init()

require(script.Util.DevTools).init() -- Studio only
require(script.Data.PlayerData).init() -- last

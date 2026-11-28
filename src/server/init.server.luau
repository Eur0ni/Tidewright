--!strict
-- Server entry point: starts every server system. PlayerData.init() always goes last, so every
-- module has registered its callbacks before the first player loads.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

require(script.Analytics).init()
require(ReplicatedStorage.Shared.Remotes).init()

-- Game systems
require(script.Match.MatchService).init()
require(script.Tips.TipService).init() -- which tips each player has seen (onboarding)

-- The Silver Pouch (docs/DESIGN.md section 5). Changes data only, never yields.
local ReceiptProcessor = require(script.Monetization.ReceiptProcessor)
ReceiptProcessor.handle("silver", function(_player, data, product)
	data.Silver += product.minAmount or 0
end)

require(script.Monetization.PassService).init()
ReceiptProcessor.init()
require(script.Tests.TestRunner).init() -- Studio: dev command runTests
require(script.Util.DevTools).init() -- Studio only
require(script.Data.PlayerData).init() -- last

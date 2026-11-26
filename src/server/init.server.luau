--!strict
-- Server entry point: starts every server system. PlayerData.init() always goes last, so every
-- module has registered its callbacks before the first player loads.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

require(script.Analytics).init()
require(ReplicatedStorage.Shared.Remotes).init()

-- Game systems: require(script.Folder.Module).init()  (Match, Pacts, Bots come in Phase 1-2)

-- The Silver Pouch (docs/DESIGN.md section 5). Changes data only, never yields.
local ReceiptProcessor = require(script.Monetization.ReceiptProcessor)
ReceiptProcessor.handle("silver", function(_player, data, product)
	data.Silver += product.minAmount or 0
end)

require(script.Monetization.PassService).init()
ReceiptProcessor.init()
require(script.Util.DevTools).init() -- Studio only
require(script.Data.PlayerData).init() -- last

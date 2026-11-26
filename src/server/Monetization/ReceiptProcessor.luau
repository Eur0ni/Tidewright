--!strict
-- The one ProcessReceipt for developer products. Each purchase is granted at most once and is
-- saved before Roblox hears PurchaseGranted (PlayerData.processPurchase), so nothing is lost or
-- doubled even if the server crashes mid-purchase. Roblox retries NotProcessedYet later.
-- From roblox-brain/modules/Purchases.
--
-- Usage (server):
--   ReceiptProcessor.handle("coins", function(player, data, product)
--       data.coins += math.max(product.minAmount or 0, ...) -- change data only, never yield
--   end)
--   ReceiptProcessor.onGranted(function(player, product) --[[ thank-you message ]] end)
--   ReceiptProcessor.init()

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Monetization = require(ReplicatedStorage.Shared.Config.Monetization)
local PlayerData = require(script.Parent.Parent.Data.PlayerData)

export type Grant = (Player, PlayerData.Data, Monetization.Product) -> ()
type GrantedCallback = (Player, Monetization.Product) -> ()

local handlers: { [string]: Grant } = {}
local grantedCallbacks: { GrantedCallback } = {}

local ReceiptProcessor = {}

-- Registers the function that grants every product of `group` (Monetization.Product.group).
function ReceiptProcessor.handle(group: string, grant: Grant)
	assert(handlers[group] == nil, `Two handlers for product group "{group}"`)
	handlers[group] = grant
end

-- fn runs after a purchase was granted for the first time (e.g. a thank-you toast, effects).
function ReceiptProcessor.onGranted(fn: GrantedCallback)
	table.insert(grantedCallbacks, fn)
end

-- Grants one purchase of `product`. DevTools calls this with a made-up purchaseId to test
-- without Robux: the same id twice must only grant once.
function ReceiptProcessor.grant(player: Player, product: Monetization.Product, purchaseId: string): Enum.ProductPurchaseDecision
	local grant = handlers[product.group]
	if not grant then
		warn(`[ReceiptProcessor] No handler for product group "{product.group}" ({product.key})`)
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	local grantedNow = false
	local decision = PlayerData.processPurchase(player, purchaseId, function(data)
		grant(player, data, product)
		grantedNow = true
	end)
	if grantedNow then
		for _, fn in grantedCallbacks do
			task.spawn(fn, player, product)
		end
	end
	return decision
end

local function processReceipt(receipt: { PlayerId: number, ProductId: number, PurchaseId: string }): Enum.ProductPurchaseDecision
	local player = Players:GetPlayerByUserId(receipt.PlayerId)
	if not player then
		return Enum.ProductPurchaseDecision.NotProcessedYet -- granted when they come back
	end
	local product = Monetization.productByAssetId(receipt.ProductId)
	if not product then
		warn(`[ReceiptProcessor] Unknown product {receipt.ProductId}`)
		return Enum.ProductPurchaseDecision.NotProcessedYet
	end
	return ReceiptProcessor.grant(player, product, receipt.PurchaseId)
end

function ReceiptProcessor.init()
	MarketplaceService.ProcessReceipt = processReceipt -- set exactly once, only here

	if RunService:IsStudio() then
		local missing = {}
		for _, product in Monetization.PRODUCTS do
			if product.assetId == 0 then
				table.insert(missing, product.key)
			end
			if not handlers[product.group] then
				warn(`[ReceiptProcessor] Product "{product.key}" has no handler for group "{product.group}"`)
			end
		end
		if #missing > 0 then
			print(`[ReceiptProcessor] Product ids not set yet (Config/Monetization): {table.concat(missing, ", ")}`)
		end
	end
end

return ReceiptProcessor

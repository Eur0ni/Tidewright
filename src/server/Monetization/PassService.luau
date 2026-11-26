--!strict
-- Game passes. Ownership is checked with Roblox on join (retried) and saved in data.passes, so
-- pass effects already work while the check runs, and keep working if Roblox is down. Buying one
-- in game grants it right away. Each pass is mirrored as a "Pass_<key>" Player attribute for the
-- shop UI. Game code asks PassService.owns(player, key).
-- From roblox-brain/modules/Purchases.

local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Monetization = require(ReplicatedStorage.Shared.Config.Monetization)
local PlayerData = require(script.Parent.Parent.Data.PlayerData)

local CHECK_TRIES = 3

type GrantedCallback = (Player, Monetization.Pass) -> ()

local grantedCallbacks: { GrantedCallback } = {}

local PassService = {}

local function publish(player: Player, data: PlayerData.Data)
	for _, pass in Monetization.PASSES do
		player:SetAttribute(`Pass_{pass.key}`, data.passes[pass.key] == true)
	end
end

local function ownsAsync(player: Player, assetId: number): boolean?
	for try = 1, CHECK_TRIES do
		local ok, owned = pcall(MarketplaceService.UserOwnsGamePassAsync, MarketplaceService, player.UserId, assetId)
		if ok then
			return owned
		end
		task.wait(2 * try)
	end
	return nil -- unknown: keep what was saved
end

local function check(player: Player, data: PlayerData.Data)
	publish(player, data)
	for _, pass in Monetization.PASSES do
		if pass.assetId ~= 0 then
			local owned = ownsAsync(player, pass.assetId)
			if owned ~= nil and player.Parent == Players and PlayerData.get(player) == data then
				data.passes[pass.key] = owned
			end
		end
	end
	if player.Parent == Players then
		publish(player, data)
	end
end

-- True if the player owns the pass (as far as we know).
function PassService.owns(player: Player, key: string): boolean
	local data = PlayerData.get(player)
	return data ~= nil and data.passes[key] == true
end

-- Gives a pass (after a purchase, or from DevTools in Studio).
function PassService.grant(player: Player, key: string): boolean
	local data = PlayerData.get(player)
	local pass = Monetization.pass(key)
	if not data or not pass then
		return false
	end
	data.passes[key] = true
	publish(player, data)
	for _, fn in grantedCallbacks do
		task.spawn(fn, player, pass)
	end
	return true
end

-- Takes a pass away again (DevTools only; a real purchase is never taken back here).
function PassService.revoke(player: Player, key: string): boolean
	local data = PlayerData.get(player)
	if not data then
		return false
	end
	data.passes[key] = nil
	publish(player, data)
	return true
end

-- fn runs when a pass is granted (a thank-you toast, switching its effect on).
function PassService.onGranted(fn: GrantedCallback)
	table.insert(grantedCallbacks, fn)
end

function PassService.init()
	PlayerData.onLoaded(check)

	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player: Player, assetId: number, purchased: boolean)
		if not purchased or assetId == 0 then
			return
		end
		for _, pass in Monetization.PASSES do
			if pass.assetId == assetId then
				PassService.grant(player, pass.key)
			end
		end
	end)

	if RunService:IsStudio() then
		local missing = {}
		for _, pass in Monetization.PASSES do
			if pass.assetId == 0 then
				table.insert(missing, pass.key)
			end
		end
		if #missing > 0 then
			print(`[PassService] Game pass ids not set yet (Config/Monetization): {table.concat(missing, ", ")}`)
		end
	end
end

return PassService

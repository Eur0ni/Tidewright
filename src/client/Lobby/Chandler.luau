--!strict
-- The Chandler (docs/DESIGN.md 2.1): the goods stall right of the spawn (Workspace.Dock.Colliders.Chandler, built by
-- tools/BuildWorld from tools/LobbyColliders) gets an "Open the ledger" prompt that opens the shop (Ui/ChandlerShop).
-- Only in the lobby and after a match; a match starting closes the book. Until the server sells cosmetics (Silver on
-- the player, a BuyCosmetic remote: Notes for Claude in docs/DESIGN.md), Buy only says that buying comes soon.

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local MatchState = require(script.Parent.Parent.Match.MatchState)
local ChandlerShop = require(script.Parent.Parent.Ui.ChandlerShop)
local Strings = require(script.Parent.Parent.Ui.Strings)
local ShipPreview = require(script.Parent.Parent.Ui.ShipPreview)

local Chandler = {}

local player = Players.LocalPlayer
local ledger: ChandlerShop.Ledger? = nil
local prompt: ProximityPrompt? = nil

local function shopOpenNow(): boolean
	return MatchState.phase == "lobby" or MatchState.phase == "over"
end

function Chandler.isOpen(): boolean
	return ledger ~= nil and ledger.isOpen()
end

function Chandler.close()
	if ledger and ledger.isOpen() then
		ledger.close()
	end
end

-- While the book is open the HUD and the Rules button step aside (their words showed through between the ribbons).
local function showOthers(visible: boolean)
	for _, name in { "MatchHud", "RulesCard" } do
		local g = player.PlayerGui:FindFirstChild(name)
		if g and g:IsA("ScreenGui") then
			g.Enabled = visible
		end
	end
end

local function refresh()
	if not Chandler.isOpen() then
		showOthers(true)
	end
	if prompt then
		prompt.Enabled = shopOpenNow() and not Chandler.isOpen()
	end
	if not shopOpenNow() then
		Chandler.close()
	end
end

local function getLedger(): ChandlerShop.Ledger
	local existing = ledger
	if existing then
		return existing
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "ChandlerShop"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = false
	gui.DisplayOrder = 5 -- over the HUD and the Rules card
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = player:WaitForChild("PlayerGui")
	local made = ChandlerShop.build(gui, {
		silver = function(): number?
			local amount = player:GetAttribute("Silver")
			return if type(amount) == "number" then amount else nil
		end,
		onBuy = function(_item: ChandlerShop.Item)
			if ledger then
				ledger.note(Strings.SHOP_SOON)
			end
		end,
		onClose = refresh,
		preview = ShipPreview.draw, -- the v2 ship test: the real ship in the preview (paintings while it's off)
	})
	ledger = made
	return made
end

function Chandler.init()
	MatchState.onChanged(refresh)
	task.spawn(function()
		local dock = Workspace:WaitForChild("Dock", 60)
		local colliders = dock and dock:WaitForChild("Colliders", 30)
		local stall = colliders and colliders:WaitForChild("Chandler", 10)
		if not (stall and stall:IsA("BasePart")) then
			return -- an older map without the named stall
		end
		local p = Instance.new("ProximityPrompt")
		p.Name = "OpenLedger"
		p.ActionText = Strings.OPEN_LEDGER
		p.ObjectText = Strings.CHANDLER
		p.HoldDuration = 0
		p.MaxActivationDistance = 9
		p.RequiresLineOfSight = false
		p.Exclusivity = Enum.ProximityPromptExclusivity.OneGlobally
		p.Enabled = shopOpenNow()
		p.Triggered:Connect(function()
			if shopOpenNow() and not Chandler.isOpen() then
				p.Enabled = false
				showOthers(false)
				getLedger().open()
			end
		end)
		p.Parent = stall
		prompt = p
	end)
end

return Chandler

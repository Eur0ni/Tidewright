--!strict
-- What a tap on the bay means, and sending orders. The server checks everything again; this only picks the
-- intent. Flow: tap your ship's island -> tap a neighbouring island to sail there (or the same island to hold);
-- "Support" -> tap the ship to help. Tap a harbor you own -> "Launch ship".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.MatchState)
local BoardView = require(script.Parent.BoardView)

local Orders = {}

Orders.selected = nil :: string?
Orders.supportMode = false

local changed = Instance.new("BindableEvent")
function Orders.onChanged(fn: () -> ()): RBXScriptConnection
	return changed.Event:Connect(fn)
end

local function fire()
	local ship = Orders.selectedShip()
	local targets = if ship and Orders.canOrder() and not Orders.supportMode then Map.neighbours(ship.at) else nil
	BoardView.select(Orders.selected, targets)
	changed:Fire()
end

function Orders.canOrder(): boolean
	return MatchState.phase == "orders" and MatchState.mySeat > 0 and MatchState.board ~= nil
end

-- My ship on the selected island, if any.
function Orders.selectedShip(): Rules.Ship?
	local board = MatchState.board
	if not board or not Orders.selected then
		return nil
	end
	local ship = Rules.shipAt(board, Orders.selected)
	return if ship and ship.owner == MatchState.mySeat then ship else nil
end

function Orders.select(island: string?)
	Orders.selected = island
	Orders.supportMode = false
	fire()
end

function Orders.tap(island: string?)
	local board = MatchState.board
	if not board or not island then
		Orders.select(nil)
		return
	end
	local ship = Orders.selectedShip()
	if Orders.canOrder() and ship then
		if Orders.supportMode then
			local helped = Rules.shipAt(board, island)
			if helped and helped.id ~= ship.id then
				Remotes.get("GiveOrder"):FireServer(ship.id, "support", helped.id)
				Orders.select(nil)
			else
				Orders.supportMode = false
				fire()
			end
			return
		end
		if island == ship.at then
			Remotes.get("GiveOrder"):FireServer(ship.id, "hold")
			Orders.select(nil)
			return
		end
		if Map.adjacent(ship.at, island) then
			Remotes.get("GiveOrder"):FireServer(ship.id, "move", island)
			Orders.select(nil)
			return
		end
	end
	Orders.select(island)
end

function Orders.hold()
	local ship = Orders.selectedShip()
	if ship and Orders.canOrder() then
		Remotes.get("GiveOrder"):FireServer(ship.id, "hold")
		Orders.select(nil)
	end
end

function Orders.startSupport()
	if Orders.selectedShip() and Orders.canOrder() then
		Orders.supportMode = not Orders.supportMode
		fire()
	end
end

function Orders.clear()
	local ship = Orders.selectedShip()
	if ship and Orders.canOrder() then
		Remotes.get("GiveOrder"):FireServer(ship.id, "clear")
	end
end

function Orders.toggleBuild()
	local island = Orders.selected
	if island and Orders.canOrder() then
		Remotes.get("PlanBuild"):FireServer(island, table.find(MatchState.builds, island) == nil)
	end
end

-- Can I plan a launch at the selected island now (ignoring coin, which the HUD shows)?
function Orders.canBuildHere(): boolean
	local board = MatchState.board
	local island = Orders.selected
	if not board or not island or not Orders.canOrder() then
		return false
	end
	local info = Map.get(island)
	return info ~= nil and (info.kind == "home" or info.kind == "great") and board.owners[island] == MatchState.mySeat
end

function Orders.init()
	MatchState.onChanged(function(phaseChanged)
		if phaseChanged then
			Orders.selected = nil
			Orders.supportMode = false
		end
		fire()
	end)
end

return Orders

--!strict
-- What a tap on the bay means, and sending orders. The server checks everything again; this only picks the
-- intent. Flow: tap your ship's island -> tap a neighbouring island to sail there (or the same island to hold);
-- "Support" -> tap the ship to help (another captain's ship: then tap the island it is going to); "Blockade" ->
-- tap a glowing island of another captain. Tap a harbor you own -> "Launch ship"; an island you hold -> "Fort".
-- An order that would break a pact first opens the confirm card (Orders.confirm, set by PactCards).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.MatchState)
local BoardView = require(script.Parent.BoardView)

local Orders = {}

Orders.selected = nil :: string?
Orders.mode = nil :: string? -- nil | "support" | "place" (pick where a foreign ship goes) | "blockade"
Orders.placeFor = nil :: number? -- mode "place": the other captain's ship I support
Orders.kept = false -- the ship stays selected only for a moment after its move (a tap on my other ship selects it)
-- fn(pact, yes): ask the player before an order breaks this pact; call yes() to send it anyway.
Orders.confirm = nil :: ((Pacts.Pact, () -> ()) -> ())?

local changed = Instance.new("BindableEvent")
function Orders.onChanged(fn: () -> ()): RBXScriptConnection
	return changed.Event:Connect(fn)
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

-- Islands of other captains next to this ship that it may blockade.
function Orders.blockadeTargets(ship: Rules.Ship): { string }
	local board = MatchState.board :: Rules.Board
	local out = {}
	for _, n in Map.neighbours(ship.at) do
		if (Rules.checkOrder(board, MatchState.mySeat, ship.id, { kind = "blockade", to = n })) then
			table.insert(out, n)
		end
	end
	return out
end

-- Where my ship can help another ship: the helped ship's island or a neighbour of it, next to my ship.
function Orders.placeTargets(ship: Rules.Ship, helpedId: number): { string }
	local board = MatchState.board :: Rules.Board
	local helped = board.ships[helpedId]
	local out = {}
	if not helped then
		return out
	end
	local options = table.clone(Map.neighbours(helped.at))
	table.insert(options, helped.at)
	for _, n in options do
		if (Rules.checkOrder(board, MatchState.mySeat, ship.id, { kind = "support", ship = helpedId, to = n })) then
			table.insert(out, n)
		end
	end
	return out
end

local function fire()
	local ship = Orders.selectedShip()
	local targets: { string }? = nil
	if ship and Orders.canOrder() then
		if Orders.mode == nil then
			targets = Map.neighbours(ship.at)
		elseif Orders.mode == "blockade" then
			targets = Orders.blockadeTargets(ship)
		elseif Orders.mode == "place" and Orders.placeFor then
			targets = Orders.placeTargets(ship, Orders.placeFor)
		end
	end
	BoardView.select(Orders.selected, targets)
	changed:Fire()
end

function Orders.select(island: string?)
	Orders.kept = false
	Orders.selected = island
	Orders.mode = nil
	Orders.placeFor = nil
	fire()
end

-- Sends one ship's order, after the confirm card if it would break a pact.
local function send(shipId: number, order: Rules.Order?, kind: string, target: any, place: string?)
	local board = MatchState.board
	if not board then
		return
	end
	local function go(confirm: boolean?)
		Remotes.get("GiveOrder"):FireServer(shipId, kind, target, place, confirm)
	end
	local breach = Pacts.newBreach(board, MatchState.mySeat, MatchState.pendingMoves(), shipId, order)
	if breach and Orders.confirm then
		Orders.confirm(breach, function()
			go(true)
		end)
	else
		go(nil)
	end
	local ship = board.ships[shipId]
	if kind == "move" and ship and not breach then
		-- The ship stays selected for 4 s, so "Ask for help" can be pressed (spec 7.3).
		Orders.select(ship.at)
		Orders.kept = true
		local at = ship.at
		task.delay(4, function()
			if Orders.selected == at and Orders.mode == nil then
				Orders.select(nil)
			end
		end)
	else
		Orders.select(nil)
	end
end

function Orders.tap(island: string?)
	local board = MatchState.board
	if not board or not island then
		Orders.select(nil)
		return
	end
	local ship = Orders.selectedShip()
	local there = Rules.shipAt(board, island)
	if Orders.kept and there and there.owner == MatchState.mySeat and there.id ~= (ship and ship.id) then
		Orders.select(island)
		return
	end
	if Orders.canOrder() and ship then
		if Orders.mode == "support" then
			local helped = Rules.shipAt(board, island)
			if helped and helped.id ~= ship.id then
				if helped.owner == MatchState.mySeat then
					send(ship.id, { kind = "support", ship = helped.id }, "support", helped.id, nil)
				else
					Orders.mode = "place"
					Orders.placeFor = helped.id
					fire()
				end
			else
				Orders.mode = nil
				fire()
			end
			return
		elseif Orders.mode == "place" and Orders.placeFor then
			if table.find(Orders.placeTargets(ship, Orders.placeFor), island) then
				send(ship.id, { kind = "support", ship = Orders.placeFor, to = island }, "support", Orders.placeFor, island)
			else
				Orders.mode = nil
				Orders.placeFor = nil
				fire()
			end
			return
		elseif Orders.mode == "blockade" then
			if table.find(Orders.blockadeTargets(ship), island) then
				send(ship.id, { kind = "blockade", to = island }, "blockade", island, nil)
			else
				Orders.mode = nil
				fire()
			end
			return
		end
		if island == ship.at then
			send(ship.id, { kind = "hold" }, "hold", nil, nil)
			return
		end
		if Map.adjacent(ship.at, island) then
			send(ship.id, { kind = "move", to = island }, "move", island, nil)
			return
		end
	end
	Orders.select(island)
end

function Orders.hold()
	local ship = Orders.selectedShip()
	if ship and Orders.canOrder() then
		send(ship.id, { kind = "hold" }, "hold", nil, nil)
	end
end

local function toggleMode(mode: string)
	if Orders.selectedShip() and Orders.canOrder() then
		Orders.mode = if Orders.mode == mode then nil else mode
		Orders.placeFor = nil
		fire()
	end
end

function Orders.startSupport()
	toggleMode("support")
end

function Orders.startBlockade()
	toggleMode("blockade")
end

function Orders.clear()
	local ship = Orders.selectedShip()
	if ship and Orders.canOrder() then
		send(ship.id, nil, "clear", nil, nil)
	end
end

function Orders.toggleBuild()
	local island = Orders.selected
	if island and Orders.canOrder() then
		Remotes.get("PlanBuild"):FireServer(island, table.find(MatchState.builds, island) == nil)
	end
end

function Orders.toggleFort()
	local island = Orders.selected
	if island and Orders.canOrder() then
		Remotes.get("PlanFort"):FireServer(island, table.find(MatchState.forts, island) == nil)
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

-- Can a fort go on the selected island (ignoring coin)? Mine, none there yet, from turn 3.
function Orders.canFortHere(): boolean
	local board = MatchState.board
	local island = Orders.selected
	return board ~= nil
		and island ~= nil
		and Orders.canOrder()
		and board.turn >= Balance.FORT_FROM_TURN
		and board.owners[island] == MatchState.mySeat
		and not board.forts[island]
end

-- The price of the next fort I'd plan here (or the one planned here, when it is already in the list).
function Orders.fortPrice(): number
	local board = MatchState.board :: Rules.Board
	local planned = table.find(MatchState.forts, Orders.selected or "")
	return Rules.fortCost(board, MatchState.mySeat, if planned then planned - 1 else #MatchState.forts)
end

-- Coin left after the launches and forts I plan.
function Orders.coinLeft(): number
	local board = MatchState.board
	if not board or MatchState.mySeat == 0 then
		return 0
	end
	return board.coin[MatchState.mySeat] - Rules.planCost(board, MatchState.mySeat, #MatchState.builds, MatchState.forts)
end

-- Who could help this ship's planned move (clear turns only), and whether I asked already.
function Orders.helpCandidates(ship: Rules.Ship): { number }
	local board = MatchState.board
	local order = MatchState.orders[ship.id]
	if not board or MatchState.fog or not order or order.kind ~= "move" or not order.to then
		return {}
	end
	return Pacts.helpCandidates(board, MatchState.mySeat, ship.id, order.to)
end

-- The help offer or pact for this ship: "asked" (waiting) or "agreed", and the helper's seat.
function Orders.helpState(ship: Rules.Ship): (string?, number?)
	local board = MatchState.board
	if board then
		for _, pact in board.pacts do
			if pact.kind == "help" and pact.ship == ship.id and pact.from == board.turn then
				return "agreed", pact.b
			end
		end
	end
	for _, o in MatchState.sent do
		if o.kind == "help" and o.ship == ship.id then
			return "asked", o.to
		end
	end
	return nil, nil
end

function Orders.askHelp(seat: number)
	local ship = Orders.selectedShip()
	if ship and Orders.canOrder() then
		Remotes.get("ProposePact"):FireServer(seat, "help", ship.id)
	end
end

function Orders.offerPeace(seat: number)
	if Orders.canOrder() then
		Remotes.get("ProposePact"):FireServer(seat, "peace")
	end
end

function Orders.init()
	MatchState.onChanged(function(phaseChanged)
		if phaseChanged then
			Orders.selected = nil
			Orders.mode = nil
			Orders.placeFor = nil
		end
		fire()
	end)
end

return Orders

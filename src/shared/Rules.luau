--!strict
-- The rules engine (docs/DESIGN.md 4.1). Pure Luau: no Instances, no services, no clock, so the server, the client
-- (for previews) and the tests all run exactly the same rules. Nothing here changes the board it is given:
-- resolve() returns a new board.
--
-- One ship per island. Every ship gets one order a turn: move to a neighbouring island, hold, or support another
-- ship's move or hold. All orders resolve at once (simplified Diplomacy):
--   strength of a move = 1 + supports for it; of a ship that stays = 1 + supports for its hold
--   the strongest move into an island wins it if it beats every other move there and the ship that stays there;
--   a tie means nobody gets in. A support is cut when its own island is attacked (not from where it helps).
--   A beaten ship that stays is pushed out to a free neighbour (its own islands first) or sinks.
-- Then ships take the islands they stand on, new ships launch, every island pays its owner, and the winner is checked.

local Map = require(script.Parent.Config.Map)
local Balance = require(script.Parent.Config.Balance)

export type Ship = { id: number, owner: number, at: string }

export type Board = {
	turn: number, -- the turn being planned (1..MAX_TURNS)
	seats: number,
	owners: { [string]: number }, -- island id -> seat (0 = nobody)
	ships: { [number]: Ship },
	nextShip: number,
	coin: { number },
	over: boolean,
	winner: number, -- 0 until the match ends
}

export type Order = {
	kind: string, -- "move" | "hold" | "support"
	to: string?, -- move: the island
	ship: number?, -- support: the ship being helped
}

export type Orders = {
	moves: { [number]: Order }, -- ship id -> order (missing = hold)
	builds: { [number]: { string } }, -- seat -> islands to launch a new ship at
}

export type Event = {
	kind: string, -- "move" | "bounce" | "cut" | "pushed" | "sunk" | "capture" | "build" | "income" | "win"
	ship: number?,
	seat: number?,
	from: string?,
	to: string?,
	island: string?,
	amount: number?,
	by: number?, -- capture: the seat that lost it
}

local Rules = {}

local function copyBoard(board: Board): Board
	local owners = table.clone(board.owners)
	local ships: { [number]: Ship } = {}
	for id, ship in board.ships do
		ships[id] = { id = ship.id, owner = ship.owner, at = ship.at }
	end
	return {
		turn = board.turn,
		seats = board.seats,
		owners = owners,
		ships = ships,
		nextShip = board.nextShip,
		coin = table.clone(board.coin),
		over = board.over,
		winner = board.winner,
	}
end
Rules.copy = copyBoard

local function sortedShipIds(board: Board): { number }
	local ids = {}
	for id in board.ships do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end
Rules.shipIds = sortedShipIds

-- A new match: every seat owns its home and its reef, with a ship on each.
function Rules.newBoard(seats: number?): Board
	local count = seats or Balance.SEATS
	assert(count >= 2 and count <= 6, "2 to 6 seats")
	local board: Board = {
		turn = 1,
		seats = count,
		owners = {},
		ships = {},
		nextShip = 1,
		coin = {},
		over = false,
		winner = 0,
	}
	for _, island in Map.ISLANDS do
		board.owners[island.id] = 0
	end
	for seat = 1, count do
		board.coin[seat] = Balance.START_COIN
		for _, island in { Map.home(seat), Map.reef(seat) } do
			board.owners[island] = seat
			board.ships[board.nextShip] = { id = board.nextShip, owner = seat, at = island }
			board.nextShip += 1
		end
	end
	return board
end

function Rules.shipAt(board: Board, island: string): Ship?
	for _, ship in board.ships do
		if ship.at == island then
			return ship
		end
	end
	return nil
end

function Rules.islandCount(board: Board, seat: number): number
	local n = 0
	for _, owner in board.owners do
		if owner == seat then
			n += 1
		end
	end
	return n
end

function Rules.shipCount(board: Board, seat: number): number
	local n = 0
	for _, ship in board.ships do
		if ship.owner == seat then
			n += 1
		end
	end
	return n
end

function Rules.supplyLimit(board: Board, seat: number): number
	return Rules.islandCount(board, seat) + Balance.SUPPLY_EXTRA
end

function Rules.income(board: Board, seat: number): number
	local n = 0
	for id, owner in board.owners do
		if owner == seat then
			local island = Map.get(id)
			n += if island then (Balance.INCOME :: any)[island.kind] or 0 else 0
		end
	end
	return n
end

-- Is this order allowed for this seat's ship right now? Returns false and a short reason if not.
function Rules.checkOrder(board: Board, seat: number, shipId: number, order: Order): (boolean, string?)
	if board.over then
		return false, "The match is over"
	end
	local ship = board.ships[shipId]
	if not ship or ship.owner ~= seat then
		return false, "Not your ship"
	end
	if order.kind == "hold" then
		return true
	elseif order.kind == "move" then
		local to = order.to
		if type(to) ~= "string" or not Map.get(to) then
			return false, "No such island"
		end
		if not Map.adjacent(ship.at, to) then
			return false, "Too far: one lane at a time"
		end
		return true
	elseif order.kind == "support" then
		local target = if type(order.ship) == "number" then board.ships[order.ship] else nil
		if not target or target.id == shipId then
			return false, "Pick another ship to support"
		end
		-- The helped ship must be next to us, or one lane from an island next to us (it may move there).
		if Map.adjacent(ship.at, target.at) then
			return true
		end
		for _, n in Map.neighbours(target.at) do
			if n ~= ship.at and Map.adjacent(ship.at, n) then
				return true
			end
		end
		return false, "Too far away to help"
	end
	return false, "Unknown order"
end

-- Can this seat plan a new ship at this island, with these launches already planned this turn?
function Rules.checkBuild(board: Board, seat: number, island: string, planned: { string }): (boolean, string?)
	if board.over then
		return false, "The match is over"
	end
	local info = Map.get(island)
	if not info or not (Balance.BUILD_KINDS :: any)[info.kind] then
		return false, "Ships launch from harbors and great ports"
	end
	if board.owners[island] ~= seat then
		return false, "Not your island"
	end
	if table.find(planned, island) then
		return false, "Already launching a ship here"
	end
	if board.coin[seat] < Balance.SHIP_COST * (#planned + 1) then
		return false, `A ship costs {Balance.SHIP_COST} coin`
	end
	if Rules.shipCount(board, seat) + #planned + 1 > Rules.supplyLimit(board, seat) then
		return false, "Not enough islands to supply another ship"
	end
	return true
end

-- Resolves one turn. Bad or missing orders count as hold. Returns the new board and what happened, in order.
function Rules.resolve(board: Board, orders: Orders): (Board, { Event })
	assert(not board.over, "The match is over")
	local b = copyBoard(board)
	local events: { Event } = {}
	local ids = sortedShipIds(b)

	-- 1. Every ship's order (invalid ones hold).
	local order: { [number]: Order } = {}
	for _, id in ids do
		local o = orders.moves[id]
		if o and Rules.checkOrder(b, b.ships[id].owner, id, o) then
			order[id] = o
		else
			order[id] = { kind = "hold" }
		end
	end

	-- 2. Which supports apply, and where.
	type Support = { ship: number, place: string, forMove: boolean }
	local supports: { [number]: Support } = {}
	for _, id in ids do
		local o = order[id]
		if o.kind == "support" then
			local targetId = o.ship :: number
			local target = b.ships[targetId]
			local targetOrder = order[targetId]
			local forMove = targetOrder.kind == "move"
			local place = if forMove then targetOrder.to :: string else target.at
			if place ~= b.ships[id].at and Map.adjacent(b.ships[id].at, place) then
				supports[id] = { ship = targetId, place = place, forMove = forMove }
			end
		end
	end

	-- 3. Cut supports: the supporter's island is attacked by another seat, not from the island it is helping into.
	for _, id in ids do
		local support = supports[id]
		if support then
			local at = b.ships[id].at
			for _, other in ids do
				local o = order[other]
				if o.kind == "move" and o.to == at and b.ships[other].owner ~= b.ships[id].owner and b.ships[other].at ~= support.place then
					supports[id] = nil
					table.insert(events, { kind = "cut", ship = id, seat = b.ships[id].owner, island = at })
					break
				end
			end
		end
	end

	local function moveStrength(id: number): number
		local n = 1
		for _, support in supports do
			if support.ship == id and support.forMove then
				n += 1
			end
		end
		return n
	end
	local function holdStrength(id: number): number
		local n = 1
		for _, support in supports do
			if support.ship == id and not support.forMove then
				n += 1
			end
		end
		return n
	end

	-- 4. Moves.
	local moveTo: { [number]: string } = {}
	local occupant: { [string]: number } = {}
	for _, id in ids do
		occupant[b.ships[id].at] = id
		local o = order[id]
		if o.kind == "move" then
			moveTo[id] = o.to :: string
		end
	end
	local function strongestOther(island: string, except: number): number
		local best = 0
		for id, to in moveTo do
			if to == island and id ~= except then
				best = math.max(best, moveStrength(id))
			end
		end
		return best
	end

	local status: { [number]: string } = {} -- "ok" | "fail"
	local progress = true
	while progress do
		progress = false
		for _, id in ids do
			local to = moveTo[id]
			if to and not status[id] then
				local ship = b.ships[id]
				local strength = moveStrength(id)
				local verdict: string? = nil
				if strength <= strongestOther(to, id) then
					verdict = "fail"
				else
					local occ = occupant[to]
					if not occ then
						verdict = "ok"
					elseif not moveTo[occ] then
						-- The ship there stays: beat its hold, and never push out your own ship.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > holdStrength(occ) then "ok" else "fail"
						end
					elseif moveTo[occ] == ship.at then
						-- Head to head: the stronger one gets through, a tie (or your own ship) stops both.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > moveStrength(occ) then "ok" else "fail"
						end
					elseif status[occ] == "ok" then
						verdict = "ok"
					elseif status[occ] == "fail" then
						-- It tried to leave and couldn't: it defends with strength 1 and no help.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > 1 then "ok" else "fail"
						end
					end
				end
				if verdict then
					status[id] = verdict
					progress = true
				end
			end
		end
	end
	for _, id in ids do
		if moveTo[id] and not status[id] then
			status[id] = "ok" -- a ring of ships all moving one step round: they all go
		end
	end

	-- Who stays, who moves, who is beaten.
	local beatenFrom: { [number]: string } = {} -- ship id -> the island the winner came from
	for _, id in ids do
		if moveTo[id] and status[id] == "ok" then
			local occ = occupant[moveTo[id]]
			if occ and not (moveTo[occ] and status[occ] == "ok") then
				beatenFrom[occ] = b.ships[id].at
			end
		end
	end
	local bounced: { [string]: boolean } = {} -- islands where a move failed: nobody may be pushed there
	for _, id in ids do
		local ship = b.ships[id]
		local to = moveTo[id]
		if to then
			if status[id] == "ok" then
				table.insert(events, { kind = "move", ship = id, seat = ship.owner, from = ship.at, to = to })
			else
				bounced[to] = true
				table.insert(events, { kind = "bounce", ship = id, seat = ship.owner, from = ship.at, to = to })
			end
		end
	end
	for _, id in ids do
		if moveTo[id] and status[id] == "ok" then
			b.ships[id].at = moveTo[id]
		end
	end

	-- 5. Beaten ships are pushed to a free neighbour, or sink.
	local taken: { [string]: boolean } = {}
	for _, ship in b.ships do
		if not beatenFrom[ship.id] then
			taken[ship.at] = true
		end
	end
	for _, id in ids do
		local from = beatenFrom[id]
		if from then
			local ship = b.ships[id]
			local best: string? = nil
			local bestRank = math.huge
			for _, n in Map.neighbours(ship.at) do
				if n ~= from and not taken[n] and not bounced[n] then
					local owner = b.owners[n]
					local rank = if owner == ship.owner then 0 elseif owner == 0 then 1 else 2
					if rank < bestRank then
						best, bestRank = n, rank
					end
				end
			end
			if best then
				table.insert(events, { kind = "pushed", ship = id, seat = ship.owner, from = ship.at, to = best })
				ship.at = best
				taken[best] = true
			else
				table.insert(events, { kind = "sunk", ship = id, seat = ship.owner, island = ship.at })
				b.ships[id] = nil
			end
		end
	end

	-- 6. Ships take the islands they stand on.
	for _, id in sortedShipIds(b) do
		local ship = b.ships[id]
		local before = b.owners[ship.at]
		if before ~= ship.owner then
			b.owners[ship.at] = ship.owner
			table.insert(events, { kind = "capture", ship = id, seat = ship.owner, island = ship.at, by = before })
		end
	end

	-- 7. New ships launch at empty islands their seat still owns.
	for seat = 1, b.seats do
		local planned = orders.builds[seat] or {}
		local done: { string } = {}
		for _, island in planned do
			if type(island) == "string" and not Rules.shipAt(b, island) and Rules.checkBuild(b, seat, island, done) then
				b.coin[seat] -= Balance.SHIP_COST
				b.ships[b.nextShip] = { id = b.nextShip, owner = seat, at = island }
				table.insert(events, { kind = "build", ship = b.nextShip, seat = seat, island = island })
				b.nextShip += 1
				table.insert(done, island)
			end
		end
	end

	-- 8. Every island pays its owner.
	for seat = 1, b.seats do
		local amount = Rules.income(b, seat)
		if amount > 0 then
			b.coin[seat] += amount
			table.insert(events, { kind = "income", seat = seat, amount = amount })
		end
	end

	-- 9. The winner: 11 islands now, or the most when the last turn ends.
	local standings = Rules.standings(b)
	if Rules.islandCount(b, standings[1]) >= Balance.WIN_ISLANDS or b.turn >= Balance.MAX_TURNS then
		b.over = true
		b.winner = standings[1]
		table.insert(events, { kind = "win", seat = b.winner })
	else
		b.turn += 1
	end
	return b, events
end

-- A board as plain arrays and string keys, safe to send through a RemoteEvent (sparse number keys are not).
function Rules.toWire(board: Board): { [string]: any }
	local ships = {}
	for _, id in sortedShipIds(board) do
		local ship = board.ships[id]
		table.insert(ships, { id = ship.id, owner = ship.owner, at = ship.at })
	end
	return {
		turn = board.turn,
		seats = board.seats,
		owners = table.clone(board.owners),
		ships = ships,
		nextShip = board.nextShip,
		coin = table.clone(board.coin),
		over = board.over,
		winner = board.winner,
	}
end

function Rules.fromWire(wire: { [string]: any }): Board
	local ships: { [number]: Ship } = {}
	for _, ship in wire.ships do
		ships[ship.id] = { id = ship.id, owner = ship.owner, at = ship.at }
	end
	return {
		turn = wire.turn,
		seats = wire.seats,
		owners = wire.owners,
		ships = ships,
		nextShip = wire.nextShip,
		coin = wire.coin,
		over = wire.over,
		winner = wire.winner,
	}
end

-- Seats from first to last: most islands, then most coin, then most ships, then the lower seat.
function Rules.standings(board: Board): { number }
	local seats = {}
	local islands, ships = {}, {}
	for seat = 1, board.seats do
		table.insert(seats, seat)
		islands[seat] = Rules.islandCount(board, seat)
		ships[seat] = Rules.shipCount(board, seat)
	end
	table.sort(seats, function(a, b)
		if islands[a] ~= islands[b] then
			return islands[a] > islands[b]
		elseif board.coin[a] ~= board.coin[b] then
			return board.coin[a] > board.coin[b]
		elseif ships[a] ~= ships[b] then
			return ships[a] > ships[b]
		end
		return a < b
	end)
	return seats
end

return Rules

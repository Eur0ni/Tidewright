--!strict
-- The rules engine (docs/DESIGN.md 4.1, docs/PHASE2-SPEC.md 1). Pure Luau: no Instances, no services, no clock, so
-- the server, the client (for previews) and the tests all run exactly the same rules. Nothing here changes the board
-- it is given: resolve() returns a new board.
--
-- One ship per island. Every ship gets one order a turn: move to a neighbouring island, hold, support another
-- ship's move or hold, or blockade a neighbouring island of another captain. All orders resolve at once
-- (simplified Diplomacy):
--   strength of a move = 1 + supports for it; of a ship that stays = 1 + supports for its hold
--   the strongest move into an island wins it if it beats every other move there and the ship that stays there;
--   a tie means nobody gets in. A support is cut when its own island is attacked (not from where it helps).
--   A fort adds 1 against moves into its island by another captain, while one of the owner's ships started there.
--   A beaten ship that stays is pushed out to a free neighbour (its own islands first) or sinks.
-- Pacts (Pacts.luau) are judged from the orders first. Then ships take the islands they stand on (a fort burns),
-- blockades hold, new ships launch, forts are built, every island pays its owner, peace pays trade, pacts expire,
-- and the winner is checked: score = islands - broken pacts.

local Map = require(script.Parent.Config.Map)
local Balance = require(script.Parent.Config.Balance)
local Pacts = require(script.Parent.Pacts)

-- One definition of each, in Pacts (which can't require Rules).
export type Ship = Pacts.Ship
export type Order = Pacts.Order -- kind "move" | "hold" | "support" | "blockade"
export type Event = Pacts.Event

export type Board = {
	turn: number, -- the turn being planned (1..MAX_TURNS)
	seats: number,
	owners: { [string]: number }, -- island id -> seat (0 = nobody)
	ships: { [number]: Ship },
	nextShip: number,
	coin: { number },
	over: boolean,
	winner: number, -- 0 until the match ends
	forts: { [string]: boolean }, -- island -> has a fort (it belongs to whoever owns the island)
	pacts: { Pacts.Pact }, -- active pacts, sorted by id
	nextPact: number,
	breaks: { Pacts.Break }, -- every broken pact this match, in order (public record)
}

export type Orders = {
	moves: { [number]: Order }, -- ship id -> order (missing = hold)
	builds: { [number]: { string } }, -- seat -> islands to launch a new ship at
	forts: { [number]: { string } }?, -- seat -> islands to build a fort on, in order (nil = none)
}

-- Event kinds: "move" | "bounce" | "cut" | "pushed" | "sunk" | "capture" | "build" | "income" | "win"
-- and, from Phase 2: "broken" | "kept" | "razed" | "blockade" | "fort" | "trade" | "expired" (PHASE2-SPEC 1.6).

local Rules = {}

local function copyList<T>(list: { T }): { T }
	local out = {}
	for i, item in list do
		out[i] = table.clone(item :: any) :: any
	end
	return out
end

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
		forts = table.clone(board.forts),
		pacts = copyList(board.pacts),
		nextPact = board.nextPact,
		breaks = copyList(board.breaks),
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
		forts = {},
		pacts = {},
		nextPact = 1,
		breaks = {},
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

local function islandIncome(id: string): number
	local island = Map.get(id)
	return if island then (Balance.INCOME :: any)[island.kind] or 0 else 0
end

function Rules.income(board: Board, seat: number): number
	local n = 0
	for id, owner in board.owners do
		if owner == seat then
			n += islandIncome(id)
		end
	end
	return n
end

-- Forts on islands this seat owns.
function Rules.fortsOwned(board: Board, seat: number): number
	local n = 0
	for id, has in board.forts do
		if has and board.owners[id] == seat then
			n += 1
		end
	end
	return n
end

-- The price of a fort when this seat already plans k forts this turn: 6, 9, 12...
function Rules.fortCost(board: Board, seat: number, k: number): number
	return Balance.FORT_COST + Balance.FORT_STEP * (Rules.fortsOwned(board, seat) + k)
end

-- What a plan of `shipCount` launches and these forts costs in all.
function Rules.planCost(board: Board, seat: number, shipCount: number, forts: { string }): number
	local cost = Balance.SHIP_COST * shipCount
	for k = 0, #forts - 1 do
		cost += Rules.fortCost(board, seat, k)
	end
	return cost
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
		local to = order.to
		if to ~= nil then
			-- A named place: next to us, and where the helped ship is or can sail to.
			local ok = type(to) == "string"
				and Map.get(to) ~= nil
				and to ~= ship.at
				and Map.adjacent(ship.at, to)
				and (to == target.at or Map.adjacent(target.at, to))
			if not ok then
				return false, "Can't help there"
			end
		elseif target.owner ~= seat then
			-- Another captain's ship: the place must be named (it can't be redirected after a deal).
			return false, "Pick where that ship is going"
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
	elseif order.kind == "blockade" then
		if not Balance.BLOCKADE or board.turn < Balance.BLOCKADE_FROM_TURN then
			return false, "No blockades yet"
		end
		local to = order.to
		if type(to) ~= "string" or not Map.get(to) or not Map.adjacent(ship.at, to) then
			return false, "Blockade an island next to your ship"
		end
		local owner = board.owners[to]
		if owner == 0 or owner == seat then
			return false, "Blockade another captain's island"
		end
		return true
	end
	return false, "Unknown order"
end

-- Can this seat plan a new ship at this island, with these launches (and forts) already planned this turn?
function Rules.checkBuild(board: Board, seat: number, island: string, planned: { string }, plannedForts: { string }?): (boolean, string?)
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
	if board.coin[seat] < Rules.planCost(board, seat, #planned + 1, plannedForts or {}) then
		return false, `A ship costs {Balance.SHIP_COST} coin`
	end
	if Rules.shipCount(board, seat) + #planned + 1 > Rules.supplyLimit(board, seat) then
		return false, "Not enough islands to supply another ship"
	end
	return true
end

-- Can this seat plan a fort at this island, with these forts and launches already planned this turn?
function Rules.checkFort(board: Board, seat: number, island: string, plannedForts: { string }, plannedShips: { string }): (boolean, string?)
	if board.over then
		return false, "The match is over"
	end
	if board.turn < Balance.FORT_FROM_TURN then
		return false, `Forts from turn {Balance.FORT_FROM_TURN}`
	end
	if type(island) ~= "string" or not Map.get(island) then
		return false, "No such island"
	end
	if board.owners[island] ~= seat then
		return false, "Not your island"
	end
	if board.forts[island] then
		return false, "Already has a fort"
	end
	if table.find(plannedForts, island) then
		return false, "Already building a fort here"
	end
	local withThis = table.clone(plannedForts)
	table.insert(withThis, island)
	if Rules.planCost(board, seat, #plannedShips, withThis) > board.coin[seat] then
		return false, `A fort costs {Rules.fortCost(board, seat, #plannedForts)} coin`
	end
	return true
end

-- How many pacts this seat has broken this match ("Oathbreaker" = more than 0).
function Rules.breaksBy(board: Board, seat: number): number
	local n = 0
	for _, entry in board.breaks do
		if entry.breaker == seat then
			n += 1
		end
	end
	return n
end

-- The one number that wins: islands minus broken pacts.
function Rules.score(board: Board, seat: number): number
	return Rules.islandCount(board, seat) - Balance.BREAK_PENALTY * Rules.breaksBy(board, seat)
end

-- A copy of the board with an accepted offer added: the only way a pact enters a board outside resolve.
function Rules.addPact(board: Board, offer: Pacts.Offer): Board
	local b = copyBoard(board)
	Pacts.insert(b, offer)
	return b
end

-- Resolves one turn. Bad or missing orders count as hold. Returns the new board and what happened, in order.
-- The steps follow docs/PHASE2-SPEC.md 1.4.
function Rules.resolve(board: Board, orders: Orders): (Board, { Event })
	-- 0. A copy to work on, and the owners at the start of the turn.
	assert(not board.over, "The match is over")
	local b = copyBoard(board)
	local events: { Event } = {}
	local ids = sortedShipIds(b)
	local t = b.turn
	local start = table.clone(b.owners)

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

	-- 2. Pact verdicts, from these orders and the start owners only (broken / kept events come first).
	Pacts.judge(b, order, start, events)

	-- 3. Which supports apply, and where. A named place must match where the helped ship goes (or stays).
	type Support = { ship: number, place: string, forMove: boolean }
	local supports: { [number]: Support } = {}
	for _, id in ids do
		local o = order[id]
		if o.kind == "support" then
			local targetId = o.ship :: number
			local target = b.ships[targetId]
			local targetOrder = order[targetId]
			local forMove = targetOrder.kind == "move" -- a blockade counts as staying
			local place = if forMove then targetOrder.to :: string else target.at
			if (o.to == nil or o.to == place) and place ~= b.ships[id].at and Map.adjacent(b.ships[id].at, place) then
				supports[id] = { ship = targetId, place = place, forMove = forMove }
			end
		end
	end

	-- 4. Cuts. A support is cut when the supporter's island is attacked by another seat, not from the island it is
	-- helping into. A blockade is cut by any move of another seat into the blockader's island, even from the
	-- blockaded island, win or bounce.
	local blockadeCut: { [number]: boolean } = {}
	for _, id in ids do
		local support = supports[id]
		local at = b.ships[id].at
		local owner = b.ships[id].owner
		if support then
			for _, other in ids do
				local o = order[other]
				if o.kind == "move" and o.to == at and b.ships[other].owner ~= owner and b.ships[other].at ~= support.place then
					supports[id] = nil
					table.insert(events, { kind = "cut", ship = id, seat = owner, island = at })
					break
				end
			end
		elseif order[id].kind == "blockade" then
			for _, other in ids do
				local o = order[other]
				if o.kind == "move" and o.to == at and b.ships[other].owner ~= owner then
					blockadeCut[id] = true
					table.insert(events, { kind = "cut", ship = id, seat = owner, island = at })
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

	-- 5. Moves.
	local moveTo: { [number]: string } = {}
	local occupant: { [string]: number } = {} -- the ship that started the turn on each island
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
	-- What a fort adds against this mover. Read from the start of the turn only, so it never depends on other
	-- moves: a fort still defends on the turn its ship sails out.
	local function fortDef(to: string, mover: Ship): number
		local owner = start[to]
		if not b.forts[to] or owner == 0 or owner == mover.owner then
			return 0
		end
		if not Balance.FORT_EMPTY_DEFENDS then
			local occ = occupant[to]
			if not occ or b.ships[occ].owner ~= owner then
				return 0
			end
		end
		return Balance.FORT_DEFENCE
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
				local f = fortDef(to, ship)
				local verdict: string? = nil
				if strength <= strongestOther(to, id) or strength <= f then
					verdict = "fail" -- forts stop weak moves, rings included
				else
					local occ = occupant[to]
					if not occ then
						verdict = "ok"
					elseif not moveTo[occ] then
						-- The ship there stays (hold, support, blockade): beat its hold and the fort, and never push
						-- out your own ship.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > holdStrength(occ) + f then "ok" else "fail"
						end
					elseif moveTo[occ] == ship.at then
						-- Head to head: the stronger one gets through, a tie (or your own ship) stops both.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > moveStrength(occ) + f then "ok" else "fail"
						end
					elseif status[occ] == "ok" then
						verdict = "ok" -- it left; the first line already beat the fort
					elseif status[occ] == "fail" then
						-- It tried to leave and couldn't: it defends with strength 1 and no help.
						if b.ships[occ].owner == ship.owner then
							verdict = "fail"
						else
							verdict = if strength > 1 + f then "ok" else "fail"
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

	-- 6. Who stays, who moves, who is beaten.
	local beatenFrom: { [number]: string } = {} -- ship id -> the island the winner came from
	for _, id in ids do
		if moveTo[id] and status[id] == "ok" then
			local occ = occupant[moveTo[id]]
			if occ and not (moveTo[occ] and status[occ] == "ok") then
				beatenFrom[occ] = b.ships[id].at
			end
		end
	end
	-- What stopped a failed move: the strongest thing in its way (another move into the island, the ship staying
	-- there with its supports, a fort), so the report can say "Blocked: 1 vs 2". nil when your own ship was in the way.
	local function against(id: number): number?
		local to = moveTo[id] :: string
		local ship = b.ships[id]
		local f = fortDef(to, ship)
		local power = math.max(strongestOther(to, id), f)
		local occ = occupant[to]
		if occ and occ ~= id then
			if b.ships[occ].owner == ship.owner and not (moveTo[occ] and status[occ] == "ok") then
				return nil
			elseif not moveTo[occ] then
				power = math.max(power, holdStrength(occ) + f)
			elseif moveTo[occ] == ship.at then
				power = math.max(power, moveStrength(occ) + f)
			elseif status[occ] == "fail" then
				power = math.max(power, 1 + f)
			end
		end
		return power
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
				table.insert(events, {
					kind = "bounce",
					ship = id,
					seat = ship.owner,
					from = ship.at,
					to = to,
					amount = moveStrength(id), -- this move's strength (1 + supports)
					power = against(id), -- what it lost to (nil: your own ship was in the way)
				})
			end
		end
	end
	for _, id in ids do
		if moveTo[id] and status[id] == "ok" then
			b.ships[id].at = moveTo[id]
		end
	end

	-- 7. Beaten ships are pushed to a free neighbour, or sink. Never onto a peace partner's island or another
	-- captain's fort (peaces as they stand after step 2). A push never breaks a pact.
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
				local owner = b.owners[n]
				local foreign = owner ~= 0 and owner ~= ship.owner
				local barred = foreign and (b.forts[n] == true or Pacts.atPeace(b, owner, ship.owner))
				if n ~= from and not taken[n] and not bounced[n] and not barred then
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

	-- 8. Ships take the islands they stand on. A captured fort burns.
	for _, id in sortedShipIds(b) do
		local ship = b.ships[id]
		local before = b.owners[ship.at]
		if before ~= ship.owner then
			b.owners[ship.at] = ship.owner
			table.insert(events, { kind = "capture", ship = id, seat = ship.owner, island = ship.at, by = before })
			if b.forts[ship.at] then
				b.forts[ship.at] = nil
				table.insert(events, { kind = "razed", island = ship.at, seat = ship.owner, by = before })
			end
		end
	end

	-- 9. Blockades that weren't cut, of islands another captain owns now: no pay, no launch, no fort this turn.
	local blockaded: { [string]: boolean } = {}
	for _, id in ids do
		local o = order[id]
		local ship = b.ships[id]
		if o.kind == "blockade" and not blockadeCut[id] and ship then
			local to = o.to :: string
			local owner = b.owners[to]
			if owner ~= 0 and owner ~= ship.owner and not blockaded[to] then
				blockaded[to] = true
				table.insert(events, {
					kind = "blockade",
					ship = id,
					seat = ship.owner,
					from = ship.at,
					island = to,
					by = owner,
					amount = islandIncome(to),
				})
			end
		end
	end

	-- 10. New ships launch at empty islands their seat still owns (not blockaded). Ships are paid before forts.
	for seat = 1, b.seats do
		local planned = orders.builds[seat] or {}
		for _, island in planned do
			-- The board already holds the ships launched a moment ago (coin paid, supply counted), so nothing more
			-- is "planned" here.
			if type(island) == "string" and not blockaded[island] and not Rules.shipAt(b, island) and Rules.checkBuild(b, seat, island, {}) then
				b.coin[seat] -= Balance.SHIP_COST
				b.ships[b.nextShip] = { id = b.nextShip, owner = seat, at = island }
				table.insert(events, { kind = "build", ship = b.nextShip, seat = seat, island = island })
				b.nextShip += 1
			end
		end
	end

	-- 11. Forts, in each seat's list order. Forts built a moment ago count as owned (the next costs more). A fort
	-- that can't be built costs nothing; a new fort defends from the next turn.
	local fortLists: { [number]: { string } } = orders.forts or {}
	for seat = 1, b.seats do
		local planned: { string } = fortLists[seat] or {}
		for _, island in planned do
			if
				type(island) == "string"
				and t >= Balance.FORT_FROM_TURN
				and b.owners[island] == seat
				and not blockaded[island]
				and not b.forts[island]
			then
				local cost = Rules.fortCost(b, seat, 0)
				if b.coin[seat] >= cost then
					b.coin[seat] -= cost
					b.forts[island] = true
					table.insert(events, { kind = "fort", seat = seat, island = island, amount = cost })
				end
			end
		end
	end

	-- 12. Every island that isn't blockaded pays its owner. Then every standing peace pays trade to each side.
	for seat = 1, b.seats do
		local amount = 0
		for _, info in Map.ISLANDS do
			if b.owners[info.id] == seat and not blockaded[info.id] then
				amount += islandIncome(info.id)
			end
		end
		if amount > 0 then
			b.coin[seat] += amount
			table.insert(events, { kind = "income", seat = seat, amount = amount })
		end
	end
	if Balance.TRADE_COIN > 0 then
		for _, pact in b.pacts do
			if pact.kind == "peace" and pact.from <= t and t <= pact.untilTurn then
				b.coin[pact.a] += Balance.TRADE_COIN
				b.coin[pact.b] += Balance.TRADE_COIN
				table.insert(events, { kind = "trade", seat = pact.a, by = pact.b, amount = Balance.TRADE_COIN })
				table.insert(events, { kind = "trade", seat = pact.b, by = pact.a, amount = Balance.TRADE_COIN })
			end
		end
	end

	-- 13. Pacts whose last turn this was end.
	Pacts.expire(b, events)

	-- 14. The winner: a score of 11 now, or the best score when the last turn ends.
	local standings = Rules.standings(b)
	if Rules.score(b, standings[1]) >= Balance.WIN_ISLANDS or t >= Balance.MAX_TURNS then
		b.over = true
		b.winner = standings[1]
		table.insert(events, { kind = "win", seat = b.winner })
	else
		b.turn += 1
	end
	return b, events
end

-- A board as plain arrays and string keys (sparse number keys don't survive a RemoteEvent). The full serializer, for
-- tests and DevTools: the server sends clients only what View.payload builds.
function Rules.toWire(board: Board): { [string]: any }
	local ships = {}
	for _, id in sortedShipIds(board) do
		local ship = board.ships[id]
		table.insert(ships, { id = ship.id, owner = ship.owner, at = ship.at })
	end
	local forts = {}
	for id, has in board.forts do
		if has then
			table.insert(forts, id)
		end
	end
	table.sort(forts)
	return {
		turn = board.turn,
		seats = board.seats,
		owners = table.clone(board.owners),
		ships = ships,
		nextShip = board.nextShip,
		coin = table.clone(board.coin),
		over = board.over,
		winner = board.winner,
		forts = forts,
		pacts = copyList(board.pacts),
		nextPact = board.nextPact,
		breaks = copyList(board.breaks),
	}
end

-- Back from the wire. Fields missing on older wires (and on View.payload boards, which never carry nextShip or
-- nextPact) get their defaults.
function Rules.fromWire(wire: { [string]: any }): Board
	local ships: { [number]: Ship } = {}
	local nextShip = 1
	for _, ship in wire.ships do
		ships[ship.id] = { id = ship.id, owner = ship.owner, at = ship.at }
		nextShip = math.max(nextShip, ship.id + 1)
	end
	local forts: { [string]: boolean } = {}
	for _, id in wire.forts or {} do
		forts[id] = true
	end
	local pacts: { Pacts.Pact } = copyList(wire.pacts or {})
	local nextPact = 1
	for _, pact in pacts do
		nextPact = math.max(nextPact, pact.id + 1)
	end
	return {
		turn = wire.turn,
		seats = wire.seats,
		owners = wire.owners,
		ships = ships,
		nextShip = wire.nextShip or nextShip,
		coin = wire.coin,
		over = wire.over,
		winner = wire.winner,
		forts = forts,
		pacts = pacts,
		nextPact = wire.nextPact or nextPact,
		breaks = copyList(wire.breaks or {}),
	}
end

-- Seats from first to last: best score, then most coin, then most ships, then the lower seat.
function Rules.standings(board: Board): { number }
	local seats = {}
	local scores, ships = {}, {}
	for seat = 1, board.seats do
		table.insert(seats, seat)
		scores[seat] = Rules.score(board, seat)
		ships[seat] = Rules.shipCount(board, seat)
	end
	table.sort(seats, function(a, b)
		if scores[a] ~= scores[b] then
			return scores[a] > scores[b]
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

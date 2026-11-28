--!strict
-- Pacts between captains (docs/PHASE2-SPEC.md 2). Pure Luau like Rules: no Instances, no services, no clock (the
-- server passes the time in). Module graph: Rules -> Pacts -> {Map, Balance}. Pacts never requires Rules: it is only
-- given orders that Rules (or the server) has already checked, and it checks lanes with Map itself.
--
-- Two kinds:
--   peace  two captains, the turn it is agreed and the next 2. Neither may sail into, blockade, or name a foreign
--          support into the other's islands. +1 coin each a turn. Renewable in its last turn.
--   help   this turn only: the asker's ship sails to an island, and one ship of the helper supports it there.
-- A pact is judged from the turn's orders and the owners at the start of the turn, never from results. A break is
-- public for the whole match (board.breaks) and costs the breaker 1 from their score.

local Map = require(script.Parent.Config.Map)
local Balance = require(script.Parent.Config.Balance)

-- The shared shapes. Rules re-exports Ship, Order and Event, so there is one definition of each.
export type Ship = { id: number, owner: number, at: string }

export type Order = {
	kind: string, -- "move" | "hold" | "support" | "blockade"
	to: string?, -- move / blockade: the island; support: where the helped ship goes or stays
	ship: number?, -- support: the ship being helped
}

export type Event = {
	kind: string, -- see Rules.luau for the full list
	ship: number?,
	seat: number?,
	from: string?,
	to: string?,
	island: string?,
	amount: number?, -- income, trade, fort cost, blockade income; bounce: this move's strength
	power: number?, -- bounce: the strongest thing in its way (nil: your own ship); never sent in the fog
	by: number?, -- capture / razed: the seat that lost it; pacts: the other side
	pact: number?, -- broken / kept / expired: the pact id
	what: string?, -- "peace" | "help"
}

export type Pact = {
	id: number,
	kind: string, -- "peace" | "help"
	a: number, -- peace: the lower seat; help: the asker (whose ship moves)
	b: number, -- peace: the higher seat; help: the helper
	from: number, -- first turn it covers (the turn it was agreed)
	untilTurn: number, -- last turn it covers, inclusive (help: = from)
	ship: number?, -- help: the asker's ship
	island: string?, -- help: the island that ship sails to
}

export type Break = { turn: number, breaker: number, victim: number, what: string } -- what = "peace" | "help"

export type Offer = { id: number, kind: string, from: number, to: number, turn: number, ship: number?, island: string? }

-- One send in a turn, for the offer limits (server state, passed in).
export type Sent = { from: number, at: number }

-- The part of a Rules.Board that pacts read and change (a Rules.Board has all of these fields).
export type Board = {
	turn: number,
	seats: number,
	over: boolean,
	owners: { [string]: number },
	ships: { [number]: Ship },
	pacts: { Pact },
	nextPact: number,
	breaks: { Break },
}

local Pacts = {}

local MAX_OPEN_TO_HUMAN = 2 -- open offers addressed to one human at once

local function sortedShipIds(board: Board): { number }
	local ids = {}
	for id in board.ships do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

local function validSeat(board: Board, seat: any): boolean
	return type(seat) == "number" and seat % 1 == 0 and seat >= 1 and seat <= board.seats
end

-- Is this a fog turn? Reads Balance.FOG_TURNS at call time (DevTools can swap the table).
function Pacts.isFogTurn(turn: number): boolean
	return table.find(Balance.FOG_TURNS, turn) ~= nil
end

-- A peace that covers this board's turn.
local function standing(board: Board, pact: Pact): boolean
	return pact.kind == "peace" and pact.from <= board.turn and board.turn <= pact.untilTurn
end

-- The standing peace between two seats, if any.
function Pacts.peaceBetween(board: Board, x: number, y: number): Pact?
	for _, pact in board.pacts do
		if standing(board, pact) and ((pact.a == x and pact.b == y) or (pact.a == y and pact.b == x)) then
			return pact
		end
	end
	return nil
end

function Pacts.atPeace(board: Board, x: number, y: number): boolean
	return x ~= y and Pacts.peaceBetween(board, x, y) ~= nil
end

-- How many captains this seat is at peace with right now.
function Pacts.peaceCount(board: Board, seat: number): number
	local n = 0
	for _, pact in board.pacts do
		if standing(board, pact) and (pact.a == seat or pact.b == seat) then
			n += 1
		end
	end
	return n
end

-- The seats at peace with this seat, sorted.
function Pacts.partners(board: Board, seat: number): { number }
	local list = {}
	for _, pact in board.pacts do
		if standing(board, pact) then
			if pact.a == seat then
				table.insert(list, pact.b)
			elseif pact.b == seat then
				table.insert(list, pact.a)
			end
		end
	end
	table.sort(list)
	return list
end

-- The help pact asked for this ship this turn, if any.
local function helpFor(board: Board, shipId: number): Pact?
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn and pact.ship == shipId then
			return pact
		end
	end
	return nil
end

-- Which seat does this (already checked) order attack? `start` = the owners at the start of the turn.
--   move / blockade: the owner of the island, unless nobody or the ship's own seat
--   support of another captain's ship, with a place: the owner of that place, unless nobody, the supporter's seat
--     or the helped ship's seat
--   everything else (hold, supports of your own ships): nil. Your own ship's move is judged by itself.
function Pacts.hostile(board: Board, start: { [string]: number }, ship: Ship, order: Order): number?
	local to = order.to
	if order.kind == "move" or order.kind == "blockade" then
		local owner = if to then start[to] else nil
		if owner and owner ~= 0 and owner ~= ship.owner then
			return owner
		end
	elseif order.kind == "support" and to then
		local target = if type(order.ship) == "number" then board.ships[order.ship] else nil
		if target and target.owner ~= ship.owner then
			local owner = start[to]
			if owner and owner ~= 0 and owner ~= ship.owner and owner ~= target.owner then
				return owner
			end
		end
	end
	return nil
end

-- Does this order keep the help pact? A support of the named ship into the named island, from any ship of the helper.
function Pacts.keeps(order: Order?, pact: Pact): boolean
	return order ~= nil and order.kind == "support" and order.ship == pact.ship and order.to == pact.island
end

-- The helper's ship for a help pact: the lowest-id ship of the helper next to the island (not on it), preferring
-- ships whose pending order is none or hold. `pending` = the helper's pending moves (nil = no orders yet).
function Pacts.helperShip(board: Board, helper: number, shipId: number, island: string, pending: { [number]: Order }?): number?
	local any: number? = nil
	for _, id in sortedShipIds(board) do
		local ship = board.ships[id]
		if ship.owner == helper and id ~= shipId and ship.at ~= island and Map.adjacent(ship.at, island) then
			local o = if pending then pending[id] else nil
			if not o or o.kind == "hold" then
				return id
			end
			any = any or id
		end
	end
	return any
end

-- Can `from` offer peace to `to` now? Returns the pact too when the offer is a renewal.
function Pacts.checkPeace(board: Board, from: number, to: number): (boolean, string?, Pact?)
	if board.over then
		return false, "The match is over"
	end
	if not validSeat(board, to) or to == from then
		return false, "Pick another captain"
	end
	local existing = Pacts.peaceBetween(board, from, to)
	if existing then
		-- Only a renewal, in its last turn, and never on the last turn of the match. It skips the count checks.
		if existing.untilTurn == board.turn and board.turn < Balance.MAX_TURNS then
			return true, nil, existing
		end
		return false, "You're already at peace"
	end
	if Pacts.peaceCount(board, from) >= Balance.MAX_PEACE then
		return false, `You can have peace with {Balance.MAX_PEACE} captains at a time`
	end
	if Pacts.peaceCount(board, to) >= Balance.MAX_PEACE then
		return false, `They already have peace with {Balance.MAX_PEACE} captains`
	end
	-- A help promise of one into the other's island this turn: its fill-in support would break the new peace.
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn and pact.island then
			local owner = board.owners[pact.island]
			if (pact.b == from and owner == to) or (pact.b == to and owner == from) then
				return false, "You promised help against them this turn"
			end
		end
	end
	return true
end

-- Can `asker` ask `helper` to support ship `shipId` sailing to `island` this turn?
function Pacts.checkHelp(board: Board, asker: number, shipId: number, island: string, helper: number): (boolean, string?)
	if board.over then
		return false, "The match is over"
	end
	if not Balance.HELP_IN_FOG and Pacts.isFogTurn(board.turn) then
		return false, "No help in the fog"
	end
	local ship = if type(shipId) == "number" then board.ships[shipId] else nil
	if not ship or ship.owner ~= asker then
		return false, "Not your ship"
	end
	if type(island) ~= "string" or not Map.get(island) or island == ship.at or not Map.adjacent(ship.at, island) then
		return false, "That ship can't sail there"
	end
	if not validSeat(board, helper) or helper == asker then
		return false, "Pick another captain"
	end
	local owner = board.owners[island]
	if owner == asker then
		return false, "That's your own island"
	end
	if owner == helper then
		return false, "They won't help take their own island"
	end
	if owner ~= 0 and Pacts.atPeace(board, owner, helper) then
		return false, "They're at peace with that captain"
	end
	if helpFor(board, shipId) then
		return false, "That ship already asked for help"
	end
	-- Safe to look at ships here: help only exists on clear turns, where every ship is public.
	if Pacts.helperShip(board, helper, shipId, island) == nil then
		return false, "No ship of theirs can reach"
	end
	return true
end

-- The seats that could be asked for help with this move, sorted by seat.
function Pacts.helpCandidates(board: Board, asker: number, shipId: number, island: string): { number }
	local list = {}
	for seat = 1, board.seats do
		if (Pacts.checkHelp(board, asker, shipId, island, seat)) then
			table.insert(list, seat)
		end
	end
	return list
end

-- Adds an accepted offer to the board (changes it; Rules.addPact passes a copy). The checks must pass.
function Pacts.insert(board: Board, offer: Offer): Board
	assert(offer.turn == board.turn, "That offer is from another turn")
	if offer.kind == "peace" then
		local ok, reason, renewal = Pacts.checkPeace(board, offer.from, offer.to)
		assert(ok, reason)
		if renewal then
			renewal.untilTurn = math.min(board.turn + Balance.PEACE_TURNS, Balance.MAX_TURNS)
		else
			table.insert(board.pacts, {
				id = board.nextPact,
				kind = "peace",
				a = math.min(offer.from, offer.to),
				b = math.max(offer.from, offer.to),
				from = board.turn,
				untilTurn = math.min(board.turn + Balance.PEACE_TURNS - 1, Balance.MAX_TURNS),
			})
			board.nextPact += 1
		end
	elseif offer.kind == "help" then
		local ok, reason = Pacts.checkHelp(board, offer.from, offer.ship :: number, offer.island :: string, offer.to)
		assert(ok, reason)
		table.insert(board.pacts, {
			id = board.nextPact,
			kind = "help",
			a = offer.from,
			b = offer.to,
			from = board.turn,
			untilTurn = board.turn,
			ship = offer.ship,
			island = offer.island,
		})
		board.nextPact += 1
	else
		error("Unknown pact kind")
	end
	return board
end

-- Resolve step 2: judges every pact from the checked orders (`order`: ship id -> order, every ship has one) and the
-- owners at the start of the turn. Records breaks, removes broken pacts, and adds broken / kept events.
function Pacts.judge(b: Board, order: { [number]: Order }, start: { [string]: number }, events: { Event })
	local t = b.turn
	local ids = sortedShipIds(b)
	local keep: { Pact } = {}
	for _, pact in b.pacts do
		local broken = false
		if standing(b, pact) then
			-- Each side breaks it with its first order (by ship id) that attacks the other.
			for _, side in { { pact.a, pact.b }, { pact.b, pact.a } } do
				local seat, other = side[1], side[2]
				for _, id in ids do
					local ship = b.ships[id]
					local o = order[id]
					if ship.owner == seat and o and Pacts.hostile(b, start, ship, o) == other then
						broken = true
						table.insert(b.breaks, { turn = t, breaker = seat, victim = other, what = "peace" })
						table.insert(events, { kind = "broken", seat = seat, by = other, pact = pact.id, what = "peace", island = o.to })
						break
					end
				end
			end
		elseif pact.kind == "help" and pact.from == t then
			local ship = if pact.ship then b.ships[pact.ship] else nil
			local o = if ship then order[ship.id] else nil
			local sailed = ship ~= nil and ship.owner == pact.a and o ~= nil and o.kind == "move" and o.to == pact.island
			if sailed then -- otherwise it is void: no event, nobody marked
				local kept = false
				for _, id in ids do
					if b.ships[id].owner == pact.b and Pacts.keeps(order[id], pact) then
						kept = true
						break
					end
				end
				if kept then
					table.insert(events, { kind = "kept", seat = pact.b, by = pact.a, pact = pact.id, what = "help", island = pact.island })
				else
					broken = true
					table.insert(b.breaks, { turn = t, breaker = pact.b, victim = pact.a, what = "help" })
					table.insert(events, { kind = "broken", seat = pact.b, by = pact.a, pact = pact.id, what = "help", island = pact.island })
				end
			end
		end
		if not broken then
			table.insert(keep, pact)
		end
	end
	b.pacts = keep
end

-- Resolve step 13: a peace whose last turn this was ends (`expired` event); this turn's help pacts go silently.
function Pacts.expire(b: Board, events: { Event })
	local keep: { Pact } = {}
	for _, pact in b.pacts do
		if pact.untilTurn <= b.turn then
			if pact.kind == "peace" then
				table.insert(events, { kind = "expired", seat = pact.a, by = pact.b, pact = pact.id, what = "peace" })
			end
		else
			table.insert(keep, pact)
		end
	end
	b.pacts = keep
end

-- The pact ids this seat would break with these pending moves (owners = this board's, as at the lock). A help
-- pact counts as broken when no order of the helper keeps it (it assumes the asker sails, as promised).
local function brokenBy(board: Board, seat: number, moves: { [number]: Order }): { [number]: boolean }
	local ids = sortedShipIds(board)
	local broken: { [number]: boolean } = {}
	for _, pact in board.pacts do
		if standing(board, pact) and (pact.a == seat or pact.b == seat) then
			local other = if pact.a == seat then pact.b else pact.a
			for _, id in ids do
				local ship = board.ships[id]
				local o = moves[id]
				if ship.owner == seat and o and Pacts.hostile(board, board.owners, ship, o) == other then
					broken[pact.id] = true
					break
				end
			end
		elseif pact.kind == "help" and pact.from == board.turn and pact.b == seat then
			local kept = false
			for _, id in ids do
				if board.ships[id].owner == seat and Pacts.keeps(moves[id], pact) then
					kept = true
					break
				end
			end
			if not kept then
				broken[pact.id] = true
			end
		end
	end
	return broken
end

-- The pact that this one order change would newly break (for the confirm card and the server's GiveOrder check),
-- or nil. `pendingMoves` = the seat's orders before the change; `newOrder` nil = hold.
function Pacts.newBreach(board: Board, seat: number, pendingMoves: { [number]: Order }, shipId: number, newOrder: Order?): Pact?
	local before = brokenBy(board, seat, pendingMoves)
	local after = table.clone(pendingMoves)
	after[shipId] = newOrder or { kind = "hold" }
	local now = brokenBy(board, seat, after)
	for _, pact in board.pacts do
		if now[pact.id] and not before[pact.id] then
			return pact
		end
	end
	return nil
end

-- May this offer be sent now? Server state is passed in: `open` = open offers, `sentThisTurn` = this turn's sends,
-- `declined` = offers declined this turn, `now` = the server clock. `toHuman` false lifts the 2-open cap (AI
-- targets answer within seconds); nil counts as a human.
function Pacts.admit(open: { Offer }, offer: Offer, sentThisTurn: { Sent }, declined: { Offer }, now: number, toHuman: boolean?): (boolean, string?)
	for _, o in open do
		if (o.from == offer.from and o.to == offer.to) or (o.from == offer.to and o.to == offer.from) then
			return false, "There's already an offer between you"
		end
	end
	for _, d in declined do
		if d.from == offer.from and d.to == offer.to and d.kind == offer.kind then
			return false, "They said no to that this turn"
		end
	end
	local count, last = 0, -math.huge
	for _, s in sentThisTurn do
		if s.from == offer.from then
			count += 1
			last = math.max(last, s.at)
		end
	end
	if count >= Balance.OFFERS_PER_TURN then
		return false, `You can send {Balance.OFFERS_PER_TURN} offers a turn`
	end
	if now - last < Balance.OFFER_COOLDOWN then
		return false, "Wait a moment before the next offer"
	end
	if toHuman ~= false then
		local waiting = 0
		for _, o in open do
			if o.to == offer.to then
				waiting += 1
			end
		end
		if waiting >= MAX_OPEN_TO_HUMAN then
			return false, "They have offers waiting"
		end
	end
	return true
end

return Pacts

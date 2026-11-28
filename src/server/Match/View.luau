--!strict
-- What each seat may see (docs/PHASE2-SPEC.md 4). Pure Luau like Rules: no Instances, no services, no clock.
--
-- View.payload is the ONLY builder of the match data a client gets. It builds every table from scratch, field by
-- field, from an allowlist (spec table 4.3). It never clones server state and deletes parts. View.audit checks a
-- payload against the true board, so a leak shows up in the tests and in the DevTools `fogAudit` command.
--
-- Fog turns (Balance.FOG_TURNS): a board whose turn is a fog turn is fogged while the match isn't over. The rule is
-- keyed to the board, never to the phase name, so it covers the Tide and Report before the fog turn and that turn's
-- Orders. In a fog window a seat sees its own ships, and other ships only on or next to its own islands (its
-- "sight"). Flags, forts, coin, ship counts, standings, peace pacts and breaks always show. Help pacts, help offers,
-- kept events, income and trade are private to their seats on every turn.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

export type Sight = { [string]: boolean } -- island id -> in sight

export type SeatInfo = { kind: string, name: string, userId: number, ready: boolean }

-- One seat's orders this turn (server state, one per seat).
export type Pending = { moves: { [number]: Rules.Order }, builds: { string }, forts: { string } }

-- What the server holds that a payload is built from.
export type Snapshot = {
	phase: string, -- "lobby" | "orders" | "tide" | "report" | "over"
	endsAt: number,
	serial: number,
	match: number,
	board: Rules.Board?,
	before: Rules.Board?, -- the board before the last Tide (a Board, not a wire)
	events: { Rules.Event }, -- everything the last Tide did
	seats: { SeatInfo },
	pending: { Pending }, -- by seat
	offers: { Pacts.Offer }, -- every open offer
	sent: { Pacts.Offer }?, -- the offers to list as sent (nil = offers); only the seat's own go out
}

local View = {}

-- The one refusal for a support target that is hidden or doesn't exist, so the text gives nothing away.
View.HIDDEN_SHIP = "Pick a ship you can see"

-- The phases that show the last Tide: its events and the board before it.
local TIDE_PHASES: { [string]: boolean } = { tide = true, report = true, over = true }

local function set(list: { string }): { [string]: boolean }
	local out = {}
	for _, key in list do
		out[key] = true
	end
	return out
end

-- Every event kind (PHASE2-SPEC 1.6). Anything else is never sent.
local KINDS = set({
	"move", "bounce", "cut", "pushed", "sunk", "capture", "build", "income", "win",
	"broken", "kept", "razed", "blockade", "fort", "trade", "expired",
})

-- The allowlist: the only fields each part of a payload may have (the audit checks every one).
local KEYS = {
	payload = set({
		"serial", "match", "phase", "endsAt", "mySeat", "seats", "board", "shipCounts", "standings", "before",
		"events", "fog", "fogNext", "mine", "offers", "sent",
	}),
	board = set({ "turn", "seats", "owners", "coin", "over", "winner", "forts", "breaks", "ships", "pacts" }),
	ship = set({ "id", "owner", "at" }),
	pact = set({ "id", "kind", "a", "b", "from", "untilTurn", "ship", "island" }),
	breakEntry = set({ "turn", "breaker", "victim", "what" }),
	event = set({ "kind", "ship", "seat", "from", "to", "island", "amount", "by", "pact", "what", "power" }),
	offer = set({ "id", "kind", "from", "to", "ship", "island" }),
	seat = set({ "kind", "name", "userId", "ready" }),
	mine = set({ "moves", "builds", "forts" }),
	order = set({ "ship", "kind", "to", "target" }),
	fog = set({ "sight" }),
}

local ISLANDS: { [string]: boolean } = {}
for _, info in Map.ISLANDS do
	ISLANDS[info.id] = true
end

-- Is this list of fog turns valid? Sorted, whole turns from 2 to MAX_TURNS, never two in a row ({} = no fog).
-- nil checks Balance.FOG_TURNS: View checks it at load, and DevTools calls this after it swaps the list.
function View.checkFogTurns(turns: { number }?): (boolean, string?)
	local list: any = if turns ~= nil then turns else Balance.FOG_TURNS
	if type(list) ~= "table" then
		return false, "Fog turns must be a list"
	end
	local n = 0
	for _ in list do
		n += 1
	end
	if n ~= #list then
		return false, "Fog turns must be a list"
	end
	for i = 1, n do
		local turn = list[i]
		if type(turn) ~= "number" or turn % 1 ~= 0 then
			return false, "Fog turns must be whole turns"
		elseif turn < 2 or turn > Balance.MAX_TURNS then
			return false, `Fog turns must be from 2 to {Balance.MAX_TURNS}`
		elseif i > 1 and turn <= list[i - 1] then
			return false, "Fog turns must be sorted"
		elseif i > 1 and turn == list[i - 1] + 1 then
			return false, "Fog turns can't be next to each other"
		end
	end
	return true
end
assert(View.checkFogTurns())

-- The one server rule: a payload is fogged when its board's turn is a fog turn and the match isn't over.
function View.fogged(board: Rules.Board): boolean
	return not board.over and Pacts.isFogTurn(board.turn)
end

-- The islands this seat owns and their lane neighbours. Every ship that could attack or support an attack on one
-- of its islands stands on one of these. Seat 0 (onlookers) sees nothing.
function View.sight(board: Rules.Board, seat: number): Sight
	local sight: Sight = {}
	if seat < 1 then
		return sight -- owner 0 means nobody: never match it
	end
	for island, owner in board.owners do
		if owner == seat then
			sight[island] = true
			for _, n in Map.neighbours(island) do
				sight[n] = true
			end
		end
	end
	return sight
end

local function sortedKeys(sight: Sight): { string }
	local list = {}
	for island, on in sight do
		if on then
			table.insert(list, island)
		end
	end
	table.sort(list)
	return list
end

local function fortList(board: Rules.Board): { string }
	local list = {}
	for _, info in Map.ISLANDS do
		if board.forts[info.id] then
			table.insert(list, info.id)
		end
	end
	table.sort(list)
	return list
end

-- Peace pacts are public; a help pact only goes to its two seats.
local function pactShown(pact: Pacts.Pact, seat: number): boolean
	return pact.kind == "peace" or (pact.kind == "help" and seat >= 1 and (pact.a == seat or pact.b == seat))
end

-- One board for one seat, built field by field in the Rules.toWire shape (without nextShip and nextPact), so the
-- client decodes it with Rules.fromWire. `sight` nil = every ship (a clear board).
local function boardFor(board: Rules.Board, seat: number, sight: Sight?): { [string]: any }
	local owners: { [string]: number } = {}
	for _, info in Map.ISLANDS do
		owners[info.id] = board.owners[info.id]
	end
	local coin: { number } = {}
	for i = 1, board.seats do
		coin[i] = board.coin[i]
	end
	local ships = {}
	for _, id in Rules.shipIds(board) do
		local ship = board.ships[id]
		if sight == nil or ship.owner == seat or sight[ship.at] then
			table.insert(ships, { id = ship.id, owner = ship.owner, at = ship.at })
		end
	end
	local pacts = {}
	for _, pact in board.pacts do
		if pactShown(pact, seat) then
			table.insert(pacts, {
				id = pact.id,
				kind = pact.kind,
				a = pact.a,
				b = pact.b,
				from = pact.from,
				untilTurn = pact.untilTurn,
				ship = pact.ship,
				island = pact.island,
			})
		end
	end
	local breaks = {}
	for _, entry in board.breaks do
		table.insert(breaks, { turn = entry.turn, breaker = entry.breaker, victim = entry.victim, what = entry.what })
	end
	return {
		turn = board.turn,
		seats = board.seats,
		owners = owners,
		coin = coin,
		over = board.over,
		winner = board.winner,
		forts = fortList(board),
		breaks = breaks,
		ships = ships,
		pacts = pacts,
	}
end

local function inSight(sight: Sight, island: string?): boolean
	return island ~= nil and sight[island] == true
end

-- The last Tide's events for seat k (spec 4.4). Privacy every turn: `kept` only to its two seats, a broken help
-- pact's island only to its two seats, income and trade only to their own seat. With `sight` (a fog window, sight on
-- the board being shown), other seats' events only where k can see; k's own events always go in full.
function View.events(events: { Rules.Event }, k: number, sight: Sight?): { Rules.Event }
	-- Where pushed ships ended up: a bounce or cut must not name a ship that was then pushed out of sight.
	local pushedTo: { [number]: string } = {}
	for _, e in events do
		if e.kind == "pushed" and e.ship and e.to then
			pushedTo[e.ship] = e.to
		end
	end
	local out: { Rules.Event } = {}
	for _, e in events do
		local kind = e.kind
		if KINDS[kind] then
			local own = k >= 1 and e.seat == k
			local member = own or (k >= 1 and e.by == k)
			local copy: Rules.Event = {
				kind = kind,
				ship = e.ship,
				seat = e.seat,
				from = e.from,
				to = e.to,
				island = e.island,
				amount = e.amount,
				by = e.by,
				pact = e.pact,
				what = e.what,
				-- a bounce's opposing strength: never in a fog window (it would count hidden supporters)
				power = if sight then nil else e.power,
			}
			local send = true
			if (kind == "income" or kind == "trade") and not own then
				send = false
			elseif kind == "kept" and not member then
				send = false
			elseif kind == "broken" and e.what == "help" and not member then
				copy.island = nil
			end
			if send and sight and not own then
				local stays = e.ship == nil or pushedTo[e.ship] == nil or sight[pushedTo[e.ship]] == true
				if kind == "move" or kind == "pushed" then
					send = inSight(sight, e.to)
				elseif kind == "bounce" then
					send = inSight(sight, e.from) and inSight(sight, e.to) and stays
				elseif kind == "cut" then
					send = inSight(sight, e.island) and stays
				elseif kind == "sunk" or kind == "build" then
					send = inSight(sight, e.island)
				elseif kind == "blockade" then
					send = inSight(sight, e.from) -- the blockader's island; always in sight when k owns the target
				elseif kind == "capture" then
					if not inSight(sight, e.island) then
						copy.ship = nil -- flags are public, the ship isn't
					end
				elseif kind == "broken" or kind == "kept" then
					if not inSight(sight, e.island) then
						copy.island = nil
					end
				end
			end
			if send then
				table.insert(out, copy)
			end
		end
	end
	return out
end

local function offerCopy(o: Pacts.Offer): { [string]: any }
	return { id = o.id, kind = o.kind, from = o.from, to = o.to, ship = o.ship, island = o.island }
end

local function strings(list: { string }?): { string }
	local out = {}
	for _, s in list or {} do
		if type(s) == "string" then
			table.insert(out, s)
		end
	end
	return out
end

-- Is `before` the clear board B(T-1) of a fog window on turn T? Anything else is never sent in a fog window.
local function clearBefore(before: Rules.Board, board: Rules.Board): boolean
	return before.turn == board.turn - 1 and not Pacts.isFogTurn(before.turn)
end

-- The match data for one seat (0 = an onlooker). The only payload builder: MatchService sends nothing else.
function View.payload(snapshot: Snapshot, seat: number): { [string]: any }
	local board = snapshot.board
	local fog = board ~= nil and View.fogged(board)
	local sight = if board and fog then View.sight(board, seat) else nil
	local tide = TIDE_PHASES[snapshot.phase] == true

	local seats = {}
	for i, s in snapshot.seats do
		seats[i] = { kind = s.kind, name = s.name, userId = s.userId, ready = s.ready }
	end
	local offers, sent = {}, {}
	if seat >= 1 then
		for _, o in snapshot.offers do
			-- No help offer exists in a fog window (checkHelp refuses); never send one there.
			if o.to == seat and not (fog and o.kind == "help") then
				table.insert(offers, offerCopy(o))
			end
		end
		for _, o in snapshot.sent or snapshot.offers do
			if o.from == seat and not (fog and o.kind == "help") then
				table.insert(sent, offerCopy(o))
			end
		end
	end

	local out: { [string]: any } = {
		serial = snapshot.serial,
		match = snapshot.match,
		phase = snapshot.phase,
		endsAt = snapshot.endsAt,
		mySeat = seat,
		seats = seats,
		events = {},
		offers = offers,
		sent = sent,
		fogNext = false,
	}
	if not board then
		return out
	end

	out.board = boardFor(board, seat, sight)
	-- Counts and standings come from the full board, so the HUD never counts the filtered one.
	local shipCounts = {}
	for s = 1, board.seats do
		shipCounts[s] = Rules.shipCount(board, s)
	end
	out.shipCounts = shipCounts
	out.standings = Rules.standings(board)
	out.fogNext = not board.over and Pacts.isFogTurn(board.turn + 1)
	if sight then
		out.fog = { sight = sortedKeys(sight) }
	end
	if tide then
		out.events = View.events(snapshot.events, seat, sight)
		local before = snapshot.before
		if before and (not fog or clearBefore(before, board)) then
			out.before = boardFor(before, seat, nil)
		end
	end
	if seat >= 1 and snapshot.phase == "orders" then
		local pending = snapshot.pending[seat]
		if pending then
			local moves = {}
			for _, id in Rules.shipIds(board) do
				local o = pending.moves[id]
				if o and board.ships[id].owner == seat then
					table.insert(moves, { ship = id, kind = o.kind, to = o.to, target = o.ship })
				end
			end
			out.mine = { moves = moves, builds = strings(pending.builds), forts = strings(pending.forts) }
		end
	end
	return out
end

-- What an AI plans, offers and answers on: in a fog window, ships outside its sight are gone; other pairs' help
-- pacts are always gone. A copy: the board passed in is never changed.
function View.botBoard(board: Rules.Board, seat: number): Rules.Board
	local b = Rules.copy(board)
	if View.fogged(board) then
		local sight = View.sight(board, seat)
		local ships: { [number]: Rules.Ship } = {}
		for id, ship in b.ships do
			if ship.owner == seat or sight[ship.at] then
				ships[id] = ship
			end
		end
		b.ships = ships
	end
	local pacts: { Pacts.Pact } = {}
	for _, pact in b.pacts do
		if pactShown(pact, seat) then
			table.insert(pacts, pact)
		end
	end
	b.pacts = pacts
	return b
end

-- GiveOrder's visibility check, run on a support target BEFORE Rules.checkOrder (whose "Too far away to help" would
-- show that a hidden ship exists). A missing id and a ship hidden in the fog get exactly the same text.
function View.checkShip(board: Rules.Board, seat: number, shipId: any): (boolean, string?)
	local ship = if type(shipId) == "number" then board.ships[shipId] else nil
	if not ship then
		return false, View.HIDDEN_SHIP
	end
	if ship.owner ~= seat and View.fogged(board) and not View.sight(board, seat)[ship.at] then
		return false, View.HIDDEN_SHIP
	end
	return true
end

-- Audit helpers: each adds one line per problem to `problems`.
type Problems = { string }

local function same(a: any, b: any): boolean
	if a == b then
		return true
	end
	if type(a) ~= "table" or type(b) ~= "table" then
		return false
	end
	for key, value in a do
		if not same(value, b[key]) then
			return false
		end
	end
	for key in b do
		if a[key] == nil then
			return false
		end
	end
	return true
end

local function isList(value: any): boolean
	if type(value) ~= "table" then
		return false
	end
	local n = 0
	for _ in value do
		n += 1
	end
	return n == #value
end

-- Where a problem is, e.g. "board.ships[3]" (only built when there is a problem).
local function at(name: string, index: number?): string
	return if index then `{name}[{index}]` else name
end

local function checkKeys(value: any, allowed: { [string]: boolean }, name: string, index: number?, problems: Problems): boolean
	if type(value) ~= "table" then
		table.insert(problems, `{at(name, index)} is missing or not a table`)
		return false
	end
	for key in value do
		if type(key) ~= "string" or not allowed[key] then
			table.insert(problems, `{at(name, index)} has a field outside the allowlist: {tostring(key)}`)
		end
	end
	return true
end

-- A list whose items are tables with only allowed fields.
local function checkList(value: any, allowed: { [string]: boolean }, name: string, problems: Problems): boolean
	if not isList(value) then
		table.insert(problems, `{name} is not a list`)
		return false
	end
	for i, item in value do
		checkKeys(item, allowed, name, i, problems)
	end
	return true
end

-- The path to a nextShip / nextPact anywhere in the payload, if any (checklist 4.5 #8).
local function findSecret(value: any, depth: number): string?
	if type(value) ~= "table" or depth > 8 then
		return nil
	end
	for key, item in value do
		if key == "nextShip" or key == "nextPact" then
			return key
		end
		local found = findSecret(item, depth + 1)
		if found then
			return `{tostring(key)}.{found}`
		end
	end
	return nil
end

-- One payload board (`board` or `before`) against its true board (nil = only the shape and privacy checks).
local function auditBoard(wire: any, truth: Rules.Board?, seat: number, sight: Sight?, where: string, problems: Problems)
	if not checkKeys(wire, KEYS.board, where, nil, problems) then
		return
	end
	-- Ships: each one true, and in a fog window only the seat's own and those in sight.
	local sent: { [number]: boolean } = {}
	if checkList(wire.ships, KEYS.ship, `{where}.ships`, problems) then
		for _, ship in wire.ships do
			if type(ship) == "table" then
				local real = if truth and type(ship.id) == "number" then truth.ships[ship.id] else nil
				if truth and (not real or real.owner ~= ship.owner or real.at ~= ship.at) then
					table.insert(problems, `{where}: ship {tostring(ship.id)} isn't where the true board has it`)
				end
				if type(ship.id) == "number" then
					if sent[ship.id] then
						table.insert(problems, `{where}: ship {ship.id} is sent twice`)
					end
					sent[ship.id] = true
				end
				local hidden = sight ~= nil
					and ((ship.owner ~= seat and not sight[ship.at]) or (real ~= nil and real.owner ~= seat and not sight[real.at]))
				if hidden then
					table.insert(
						problems,
						if seat < 1
							then `{where}: an onlooker got ship {tostring(ship.id)} in the fog`
							else `{where}: ship {tostring(ship.id)} at {tostring(ship.at)} is out of sight`
					)
				end
			end
		end
	end
	if truth then
		for _, id in Rules.shipIds(truth) do
			local ship = truth.ships[id]
			if not sent[id] and (sight == nil or ship.owner == seat or sight[ship.at]) then
				table.insert(problems, `{where}: ship {id} should be sent and isn't`)
			end
		end
	end

	-- Pacts: every peace, and help pacts only with this seat in them.
	local shown: { [number]: boolean } = {}
	if checkList(wire.pacts, KEYS.pact, `{where}.pacts`, problems) then
		for _, pact in wire.pacts do
			if type(pact) == "table" then
				local mine = seat >= 1 and (pact.a == seat or pact.b == seat)
				if pact.kind ~= "peace" and not mine then
					table.insert(problems, `{where}: {tostring(pact.kind)} pact {tostring(pact.id)} of other captains`)
				end
				if type(pact.id) == "number" then
					shown[pact.id] = true
				end
				if truth then
					local real: Pacts.Pact? = nil
					for _, p in truth.pacts do
						if p.id == pact.id then
							real = p
						end
					end
					if not real or not same(pact, {
						id = real.id,
						kind = real.kind,
						a = real.a,
						b = real.b,
						from = real.from,
						untilTurn = real.untilTurn,
						ship = real.ship,
						island = real.island,
					}) then
						table.insert(problems, `{where}: pact {tostring(pact.id)} isn't on the true board`)
					end
				end
			end
		end
	end
	if truth then
		for _, pact in truth.pacts do
			if pactShown(pact, seat) and not shown[pact.id] then
				table.insert(problems, `{where}: pact {pact.id} should be sent and isn't`)
			end
		end
	end

	checkList(wire.breaks, KEYS.breakEntry, `{where}.breaks`, problems)
	if wire.owners ~= nil then
		checkKeys(wire.owners, ISLANDS, `{where}.owners`, nil, problems)
	end
	if truth then
		-- The public fields, exactly.
		for _, key in { "turn", "seats", "over", "winner" } do
			if wire[key] ~= (truth :: any)[key] then
				table.insert(problems, `{where}.{key} isn't the true one`)
			end
		end
		if not same(wire.owners, truth.owners) then
			table.insert(problems, `{where}.owners aren't the true ones`)
		end
		if not same(wire.coin, truth.coin) then
			table.insert(problems, `{where}.coin isn't the true one`)
		end
		if not same(wire.forts, fortList(truth)) then
			table.insert(problems, `{where}.forts aren't the true ones`)
		end
		if not same(wire.breaks, truth.breaks) then
			table.insert(problems, `{where}.breaks aren't the true ones`)
		end
	end
end

-- The payload's events for seat k: the privacy rules, the 4.4 fog table, no event naming a hidden ship, and (with
-- the true events) nothing invented: each one is a true event with at most some fields removed, in order.
local function auditEvents(list: any, phase: any, board: Rules.Board, seat: number, sight: Sight?, truth: { Rules.Event }?, problems: Problems)
	if not checkList(list, KEYS.event, "events", problems) then
		return
	end
	if #list > 0 and not TIDE_PHASES[phase] then
		table.insert(problems, "events are sent outside the Tide")
	end
	local nextTrue = 1
	for i, e in list do
		if type(e) == "table" then
			local kind = e.kind
			local function where(): string
				return `events[{i}] ({tostring(kind)})`
			end
			if not KINDS[kind] then
				table.insert(problems, `{where()} is not a known kind`)
			end
			local own = seat >= 1 and e.seat == seat
			local member = own or (seat >= 1 and e.by == seat)
			if sight and e.power ~= nil then
				table.insert(problems, `{where()} carries a bounce's opposing strength in the fog`)
			end
			if not own then
				if kind == "income" or kind == "trade" then
					table.insert(problems, `{where()} of seat {tostring(e.seat)} is private`)
				elseif kind == "kept" and not member then
					table.insert(problems, `{where()} goes only to its two seats`)
				elseif kind == "broken" and e.what == "help" and e.island ~= nil and not member then
					table.insert(problems, `{where()}: a broken help pact's island goes only to its two seats`)
				end
				if sight then
					local bad = false
					if kind == "move" or kind == "pushed" then
						bad = not inSight(sight, e.to)
					elseif kind == "bounce" then
						bad = not (inSight(sight, e.from) and inSight(sight, e.to))
					elseif kind == "cut" or kind == "sunk" or kind == "build" then
						bad = not inSight(sight, e.island)
					elseif kind == "blockade" then
						bad = not inSight(sight, e.from)
					elseif kind == "capture" then
						bad = e.ship ~= nil and not inSight(sight, e.island)
					elseif kind == "broken" or kind == "kept" then
						bad = e.island ~= nil and not inSight(sight, e.island)
					end
					if bad then
						table.insert(problems, `{where()} breaks the fog table`)
					end
					local ship = if type(e.ship) == "number" then board.ships[e.ship] else nil
					if ship and ship.owner ~= seat and not sight[ship.at] then
						table.insert(problems, `{where()} names ship {e.ship}, now out of sight`)
					end
				end
			end
			if truth then
				local found = false
				while nextTrue <= #truth and not found do
					local t = truth[nextTrue] :: any
					nextTrue += 1
					found = t.kind == kind
					if found then
						for key, value in e do
							if t[key] ~= value then
								found = false
							end
						end
					end
				end
				if not found then
					table.insert(problems, `{where()} isn't one of the true events, in order`)
					nextTrue = 1
				end
			end
		end
	end
end

-- Checks a payload for one seat against the true board (spec 9.2). `snapshot` (optional) adds the true events and
-- `before`. Returns ok and one line per problem.
function View.audit(payload: { [string]: any }, trueBoard: Rules.Board?, seat: number, snapshot: Snapshot?): (boolean, { string })
	local problems: Problems = {}
	local p: any = payload
	if not checkKeys(p, KEYS.payload, "payload", nil, problems) then
		return false, problems
	end
	local secret = findSecret(p, 0)
	if secret then
		table.insert(problems, `payload.{secret} is sent`)
	end
	if p.mySeat ~= seat then
		table.insert(problems, "mySeat isn't this seat")
	end
	checkList(p.seats, KEYS.seat, "seats", problems)

	local board = trueBoard
	local fog = board ~= nil and View.fogged(board)
	local sight = if board and fog then View.sight(board, seat) else nil

	-- Offers: only to this seat, only from this seat; no help offer in the fog.
	for _, field in { "offers", "sent" } do
		if checkList(p[field], KEYS.offer, field, problems) then
			for i, o in p[field] do
				if type(o) == "table" then
					local ok = seat >= 1 and (if field == "offers" then o.to == seat else o.from == seat)
					if not ok then
						table.insert(problems, `{field}[{i}] is an offer without this seat`)
					end
					if fog and o.kind == "help" then
						table.insert(problems, `{field}[{i}] is a help offer in the fog`)
					end
				end
			end
		end
	end

	if not board then
		if p.board ~= nil or p.before ~= nil or p.mine ~= nil or p.fog ~= nil then
			table.insert(problems, "board data is sent with no match")
		end
		return #problems == 0, problems
	end

	auditBoard(p.board, board, seat, sight, "board", problems)
	local shipCounts = {}
	for s = 1, board.seats do
		shipCounts[s] = Rules.shipCount(board, s)
	end
	if not same(p.shipCounts, shipCounts) then
		table.insert(problems, "shipCounts aren't from the full board")
	end
	if not same(p.standings, Rules.standings(board)) then
		table.insert(problems, "standings aren't from the full board")
	end
	if p.fogNext ~= (not board.over and Pacts.isFogTurn(board.turn + 1)) then
		table.insert(problems, "fogNext is wrong")
	end
	if sight then
		if checkKeys(p.fog, KEYS.fog, "fog", nil, problems) and not same(p.fog.sight, sortedKeys(sight)) then
			table.insert(problems, "fog.sight isn't this seat's sight")
		end
	elseif p.fog ~= nil then
		table.insert(problems, "fog is sent on a clear board")
	end

	auditEvents(p.events, p.phase, board, seat, sight, if snapshot then snapshot.events else nil, problems)

	-- `before`: only with the Tide; in a fog window always the clear board B(T-1) (checklist 4.5 #3).
	if p.before ~= nil then
		if not TIDE_PHASES[p.phase] then
			table.insert(problems, "before is sent outside the Tide")
		end
		auditBoard(p.before, if snapshot then snapshot.before else nil, seat, nil, "before", problems)
		if fog and type(p.before) == "table" then
			local turn = p.before.turn
			if turn ~= board.turn - 1 or type(turn) ~= "number" or Pacts.isFogTurn(turn) then
				table.insert(problems, "before in a fog window isn't the clear board B(T-1)")
			end
		end
	end

	-- My orders: only in the orders phase, only my own ships, and never naming a ship I can't see.
	if p.mine ~= nil then
		if p.phase ~= "orders" or seat < 1 then
			table.insert(problems, "orders are sent outside the orders phase or to an onlooker")
		end
		if checkKeys(p.mine, KEYS.mine, "mine", nil, problems) and checkList(p.mine.moves, KEYS.order, "mine.moves", problems) then
			for i, o in p.mine.moves do
				if type(o) == "table" then
					local ship = if type(o.ship) == "number" then board.ships[o.ship] else nil
					if not ship or ship.owner ~= seat then
						table.insert(problems, `mine.moves[{i}] isn't an order for this seat's ship`)
					end
					if o.target ~= nil then
						local ok = View.checkShip(board, seat, o.target)
						if not ok then
							table.insert(problems, `mine.moves[{i}] names a ship this seat can't see`)
						end
					end
				end
			end
		end
	end
	return #problems == 0, problems
end

return View

--!strict
-- AI captains (docs/DESIGN.md 4.3, docs/PHASE2-SPEC.md 3.4 and 6): plan one seat's orders for a turn. Pure (rules
-- + a Random), so tests can play whole matches of bots. "Normal": take free islands, attack weak ones with help,
-- guard harbors, launch ships, build forts, blockade with idle ships. Diplomacy (BotDiplomat) decides who is a
-- partner, who to betray and which promises to keep; this module only follows that context, so an AI never breaks
-- a pact by accident.
--
-- It plans on its own view (View.botBoard): in the fog it only knows the ships it can see.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

local BotCaptain = {}

-- What BotDiplomat tells the plan (PHASE2-SPEC 6.1).
export type Ctx = {
	partners: { [number]: boolean }, -- seats at peace with me
	betray: number?, -- the partner I betray this turn (moves into their islands are allowed, and wanted)
	bonus: { [number]: number }, -- extra score for moves into this seat's islands
	asked: { Pacts.Pact }, -- help I asked for this turn: that ship sails as agreed
	given: { Pacts.Pact }, -- help I promised and keep this turn: a ship of mine supports it
	wronged: { [number]: boolean }, -- seats that broke a pact with me (their ships always count as a threat)
}

-- An attack that fails by exactly 1 on paper: worth asking another captain for help (6.4).
export type Want = { ship: number, to: string, strength: number, defence: number }

export type Plan = {
	moves: { [number]: Rules.Order },
	builds: { string },
	forts: { string },
	wants: { Want }, -- for BotDiplomat's help ask (from the draft plan)
	gains: { [number]: boolean }, -- seats whose islands this plan takes on paper (BotDiplomat's peace answer)
}

local NAMES = {
	"Captain Marrow", "Captain Holloway", "Old Brannoch", "Captain Teague", "Mistress Vane", "Captain Ashby",
	"Captain Locke", "Widow Carrow", "Captain Dunmore", "Captain Fenn",
}
BotCaptain.NAMES = NAMES

local function value(island: string): number
	local info = Map.get(island)
	return if info then ((Balance.INCOME :: any)[info.kind] or 1) else 1
end

-- Which ship stands on each island, built once per board (boards are never changed after a view is made, and a
-- plan never changes its board). Rules.shipAt scans every ship; the AI asks this thousands of times a turn.
local index: { [any]: { [string]: Rules.Ship } } = setmetatable({}, { __mode = "k" }) :: any
function BotCaptain.shipAt(board: Rules.Board, island: string): Rules.Ship?
	local at = index[board]
	if not at then
		local built: { [string]: Rules.Ship } = {}
		for _, ship in board.ships do
			built[ship.at] = ship
		end
		index[board] = built
		at = built
	end
	return (at :: { [string]: Rules.Ship })[island]
end
local shipAt = BotCaptain.shipAt

local function isPort(island: string): boolean
	local info = Map.get(island)
	return info ~= nil and (info.kind == "home" or info.kind == "great")
end

-- The context a plan uses when it is given none: the board's own peaces count, every promise is kept.
function BotCaptain.defaultContext(board: Rules.Board, seat: number): Ctx
	local partners: { [number]: boolean } = {}
	for _, p in Pacts.partners(board, seat) do
		partners[p] = true
	end
	local wronged: { [number]: boolean } = {}
	for _, entry in board.breaks do
		if entry.victim == seat then
			wronged[entry.breaker] = true
		end
	end
	local asked, given = {}, {}
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn then
			if pact.a == seat then
				table.insert(asked, pact)
			elseif pact.b == seat then
				table.insert(given, pact)
			end
		end
	end
	return { partners = partners, bonus = {}, asked = asked, given = given, wronged = wronged }
end

-- Other captains' ships next to an island (the threat to it next turn). Partners' ships don't count, unless they
-- broke a pact with me once: peace frees ships from guard duty (6.2).
function BotCaptain.threat(board: Rules.Board, seat: number, island: string, ctx: Ctx): number
	local n = 0
	for _, near in Map.neighbours(island) do
		local ship = shipAt(board, near)
		if ship and ship.owner ~= seat and (not ctx.partners[ship.owner] or ctx.wronged[ship.owner]) then
			n += 1
		end
	end
	return n
end
local threat = BotCaptain.threat

-- What a move into this island must beat, on paper: 1 + fort for a foreign island held by a ship, 0 for an empty
-- one (an empty fort doesn't defend).
function BotCaptain.defence(board: Rules.Board, seat: number, island: string): number
	local there = shipAt(board, island)
	if not there or there.owner == seat then
		return 0
	end
	local fort = if board.forts[island] and board.owners[island] == there.owner then Balance.FORT_DEFENCE else 0
	return 1 + fort
end

-- The ship of mine that keeps a help promise: next to the island, not on it, not one of `busy` (asking ships and
-- ships already promised). Lowest id first. BotDiplomat uses the same choice when it answers.
function BotCaptain.helperShip(board: Rules.Board, seat: number, pact: { ship: number?, island: string? }, busy: { [number]: boolean }): number?
	local island = pact.island :: string
	for _, id in Rules.shipIds(board) do
		local ship = board.ships[id]
		if ship.owner == seat and id ~= pact.ship and not busy[id] and ship.at ~= island and Map.adjacent(ship.at, island) then
			local order: Rules.Order = { kind = "support", ship = pact.ship, to = island }
			if Rules.checkOrder(board, seat, id, order) then
				return id
			end
		end
	end
	return nil
end

-- The ships promised to `given`, in pact order (asking ships are never used).
function BotCaptain.promised(board: Rules.Board, seat: number, ctx: Ctx): { [number]: Pacts.Pact }
	local busy: { [number]: boolean } = {}
	for _, pact in ctx.asked do
		if pact.ship then
			busy[pact.ship] = true
		end
	end
	local out: { [number]: Pacts.Pact } = {}
	for _, pact in ctx.given do
		local id = BotCaptain.helperShip(board, seat, pact, busy)
		if id then
			busy[id] = true
			out[id] = pact
		end
	end
	return out
end

function BotCaptain.plan(board: Rules.Board, seat: number, rng: Random, context: Ctx?): Plan
	local ctx = context or BotCaptain.defaultContext(board, seat)
	local moves: { [number]: Rules.Order } = {}
	local mine: { Rules.Ship } = {}
	for _, id in Rules.shipIds(board) do
		local ship = board.ships[id]
		if ship.owner == seat then
			table.insert(mine, ship)
		end
	end

	-- 1. Promises first: help I keep, and the ships I asked help for sail as agreed.
	local used: { [number]: boolean } = {}
	local targeted: { [string]: boolean } = {}
	local helping: { [number]: boolean } = {}
	local helped: { [number]: boolean } = {}
	local forced: { [number]: boolean } = {} -- asking ships: never called off
	for id, pact in BotCaptain.promised(board, seat, ctx) do
		moves[id] = { kind = "support", ship = pact.ship, to = pact.island }
		used[id] = true
		helping[id] = true
	end
	type Attack = { ship: Rules.Ship, to: string }
	local attacks: { Attack } = {}
	for _, pact in ctx.asked do
		local ship = if pact.ship then board.ships[pact.ship] else nil
		local to = pact.island
		if ship and ship.owner == seat and to and not used[ship.id] and not targeted[to] then
			moves[ship.id] = { kind = "move", to = to }
			used[ship.id] = true
			targeted[to] = true
			forced[ship.id] = true
			table.insert(attacks, { ship = ship, to = to })
		end
	end

	-- 2. Score every (ship, target) pair. Holding is a target too. Moves into a partner's islands are not choices,
	-- unless that partner is betrayed this turn.
	type Choice = { ship: Rules.Ship, to: string?, score: number, attack: boolean }
	local choices: { Choice } = {}
	for _, ship in mine do
		if not used[ship.id] then
			local guard = if isPort(ship.at) then 3 * threat(board, seat, ship.at, ctx) else 0
			table.insert(choices, { ship = ship, to = nil, score = 1 + guard + rng:NextNumber() * 0.5, attack = false })
			for _, n in Map.neighbours(ship.at) do
				local owner = board.owners[n]
				local partner = owner ~= 0 and owner ~= seat and ctx.partners[owner] == true and ctx.betray ~= owner
				if not partner then
					local there = shipAt(board, n)
					local score: number
					local attack = false
					-- Other captains' ships next to it may go there too (a bounce): worth less, and worth a support.
					local contested = threat(board, seat, n, ctx)
					if there and there.owner == seat then
						score = -1
					elseif there then
						score = 3 + value(n) * 2 - 2 * (BotCaptain.defence(board, seat, n) - 1) -- needs help to win
						attack = true
					elseif owner == 0 then
						score = 8 + value(n) * 3 - contested * 2
					elseif owner ~= seat then
						score = 7 + value(n) * 3 - contested * 2
					else
						score = 0.5
					end
					if owner ~= 0 and owner ~= seat then
						score += ctx.bonus[owner] or 0
					end
					table.insert(choices, { ship = ship, to = n, score = score + rng:NextNumber() * 5, attack = attack or contested > 0 })
				end
			end
		end
	end
	table.sort(choices, function(a, b)
		return a.score > b.score
	end)

	-- 3. Greedy: best choices first, one per ship, one ship per target island.
	for _, choice in choices do
		if not used[choice.ship.id] and not (choice.to and targeted[choice.to]) then
			used[choice.ship.id] = true
			if choice.to then
				targeted[choice.to] = true
				moves[choice.ship.id] = { kind = "move", to = choice.to }
				if choice.attack then
					table.insert(attacks, { ship = choice.ship, to = choice.to })
				end
			else
				moves[choice.ship.id] = { kind = "hold" }
			end
		end
	end

	-- 4. Attacks and contested moves want help: another ship of ours next to the target supports the move. An idle
	-- ship helps first; a ship with its own contested move helps half the time (one strong move beats two bounces).
	-- An attack that can't win on paper is usually called off; a contested free island is still worth a try, and a
	-- ship that asked for help always sails.
	local wants: { Want } = {}
	local gains: { [number]: boolean } = {}
	for _, attack in attacks do
		if not helping[attack.ship.id] then
			local helper: Rules.Ship? = nil
			for _, pass in { 1, 2 } do
				for _, ship in mine do
					local o = moves[ship.id]
					local free = ship.id ~= attack.ship.id
						and not helping[ship.id]
						and not helped[ship.id]
						and not forced[ship.id]
						and Map.adjacent(ship.at, attack.to)
					if free and not helper then
						if pass == 1 and o.kind == "hold" and threat(board, seat, ship.at, ctx) == 0 then
							helper = ship
						elseif pass == 2 and o.kind == "move" and o.to and threat(board, seat, o.to, ctx) > 0 and rng:NextNumber() < 0.5 then
							helper = ship
						end
					end
				end
			end
			local strength = 1
			if helper then
				moves[helper.id] = { kind = "support", ship = attack.ship.id }
				helping[helper.id] = true
				helped[attack.ship.id] = true
				strength = 2
			end
			local defence = BotCaptain.defence(board, seat, attack.to)
			-- For a help ask, a race for an empty island counts as a defence of 1: a rival ship next to it would
			-- bounce us, and one ship of help wins it (AI policy, Balance.AI.HELP_CONTESTED).
			local askDefence = defence
			if Balance.AI.HELP_CONTESTED and defence == 0 and threat(board, seat, attack.to, ctx) > 0 then
				askDefence = 1
			end
			if strength <= askDefence and strength + 1 > askDefence and not forced[attack.ship.id] then
				table.insert(wants, { ship = attack.ship.id, to = attack.to, strength = strength, defence = askDefence })
			end
			if strength <= defence and not forced[attack.ship.id] and rng:NextNumber() < 0.75 then
				moves[attack.ship.id] = { kind = "hold" }
			end
		end
	end
	for id, o in moves do
		if o.kind == "move" and o.to then
			local owner = board.owners[o.to]
			local strength = 1
			for _, other in moves do
				if other.kind == "support" and other.ship == id then
					strength += 1
				end
			end
			if owner ~= 0 and owner ~= seat and strength > BotCaptain.defence(board, seat, o.to) then
				gains[owner] = true
			end
		end
	end

	-- 5. Blockades (from turn 4): a ship that just holds blockades its best neighbour owned by a non-partner other
	-- captain. It still defends like a hold. Supports and moves are never turned into blockades.
	if Balance.BLOCKADE and board.turn >= Balance.BLOCKADE_FROM_TURN then
		for _, ship in mine do
			if moves[ship.id].kind == "hold" then
				local best: string? = nil
				local bestValue = -math.huge
				for _, n in Map.neighbours(ship.at) do
					local owner = board.owners[n]
					if owner ~= 0 and owner ~= seat and (not ctx.partners[owner] or ctx.betray == owner) then
						local v = value(n) + (ctx.bonus[owner] or 0)
						if v > bestValue then
							best, bestValue = n, v
						end
					end
				end
				if best then
					moves[ship.id] = { kind = "blockade", to = best }
				end
			end
		end
	end

	-- 6. Launch ships at harbors that will be empty (their ship sails away, or none is there).
	local builds: { string } = {}
	for _, info in Map.ISLANDS do
		local island = info.id
		if board.owners[island] == seat and (Balance.BUILD_KINDS :: any)[info.kind] then
			local there = shipAt(board, island)
			local leaving = there and moves[there.id] and moves[there.id].kind == "move"
			if (not there or leaving) and Rules.checkBuild(board, seat, island, builds) then
				table.insert(builds, island)
			end
		end
	end

	-- 7. Forts (from turn 3), after the launches: on my islands where my ship stays this turn. Home 4, great port 3,
	-- threatened 2, any other 1 (only when rich). Always keeps the price of a ship back.
	local forts: { string } = {}
	if board.turn >= Balance.FORT_FROM_TURN then
		type Spot = { island: string, priority: number }
		local spots: { Spot } = {}
		local coin = board.coin[seat]
		for _, ship in mine do
			local island = ship.at
			if board.owners[island] == seat and not board.forts[island] and moves[ship.id].kind ~= "move" then
				local kind = (Map.get(island) :: Map.Island).kind
				local priority = if kind == "home"
					then 4
					elseif kind == "great" then 3
					elseif threat(board, seat, island, ctx) > 0 then 2
					elseif coin >= Balance.AI.FORT_RICH then 1
					else 0
				if priority > 0 then
					table.insert(spots, { island = island, priority = priority })
				end
			end
		end
		table.sort(spots, function(a, b)
			if a.priority ~= b.priority then
				return a.priority > b.priority
			end
			return a.island < b.island
		end)
		local most = if coin >= Balance.AI.FORT_RICH then Balance.AI.FORTS_PER_TURN + 1 else Balance.AI.FORTS_PER_TURN
		for _, spot in spots do
			if #forts >= most then
				break
			end
			local withThis = table.clone(forts)
			table.insert(withThis, spot.island)
			local cost = Rules.planCost(board, seat, #builds, withThis)
			if cost + Balance.SHIP_COST <= coin and Rules.checkFort(board, seat, spot.island, forts, builds) then
				table.insert(forts, spot.island)
			end
		end
	end

	return { moves = moves, builds = builds, forts = forts, wants = wants, gains = gains }
end

return BotCaptain

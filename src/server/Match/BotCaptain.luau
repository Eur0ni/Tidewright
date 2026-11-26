--!strict
-- AI captains (docs/DESIGN.md 4.3): plan one seat's orders for a turn. Pure (rules + a Random), so tests can play
-- whole matches of bots. Phase 1 is "Normal": take free islands, attack weak ones with help, guard harbors, launch
-- ships when it can. Pacts come in Phase 2.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

local BotCaptain = {}

export type Plan = { moves: { [number]: Rules.Order }, builds: { string } }

local NAMES = {
	"Captain Marrow", "Captain Holloway", "Old Brannoch", "Captain Teague", "Mistress Vane", "Captain Ashby",
	"Captain Locke", "Widow Carrow", "Captain Dunmore", "Captain Fenn",
}
BotCaptain.NAMES = NAMES

local function value(island: string): number
	local info = Map.get(island)
	return if info then ((Balance.INCOME :: any)[info.kind] or 1) else 1
end

-- Enemy ships next to an island (the threat to it next turn).
local function threat(board: Rules.Board, seat: number, island: string): number
	local n = 0
	for _, near in Map.neighbours(island) do
		local ship = Rules.shipAt(board, near)
		if ship and ship.owner ~= seat then
			n += 1
		end
	end
	return n
end

function BotCaptain.plan(board: Rules.Board, seat: number, rng: Random): Plan
	local moves: { [number]: Rules.Order } = {}
	local mine: { Rules.Ship } = {}
	for _, id in Rules.shipIds(board) do
		local ship = board.ships[id]
		if ship.owner == seat then
			table.insert(mine, ship)
		end
	end

	-- Score every (ship, target) pair. Holding is a target too.
	type Choice = { ship: Rules.Ship, to: string?, score: number, attack: boolean }
	local choices: { Choice } = {}
	for _, ship in mine do
		local hereKind = (Map.get(ship.at) :: Map.Island).kind
		local guard = if hereKind == "home" or hereKind == "great" then 3 * threat(board, seat, ship.at) else 0
		table.insert(choices, { ship = ship, to = nil, score = 1 + guard + rng:NextNumber() * 0.5, attack = false })
		for _, n in Map.neighbours(ship.at) do
			local owner = board.owners[n]
			local there = Rules.shipAt(board, n)
			local score: number
			local attack = false
			-- Other captains' ships next to it may go there too (a bounce): worth less, and worth a support.
			local contested = threat(board, seat, n)
			if there and there.owner == seat then
				score = -1
			elseif there then
				score = 3 + value(n) * 2 -- needs help to win
				attack = true
			elseif owner == 0 then
				score = 8 + value(n) * 3 - contested * 2
			elseif owner ~= seat then
				score = 7 + value(n) * 3 - contested * 2
			else
				score = 0.5
			end
			table.insert(choices, { ship = ship, to = n, score = score + rng:NextNumber() * 5, attack = attack or contested > 0 })
		end
	end
	table.sort(choices, function(a, b)
		return a.score > b.score
	end)

	-- Greedy: best choices first, one per ship, one ship per target island.
	local used: { [number]: boolean } = {}
	local targeted: { [string]: boolean } = {}
	local attacks: { { ship: Rules.Ship, to: string } } = {}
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

	-- Attacks and contested moves want help: another ship of ours next to the target supports the move. An idle
	-- ship helps first; a ship with its own contested move helps half the time (one strong move beats two bounces).
	-- An attack on a ship with no help is usually called off; a contested free island is still worth a try.
	local helping: { [number]: boolean } = {}
	local helped: { [number]: boolean } = {}
	for _, attack in attacks do
		if not helping[attack.ship.id] then
			local helper: Rules.Ship? = nil
			for _, pass in { 1, 2 } do
				for _, ship in mine do
					local o = moves[ship.id]
					local free = ship.id ~= attack.ship.id and not helping[ship.id] and not helped[ship.id] and Map.adjacent(ship.at, attack.to)
					if free and not helper then
						if pass == 1 and o.kind == "hold" and threat(board, seat, ship.at) == 0 then
							helper = ship
						elseif pass == 2 and o.kind == "move" and o.to and threat(board, seat, o.to) > 0 and rng:NextNumber() < 0.5 then
							helper = ship
						end
					end
				end
			end
			if helper then
				moves[helper.id] = { kind = "support", ship = attack.ship.id }
				helping[helper.id] = true
				helped[attack.ship.id] = true
			elseif Rules.shipAt(board, attack.to) and rng:NextNumber() < 0.75 then
				moves[attack.ship.id] = { kind = "hold" }
			end
		end
	end

	-- Launch ships at harbors that will be empty (their ship sails away, or none is there).
	local builds: { string } = {}
	for _, info in Map.ISLANDS do
		local island = info.id
		if board.owners[island] == seat and (Balance.BUILD_KINDS :: any)[info.kind] then
			local there = Rules.shipAt(board, island)
			local leaving = there and moves[there.id] and moves[there.id].kind == "move"
			if (not there or leaving) and Rules.checkBuild(board, seat, island, builds) then
				table.insert(builds, island)
			end
		end
	end
	return { moves = moves, builds = builds }
end

return BotCaptain

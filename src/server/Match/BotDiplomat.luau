--!strict
-- AI diplomacy (docs/PHASE2-SPEC.md 6): what an AI captain offers, how it answers, whom it betrays, and the context
-- its plan follows. Pure (rules + a Random), like BotCaptain, so offline tests play whole matches with pacts. It
-- only reads its own view (View.botBoard): in the fog it knows only the ships it sees, and it never sees other
-- pairs' help pacts. Everything it remembers (who broke a pact with it) lives on the board.
--
-- A turn: at orders start a draft plan (a throwaway Random) feeds `offers`; offers are answered with `answer`; at
-- the lock `context` decides betrayal and which promises to keep, and the final BotCaptain.plan follows it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local BotCaptain = require(script.Parent.BotCaptain)

local AI = Balance.AI

local BotDiplomat = {}

export type Options = {
	humans: { [number]: boolean }?, -- seats played by people (early peace offers go to them more often)
	noPacts: boolean?, -- this AI makes no pacts at all (tests: the loners of a seat split)
}

local function oathbreaker(view: Rules.Board, seat: number): boolean
	return Rules.breaksBy(view, seat) > 0
end

-- Did `who` ever break a pact with `seat`?
function BotDiplomat.wronged(view: Rules.Board, seat: number, who: number): boolean
	for _, entry in view.breaks do
		if entry.victim == seat and entry.breaker == who then
			return true
		end
	end
	return false
end

-- The leader by score (then coin, then the lower seat: ship counts can hide in the fog), and whether the gang-up
-- on it is on.
function BotDiplomat.leader(view: Rules.Board): (number, boolean)
	local seats = {}
	for seat = 1, view.seats do
		table.insert(seats, seat)
	end
	table.sort(seats, function(a, b)
		local sa, sb = Rules.score(view, a), Rules.score(view, b)
		if sa ~= sb then
			return sa > sb
		elseif view.coin[a] ~= view.coin[b] then
			return view.coin[a] > view.coin[b]
		end
		return a < b
	end)
	local first, second = seats[1], seats[2]
	local on = view.turn >= AI.GANG_FROM_TURN and Rules.score(view, first) - Rules.score(view, second) >= AI.GANG_MARGIN
	return first, on
end

-- Target bonus for moves into each seat's islands (6.2).
function BotDiplomat.targets(view: Rules.Board, seat: number, betray: number?): { [number]: number }
	local leader, on = BotDiplomat.leader(view)
	local out: { [number]: number } = {}
	for other = 1, view.seats do
		if other ~= seat then
			local bonus = 0
			if on and other == leader then
				bonus += AI.GANG_BONUS
			end
			if BotDiplomat.wronged(view, seat, other) then
				bonus += AI.WRONGED_BONUS
			end
			if other == betray then
				bonus += AI.BETRAY_BONUS
			end
			out[other] = bonus
		end
	end
	return out
end

-- The context with no dice: current partners and promises (all kept), the target bonuses, no betrayal. Draft
-- plans use it.
function BotDiplomat.baseContext(view: Rules.Board, seat: number): BotCaptain.Ctx
	local ctx = BotCaptain.defaultContext(view, seat)
	ctx.bonus = BotDiplomat.targets(view, seat, nil)
	-- A help ask into an island of a captain I'm now at peace with is dropped (sailing there would break the peace).
	local asked = {}
	for _, pact in ctx.asked do
		local owner = view.owners[pact.island :: string]
		if not ctx.partners[owner] then
			table.insert(asked, pact)
		end
	end
	ctx.asked = asked
	return ctx
end

-- A draft plan on a throwaway Random (drawn from the talk stream), so the real plan's dice are untouched.
function BotDiplomat.draft(view: Rules.Board, seat: number, rng: Random): BotCaptain.Plan
	return BotCaptain.plan(view, seat, Random.new(rng:NextInteger(1, 2 ^ 30)), BotDiplomat.baseContext(view, seat))
end

-- My ships next to an island of `other` (or a ship of mine that could reach one), per island: the moves that would
-- take an island of theirs on paper. Strength = 1 + my other ships next to it.
local function paperWins(view: Rules.Board, seat: number, other: number): { string }
	local list: { string } = {}
	for _, info in Map.ISLANDS do
		local island = info.id
		if view.owners[island] == other then
			local near = 0
			for _, n in Map.neighbours(island) do
				local ship = BotCaptain.shipAt(view, n)
				if ship and ship.owner == seat then
					near += 1
				end
			end
			if near > 0 and near > BotCaptain.defence(view, seat, island) then
				table.insert(list, island)
			end
		end
	end
	return list
end

-- The partner this AI betrays this turn, if any (6.5). Decided once, at the lock.
function BotDiplomat.betrayal(view: Rules.Board, seat: number, rng: Random): number?
	local t = view.turn
	if t < AI.BREAK_FROM_TURN or view.over then
		return nil
	end
	local leader = BotDiplomat.leader(view)
	local myScore = Rules.score(view, seat)
	for _, pact in view.pacts do
		if pact.kind == "peace" and (pact.a == seat or pact.b == seat) and pact.from < t and pact.untilTurn >= t then
			local partner = if pact.a == seat then pact.b else pact.a
			local wins = paperWins(view, seat, partner)
			if #wins > 0 then
				local chance = 0
				if partner == leader and Rules.score(view, partner) - myScore >= 2 then
					chance = math.max(chance, AI.BREAK_LEADER)
				end
				for _, island in wins do
					local kind = (Map.get(island) :: Map.Island).kind
					if (kind == "home" or kind == "great") and not BotCaptain.shipAt(view, island) then
						chance = math.max(chance, AI.BREAK_PORT)
					end
				end
				if t >= Balance.MAX_TURNS then
					local best = -math.huge
					for other = 1, view.seats do
						if other ~= seat then
							local s = Rules.score(view, other) - (if other == partner then #wins else 0)
							best = math.max(best, s)
						end
					end
					if myScore + #wins - Balance.BREAK_PENALTY > best then
						chance = math.max(chance, AI.BREAK_LAST)
					end
				end
				if chance > 0 and rng:NextNumber() < chance then
					return partner
				end
			end
		end
	end
	return nil
end

-- The full context at the lock: betrayal, targets, and which promises are kept. `broke` lists the help pacts this
-- AI breaks on purpose (it says `broke_help`): only when one of its harbors faces a non-partner threat of 2+, and
-- then only when the HELP_KEEP roll fails.
function BotDiplomat.context(view: Rules.Board, seat: number, rng: Random): (BotCaptain.Ctx, { Pacts.Pact })
	local ctx = BotDiplomat.baseContext(view, seat)
	ctx.betray = BotDiplomat.betrayal(view, seat, rng)
	ctx.bonus = BotDiplomat.targets(view, seat, ctx.betray)
	if ctx.betray then
		-- Asks into the betrayed partner's islands are back on: that move is part of the betrayal.
		local asked = {}
		for _, pact in BotCaptain.defaultContext(view, seat).asked do
			local owner = view.owners[pact.island :: string]
			if not ctx.partners[owner] or owner == ctx.betray then
				table.insert(asked, pact)
			end
		end
		ctx.asked = asked
	end
	local pressed = false
	for _, info in Map.ISLANDS do
		if view.owners[info.id] == seat and (info.kind == "home" or info.kind == "great") then
			if BotCaptain.threat(view, seat, info.id, ctx) >= 2 then
				pressed = true
			end
		end
	end
	local kept, broke = {}, {}
	for _, pact in ctx.given do
		if pressed and rng:NextNumber() >= AI.HELP_KEEP then
			table.insert(broke, pact)
		else
			table.insert(kept, pact)
		end
	end
	ctx.given = kept
	return ctx, broke
end

-- Do two seats touch (a lane between an island of one and an island of the other)?
local function touching(view: Rules.Board, x: number, y: number): boolean
	for _, info in Map.ISLANDS do
		if view.owners[info.id] == x then
			for _, n in Map.neighbours(info.id) do
				if view.owners[n] == y then
					return true
				end
			end
		end
	end
	return false
end

-- Ships of `other` (that I can see) next to my islands.
local function pressure(view: Rules.Board, seat: number, other: number): number
	local n = 0
	for _, id in Rules.shipIds(view) do
		local ship = view.ships[id]
		if ship.owner == other then
			for _, near in Map.neighbours(ship.at) do
				if view.owners[near] == seat then
					n += 1
					break
				end
			end
		end
	end
	return n
end

local function peaceOffer(view: Rules.Board, seat: number, rng: Random, options: Options): Pacts.Offer?
	local t = view.turn
	local leader, gang = BotDiplomat.leader(view)
	local function unwanted(other: number): boolean
		if oathbreaker(view, other) or BotDiplomat.wronged(view, seat, other) or (gang and other == leader) then
			return true
		end
		-- I asked for help to take one of their islands this turn.
		for _, pact in view.pacts do
			if pact.kind == "help" and pact.from == t and pact.a == seat and view.owners[pact.island :: string] == other then
				return true
			end
		end
		return false
	end
	-- A renewal in a peace's last turn.
	for _, pact in view.pacts do
		if pact.kind == "peace" and (pact.a == seat or pact.b == seat) and pact.untilTurn == t and t < Balance.MAX_TURNS then
			local partner = if pact.a == seat then pact.b else pact.a
			if not unwanted(partner) and rng:NextNumber() < AI.PEACE_RENEW and (Pacts.checkPeace(view, seat, partner)) then
				return { id = 0, kind = "peace", from = seat, to = partner, turn = t }
			end
			return nil
		end
	end
	if Pacts.peaceCount(view, seat) >= AI.MAX_PEACE then
		return nil
	end
	local touched: { number } = {}
	for other = 1, view.seats do
		if other ~= seat and touching(view, seat, other) then
			table.insert(touched, other)
		end
	end
	if #touched < AI.PEACE_NEEDS_NEIGHBOURS then
		return nil
	end
	local humans = options.humans or {}
	local function pick(onlyHumans: boolean): number?
		local best, most = nil, -1
		for _, other in touched do
			if (not onlyHumans or humans[other]) and not unwanted(other) and (Pacts.checkPeace(view, seat, other)) then
				local p = pressure(view, seat, other)
				if p > most then
					best, most = other, p
				end
			end
		end
		return best
	end
	local target: number? = nil
	local chance = AI.PEACE_OFFER
	if t <= 2 then
		local human = pick(true)
		if human then
			target, chance = human, AI.PEACE_OFFER_EARLY_HUMAN
		end
	end
	target = target or pick(false)
	if target and rng:NextNumber() < chance then
		return { id = 0, kind = "peace", from = seat, to = target, turn = t }
	end
	return nil
end

local function helpAsk(view: Rules.Board, seat: number, draft: BotCaptain.Plan): Pacts.Offer?
	if oathbreaker(view, seat) or (not Balance.HELP_IN_FOG and Pacts.isFogTurn(view.turn)) then
		return nil
	end
	local partners: { [number]: boolean } = {}
	for _, p in Pacts.partners(view, seat) do
		partners[p] = true
	end
	for _, want in draft.wants do
		local owner = view.owners[want.to]
		if not partners[owner] then
			local candidates = Pacts.helpCandidates(view, seat, want.ship, want.to)
			table.sort(candidates, function(a, b)
				local pa, pb = partners[a] == true, partners[b] == true
				if pa ~= pb then
					return pa
				end
				return a < b
			end)
			for _, helper in candidates do
				if not oathbreaker(view, helper) then
					return { id = 0, kind = "help", from = seat, to = helper, turn = view.turn, ship = want.ship, island = want.to }
				end
			end
		end
	end
	return nil
end

-- At most one peace (or renewal) offer and one help ask this turn, from the draft plan (6.3, 6.4). The offers have
-- id 0: the caller numbers them.
function BotDiplomat.offers(view: Rules.Board, seat: number, rng: Random, draft: BotCaptain.Plan, options: Options?): { Pacts.Offer }
	local opts = options or {}
	if opts.noPacts or view.over then
		return {}
	end
	local out: { Pacts.Offer } = {}
	local peace = peaceOffer(view, seat, rng, opts)
	if peace then
		table.insert(out, peace)
	end
	local ask = helpAsk(view, seat, draft)
	-- Never ask for help against the captain I'm offering peace to: one of the two would be wasted.
	if ask and not (peace and view.owners[ask.island :: string] == peace.to) then
		table.insert(out, ask)
	end
	return out
end

-- Answer an offer addressed to this AI: accept?, and the line it says (Config/Lines keys). `draft` = this AI's
-- draft plan this turn (for "would I rather take their island?").
function BotDiplomat.answer(view: Rules.Board, seat: number, offer: Pacts.Offer, rng: Random, draft: BotCaptain.Plan, options: Options?): (boolean, string)
	local opts = options or {}
	local from = offer.from
	if opts.noPacts or view.over then
		return false, "decline"
	end
	if BotDiplomat.wronged(view, seat, from) then
		return false, "decline_oath"
	end
	local leader, gang = BotDiplomat.leader(view)
	if offer.kind == "peace" then
		local ok, _, renewal = Pacts.checkPeace(view, from, seat)
		if not ok then
			return false, "decline"
		end
		if gang and from == leader then
			return false, "decline"
		end
		if not renewal and Pacts.peaceCount(view, seat) >= AI.MAX_PEACE then
			return false, "decline"
		end
		-- My own help ask into their island this turn would turn into a break.
		for _, pact in view.pacts do
			if pact.kind == "help" and pact.from == view.turn and pact.a == seat and view.owners[pact.island :: string] == from then
				return false, "decline"
			end
		end
		if not renewal and draft.gains[from] then
			return false, "decline"
		end
		local chance = AI.PEACE_ACCEPT
		local oath = oathbreaker(view, from)
		if oath then
			chance = AI.PEACE_ACCEPT_OATH
		end
		if Rules.score(view, from) - Rules.score(view, seat) >= 2 then
			chance = math.min(chance, AI.PEACE_ACCEPT_LEADER)
		end
		if rng:NextNumber() < chance then
			return true, "accept_peace"
		end
		return false, if oath then "decline_oath" else "decline"
	elseif offer.kind == "help" then
		if oathbreaker(view, from) then
			return false, "decline_oath"
		end
		local island = offer.island :: string
		local ok = Pacts.checkHelp(view, from, offer.ship :: number, island, seat)
		if not ok then
			return false, "decline_help"
		end
		local owner = view.owners[island]
		local partners: { [number]: boolean } = {}
		for _, p in Pacts.partners(view, seat) do
			partners[p] = true
		end
		if partners[owner] then
			return false, "decline_help"
		end
		-- The ship I'd send: not one of my asking ships, not one already promised.
		local ctx = BotDiplomat.baseContext(view, seat)
		local busy: { [number]: boolean } = {}
		for _, pact in ctx.asked do
			busy[pact.ship :: number] = true
		end
		for id in BotCaptain.promised(view, seat, ctx) do
			busy[id] = true
		end
		local helper = BotCaptain.helperShip(view, seat, offer, busy)
		if not helper then
			return false, "decline_help"
		end
		-- Its own island must be safe enough to leave for a turn: not a harbor with a non-partner ship next to it,
		-- and never facing two (the ship on the target island doesn't count: it is the one being attacked).
		local at = view.ships[helper].at
		local danger = 0
		for _, n in Map.neighbours(at) do
			local ship = BotCaptain.shipAt(view, n)
			if ship and n ~= island and ship.owner ~= seat and not partners[ship.owner] then
				danger += 1
			end
		end
		local kind = (Map.get(at) :: Map.Island).kind
		if danger >= 2 or (danger >= 1 and (kind == "home" or kind == "great")) then
			return false, "decline_help"
		end
		local chance = AI.HELP_ACCEPT
		if partners[from] then
			chance += AI.HELP_PARTNER
		end
		if gang and owner == leader then
			chance += AI.HELP_VS_LEADER
		end
		if rng:NextNumber() < chance then
			return true, "accept_help"
		end
		return false, "decline_help"
	end
	return false, "decline"
end

return BotDiplomat

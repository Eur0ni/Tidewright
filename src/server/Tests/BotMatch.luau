--!strict
-- One whole AI match with pacts, in the same order as live (docs/PHASE2-SPEC.md 9.3): views, diplomacy (offers
-- answered at once, on the target's own view), contexts and plans on each AI's view, resolve. It asserts the
-- "always" rules every turn and counts what happened. Used by Bots.spec.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local BotCaptain = require(script.Parent.Parent.Match.BotCaptain)
local BotDiplomat = require(script.Parent.Parent.Match.BotDiplomat)
local View = require(script.Parent.Parent.Match.View)

local BotMatch = {}

export type Options = {
	diplomacy: boolean,
	pactSeats: { [number]: boolean }?, -- nil = every seat uses pacts
	extraDraw: boolean?, -- one extra rngPlan draw at turn 6 (the noise baseline)
	audit: boolean?, -- View.audit on every fog-window payload
}

export type Stats = {
	turns: number,
	capture: number,
	late: number, -- captures in turns 7-12
	build: number,
	pushed: number,
	sunk: number,
	fort: number,
	razed: number,
	blockade: number,
	made: number,
	asks: number, -- help asks sent
	helpMade: number, -- help asks agreed
	asksToLoners: number,
	renewed: number,
	peaceTurns: number, -- pairs at peace, summed over turns (at the lock)
	kept: number,
	helpBroken: number,
	peaceBroken: number,
	audited: number,
	leader8: number, -- the leader at the start of turn 8
	coin: { number },
	trace: { string }, -- for the same-seed check
}

local SEATS: { View.SeatInfo } = {}
for i = 1, 6 do
	SEATS[i] = { kind = "bot", name = `Bot {i}`, userId = -i, ready = true }
end

-- A deterministic text of any value (sorted keys), for the same-seed check.
local function dump(value: any): string
	if type(value) ~= "table" then
		return tostring(value)
	end
	local keys = {}
	for k in value do
		table.insert(keys, k)
	end
	table.sort(keys, function(a, b)
		return tostring(a) < tostring(b)
	end)
	local parts = {}
	for _, k in keys do
		table.insert(parts, tostring(k) .. "=" .. dump(value[k]))
	end
	return "{" .. table.concat(parts, ",") .. "}"
end

local function auditAll(snapshot: View.Snapshot, truth: Rules.Board): number
	local n = 0
	for seat = 0, 6 do
		local ok, problems = View.audit(View.payload(snapshot, seat), truth, seat, snapshot)
		assert(ok, `audit, turn {truth.turn} {snapshot.phase}, seat {seat}: {table.concat(problems, "; ")}`)
		n += 1
	end
	return n
end

function BotMatch.play(seed: number, opts: Options): (Rules.Board, Stats)
	local rng = Random.new(seed)
	local talk = Random.new(seed + 7919)
	local b = Rules.newBoard(6)
	local s: Stats = {
		turns = 0, capture = 0, late = 0, build = 0, pushed = 0, sunk = 0, fort = 0, razed = 0, blockade = 0,
		made = 0, asks = 0, helpMade = 0, asksToLoners = 0, renewed = 0, peaceTurns = 0, kept = 0, helpBroken = 0, peaceBroken = 0, audited = 0, leader8 = 0,
		coin = {}, trace = {},
	}
	local function pacts(seat: number): boolean
		return opts.diplomacy and (opts.pactSeats == nil or (opts.pactSeats :: any)[seat] == true)
	end
	local before: Rules.Board? = nil
	local lastEvents: { Rules.Event } = {}
	local nextOffer = 1
	while not b.over do
		local t = b.turn
		if t == 8 then
			s.leader8 = Rules.standings(b)[1]
		end

		-- Diplomacy, in rotating seat order. Offers are answered at once, on the target's own view.
		local sent: { Pacts.Sent } = {}
		local declined: { Pacts.Offer } = {}
		local now = 0
		if opts.diplomacy then
			for k = 0, b.seats - 1 do
				local seat = (t + k - 1) % b.seats + 1
				local view = View.botBoard(b, seat)
				local draft = BotDiplomat.draft(view, seat, talk)
				for _, offer in BotDiplomat.offers(view, seat, talk, draft, { noPacts = not pacts(seat) }) do
					offer.id = nextOffer
					nextOffer += 1
					now += 100
					assert(not BotDiplomat.wronged(b, offer.from, offer.to), `AI {offer.from} offered to {offer.to}, who wronged it`)
					local function valid(on: Rules.Board): (boolean, Pacts.Pact?)
						if offer.kind == "peace" then
							local ok, _, renewal = Pacts.checkPeace(on, offer.from, offer.to)
							return ok, renewal
						end
						return (Pacts.checkHelp(on, offer.from, offer.ship :: number, offer.island :: string, offer.to)), nil
					end
					-- Legal on what the AI knows. The true board can still refuse it (another pair's private help
					-- promise blocks a peace): then the server refuses it quietly, and so does this harness.
					assert(valid(view), `AI {offer.from} made an offer the rules refuse ({offer.kind} to {offer.to})`)
					assert(Pacts.admit({}, offer, sent, declined, now, false), "an AI offer broke the offer limits")
					table.insert(sent, { from = seat, at = now })
					if not valid(b) then
						continue
					end
					local target = View.botBoard(b, offer.to)
					local accept = BotDiplomat.answer(target, offer.to, offer, talk, BotDiplomat.draft(target, offer.to, talk), {
						noPacts = not pacts(offer.to),
					})
					local ok, renewal = valid(b)
					if offer.kind == "help" then
						s.asks += 1
						if not pacts(offer.to) then
							s.asksToLoners += 1
						elseif accept and ok then
							s.helpMade += 1
						end
					end
					if accept and ok then
						b = Rules.addPact(b, offer)
						if offer.kind == "peace" then
							if renewal then
								s.renewed += 1
							else
								s.made += 1
							end
						end
					else
						table.insert(declined, offer)
					end
				end
			end
		end
		s.peaceTurns += #Pacts.partners(b, 1) -- counted below for every seat
		for seat = 2, b.seats do
			s.peaceTurns += #Pacts.partners(b, seat)
		end

		-- The lock: contexts and plans on each AI's own view; every order must hold on the true board.
		if opts.extraDraw and t == 6 then
			rng:NextNumber()
		end
		local orders: Rules.Orders = { moves = {}, builds = {}, forts = {} }
		local pending: { View.Pending } = {}
		local chosen: { [number]: number } = {}
		local brokeHelp: { [number]: boolean } = {}
		for seat = 1, b.seats do
			local view = View.botBoard(b, seat)
			local ctx: BotCaptain.Ctx? = nil
			if opts.diplomacy then
				local c, broke = BotDiplomat.context(view, seat, talk)
				ctx = c
				if c.betray then
					chosen[seat] = c.betray
				end
				for _, pact in broke do
					brokeHelp[pact.id] = true
				end
			end
			local plan = BotCaptain.plan(view, seat, rng, ctx)
			for shipId, order in plan.moves do
				assert(Rules.checkOrder(b, seat, shipId, order), `bot {seat} gave a bad order to ship {shipId}`)
				orders.moves[shipId] = order
			end
			orders.builds[seat] = plan.builds;
			(orders.forts :: any)[seat] = plan.forts
			pending[seat] = { moves = plan.moves, builds = plan.builds, forts = plan.forts }
		end
		if opts.audit and View.fogged(b) then
			s.audited += auditAll({
				phase = "orders", endsAt = 0, serial = t, match = seed, board = b, before = before, events = lastEvents,
				seats = SEATS, pending = pending, offers = {},
			}, b)
		end

		local events
		local start = b
		b, events = Rules.resolve(b, orders)
		before, lastEvents = start, events
		s.turns += 1
		table.insert(s.trace, dump(Rules.toWire(b)) .. dump(events))

		for _, e in events do
			local kind = e.kind
			if kind == "capture" then
				s.capture += 1
				if t >= 7 then
					s.late += 1
				end
			elseif kind == "build" then
				s.build += 1
			elseif kind == "pushed" then
				s.pushed += 1
			elseif kind == "sunk" then
				s.sunk += 1
			elseif kind == "fort" then
				s.fort += 1
			elseif kind == "razed" then
				s.razed += 1
			elseif kind == "blockade" then
				s.blockade += 1
			elseif kind == "kept" then
				s.kept += 1
			elseif kind == "broken" then
				-- Every break was chosen: a betrayal of that partner, or a promise the AI decided not to keep.
				if e.what == "peace" then
					s.peaceBroken += 1
					assert(chosen[e.seat :: number] == e.by, `turn {t}: seat {e.seat} broke its peace with {e.by} by accident`)
				else
					s.helpBroken += 1
					assert(brokeHelp[e.pact :: number], `turn {t}: seat {e.seat} broke a help promise by accident`)
				end
				for _, pact in b.pacts do
					assert(pact.id ~= e.pact, "a broken pact is still standing")
				end
			end
		end

		-- One ship per island, and every ship on an island its owner owns.
		local at = {}
		for _, ship in b.ships do
			assert(not at[ship.at], `two ships on {ship.at}`)
			at[ship.at] = true
			assert(b.owners[ship.at] == ship.owner, `ship {ship.id} stands on {ship.at}, which its owner doesn't own`)
		end
		assert(s.turns <= Balance.MAX_TURNS, "the match ran past the last turn")

		if opts.audit and View.fogged(b) then
			local tide: View.Snapshot = {
				phase = if b.over then "over" else "tide", endsAt = 0, serial = t, match = seed, board = b,
				before = before, events = events, seats = SEATS, pending = {}, offers = {},
			}
			s.audited += auditAll(tide, b)
			if not b.over then
				local report = table.clone(tide)
				report.phase = "report"
				s.audited += auditAll(report, b)
			end
		end
	end
	for seat = 1, b.seats do
		table.insert(s.coin, b.coin[seat])
	end
	return b, s
end

return BotMatch

--!strict
-- The match's dev commands (Studio only, through ServerStorage.DevTools; docs/PHASE2-SPEC.md 7.4). Kept out of
-- MatchService so that file stays about the match itself.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local View = require(script.Parent.View)
local PactService = require(script.Parent.PactService)
local TalkService = require(script.Parent.TalkService)
local Scenarios = require(script.Parent.Scenarios)
local VisualScenarios = require(script.Parent.VisualScenarios)
local DevTools = require(script.Parent.Parent.Util.DevTools)

local MatchDevTools = {}

local function deepEqual(a: any, b: any): boolean
	if type(a) ~= "table" or type(b) ~= "table" then
		return a == b
	end
	for k, v in a do
		if not deepEqual(v, b[k]) then
			return false
		end
	end
	for k in b do
		if a[k] == nil then
			return false
		end
	end
	return true
end

function MatchDevTools.init(M: any)
	local state = M.state
	local timers = M.timers

	DevTools.register("startMatch", function(player, seats: number?)
		M.start({ player }, seats)
		return `match {state.match} started`
	end)
	DevTools.register("timers", function(_, orders: number?, tide: number?, report: number?)
		timers.orders = orders or Balance.ORDERS_SECONDS
		timers.tide = tide or Balance.TIDE_SECONDS
		timers.report = report or Balance.REPORT_SECONDS
		timers.over = if orders then 3 else Balance.OVER_SECONDS
		return `orders {timers.orders}s, tide {timers.tide}s, report {timers.report}s`
	end)
	DevTools.register("autoplay", function(_, on: boolean?)
		M.autoplay = on ~= false
		return `autoplay {M.autoplay}`
	end)
	DevTools.register("skipPhase", function()
		state.endsAt = workspace:GetServerTimeNow()
		return state.phase
	end)
	DevTools.register("matchInfo", function()
		local board = state.board
		if not board then
			return `phase {state.phase}, no board`
		end
		local parts = { `phase {state.phase}, turn {board.turn}, over {board.over}, winner {board.winner}` }
		for i, seat in state.seats do
			table.insert(
				parts,
				`{i} {seat.name} ({seat.kind}): {Rules.islandCount(board, i)} islands, {Rules.shipCount(board, i)} ships, `
					.. `{board.coin[i]} coin, score {Rules.score(board, i)}, forts {Rules.fortsOwned(board, i)}`
			)
		end
		return table.concat(parts, "\n")
	end)
	DevTools.register("pending", function(player)
		local seat = M.seatOf(player)
		local pending = seat and state.pending[seat]
		if not pending then
			return "no seat or no orders phase"
		end
		local parts = {}
		for shipId, order in pending.moves do
			table.insert(parts, `ship {shipId}: {order.kind} {order.to or ""} {order.ship or ""}`)
		end
		table.insert(parts, `builds: {table.concat(pending.builds, ", ")}; forts: {table.concat(pending.forts, ", ")}`)
		return table.concat(parts, "\n")
	end)

	-- Phase 2
	DevTools.register("pacts", function()
		local board = state.board
		if not board then
			return "no match"
		end
		local parts = {}
		for _, p in board.pacts do
			table.insert(parts, `pact {p.id} {p.kind} {p.a}-{p.b} turns {p.from}..{p.untilTurn} {p.ship or ""} {p.island or ""}`)
		end
		for _, o in PactService.openOffers() do
			table.insert(parts, `offer {o.id} {o.kind} {o.from}->{o.to} {o.ship or ""} {o.island or ""}`)
		end
		for _, b in board.breaks do
			table.insert(parts, `break turn {b.turn}: {b.breaker} broke {b.what} with {b.victim}`)
		end
		return if #parts > 0 then table.concat(parts, "\n") else "no pacts, offers or breaks"
	end)
	DevTools.register("botOffer", function(player, seat: number?, kind: string?)
		local me = M.seatOf(player)
		if not me or not seat or not state.seats[seat] or state.seats[seat].kind ~= "bot" then
			return "botOffer <AI seat> <peace|help>, while you are seated"
		end
		return PactService.botOffer(seat, kind or "peace", me)
	end)
	DevTools.register("fogTurns", function(_, ...: number)
		local list = { ... }
		local ok, reason = View.checkFogTurns(list)
		if not ok then
			return `refused: {reason}`
		end
		Balance.FOG_TURNS = list
		M.broadcast()
		return `fog turns: {table.concat(list, ", ")}`
	end)
	DevTools.register("fogAudit", function()
		local board = state.board
		if not board then
			return "no match"
		end
		local snapshot = M.snapshot()
		local bad = {}
		for seat = 0, #state.seats do
			local ok, problems = View.audit(View.payload(snapshot, seat), board, seat, snapshot)
			if not ok then
				table.insert(bad, `seat {seat}: {table.concat(problems, "; ")}`)
			end
		end
		return if #bad == 0 then `audit clean for {#state.seats} seats and an onlooker` else table.concat(bad, "\n")
	end)
	DevTools.register("payload", function(player, seat: number?)
		local board = state.board
		if not board then
			return "no match"
		end
		local k = seat or M.seatOf(player) or 0
		local p = View.payload(M.snapshot(), k)
		local ids = {}
		for _, ship in p.board.ships do
			table.insert(ids, `{ship.id}@{ship.at}`)
		end
		local total = 0
		for _ in board.ships do
			total += 1
		end
		return `seat {k}: {#ids} ships sent, {total - #ids} hidden; {table.concat(ids, " ")}`
	end)
	DevTools.register("scenario", function(player, id: string?)
		local vis = (VisualScenarios.ALL :: any)[id or ""]
		if type(vis) == "function" then
			-- a visual check: fixed board AND fixed orders (no AI randomness, no AI offers); the rules are the real ones
			local s = vis()
			M.start({ player }, nil, Rules.copy(s.board), s.script)
			return `{s.id}: {s.title}\n- {table.concat(s.check, "\n- ")}`
		end
		local make = (Scenarios :: any)[id or ""]
		if type(make) ~= "function" then
			return "scenario helpfort | oath | visforts | viscontest | viscolours | vistide"
		end
		local s = make()
		M.start({ player }, nil, Rules.copy(s.board))
		return `{s.id}: {s.title}`
	end)
	DevTools.register("coin", function(player, n: number?)
		local seat = M.seatOf(player)
		local board = state.board
		if not seat or not board or type(n) ~= "number" then
			return "coin <n>, while you are seated"
		end
		local b = Rules.copy(board)
		b.coin[seat] = n
		state.board = b
		M.broadcast()
		return `coin {n}`
	end)

	-- Calls every handler with bad arguments: nothing may error or change the board, the orders or the offers.
	DevTools.register("fuzzRemotes", function(player)
		local handlers: { [string]: (...any) -> () } = {}
		for name, fn in M._handlers do
			if name ~= "Ready" then -- Ready(true) is a real, harmless action: it would end the orders phase
				handlers[name] = fn
			end
		end
		for name, fn in PactService._handlers do
			handlers[name] = fn
		end
		for name, fn in TalkService._handlers do
			handlers[name] = fn
		end
		local bad: { any } = { 0 / 0, math.huge, -math.huge, -1, 1e9, 0.5, string.rep("x", 5000), {}, { 1, 2 }, true, "H1" }
		local before = { board = state.board, pending = state.pending, offers = table.clone(PactService.openOffers()) }
		local copy = { pending = Rules.toWire(state.board or Rules.newBoard(6)) }
		local errors, calls = {}, 0
		for name, fn in handlers do
			for _, a in bad do
				for _, b in { nil :: any, a, "move", "support" } do
					calls += 1
					local ok, err = pcall(fn, player, a, b, a, a)
					if not ok then
						table.insert(errors, `{name}({tostring(a)}, {tostring(b)}): {err}`)
					end
				end
			end
		end
		local same = state.board == before.board
			and deepEqual(PactService.openOffers(), before.offers)
			and (state.board == nil or deepEqual(Rules.toWire(state.board), copy.pending))
		return `{calls} calls, {#errors} errors{if #errors > 0 then ": " .. table.concat(errors, " | ") else ""}; board `
			.. `and offers {if same then "unchanged" else "CHANGED"}`
	end)
end

return MatchDevTools

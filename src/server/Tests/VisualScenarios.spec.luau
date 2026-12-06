--!strict
-- The visual check scenarios (Match/VisualScenarios): every scripted turn is played with the real Rules.resolve,
-- exactly as MatchService does at the lock, and must give the events the check is about (the bounces that draw the
-- contested zigzag, the captures, the colours next to ship 2). Nothing random: the same board and orders every time.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local VisualScenarios = require(script.Parent.Parent.Match.VisualScenarios)

-- one turn of a scenario, assembled like MatchService's lock
local function play(board: Rules.Board, script: VisualScenarios.Script): (Rules.Board, { Rules.Event })
	local orders: Rules.Orders = { moves = {}, builds = {}, forts = {} }
	for seat, o in VisualScenarios.ordersFor(script, board.turn, board.seats) do
		for ship, order in o.moves do
			assert(board.ships[ship] and board.ships[ship].owner == seat, `ship {ship} is not seat {seat}'s`)
			orders.moves[ship] = order
		end
		orders.builds[seat] = o.builds;
		(orders.forts :: { [number]: { string } })[seat] = o.forts
	end
	return Rules.resolve(board, orders)
end

local function has(events: { Rules.Event }, kind: string, to: string?): boolean
	for _, e in events do
		local where = (e :: any).to or (e :: any).island
		if e.kind == kind and (to == nil or where == to) then
			return true
		end
	end
	return false
end

local function bounces(events: { Rules.Event }): { string }
	local list = {}
	for _, e in events do
		if e.kind == "bounce" and not table.find(list, (e :: any).to) then
			table.insert(list, (e :: any).to)
		end
	end
	table.sort(list)
	return list
end

return function(t)
	t.test("every scenario builds a legal board", function()
		for id, make in VisualScenarios.ALL do
			local s = make()
			t.expect.equal(s.id, id)
			for _, ship in s.board.ships do
				t.expect.equal(s.board.owners[ship.at], ship.owner) -- every ship on its own island
			end
			for island in s.board.forts do
				t.expect.truthy(s.board.owners[island] > 0) -- a fort needs an owner
			end
		end
	end)

	t.test("every scripted turn gives the events its check needs", function()
		for _, make in VisualScenarios.ALL do
			local s = make()
			local board = Rules.copy(s.board)
			local turn = board.turn
			while s.script.turns[turn] do
				local events
				board, events = play(board, s.script)
				for _, want in s.expect[turn] or {} do
					if not has(events, want.kind, want.to) then
						error(`{s.id} turn {turn}: no {want.kind} {want.to or ""}`)
					end
				end
				turn = board.turn
			end
		end
	end)

	t.test("viscontest: bounces on C1 and C4 only, C3 taken by seat 3", function()
		local s = VisualScenarios.viscontest()
		local after, events = play(Rules.copy(s.board), s.script)
		t.expect.deepEqual(bounces(events), { "C1", "C4" })
		t.expect.equal(after.owners.C3, 3)
		t.expect.equal(after.owners.C1, 0)
		t.expect.equal(after.owners.C4, 0)
	end)

	t.test("vistide: one bounce (G1), six coves and two great ports taken, then six ships home", function()
		local s = VisualScenarios.vistide()
		local b1, e1 = play(Rules.copy(s.board), s.script)
		t.expect.deepEqual(bounces(e1), { "G1" })
		for k = 1, 6 do
			t.expect.equal(b1.owners[`C{k}`], k)
		end
		t.expect.equal(b1.owners.G2, 3)
		t.expect.equal(b1.owners.G3, 5)
		local b2, e2 = play(b1, s.script)
		t.expect.deepEqual(bounces(e2), {})
		for k = 1, 6 do
			t.expect.equal(b2.ships[2 * k - 1].at, `H{k}`)
		end
	end)

	t.test("viscolours: the six islands next to ship 2 belong to six different seats", function()
		local s = VisualScenarios.viscolours()
		t.expect.equal(s.board.ships[2].at, "R1")
		local next = VisualScenarios.neighbours("R1")
		t.expect.equal(#next, 6)
		local seen = {}
		for _, id in next do
			local owner = s.board.owners[id]
			t.expect.truthy(owner >= 1 and owner <= 6)
			t.expect.falsy(seen[owner])
			seen[owner] = true
		end
		t.expect.equal(s.board.owners.C2, 0) -- the free island to select
		for _, far in { "C2", "H2", "G2" } do
			t.expect.falsy(table.find(next, far)) -- the invalid destinations of the check
		end
	end)

	t.test("unscripted seats and turns hold", function()
		local s = VisualScenarios.viscolours()
		local o = VisualScenarios.ordersFor(s.script, 1, 6)
		for seat = 1, 6 do
			t.expect.equal(next(o[seat].moves), nil)
		end
	end)
end

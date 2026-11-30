-- Ui/CoachProgress: the first-match coach shows for new players, carries on after a rejoin, never repeats finished
-- lessons, and can be replayed on purpose. Plus: the server accepts every id it saves (shared/TipIds).
return function(t)
	local expect = t.expect
	local P = t.loadClient("Ui/CoachProgress", {})
	local L = P.LESSONS

	local function seenOf(...: string)
		local s = {}
		for _, id in { ... } do
			s[id] = true
		end
		return s
	end

	t.test("parse: the TipsSeen attribute as a set (nil before the data loads)", function()
		expect.deepEqual(P.parse("ready,coin,coach_harbor"), { ready = true, coin = true, coach_harbor = true })
		expect.deepEqual(P.parse(nil), {})
		expect.deepEqual(P.parse(""), {})
		expect.deepEqual(P.parse(42), {})
	end)

	t.test("a new player starts at lesson 1", function()
		expect.equal(P.startAt(P.parse(nil), false), 1)
		expect.equal(P.startAt(P.parse("ready,coin,fog"), false), 1) -- tips seen don't count as lessons
	end)

	t.test("a rejoin carries on at the first lesson not finished", function()
		expect.equal(P.startAt(seenOf(L[1], L[2]), false), 3)
		expect.equal(P.startAt(seenOf(L[1], L[2], L[3], L[4]), false), 5)
	end)

	t.test("a gap is taught again (lessons build on each other)", function()
		expect.equal(P.startAt(seenOf(L[1], L[3], L[4]), false), 2)
	end)

	t.test("all finished: no coach (no unwanted repetition)", function()
		expect.equal(P.startAt(seenOf(L[1], L[2], L[3], L[4], L[5]), false), nil)
	end)

	t.test("replay starts at lesson 1 even when all are finished", function()
		expect.equal(P.startAt(seenOf(L[1], L[2], L[3], L[4], L[5]), true), 1)
	end)

	t.test("canStart: order lessons in the orders phase only", function()
		for i = 1, 3 do
			expect.truthy(P.canStart(i, "orders", false))
			expect.falsy(P.canStart(i, "tide", false))
			expect.falsy(P.canStart(i, "report", true))
		end
	end)

	t.test("canStart: the Tide lesson only during a Tide (a rejoin in the orders phase waits for it)", function()
		expect.falsy(P.canStart(4, "orders", false))
		expect.truthy(P.canStart(4, "tide", false))
		expect.truthy(P.canStart(4, "report", false))
	end)

	t.test("canStart: 'What happened' only after a Tide the player watched", function()
		expect.falsy(P.canStart(5, "orders", false))
		expect.truthy(P.canStart(5, "orders", true))
		expect.falsy(P.canStart(5, "tide", true))
	end)

	t.test("trust card: once ever, again on replay", function()
		expect.truthy(P.showTrust(seenOf(), false))
		expect.falsy(P.showTrust(seenOf(P.TRUST), false))
		expect.truthy(P.showTrust(seenOf(P.TRUST), true))
	end)

	t.test("idOf: one id per lesson, in order", function()
		expect.equal(P.idOf(1), "coach_harbor")
		expect.equal(P.idOf(5), "coach_result")
		expect.equal(P.idOf(6), nil)
	end)

	t.test("the server accepts every coach id (shared/TipIds), each listed once, no clash with the tips", function()
		local TipIds = t.loadClient("Shared/TipIds", {})
		local count = {}
		for _, id in TipIds do
			count[id] = (count[id] or 0) + 1
		end
		for _, id in { L[1], L[2], L[3], L[4], L[5], P.TRUST } do
			expect.equal(count[id], 1)
		end
		for id, n in count do
			expect.equal(n, 1) -- no id twice
			if string.sub(id, 1, 6) ~= "coach_" then
				expect.falsy(table.find(L, id)) -- a tip id is never a lesson id
			end
		end
	end)

	t.test("one id per lesson in Ui/Coach (its STEPS titles)", function()
		local coach = t.source("Ui/Coach")
		local steps = string.match(coach, "local STEPS: { Step } = (%b{})")
		expect.truthy(steps)
		local n = 0
		for _ in string.gmatch(steps, "\n\t\ttitle = \"") do
			n += 1
		end
		expect.equal(n, #L)
	end)
end

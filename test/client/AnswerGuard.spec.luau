-- Ui/AnswerGuard: a pact offer is answered once, even when a phone player taps Agree twice.
return function(t)
	local expect = t.expect
	local AnswerGuard = t.loadClient("Ui/AnswerGuard", {})

	t.test("the first answer goes out", function()
		local allow = AnswerGuard.new(3)
		expect.truthy(allow(5, 100))
	end)

	t.test("a second tap on the same offer within the window is dropped", function()
		local allow = AnswerGuard.new(3)
		allow(5, 100)
		expect.falsy(allow(5, 100.2))
		expect.falsy(allow(5, 102.9))
	end)

	t.test("another offer is not blocked", function()
		local allow = AnswerGuard.new(3)
		allow(5, 100)
		expect.truthy(allow(6, 100.1))
	end)

	t.test("after the window the same offer may be answered again (the server refused the first)", function()
		local allow = AnswerGuard.new(3)
		allow(5, 100)
		expect.truthy(allow(5, 103.1))
	end)

	t.test("card gate: the Studio double tap (80 ms) can't agree to the next offer", function()
		local gate = AnswerGuard.card(0.6)
		gate.opened(10.0) -- offer 1's card opens
		expect.truthy(gate.acceptsTap(11.0)) -- read, then tap Agree
		gate.answered(11.0)
		expect.truthy(gate.waitBeforeOpen(11.0) > 0) -- offer 2 does not open at once
		expect.falsy(gate.acceptsTap(11.08)) -- the second tap of the double tap is dropped
		expect.equal(gate.waitBeforeOpen(11.6), 0) -- then offer 2 opens
		gate.opened(11.6)
		expect.falsy(gate.acceptsTap(11.7)) -- and ignores taps in its first moment
		expect.truthy(gate.acceptsTap(12.3)) -- a real answer to offer 2
	end)

	t.test("card gate: a fresh gate accepts the first tap and opens at once", function()
		local gate = AnswerGuard.card(0.6)
		expect.equal(gate.waitBeforeOpen(0), 0)
		expect.truthy(gate.acceptsTap(0))
	end)

	t.test("two separate guards don't share answers", function()
		local a, b = AnswerGuard.new(3), AnswerGuard.new(3)
		a(5, 100)
		expect.truthy(b(5, 100))
	end)
end

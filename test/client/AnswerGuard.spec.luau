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

	t.test("two separate guards don't share answers", function()
		local a, b = AnswerGuard.new(3), AnswerGuard.new(3)
		a(5, 100)
		expect.truthy(b(5, 100))
	end)
end

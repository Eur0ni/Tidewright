-- Ui/PhoneFirst: who gets the phone-first HUD (Layout B). Players keep the old phone HUD until Jakub approves B for
-- them; Studio can preview it with the Workspace attribute DevPhoneFirst = "on"; PC, tablets and consoles never change.
return function(t)
	local expect = t.expect

	-- A fresh copy of the real module, with a world the test controls.
	local function world()
		local w = { attrs = {}, studio = true, compact = true, inMatch = true, phase = "orders" }
		local attrSignal = t.signal()
		local Workspace = {
			GetAttribute = function(_, k) return w.attrs[k] end,
			GetAttributeChangedSignal = function() return attrSignal end,
		}
		local services = {
			Workspace = Workspace,
			RunService = { IsStudio = function() return w.studio end },
			GuiService = { GetGuiInset = function() return { Y = 58 } end },
		}
		local layoutSignal = t.signal()
		local Layout = {
			compact = function() return w.compact end,
			onChanged = function(fn) layoutSignal:Connect(fn) end,
			scale = function() return 0.72 end,
		}
		local MatchState = setmetatable({ inMatch = function() return w.inMatch end }, {
			__index = function(_, k) return if k == "phase" then w.phase else nil end,
		})
		local game = { GetService = function(_, n) return assert(services[n], n) end }
		local TestBuild = t.loadClient("TestBuild", { game = game }) -- the real module, on this world
		w.PhoneFirst = t.loadClient("Ui/PhoneFirst", {
			game = game,
			script = { Parent = { Layout = Layout, Parent = { Match = { MatchState = MatchState }, TestBuild = TestBuild } } },
			require = function(m) return m end,
			Vector2 = { new = function(x, y) return { X = x, Y = y } end },
		})
		function w.set(name, value)
			w.attrs[name] = value
			attrSignal:Fire()
		end
		w.layoutChanged = function() layoutSignal:Fire() end
		return w
	end

	t.test("the default is OFF: players keep the old phone HUD", function()
		expect.equal(world().PhoneFirst.DEFAULT, "off")
	end)

	t.test("a phone in a live game: old phone HUD", function()
		local w = world()
		w.studio = false
		expect.falsy(w.PhoneFirst.enabled())
		expect.falsy(w.PhoneFirst.active())
	end)

	t.test("a phone in a live game ignores the Studio switch", function()
		local w = world()
		w.studio = false
		w.attrs.DevPhoneFirst = "on"
		expect.falsy(w.PhoneFirst.enabled())
	end)

	t.test("the private test copy (Workspace TestBuild = true) on a real phone: the switch works there", function()
		local w = world()
		w.studio = false
		w.attrs.TestBuild = true
		expect.falsy(w.PhoneFirst.enabled()) -- the copy alone changes nothing: DEFAULT (off)
		w.attrs.DevPhoneFirst = "on"
		expect.truthy(w.PhoneFirst.enabled())
		w.compact = false -- a PC or tablet joining the test copy: never Layout B
		expect.falsy(w.PhoneFirst.enabled())
	end)

	t.test("a TestBuild mark that isn't exactly true never counts (the real game stays on its defaults)", function()
		local w = world()
		w.studio = false
		w.attrs.DevPhoneFirst = "on"
		for _, almost in { "true", 1, "yes", false } do
			w.attrs.TestBuild = almost
			expect.falsy(w.PhoneFirst.enabled())
		end
	end)

	t.test("Studio phone with no switch: old phone HUD", function()
		expect.falsy(world().PhoneFirst.enabled())
	end)

	t.test("Studio phone, DevPhoneFirst on: Layout B", function()
		local w = world()
		w.attrs.DevPhoneFirst = "on"
		expect.truthy(w.PhoneFirst.enabled())
		expect.truthy(w.PhoneFirst.active())
	end)

	t.test("Studio phone, DevPhoneFirst off or another value: old phone HUD", function()
		local w = world()
		w.attrs.DevPhoneFirst = "off"
		expect.falsy(w.PhoneFirst.enabled())
		w.attrs.DevPhoneFirst = "v2"
		expect.falsy(w.PhoneFirst.enabled())
		w.attrs.DevPhoneFirst = true
		expect.falsy(w.PhoneFirst.enabled())
	end)

	t.test("PC, tablet or console (not compact): never Layout B, even with the switch on", function()
		local w = world()
		w.compact = false
		w.attrs.DevPhoneFirst = "on"
		expect.falsy(w.PhoneFirst.enabled())
		w.studio = false
		expect.falsy(w.PhoneFirst.enabled())
	end)

	t.test("only during a match: not in the lobby or on the over screen", function()
		local w = world()
		w.attrs.DevPhoneFirst = "on"
		w.phase = "over"
		expect.falsy(w.PhoneFirst.active())
		w.inMatch, w.phase = false, "lobby"
		expect.falsy(w.PhoneFirst.active())
		w.inMatch, w.phase = true, "tide"
		expect.truthy(w.PhoneFirst.active())
	end)

	t.test("approval later = one line: DEFAULT on gives phones Layout B, Studio off still previews the old HUD", function()
		local w = world()
		w.PhoneFirst.DEFAULT = "on"
		w.studio = false
		expect.truthy(w.PhoneFirst.enabled())
		w.studio = true
		w.attrs.DevPhoneFirst = "off"
		expect.falsy(w.PhoneFirst.enabled())
		w.compact = false
		w.attrs.DevPhoneFirst = nil
		expect.falsy(w.PhoneFirst.enabled())
	end)

	-- stand-ins for GUI instances: a class, Visible / Enabled and a Parent
	local function gui(class: string, props: { [string]: any }): any
		local node = props
		node.IsA = function(_, what)
			if what == "GuiObject" then
				return class == "Frame" or class == "TextButton"
			elseif what == "LayerCollector" then
				return class == "ScreenGui"
			end
			return class == what
		end
		return node
	end

	t.test("shown: a button on a visible card in an enabled ScreenGui", function()
		local screen = gui("ScreenGui", { Enabled = true })
		local card = gui("Frame", { Visible = true, Parent = screen })
		local agree = gui("TextButton", { Visible = true, Parent = card })
		expect.truthy(world().PhoneFirst.shown(agree))
	end)

	t.test("shown: the card around the button is hidden -> not shown (the coach's ring must not float there)", function()
		local screen = gui("ScreenGui", { Enabled = true })
		local card = gui("Frame", { Visible = false, Parent = screen })
		local agree = gui("TextButton", { Visible = true, Parent = card })
		expect.falsy(world().PhoneFirst.shown(agree))
	end)

	t.test("shown: the ScreenGui is off, or the button is not in one", function()
		local screen = gui("ScreenGui", { Enabled = false })
		local card = gui("Frame", { Visible = true, Parent = screen })
		local agree = gui("TextButton", { Visible = true, Parent = card })
		local PhoneFirst = world().PhoneFirst
		expect.falsy(PhoneFirst.shown(agree))
		expect.falsy(PhoneFirst.shown(gui("TextButton", { Visible = true })))
	end)

	t.test("onChanged runs on the switch and on a screen change", function()
		local w = world()
		local calls = 0
		w.PhoneFirst.onChanged(function() calls += 1 end)
		w.set("DevPhoneFirst", "on")
		w.layoutChanged()
		expect.equal(calls, 2)
	end)
end

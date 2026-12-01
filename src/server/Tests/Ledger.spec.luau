--!strict
-- Shop/Ledger (a proposal on top of PR #8): the wallet's guards around Economy, with the real Config/Cosmetics.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cosmetics = require(ReplicatedStorage.Shared.Config.Cosmetics)
local Economy = require(script.Parent.Parent.Shop.Economy)
local Ledger = require(script.Parent.Parent.Shop.Ledger)

local function wallet(silver: any): any
	return { Silver = silver, Owned = {}, Equipped = {}, RewardedMatches = {} }
end

local function priceOf(id: string): number?
	local item = Cosmetics.get(id)
	return if item then item.price else nil
end

local function deepCopy(v: any): any
	if type(v) ~= "table" then
		return v
	end
	local c = {}
	for k, x in v do
		c[k] = deepCopy(x)
	end
	return c
end

return function(t)
	local expect = t.expect

	t.test("clean: only whole, finite amounts of 0 or more", function()
		expect.equal(Ledger.clean(120), 120)
		expect.equal(Ledger.clean(12.9), 12)
		expect.equal(Ledger.clean(-5), 0)
		expect.equal(Ledger.clean(0 / 0), 0)
		expect.equal(Ledger.clean(math.huge), 0)
		expect.equal(Ledger.clean("500"), 0)
		expect.equal(Ledger.clean(nil), 0)
	end)

	t.test("the real catalog passes the checks", function()
		local problems = Ledger.checkCatalog(Cosmetics.ITEMS :: any, Cosmetics.SLOTS)
		expect.equal(#problems, 0, table.concat(problems, "; "))
	end)

	t.test("the catalog checks catch a negative price, a priced unlock, a duplicate and a slot without a free item", function()
		local bad = {
			{ id = "sails-plain", slot = "sail", price = 0 },
			{ id = "sails-cheap", slot = "sail", price = -100 },
			{ id = "sails-cheap", slot = "sail", price = 10 },
			{ id = "hull-gold", slot = "hull", price = 50, unlock = "sea_chest" },
		}
		local problems = Ledger.checkCatalog(bad :: any, { "sail", "hull" })
		local text = table.concat(problems, "; ")
		expect.truthy(string.find(text, "sails-cheap: price -100", 1, true))
		expect.truthy(string.find(text, "sails-cheap twice", 1, true))
		expect.truthy(string.find(text, "hull-gold: an unlock item has a Silver price", 1, true))
		expect.truthy(string.find(text, "hull: 0 free items", 1, true))
	end)

	t.test("buy: Silver is taken once and the item owned; a second buy is refused and costs nothing", function()
		local w = wallet(1000)
		expect.equal(Ledger.buy(w, "sails-crimson", nil, Economy, priceOf), true)
		expect.equal(w.Silver, 200)
		expect.equal(w.Owned["sails-crimson"], true)
		local ok, why = Ledger.buy(w, "sails-crimson", nil, Economy, priceOf)
		expect.equal(ok, false)
		expect.equal(why, "Already yours")
		expect.equal(w.Silver, 200)
	end)

	t.test("buy: never below zero (not enough, a negative or broken balance)", function()
		local w = wallet(799)
		expect.equal(Ledger.buy(w, "sails-crimson", nil, Economy, priceOf), false)
		expect.equal(w.Silver, 799)
		for _, broken in { -500, 0 / 0, math.huge, "9999" } do
			local b = wallet(broken)
			expect.equal(Ledger.buy(b, "lantern-green", nil, Economy, priceOf), false)
			expect.equal(b.Silver, 0)
			expect.equal(b.Owned["lantern-green"], nil)
		end
	end)

	t.test("buy: a broken price in the catalog never sells (and never pays the player)", function()
		local w = wallet(100)
		local fakeEconomy = { -- an Economy that would sell at a negative price
			buy = function(data: any, id: any)
				data.Silver -= -250
				data.Owned[id] = true
				return true, nil
			end,
		}
		local ok, why = Ledger.buy(w, "sails-crimson", nil, fakeEconomy, function()
			return -250
		end)
		expect.equal(ok, false)
		expect.equal(why, "Not for sale")
		expect.equal(w.Silver, 100)
		expect.equal(w.Owned["sails-crimson"], nil)
		-- even with a clean-looking price, a sale that leaves the wallet richer is undone
		local ok2 = Ledger.buy(w, "sails-crimson", nil, fakeEconomy, priceOf)
		expect.equal(ok2, false)
		expect.equal(w.Silver, 100)
		expect.equal(w.Owned["sails-crimson"], nil)
	end)

	t.test("buy: unknown ids, wrong types and unlock-only items are refused", function()
		local w = wallet(5000)
		expect.equal(Ledger.buy(w, "sails-golden", nil, Economy, priceOf), false)
		expect.equal(Ledger.buy(w, 42, nil, Economy, priceOf), false)
		expect.equal(Ledger.buy(w, { "sails-crimson" }, nil, Economy, priceOf), false)
		expect.equal(Ledger.buy(w, "hull-blue", nil, Economy, priceOf), false) -- the Sea Chest's: not for Silver
		expect.equal(w.Silver, 5000)
	end)

	t.test("equip: only items the player owns, in their own slot", function()
		local w = wallet(1000)
		expect.equal(Economy.equip(w, "sails-crimson"), false) -- not bought
		Ledger.buy(w, "sails-crimson", nil, Economy, priceOf)
		expect.equal(Economy.equip(w, "sails-crimson"), true)
		expect.equal(w.Equipped.sail, "sails-crimson")
		expect.equal(Economy.equip(w, "hull-blue"), false) -- no Sea Chest
		expect.equal(Economy.equip(w, "hull-blue", { sea_chest = true }), true)
		expect.equal(Economy.equipped(w, "hull", nil), "hull-tarred") -- the pass lapsed: the free hull shows
	end)

	t.test("award: a match pays once, whatever calls it again", function()
		local w = wallet(0)
		expect.equal(Ledger.award(w, "job1:3", 140), 140)
		expect.equal(Ledger.award(w, "job1:3", 140), 0)
		expect.equal(Ledger.award(w, "job1:4", 60), 60)
		expect.equal(w.Silver, 200)
	end)

	t.test("award: bad amounts and keys pay nothing", function()
		local w = wallet(10)
		expect.equal(Ledger.award(w, "job1:5", -40), 0)
		expect.equal(Ledger.award(w, "job1:6", 0 / 0), 0)
		expect.equal(Ledger.award(w, "", 50), 0)
		expect.equal(Ledger.award(w, nil, 50), 0)
		expect.equal(w.Silver, 10)
	end)

	t.test("award: the save remembers only the last matches (small), and a remembered one still never pays twice", function()
		local w = wallet(0)
		for i = 1, Ledger.RECENT_MATCHES + 5 do
			Ledger.award(w, `job:{i}`, 1)
		end
		expect.equal(#w.RewardedMatches, Ledger.RECENT_MATCHES)
		expect.equal(Ledger.award(w, `job:{Ledger.RECENT_MATCHES + 5}`, 1), 0)
	end)

	t.test("repair: a damaged save is made safe without losing a purchase", function()
		local w: any = { Silver = -3, Owned = { ["sails-crimson"] = true, ["fig-old"] = true, [7] = true, ["x"] = "yes" }, Equipped = { sail = "sails-crimson", hull = 5 } }
		Ledger.repair(w)
		expect.equal(w.Silver, 0)
		expect.equal(w.Owned["sails-crimson"], true)
		expect.equal(w.Owned["fig-old"], true) -- not in the catalog now: kept, it may come back
		expect.equal(w.Owned[7], nil)
		expect.equal(w.Owned["x"], nil)
		expect.equal(w.Equipped.sail, "sails-crimson")
		expect.equal(w.Equipped.hull, nil)
		expect.deepEqual(w.RewardedMatches, {})
	end)

	t.test("leaving and rejoining keeps purchases: the saved wallet comes back the same", function()
		local w = wallet(3000)
		Ledger.buy(w, "fig-whale", nil, Economy, priceOf)
		Economy.equip(w, "fig-whale")
		Ledger.award(w, "job1:1", 100)
		local saved = deepCopy(w) -- what ProfileStore keeps; the next session loads it
		Ledger.repair(saved)
		expect.deepEqual(saved, w)
		expect.equal(Economy.equipped(saved, "figurehead", nil), "fig-whale")
		expect.equal(Ledger.award(saved, "job1:1", 100), 0) -- the same match after a rejoin: not paid again
	end)
end

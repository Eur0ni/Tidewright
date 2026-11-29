--!strict
-- Silver and cosmetic sales (docs/DESIGN.md 3.2): Shop/Economy and Config/Cosmetics, offline.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cosmetics = require(ReplicatedStorage.Shared.Config.Cosmetics)
local Economy = require(script.Parent.Parent.Shop.Economy)

local function wallet(silver: number): Economy.Wallet
	return { Silver = silver, Owned = {}, Equipped = {} }
end

return function(t)
	local expect = t.expect

	t.test("the stock: 30 items, 6 per slot, one free item per slot, prices from the design", function()
		expect.equal(#Cosmetics.ITEMS, 30)
		for _, slot in Cosmetics.SLOTS do
			local n = 0
			for _, item in Cosmetics.ITEMS do
				if item.slot == slot then
					n += 1
				end
			end
			expect.equal(n, 6, slot)
			expect.truthy(Cosmetics.default(slot), slot)
		end
		expect.equal(Cosmetics.default("sail"), "sails-plain")
		expect.equal(Cosmetics.default("hull"), "hull-tarred")
		expect.equal((Cosmetics.get("sails-night") :: Cosmetics.Item).price, 800)
		expect.equal((Cosmetics.get("hull-copper") :: Cosmetics.Item).price, 2000)
		expect.equal((Cosmetics.get("banner-anchor") :: Cosmetics.Item).price, 300)
		expect.equal(Cosmetics.look("sails-crimson"), "crimson")
		expect.equal(Cosmetics.look("hull-copper"), "copper")
	end)

	t.test("Silver for a match: 40 + 5 per island + 60 for a win + 10 per kept pact, x2 on the morning tide", function()
		expect.equal(Economy.silverFor({ finished = true, islands = 3, won = false, pactsKept = 0, firstToday = false }), 55)
		expect.equal(Economy.silverFor({ finished = true, islands = 11, won = true, pactsKept = 2, firstToday = false }), 175)
		expect.equal(Economy.silverFor({ finished = true, islands = 0, won = false, pactsKept = 1, firstToday = true }), 100)
		expect.equal(Economy.silverFor({ finished = false, islands = 9, won = false, pactsKept = 3, firstToday = true }), 0)
	end)

	t.test("buying: Silver taken once, the item stays owned, nothing changes on a refusal", function()
		local w = wallet(1000)
		local ok = Economy.buy(w, "sails-night")
		expect.equal(ok, true)
		expect.equal(w.Silver, 200)
		expect.equal(w.Owned["sails-night"], true)
		local again, why = Economy.buy(w, "sails-night")
		expect.equal(again, false)
		expect.equal(why, "Already yours")
		expect.equal(w.Silver, 200)
		local poor, why2 = Economy.buy(w, "hull-copper")
		expect.equal(poor, false)
		expect.equal(why2, "Not enough Silver")
		expect.equal(w.Owned["hull-copper"], nil)
		expect.equal(w.Silver, 200)
	end)

	t.test("buying: bad ids, free items and unlock-only items are refused", function()
		local w = wallet(99999)
		expect.equal((Economy.canBuy(w, "sails-gold")), false)
		expect.equal((Economy.canBuy(w, 42)), false)
		expect.equal((Economy.canBuy(w, nil)), false)
		local _, freeWhy = Economy.canBuy(w, "sails-plain")
		expect.equal(freeWhy, "Already yours")
		local _, lockWhy = Economy.canBuy(w, "sails-charter")
		expect.equal(lockWhy, "Not sold for Silver")
		expect.equal(w.Silver, 99999)
	end)

	t.test("equipping: only owned items; a lapsed unlock falls back to the free look; one per slot", function()
		local w = wallet(800)
		expect.equal((Economy.equip(w, "sails-crimson")), false)
		Economy.buy(w, "sails-crimson")
		expect.equal((Economy.equip(w, "sails-crimson")), true)
		expect.equal(Economy.equipped(w, "sail"), "sails-crimson")
		expect.equal(Economy.equipped(w, "hull"), "hull-tarred")
		local pass = { harbor_charter = true }
		expect.equal((Economy.equip(w, "sails-charter", pass)), true)
		expect.equal(Economy.equipped(w, "sail", pass), "sails-charter")
		expect.equal(Economy.equipped(w, "sail", {}), "sails-plain") -- the subscription ended
		expect.equal(w.Owned["sails-crimson"], true) -- bought items are never lost
	end)
end

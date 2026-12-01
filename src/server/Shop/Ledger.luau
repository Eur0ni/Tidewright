--!strict
-- The Silver wallet's guards: a PROPOSAL for Zrzy69's review (30 Nov 2026), on top of PR #8's Shop/Economy. Pure
-- functions over a player's saved data, for the server only, used around Economy.buy / Economy.equip and the
-- end-of-match award (wiring plan: docs/SILVER-SHOP-PROPOSAL.md). Tests: Tests/Ledger.spec.
-- It never decides an amount: what a match pays is Economy.silverFor, whose numbers are still being decided.
-- It never deletes a purchase: an id missing from the catalog stays owned (the item may come back).

local Ledger = {}

Ledger.RECENT_MATCHES = 20 -- rewarded match keys a save remembers (a retried or doubled award comes within a few)

-- A whole, finite, non-negative amount of Silver; anything else (NaN, inf, negative, text, nil) becomes 0.
function Ledger.clean(v: unknown): number
	if type(v) ~= "number" or v ~= v or v == math.huge or v == -math.huge then
		return 0
	end
	return math.max(0, math.floor(v))
end

-- Repairs a loaded wallet in place: Silver clean; Owned only `id = true` entries; Equipped only `slot = id` strings;
-- RewardedMatches a list. Unknown ids are KEPT (Economy.equipped already falls back to the free item).
function Ledger.repair(data: any)
	data.Silver = Ledger.clean(data.Silver)
	if type(data.Owned) ~= "table" then
		data.Owned = {}
	end
	for id, v in data.Owned do
		if type(id) ~= "string" or v ~= true then
			data.Owned[id] = nil
		end
	end
	if type(data.Equipped) ~= "table" then
		data.Equipped = {}
	end
	for slot, id in data.Equipped do
		if type(slot) ~= "string" or type(id) ~= "string" then
			data.Equipped[slot] = nil
		end
	end
	if type(data.RewardedMatches) ~= "table" then
		data.RewardedMatches = {}
	end
end

-- Pays a match's Silver at most once. `key` names the match: the server's JobId .. ":" .. the match number. The same
-- key again pays nothing (a retried end of match, a rejoin, two code paths). Returns the Silver paid.
function Ledger.award(data: any, key: unknown, amount: unknown): number
	if type(key) ~= "string" or key == "" then
		return 0
	end
	if type(data.RewardedMatches) ~= "table" then
		data.RewardedMatches = {}
	end
	local list = data.RewardedMatches :: { string }
	if table.find(list, key) then
		return 0
	end
	local paid = Ledger.clean(amount)
	table.insert(list, key)
	while #list > Ledger.RECENT_MATCHES do
		table.remove(list, 1)
	end
	data.Silver = Ledger.clean(data.Silver) + paid
	return paid
end

export type Economy = {
	buy: (data: any, id: unknown, unlocks: { [string]: boolean }?) -> (boolean, string?),
}

-- Economy.buy with the wallet's guards: Silver cleaned first, a broken price (not a clean amount) never sells, and if
-- anything still left the wallet negative or richer, the sale is undone and refused.
function Ledger.buy(
	data: any,
	id: unknown,
	unlocks: { [string]: boolean }?,
	economy: Economy,
	priceOf: (string) -> number?
): (boolean, string?)
	data.Silver = Ledger.clean(data.Silver)
	if type(id) == "string" then
		local price = priceOf(id)
		if price ~= nil and Ledger.clean(price) ~= price then
			return false, "Not for sale"
		end
	end
	local before = data.Silver
	local hadIt = type(id) == "string" and data.Owned[id] == true
	local ok, why = economy.buy(data, id, unlocks)
	if ok and (data.Silver < 0 or data.Silver > before) then
		data.Silver = before
		if type(id) == "string" and not hadIt then
			data.Owned[id] = nil
		end
		return false, "Not for sale"
	end
	return ok, why
end

export type Item = { id: string, slot: string, price: number, unlock: string? }

-- Problems in the catalog (empty = fine): ids unique and "<kind>-<look>", a known slot, a clean price, an unlock item
-- costs no Silver, every slot has one free item. The server should refuse to sell while this is not empty.
function Ledger.checkCatalog(items: { Item }, slots: { string }): { string }
	local problems = {}
	local seen: { [string]: boolean } = {}
	local free: { [string]: number } = {}
	for _, item in items do
		if type(item.id) ~= "string" or not string.match(item.id, "^%a+%-%w+$") then
			table.insert(problems, `bad id {tostring(item.id)}`)
		elseif seen[item.id] then
			table.insert(problems, `{item.id} twice`)
		end
		seen[tostring(item.id)] = true
		if not table.find(slots, item.slot) then
			table.insert(problems, `{item.id}: unknown slot {tostring(item.slot)}`)
		end
		if Ledger.clean(item.price) ~= item.price then
			table.insert(problems, `{item.id}: price {tostring(item.price)} is not a whole amount of 0 or more`)
		end
		if item.unlock ~= nil and item.price ~= 0 then
			table.insert(problems, `{item.id}: an unlock item has a Silver price`)
		end
		if item.price == 0 and item.unlock == nil then
			free[item.slot] = (free[item.slot] or 0) + 1
		end
	end
	for _, slot in slots do
		if free[slot] ~= 1 then
			table.insert(problems, `{slot}: {free[slot] or 0} free items (needs exactly 1)`)
		end
	end
	return problems
end

return Ledger

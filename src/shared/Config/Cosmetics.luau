--!strict
-- The Chandler's stock (docs/DESIGN.md 3.2 and 5): every cosmetic, its slot, its price in Silver and what unlocks it.
-- Pure data. The same 30 items and prices as the Ledger's Shop.DEMO (src/client/Ui/ChandlerShop.luau) on the art
-- branch; the shop should read this list once the server sells. Cosmetics only change how a ship looks: never a
-- ship's strength, speed, sight or anything in the rules, and never the captain's colour (pennant and ring).

export type Item = {
	id: string,
	slot: string, -- "sail" | "hull" | "figurehead" | "lantern" | "banner"
	price: number, -- Silver; 0 = every captain owns it from the start
	unlock: string?, -- not sold for Silver: a game pass / subscription key (Config/Monetization) or a badge
}

local Cosmetics = {}

Cosmetics.SLOTS = { "sail", "hull", "figurehead", "lantern", "banner" }

local ITEMS: { Item } = {
	{ id = "sails-plain", slot = "sail", price = 0 },
	{ id = "sails-crimson", slot = "sail", price = 800 },
	{ id = "sails-striped", slot = "sail", price = 800 },
	{ id = "sails-night", slot = "sail", price = 800 },
	{ id = "sails-charter", slot = "sail", price = 0, unlock = "harbor_charter" },
	{ id = "sails-gull", slot = "sail", price = 800 },
	{ id = "hull-tarred", slot = "hull", price = 0 },
	{ id = "hull-white", slot = "hull", price = 2000 },
	{ id = "hull-green", slot = "hull", price = 2000 },
	{ id = "hull-copper", slot = "hull", price = 2000 },
	{ id = "hull-blue", slot = "hull", price = 0, unlock = "sea_chest" },
	{ id = "hull-ember", slot = "hull", price = 2000 },
	{ id = "fig-plain", slot = "figurehead", price = 0 },
	{ id = "fig-gull", slot = "figurehead", price = 2000 },
	{ id = "fig-serpent", slot = "figurehead", price = 2000 },
	{ id = "fig-whale", slot = "figurehead", price = 2000 },
	{ id = "fig-lady", slot = "figurehead", price = 2000 },
	{ id = "fig-kraken", slot = "figurehead", price = 2000 },
	{ id = "lantern-brass", slot = "lantern", price = 0 },
	{ id = "lantern-green", slot = "lantern", price = 300 },
	{ id = "lantern-red", slot = "lantern", price = 300 },
	{ id = "lantern-moon", slot = "lantern", price = 300 },
	{ id = "lantern-twin", slot = "lantern", price = 500 },
	{ id = "lantern-storm", slot = "lantern", price = 300 },
	{ id = "banner-plain", slot = "banner", price = 0 },
	{ id = "banner-gull", slot = "banner", price = 300 },
	{ id = "banner-anchor", slot = "banner", price = 300 },
	{ id = "banner-compass", slot = "banner", price = 300 },
	{ id = "banner-oars", slot = "banner", price = 300 },
	{ id = "banner-lighthouse", slot = "banner", price = 0, unlock = "admiral_badge" },
}

local byId: { [string]: Item } = {}
local free: { [string]: string } = {} -- slot -> the free item every ship starts with
for _, item in ITEMS do
	byId[item.id] = item
	if item.price == 0 and not item.unlock then
		free[item.slot] = item.id
	end
end

Cosmetics.ITEMS = ITEMS

function Cosmetics.get(id: string): Item?
	return byId[id]
end

-- The item a slot shows when nothing else is equipped ("sails-plain", "hull-tarred"...).
function Cosmetics.default(slot: string): string?
	return free[slot]
end

-- The ship look id the art uses (Match/ShipArt, Looks_LOD*): "sails-crimson" -> "crimson", "hull-copper" -> "copper".
function Cosmetics.look(id: string): string?
	return string.match(id, "^%a+%-(%w+)$")
end

return Cosmetics

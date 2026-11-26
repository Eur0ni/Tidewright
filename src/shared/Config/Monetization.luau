--!strict
-- Every game pass and developer product in this game. `assetId` is the id from the Creator
-- Dashboard; 0 means it isn't created yet: the shop should hide it, and it can't be bought.
-- Shared (src/shared/Config/Monetization.luau): the shop UI reads it, the server grants purchases.
-- From roblox-brain/modules/Purchases. Replace the examples with this game's items.

export type Pass = {
	key: string, -- the player attribute "Pass_<key>" is true when owned
	assetId: number,
	name: string,
	icon: string,
	price: number, -- Robux, shown before the prompt (the real price comes from Roblox)
	text: string,
}

export type Product = {
	key: string,
	assetId: number,
	group: string, -- which ReceiptProcessor handler grants it, e.g. "coins"
	name: string,
	icon: string,
	price: number,
	text: string,
	minutes: number?, -- example field: coin packs pay this many minutes of the player's income
	minAmount: number?, -- example field: never less than this
}

local Monetization = {}

-- Tidewright (docs/DESIGN.md section 5): cosmetics and convenience only, nothing usable in a match.
-- Prices are first guesses; the shop reads the real price from Roblox. Made in Phase 5.
local PASSES: { Pass } = {
	{ key = "sea_chest", assetId = 0, name = "Captain's Sea Chest", icon = "⚓", price = 299, text = "A hull and sail set you can't get with Silver, and a second ship in your dry dock." },
}

local PRODUCTS: { Product } = {
	{ key = "silver_pouch", assetId = 0, group = "silver", name = "Silver Pouch", icon = "💰", price = 49, text = "500 Silver for cosmetics. Can't be used in matches.", minAmount = 500 },
}

Monetization.PASSES = PASSES
Monetization.PRODUCTS = PRODUCTS

function Monetization.pass(key: string): Pass?
	for _, pass in PASSES do
		if pass.key == key then
			return pass
		end
	end
	return nil
end

function Monetization.product(key: string): Product?
	for _, product in PRODUCTS do
		if product.key == key then
			return product
		end
	end
	return nil
end

function Monetization.productByAssetId(assetId: number): Product?
	if assetId == 0 then
		return nil
	end
	for _, product in PRODUCTS do
		if product.assetId == assetId then
			return product
		end
	end
	return nil
end

return Monetization

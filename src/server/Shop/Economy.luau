--!strict
-- Silver and the Chandler's sales (docs/DESIGN.md 3.2), as pure functions over a player's saved data, so the rules
-- are tested offline (Economy.spec) before any remote or ProfileStore code uses them. NOT WIRED YET: the server's
-- BuyCosmetic remote, the end-of-match award and the Silver player attribute still need writing (Zrzy69's part).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cosmetics = require(ReplicatedStorage.Shared.Config.Cosmetics)

local Economy = {}

-- DESIGN 3.2: finish a match 40, each island owned at the end +5, win +60, each pact kept to the end +10, first match
-- of the day ("Morning Tide") x2.
Economy.FINISH = 40
Economy.PER_ISLAND = 5
Economy.WIN = 60
Economy.PER_PACT_KEPT = 10
Economy.MORNING_TIDE = 2

export type MatchResult = {
	finished: boolean, -- was still seated when the match ended (a captain who left gets nothing)
	islands: number, -- islands owned at the end
	won: boolean,
	pactsKept: number,
	firstToday: boolean,
}

export type Wallet = { Silver: number, Owned: { [string]: boolean }, Equipped: { [string]: string } }

function Economy.silverFor(result: MatchResult): number
	if not result.finished then
		return 0
	end
	local silver = Economy.FINISH
		+ Economy.PER_ISLAND * math.max(result.islands, 0)
		+ (if result.won then Economy.WIN else 0)
		+ Economy.PER_PACT_KEPT * math.max(result.pactsKept, 0)
	return if result.firstToday then silver * Economy.MORNING_TIDE else silver
end

-- Does this player own the item? The free ones always; unlocked ones while they have the unlock.
function Economy.owns(data: Wallet, id: string, unlocks: { [string]: boolean }?): boolean
	local item = Cosmetics.get(id)
	if not item then
		return false
	end
	if item.unlock then
		return unlocks ~= nil and unlocks[item.unlock] == true
	end
	return item.price == 0 or data.Owned[id] == true
end

-- Can they buy it for Silver? Returns true, or false and the line the shop shows.
function Economy.canBuy(data: Wallet, id: unknown, unlocks: { [string]: boolean }?): (boolean, string?)
	if type(id) ~= "string" then
		return false, "No such item"
	end
	local item = Cosmetics.get(id)
	if not item then
		return false, "No such item"
	end
	if Economy.owns(data, id, unlocks) then
		return false, "Already yours"
	end
	if item.unlock then
		return false, "Not sold for Silver"
	end
	if data.Silver < item.price then
		return false, "Not enough Silver"
	end
	return true, nil
end

-- Sells it: takes the Silver, adds the item. Nothing changes when canBuy says no.
function Economy.buy(data: Wallet, id: unknown, unlocks: { [string]: boolean }?): (boolean, string?)
	local ok, why = Economy.canBuy(data, id, unlocks)
	if not ok then
		return false, why
	end
	local item = Cosmetics.get(id :: string) :: Cosmetics.Item
	data.Silver -= item.price
	data.Owned[item.id] = true
	return true, nil
end

-- Puts an owned item on the ship (one per slot).
function Economy.equip(data: Wallet, id: unknown, unlocks: { [string]: boolean }?): (boolean, string?)
	if type(id) ~= "string" or not Cosmetics.get(id) then
		return false, "No such item"
	end
	if not Economy.owns(data, id, unlocks) then
		return false, "Not yours yet"
	end
	data.Equipped[(Cosmetics.get(id) :: Cosmetics.Item).slot] = id
	return true, nil
end

-- What a slot shows: the equipped item while it is still owned (an unlock can lapse), else the free one.
function Economy.equipped(data: Wallet, slot: string, unlocks: { [string]: boolean }?): string?
	local id = data.Equipped[slot]
	if id and Economy.owns(data, id, unlocks) then
		return id
	end
	return Cosmetics.default(slot)
end

return Economy

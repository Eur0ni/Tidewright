--!strict
-- Every number of a match (docs/DESIGN.md section 3). Pure data, shared by the rules, the server and the HUD.

local Balance = {}

Balance.SEATS = 6
Balance.MAX_TURNS = 12
Balance.WIN_ISLANDS = 11 -- of 21: more than half

-- Coin each island pays its owner at the end of every turn.
Balance.INCOME = {
	home = 3,
	great = 2,
	cove = 1,
	reef = 1,
}

Balance.START_COIN = 4 -- each captain starts with their home harbor and its reef, one ship on each
Balance.SHIP_COST = 4
Balance.SUPPLY_EXTRA = 1 -- most ships you can have = islands owned + this
Balance.BUILD_KINDS = { home = true, great = true } -- where new ships are launched (an empty island you own)

-- Seconds per phase (live mode).
Balance.ORDERS_SECONDS = 75
Balance.TIDE_SECONDS = 8
Balance.REPORT_SECONDS = 4
Balance.OVER_SECONDS = 20 -- the result screen, then the table is free again

return Balance

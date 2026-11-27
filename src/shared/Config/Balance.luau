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

-- Phase 2: forts (docs/DESIGN.md 3.1). The coin sink: each fort you own makes the next cost FORT_STEP more.
Balance.FORT_COST = 6 -- your first fort
Balance.FORT_STEP = 3 -- 6, 9, 12, 15...
Balance.FORT_DEFENCE = 1 -- added against every move into the island by another captain...
Balance.FORT_EMPTY_DEFENDS = false -- ...only while one of the owner's ships started the turn there (true froze the bay)
Balance.FORT_FROM_TURN = 3

-- Phase 2: blockade (4.1). false turns the order off everywhere (a cut switch; the rules and tests stay).
Balance.BLOCKADE = true
Balance.BLOCKADE_FROM_TURN = 4

-- Phase 2: pacts (4.4)
Balance.PEACE_TURNS = 3 -- the turn it's agreed and the next two; renewing in its last turn adds 3
Balance.MAX_PEACE = 2 -- per captain at once (AI policy: 1, Balance.AI.MAX_PEACE)
Balance.TRADE_COIN = 1 -- each side of a standing peace, every turn
Balance.BREAK_PENALTY = 1 -- score = islands - this per broken pact
Balance.HELP_IN_FOG = false
Balance.OFFERS_PER_TURN = 3
Balance.OFFER_COOLDOWN = 10 -- seconds between one captain's offers (server)

-- Phase 2: fog (2.2). Sorted, 2..MAX_TURNS, never two in a row (checked at load). {} switches fog off.
Balance.FOG_TURNS = { 4, 8 }

-- Phase 2: talk (4.4)
Balance.CALLOUT_SECONDS = 10 -- Roblox's preset rule: one send per 10 s

-- Phase 2: AI captains, Normal (BotDiplomat / BotCaptain). Measured in the probe; re-tune once on day 1, then lock.
Balance.AI = {
	PEACE_OFFER = 0.35, PEACE_OFFER_EARLY_HUMAN = 0.5, PEACE_ACCEPT = 0.85, PEACE_ACCEPT_LEADER = 0.2,
	PEACE_ACCEPT_OATH = 0.2, PEACE_RENEW = 0.4, MAX_PEACE = 1, PEACE_NEEDS_NEIGHBOURS = 2,
	HELP_ACCEPT = 0.7, HELP_PARTNER = 0.15, HELP_VS_LEADER = 0.2, HELP_KEEP = 0.92,
	BREAK_FROM_TURN = 5, BREAK_LEADER = 0.6, BREAK_PORT = 0.35, BREAK_LAST = 0.8, BETRAY_BONUS = 4,
	GANG_FROM_TURN = 6, GANG_MARGIN = 2, GANG_BONUS = 3, WRONGED_BONUS = 2,
	FORTS_PER_TURN = 1, FORT_RICH = 25,
	HELP_CONTESTED = true, -- also ask for help in a race for an empty island (a rival ship next to it)
	OFFER_DELAY = { 6, 20 }, ANSWER_DELAY = { 1.5, 4 }, LINES_PER_TURN = 4, -- seconds, live only
}

return Balance

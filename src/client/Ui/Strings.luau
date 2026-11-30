--!strict
-- Every teaching text in one place (Jakub's onboarding pass, 28 Nov), so it can be translated later: the lobby line,
-- the goal banner, the harbor marker, the just-in-time tips (ids in shared/TipIds), the "Rules of the bay" card and the
-- report's "why a move failed" lines. Short and plain: a 9-15 year old should get each one in a single read.
-- Numbers come from Config/Balance, so a rule change updates the text too.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Balance = require(ReplicatedStorage.Shared.Config.Balance)

local Strings = {}

local fortSecond = Balance.FORT_COST + Balance.FORT_STEP
local fortThird = Balance.FORT_COST + 2 * Balance.FORT_STEP
local fogTurns = table.concat((function()
	local list = {}
	for _, t in Balance.FOG_TURNS do
		table.insert(list, tostring(t))
	end
	return list
end)(), " and ")

-- The lobby: what the game is, in one line.
Strings.LOBBY = `Own {Balance.WIN_ISLANDS} of 21 islands. A 20-minute match against up to 5 captains.`
-- The prompt on the six chairs round the Harbormaster's table (Lobby/Chairs): sitting down sets sail.
Strings.TAKE_A_SEAT = "Take a seat"
Strings.HARBORMASTER_TABLE = "Harbormaster's table"
Strings.OPEN_LEDGER = "Open the ledger"
Strings.CHANDLER = "The Chandler"
Strings.SHOP_SOON = "The Chandler takes Silver from the next update. Have a look around for now."

-- Match start.
Strings.GOAL = `Own {Balance.WIN_ISLANDS} islands, or the most when turn {Balance.MAX_TURNS} ends`
Strings.GOAL_SUB = "Each turn: give your ships orders, press Ready, then watch the Tide"
Strings.HARBOR_MARKER = "Your harbor"
Strings.FIRST_HINT = "Tap one of your ships, then an island next to it" -- under the bay while nothing is selected

-- The tip card and the rules card.
Strings.GOT_IT = "Got it"
Strings.RULES_BUTTON = "Rules"
Strings.RULES_TITLE = "Rules of the bay"
Strings.CLOSE = "Close"

export type Tip = { title: string, text: string }

-- One per id in shared/TipIds, shown once ever, the first time it matters.
Strings.TIPS = {
	ready = {
		title = "Everyone moves at once",
		text = "Give each ship an order, then press Ready. When the clock runs out, all ships move at the same time.",
	},
	coin = {
		title = "Coin builds ships",
		text = `Your islands pay coin every turn. A new ship costs {Balance.SHIP_COST} coin at your harbor. You can have one ship more than your islands.`,
	},
	blocked = {
		title = "Your move was blocked",
		text = "Strength = 1 + supports. The stronger side wins, and a tie stops both. Use Support with another ship to add +1.",
	},
	fort = {
		title = "Forts",
		text = `You can now build a fort on your island: +1 strength while your ship is there. {Balance.FORT_COST} coin, then {fortSecond}, {fortThird}...`,
	},
	fog = {
		title = "Fog next turn",
		text = `On turns {fogTurns} you only see ships next to your islands. The others are still out there.`,
	},
	blockade = {
		title = "Blockade",
		text = "A ship next to another captain's island can blockade it: that island pays nothing and builds nothing this turn.",
	},
	oath = {
		title = "You broke a pact",
		text = `That takes {Balance.BREAK_PENALTY} off your score for the rest of the match. Score = islands minus broken pacts.`,
	},
	grab = {
		title = "Free islands first",
		text = "Islands nobody owns need no fight. Sail onto the empty ones next to your ships first.",
	},
	launch = {
		title = "Build a ship",
		text = `You have {Balance.SHIP_COST} coin and room for one more ship. Tap your harbor, then Launch.`,
	},
	twoships = {
		title = "Two ships beat one",
		text = "Move one ship onto the island and give your other ship Support on that move: 2 against 1 wins.",
	},
	guard = {
		title = "Guard your harbor",
		text = `An enemy ship is next to your harbor. Keep a ship on it: it pays {Balance.INCOME.home} coin a turn and builds your ships.`,
	},
	peace = {
		title = "Make a friend",
		text = `Tap a neighbour's island, then Offer peace: {Balance.PEACE_TURNS} turns of no attacks and +{Balance.TRADE_COIN} coin each. Then you only watch your other side.`,
	},
	leader = {
		title = "Someone is close to winning",
		text = `A captain owns {Balance.WIN_ISLANDS - 3} islands. At {Balance.WIN_ISLANDS} they win at once: take their islands, and ask the others to help.`,
	},
	lastturns = {
		title = "The last turns",
		text = `When turn {Balance.MAX_TURNS} ends, the best score wins: islands minus broken pacts. Every island counts now.`,
	},
} :: { [string]: Tip }

-- The "Rules of the bay" card: the whole game, one line each, in the order a match teaches it.
Strings.RULES = {
	{ title = "Goal", text = `Own {Balance.WIN_ISLANDS} of the 21 islands, or have the best score when turn {Balance.MAX_TURNS} ends.` },
	{ title = "A turn", text = `Give orders ({Balance.ORDERS_SECONDS} s), press Ready, then all ships move at once in the Tide.` },
	{ title = "Move", text = "Tap your ship, then a glowing island next to it. One lane per turn." },
	{ title = "Hold", text = "Stay and defend. A ship with no order holds." },
	{ title = "Support", text = "Add +1 to another ship's move or hold. Your own ship, or another captain's." },
	{ title = "Fights", text = "Strength = 1 + supports. The stronger side wins; a tie stops both. The loser is pushed back or sinks." },
	{ title = "Islands", text = "A ship that ends its move on an island takes it." },
	{ title = "Coin", text = "Each turn: home harbor 3, great port 2, other islands 1." },
	{ title = "Ships", text = `A new ship costs {Balance.SHIP_COST} coin at a harbor or great port. Ships: at most islands + 1.` },
	{ title = "Forts", text = `From turn {Balance.FORT_FROM_TURN}: +1 strength while your ship is there. {Balance.FORT_COST}, {fortSecond}, {fortThird}... coin.` },
	{ title = "Blockade", text = `From turn {Balance.BLOCKADE_FROM_TURN}: an enemy island next to your ship pays and builds nothing this turn.` },
	{ title = "Peace", text = `{Balance.PEACE_TURNS} turns of no attacks between two captains, and +{Balance.TRADE_COIN} coin each turn for both.` },
	{ title = "Help", text = "Ask a captain to support your move. If they agree, their ship's order is set for them." },
	{ title = "Broken pacts", text = `Allowed, but each one takes {Balance.BREAK_PENALTY} off your score for the whole match.` },
	{ title = "Fog", text = `On turns {fogTurns} you only see ships next to your islands.` },
	{ title = "Score", text = "Islands minus broken pacts. Ties go to coin, then ships." },
} :: { Tip }

-- The report after a Tide: why my move failed. `fog` = the Tide ran in a fog window, where the server never sends
-- the other side's strength (it would count hidden ships).
function Strings.blocked(amount: number?, power: number?, islandName: string, fog: boolean): string
	if fog then
		return `Blocked at {islandName}: the fog hides how strong they were`
	elseif amount and power then
		if amount == power then
			return `Blocked at {islandName}: {amount} vs {power}, a tie stops both`
		end
		return `Blocked at {islandName}: {amount} vs {power}`
	elseif amount then
		return `Blocked at {islandName}: your own ship was in the way`
	end
	return `Blocked at {islandName}`
end

return Strings

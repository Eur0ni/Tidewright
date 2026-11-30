--!strict
-- The just-in-time tips (Jakub's onboarding pass, 28 Nov): their ids, in the order a new player usually meets them.
-- The server only accepts these ids (TipService) and saves which ones a player has seen, so each shows once ever.
-- The words are in src/client/Ui/Strings.luau. Never rename an id: saved data uses them.

return {
	"ready", -- turn 1: all ships move together, press Ready
	"coin", -- turn 2: coin, launching ships, the islands + 1 limit
	"blocked", -- the first failed move: strength = 1 + supports, what Support does
	"fort", -- turn 3: forts
	"fog", -- the turn before the first fog turn: fog on turns 4 and 8
	"blockade", -- turn 4, with a ship next to another captain's island: blockade
	"oath", -- the first pact you break: -1 from your score
	-- 29 Nov (Jakub: "make the tutorial for all situations"): the strategy, each the first time it matters
	"grab", -- an empty island next to your ship: free islands need no fight
	"launch", -- enough coin and room for a ship: Launch at your harbor
	"twoships", -- two of your ships next to the same enemy island: move + support wins 2 against 1
	"guard", -- an enemy ship next to your empty home harbor
	"peace", -- turn 3+, another captain's island next to yours: offer peace
	"leader", -- another captain is 3 islands from winning: gang up on them
	"lastturns", -- the last two turns: the best score wins
	-- 30 Nov: the first-match coach's finished lessons (client Ui/CoachProgress; saved here so the coach shows in a
	-- player's first match only and a rejoin carries on). Not shown as tips: Ui/Strings has no words for them.
	"coach_harbor", -- lesson 1: your harbor
	"coach_order", -- lesson 2: give an order
	"coach_ready", -- lesson 3: press Ready
	"coach_tide", -- lesson 4: the Tide
	"coach_result", -- lesson 5: what happened
	"coach_trust", -- the card about the first peace offer or call for help
}

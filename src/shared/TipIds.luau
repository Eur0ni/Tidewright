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
}

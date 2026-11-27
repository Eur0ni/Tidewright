--!strict
-- Client entry point: starts every client system (board view, camera, orders, HUD, fog).

local Match = script:WaitForChild("Match")
local Ui = script:WaitForChild("Ui")

local MatchState = require(Match:WaitForChild("MatchState"))
local BoardView = require(Match:WaitForChild("BoardView"))
local Orders = require(Match:WaitForChild("Orders"))
local StrategyCamera = require(Match:WaitForChild("StrategyCamera"))
local FogView = require(Match:WaitForChild("FogView"))
local MatchHud = require(Ui:WaitForChild("MatchHud"))

BoardView.init()
Orders.init()
StrategyCamera.init(Orders.tap)
MatchHud.init()
FogView.init()

-- The strategy camera while a match runs (seated players and onlookers), the normal camera in the lobby.
local cameraMatch = 0
MatchState.onChanged(function()
	if MatchState.inMatch() and MatchState.phase ~= "over" then
		if not StrategyCamera.isActive() or cameraMatch ~= MatchState.match then
			cameraMatch = MatchState.match
			StrategyCamera.start(MatchState.mySeat)
		end
	elseif MatchState.phase == "lobby" then
		StrategyCamera.stop()
	end
end)

MatchState.init() -- last: the first state from the server can arrive at once

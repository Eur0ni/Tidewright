--!strict
-- Client entry point: starts every client system (board view, camera, orders, HUD, fog).

local Match = script:WaitForChild("Match")
local Ui = script:WaitForChild("Ui")
local Lobby = script:WaitForChild("Lobby")

local MatchState = require(Match:WaitForChild("MatchState"))
local BoardView = require(Match:WaitForChild("BoardView"))
local Orders = require(Match:WaitForChild("Orders"))
local StrategyCamera = require(Match:WaitForChild("StrategyCamera"))
local FogView = require(Match:WaitForChild("FogView"))
local MatchHud = require(Ui:WaitForChild("MatchHud"))
local Tips = require(Ui:WaitForChild("Tips"))
local RulesCard = require(Ui:WaitForChild("RulesCard"))
local HarborMarker = require(Match:WaitForChild("HarborMarker"))
local MatchSounds = require(Match:WaitForChild("MatchSounds"))
local GamepadControls = require(Ui:WaitForChild("GamepadControls"))
local Chairs = require(Lobby:WaitForChild("Chairs"))
local Chandler = require(Lobby:WaitForChild("Chandler"))
local HarborShip = require(Lobby:WaitForChild("HarborShip"))
local Coach = require(Ui:WaitForChild("Coach"))
local PhoneHud = require(Ui:WaitForChild("PhoneHud"))
local TestBuildTag = require(Ui:WaitForChild("TestBuildTag"))
local WhaleLive = require(Match:WaitForChild("WhaleLive"))
local AmbientLive = require(Match:WaitForChild("Ambient"):WaitForChild("AmbientLive"))
local FortDefence = require(Match:WaitForChild("FortDefence"))
local BoardDress = require(Match:WaitForChild("BoardDress"))
local IslandArt = require(Match:WaitForChild("IslandArt"))

BoardView.init()
Orders.init()
StrategyCamera.init(Orders.tap)
MatchHud.init()
FogView.init()
-- Teaching (Jakub's onboarding pass, 28 Nov): goal banner and tips, the Rules of the bay card, the harbor marker.
Tips.init()
RulesCard.init()
HarborMarker.init()
MatchSounds.init() -- the bay's sounds: water, far gulls, the Lock bell, a fight horn, the foghorn
GamepadControls.init() -- a controller: sticks pan and zoom, A chooses under the crosshair, X Ready, Y Rules
Chairs.init() -- the lobby: "Take a seat" at the Harbormaster's table sets sail
Chandler.init() -- the lobby: "Open the ledger" at the Chandler's stall opens the shop
HarborShip.init() -- the moored ship at the quay follows the ship art switch (v1 / v2, Match/ShipArt)
Coach.init() -- the first-match coach (prototype; Studio only, Workspace attribute DevTutorial = "on")
PhoneHud.init() -- the phone-first match HUD, Layout B (phones; off for players, Studio: DevPhoneFirst = "on")
TestBuildTag.init() -- "TEST BUILD" at the top, only in the private test copy for real phones (TestBuild)
WhaleLive.init() -- the living whale on the board (Q22 Stage D; developer switch DevWhale, Match/WhaleLive)
AmbientLive.init() -- Q27 living world: dolphins, gulls, fish (developer switch DevAmbient, Match/Ambient)
FortDefence.init() -- the fort defence badge on the board and in the island panel (developer switch DevFortDefence)
BoardDress.init(IslandArt.rebuild) -- the approved sea, shore foam, dashed lanes and rings (developer switches DevSeaV2, DevLinesV2)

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

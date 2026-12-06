--!strict
-- Q22 Stage D: the living whale on the board during a match (Match/Whale, from art/production/ambient-whale/controller),
-- behind the developer switch DevWhale (Studio or the private test copy, TestBuild.devSwitches). Client only and
-- decorative: nothing is sent to the server, nothing can be clicked, it never blocks a ship.
-- One whale per match, the same on every screen, late joiners and reconnects included (Q23, 5 Dec): the server's clock
-- and the match number, both already on every client, drive Whale/WhaleSchedule. No server change is needed (Q22 had
-- planned two new match-state values, whaleSeed and startedAt; they are no longer used).
-- Studio only: the Workspace attribute DevWhaleSkip (seconds) moves the whale's clock ahead, to see it surface without
-- waiting.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.TestBuild)
local MatchState = require(script.Parent.MatchState)
local WhaleRoblox = require(script.Parent.Whale.WhaleRoblox)

local WhaleLive = {}

WhaleLive.SWITCH = "DevWhale"
WhaleLive.SCALE = 1.5 -- the approved board size: 1.5x the ship's true scale (about 10.5 studs long)
local SEA_Y = 0 -- tools/BuildWorld WATER_Y

local running: any = nil
local runningMatch: number? = nil
local model: Model? = nil

local function source(): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("WhaleV2")
	local whale = folder and folder:FindFirstChild("Whale")
	return if whale and whale:IsA("Model") then whale else nil
end

function WhaleLive.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute(WhaleLive.SWITCH) == true and source() ~= nil
end

local function stop()
	if running then
		running:stop()
		running = nil
	end
	if model then
		model:Destroy()
		model = nil
	end
	runningMatch = nil
end

local function start()
	local src = source() :: Model
	local copy = src:Clone()
	copy:ScaleTo(WhaleLive.SCALE)
	local folder = Workspace:FindFirstChild("WhaleArt")
	if not folder then
		local f = Instance.new("Folder")
		f.Name = "WhaleArt"
		f.Parent = Workspace
		folder = f
	end
	copy.Parent = folder
	model = copy
	local function clock(): number
		local skip = Workspace:GetAttribute("DevWhaleSkip")
		return Workspace:GetServerTimeNow() + (if RunService:IsStudio() and type(skip) == "number" then skip else 0)
	end
	local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	running = WhaleRoblox.start({
		model = copy,
		seaY = SEA_Y,
		match = MatchState.match,
		clock = clock,
		quality = if touch then 0.5 else 1,
	})
	runningMatch = MatchState.match
end

local function refresh()
	local live = MatchState.inMatch() and MatchState.phase ~= "over"
	if live and WhaleLive.enabled() then
		if runningMatch ~= MatchState.match then
			stop()
			start()
		end
	elseif runningMatch then
		stop()
	end
end

-- Studio only (Q25 visual checks): set the Workspace attribute DevWhaleSeek to a number of seconds (say 3) and the
-- whale's clock is wound so this match's next surfacing comes that many seconds later (DevWhaleSkip is set for it and
-- the whale restarts on the new clock); the attribute then clears itself. Lets the surfacing, foam, spout, swim, dive
-- and splash timing be watched on demand, the same every time for the same match number and moment.
local function seek()
	local lead = Workspace:GetAttribute("DevWhaleSeek")
	if not RunService:IsStudio() or type(lead) ~= "number" then
		return
	end
	Workspace:SetAttribute("DevWhaleSeek", nil)
	if not runningMatch then
		warn("[WhaleLive] DevWhaleSeek: no whale running (DevWhale on, in a match?)")
		return
	end
	local skip = Workspace:GetAttribute("DevWhaleSkip")
	local now = Workspace:GetServerTimeNow() + (if type(skip) == "number" then skip else 0)
	local at = WhaleRoblox.nextShow(now, runningMatch)
	if not at then
		warn("[WhaleLive] DevWhaleSeek: no surfacing in the next two watches")
		return
	end
	Workspace:SetAttribute("DevWhaleSkip", at - lead - Workspace:GetServerTimeNow())
	stop()
	start() -- a fresh whale on the new clock (a jump of minutes in one frame would skip its events)
	print(`[WhaleLive] the whale surfaces in {lead} s (DevWhaleSkip {math.floor(at - lead - Workspace:GetServerTimeNow())})`)
end

function WhaleLive.init()
	MatchState.onChanged(refresh)
	Workspace:GetAttributeChangedSignal(WhaleLive.SWITCH):Connect(refresh)
	Workspace:GetAttributeChangedSignal("DevWhaleSeek"):Connect(seek)
end

return WhaleLive

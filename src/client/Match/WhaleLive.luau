--!strict
-- Q22 Stage D: the living whale on the board during a match (Match/Whale, from art/production/ambient-whale/controller),
-- behind the developer switch DevWhale (Studio or the private test copy, TestBuild.devSwitches). Client only and
-- decorative: nothing is sent to the server, nothing can be clicked, it never blocks a ship.
-- One whale per match, the same on every screen once the server shares two numbers in the match state: whaleSeed and
-- startedAt (workspace:GetServerTimeNow() when the match began). Those are the rules owner's files (docs/DESIGN.md,
-- "Notes for Claude"); until then the match number is the seed and the start is when this client first saw the match,
-- so players who join late see the whale at another point of its cycle.
-- Studio only: the Workspace attribute DevWhaleSkip (seconds) moves the whale's clock ahead, to see it surface without
-- waiting (it starts under water for 30-75 s).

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
local firstSeen: { [number]: number } = {}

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
	local raw = MatchState.raw or {}
	local seed = tonumber(raw.whaleSeed) or MatchState.match
	local startAt = tonumber(raw.startedAt) or firstSeen[MatchState.match] or Workspace:GetServerTimeNow()
	local skip = Workspace:GetAttribute("DevWhaleSkip")
	if RunService:IsStudio() and type(skip) == "number" then
		startAt -= skip
	end
	local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	running = WhaleRoblox.start({
		model = copy,
		seaY = SEA_Y,
		seed = seed,
		matchStart = startAt,
		quality = if touch then 0.5 else 1,
	})
	runningMatch = MatchState.match
end

local function refresh()
	local live = MatchState.inMatch() and MatchState.phase ~= "over"
	if live and not firstSeen[MatchState.match] then
		firstSeen[MatchState.match] = Workspace:GetServerTimeNow()
	end
	if live and WhaleLive.enabled() then
		if runningMatch ~= MatchState.match then
			stop()
			start()
		end
	elseif runningMatch then
		stop()
	end
end

function WhaleLive.init()
	MatchState.onChanged(refresh)
	Workspace:GetAttributeChangedSignal(WhaleLive.SWITCH):Connect(refresh)
end

return WhaleLive

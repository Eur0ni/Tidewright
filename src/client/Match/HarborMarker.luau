--!strict
-- "Your harbor" (Jakub's onboarding pass, 28 Nov): on the first two turns of every match, a parchment sign with a
-- pointer floats over the player's home harbor and a brass ring lies on the water round it, so a new player finds
-- their island at once. Client-only parts in Workspace.ClientHarborMarker; gone from turn 3, in the lobby and for
-- onlookers. The sign bobs gently (the one thing that moves, and only while it's needed).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local MatchState = require(script.Parent.MatchState)
local Style = require(script.Parent.Parent.Ui.Style)
local Strings = require(script.Parent.Parent.Ui.Strings)
local SelectionMarks = require(script.Parent.SelectionMarks)

local HarborMarker = {}

local SHOW_UNTIL_TURN = 2
local HOME_RADIUS = 22 -- tools/BuildWorld SIZE.home
local HOME_HEIGHT = 9 -- tools/BuildWorld HEIGHT.home

local folder: Folder? = nil
local shownFor = "" -- "match:seat" the marker was built for
local bob: RBXScriptConnection? = nil

local function clear()
	if bob then
		bob:Disconnect()
		bob = nil
	end
	if folder then
		folder:Destroy()
		folder = nil
	end
	shownFor = ""
end

local function build(seat: number)
	clear()
	local home = Map.get(Map.home(seat))
	if not home then
		return
	end
	local f = Instance.new("Folder")
	f.Name = "ClientHarborMarker"

	-- The brass ring on the water round the island.
	local ring = Instance.new("Part")
	ring.Name = "Ring"
	ring.Anchored = true
	ring.CanCollide = false
	ring.CanQuery = false
	ring.CanTouch = false
	ring.CastShadow = false
	ring.Shape = Enum.PartType.Cylinder
	ring.Size = Vector3.new(0.4, (HOME_RADIUS + 7) * 2, (HOME_RADIUS + 7) * 2)
	ring.CFrame = CFrame.new(home.x, 0.35, home.z) * CFrame.Angles(0, 0, math.rad(90))
	ring.Color = Style.BRASS
	ring.Material = Enum.Material.Neon
	-- Q24: with the outline selection (DevSelectionV3) no filled brass disc: from the board it read as a solid gold
	-- selection disc on your home (owners' Q23 review). The sign and your own ring still show your harbor.
	ring.Transparency = if SelectionMarks.enabled() then 1 else 0.55
	ring.Parent = f

	-- The sign: anchored to an invisible point over the island, always on top so the camera never loses it.
	local anchor = Instance.new("Part")
	anchor.Name = "SignAnchor"
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(1, 1, 1)
	anchor.CFrame = CFrame.new(home.x, HOME_HEIGHT + 34, home.z) -- clear of the island's own name label (height + 6)
	anchor.Parent = f

	local board = Instance.new("BillboardGui")
	board.Name = "Sign"
	board.Size = UDim2.fromOffset(170, 70)
	board.AlwaysOnTop = true
	board.LightInfluence = 0
	board.Adornee = anchor
	local plate = Style.plate("Plate", UDim2.fromOffset(170, 44), UDim2.fromOffset(0, 0))
	local text = Style.label("Text", Strings.HARBOR_MARKER, Style.MID, Style.BRASS)
	text.TextXAlignment = Enum.TextXAlignment.Center
	text.Size = UDim2.fromScale(1, 1)
	text.Parent = plate
	plate.Parent = board
	local pointer = Style.label("Pointer", "▼", Style.BIG, Style.BRASS)
	pointer.TextXAlignment = Enum.TextXAlignment.Center
	pointer.TextStrokeTransparency = 0
	pointer.TextStrokeColor3 = Style.INK
	pointer.Size = UDim2.new(1, 0, 0, 26)
	pointer.Position = UDim2.fromOffset(0, 42)
	pointer.Parent = board
	board.Parent = anchor

	f.Parent = Workspace
	folder = f
	local start = os.clock()
	bob = RunService.RenderStepped:Connect(function()
		board.StudsOffsetWorldSpace = Vector3.new(0, math.sin((os.clock() - start) * 2.2) * 1.2, 0)
	end)
end

function HarborMarker.init()
	MatchState.onChanged(function()
		local board = MatchState.board
		local seat = MatchState.mySeat
		local wanted = MatchState.inMatch() and board ~= nil and seat > 0 and board.turn <= SHOW_UNTIL_TURN and MatchState.phase ~= "over"
		if not wanted then
			if folder then
				clear()
			end
			return
		end
		local key = `{MatchState.match}:{seat}`
		if key ~= shownFor then
			build(seat)
			shownFor = key
		end
	end)
end

return HarborMarker

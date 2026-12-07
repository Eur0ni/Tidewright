--!strict
-- Selection v3 (Q24 item 6; development switch DevSelectionV3 = true, TestBuild.devSwitches). Off: BoardView's brass disc.
-- The owners rejected the solid gold selection disc. Every state now has its own SHAPE, so none depends on colour alone
-- (yellow player, colour-blind players) and the island's owner ring (its colour = the owner) stays untouched under them:
--   ownership / neutral  the island's own ring (IslandArt), unchanged
--   selected             eight ivory arc segments just outside the ring, each with a dark slate edge (reads on the
--                        yellow ring, the sea and the sand); a short settle when chosen, then still (no breathing)
--   hover (mouse only)   four short ivory ticks at the ring's quarters
--   where it may sail    a dotted ivory ring
--   contested            a zigzag ring (rust and ivory) on islands where moves bounced last turn
--   fortified            the existing fort badge (BoardView / ClientForts), not touched here
-- No glow (SmoothPlastic, never Neon), no filled discs, no looping animation. The lines get thicker as the camera
-- goes out so they keep about the same width on screen (StrategyCamera.distance).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local MatchState = require(script.Parent.MatchState)
local StrategyCamera = require(script.Parent.StrategyCamera)
local TestBuild = require(script.Parent.Parent.TestBuild)

local SelectionMarks = {}

SelectionMarks.IVORY = Color3.fromRGB(240, 232, 212)
SelectionMarks.SLATE = Color3.fromRGB(28, 34, 38)
SelectionMarks.RUST = Color3.fromRGB(176, 84, 48)
SelectionMarks.Y = 0.34 -- over the lanes (0.16) and the owner rings
SelectionMarks.ARCS = 8 -- selected: segments round the ring
SelectionMarks.ARC_FILL = 0.62 -- how much of each eighth is line (the rest a gap)
SelectionMarks.DOTS = 16 -- the destination ring's dots
SelectionMarks.ZIGS = 18 -- the contested ring's zigzag teeth

local folder: Folder? = nil
local radiusOf: (string) -> number = function()
	return 14
end
local selected: string? = nil
local targets: { string } = {}
local hover: string? = nil
local widthNow = 1
local hoverConn: RBXScriptConnection? = nil

function SelectionMarks.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevSelectionV3") == true
end

-- line width (studs) for a camera distance: about 2.5 px on a phone at any zoom
function SelectionMarks.width(d: number): number
	return math.clamp(d / 260, 0.35, 2.6)
end

local function root(): Folder
	local f = folder
	if f and f.Parent then
		return f
	end
	local nf = Instance.new("Folder")
	nf.Name = "ClientSelection"
	nf.Parent = Workspace
	folder = nf
	return nf
end

local function bar(name: string, parent: Instance, len: number, width: number, colour: Color3, cf: CFrame, h: number?)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Material = Enum.Material.SmoothPlastic
	p.Color = colour
	p.Size = Vector3.new(len, h or 0.12, width)
	p.CFrame = cf
	p.Parent = parent
	return p
end

-- a point of a circle round an island, facing along the circle (X = along, Z = outward)
local function onCircle(cx: number, cz: number, r: number, a: number, y: number): CFrame
	local pos = Vector3.new(cx + math.cos(a) * r, y, cz + math.sin(a) * r)
	local tangent = Vector3.new(-math.sin(a), 0, math.cos(a))
	return CFrame.lookAt(pos, pos + tangent) * CFrame.Angles(0, math.rad(90), 0)
end

-- an arc made of short straight pieces (so it bends with the circle)
local function arc(parent: Instance, cx: number, cz: number, r: number, a0: number, a1: number, w: number, colour: Color3, y: number, h: number?)
	local pieces = math.max(2, math.ceil((a1 - a0) * r / 5))
	local step = (a1 - a0) / pieces
	for i = 0, pieces - 1 do
		local a = a0 + step * (i + 0.5)
		bar("Arc", parent, 2 * r * math.sin(step / 2) + w * 0.4, w, colour, onCircle(cx, cz, r, a, y), h)
	end
end

local function drawSelected(parent: Instance, id: string, w: number, grow: number)
	local info = Map.get(id) :: Map.Island
	local r = radiusOf(id) + 2.5 + w + grow
	local n = SelectionMarks.ARCS
	local span = 2 * math.pi / n
	for i = 0, n - 1 do
		local a0 = span * i + span * (1 - SelectionMarks.ARC_FILL) / 2 + math.pi / 8
		local a1 = a0 + span * SelectionMarks.ARC_FILL
		-- the slate edge first (wider, just under), then the ivory line on top
		arc(parent, info.x, info.z, r, a0 - 0.02, a1 + 0.02, w * 1.9, SelectionMarks.SLATE, SelectionMarks.Y, 0.1)
		arc(parent, info.x, info.z, r, a0, a1, w, SelectionMarks.IVORY, SelectionMarks.Y + 0.04, 0.12)
	end
end

local function drawTarget(parent: Instance, id: string, w: number)
	local info = Map.get(id) :: Map.Island
	local r = radiusOf(id) + 2 + w
	for i = 0, SelectionMarks.DOTS - 1 do
		local a = 2 * math.pi * i / SelectionMarks.DOTS
		local cf = onCircle(info.x, info.z, r, a, SelectionMarks.Y)
		bar("Edge", parent, w * 1.7, w * 1.7, SelectionMarks.SLATE, cf, 0.1)
		bar("Dot", parent, w * 1.05, w * 1.05, SelectionMarks.IVORY, cf + Vector3.new(0, 0.04, 0), 0.12)
	end
end

local function drawHover(parent: Instance, id: string, w: number)
	local info = Map.get(id) :: Map.Island
	local r = radiusOf(id) + 2 + w
	for i = 0, 3 do
		local a = math.pi / 2 * i + math.pi / 4
		local pos = Vector3.new(info.x + math.cos(a) * (r + 1.5), SelectionMarks.Y, info.z + math.sin(a) * (r + 1.5))
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		local cf = CFrame.lookAt(pos, pos + out) * CFrame.Angles(0, math.rad(90), 0)
		bar("TickEdge", parent, 4 + w, w * 1.9, SelectionMarks.SLATE, cf, 0.1)
		bar("Tick", parent, 3.4 + w * 0.5, w, SelectionMarks.IVORY, cf + Vector3.new(0, 0.04, 0), 0.12)
	end
end

local function drawContested(parent: Instance, id: string, w: number)
	local info = Map.get(id) :: Map.Island
	local r = radiusOf(id) + 1.2
	local n = SelectionMarks.ZIGS * 2
	local amp = 1.2 + w
	local prev: Vector3? = nil
	for i = 0, n do
		local a = 2 * math.pi * i / n
		local rr = r + (if i % 2 == 0 then amp else 0)
		local pt = Vector3.new(info.x + math.cos(a) * rr, SelectionMarks.Y - 0.02, info.z + math.sin(a) * rr)
		if prev then
			local mid = (prev + pt) / 2
			local len = (pt - prev).Magnitude
			local cf = CFrame.lookAt(mid, pt) * CFrame.Angles(0, math.rad(90), 0)
			bar("Zig", parent, len + w * 0.5, w * 0.9, if i % 4 < 2 then SelectionMarks.RUST else SelectionMarks.IVORY, cf, 0.1)
		end
		prev = pt
	end
end

-- islands where moves bounced in the last Tide (the server's events); never anything the board doesn't show
function SelectionMarks.contested(events: { any }): { string }
	local seen, list = {}, {}
	for _, e in events do
		if e.kind == "bounce" and type(e.to) == "string" and not seen[e.to] then
			seen[e.to] = true
			table.insert(list, e.to)
		end
	end
	table.sort(list)
	return list
end

-- Q28: the server sends the Tide's events only during the Tide and the Report; the next order phase arrives with none.
-- The contested marks must stay while the player plans that turn (found with the viscontest scenario: the zigzag
-- vanished at turn 2's orders), so the last Tide's list is kept until the next Tide's events replace it, in the same
-- match and turn only.
export type Memory = { match: number, turn: number, list: { string } }
function SelectionMarks.remember(mem: Memory?, match: number, turn: number, events: { any }): ({ string }, Memory?)
	if #events > 0 then
		local list = SelectionMarks.contested(events)
		return list, { match = match, turn = turn, list = list }
	end
	if mem and mem.match == match and mem.turn == turn then
		return mem.list, mem
	end
	return {}, nil
end

local contestedNow: { string } = {}
local memory: Memory? = nil

local settle = 0 -- 1 right after a new selection, eases to 0
local settleId = 0

local function redraw()
	local f = root()
	f:ClearAllChildren()
	if not SelectionMarks.enabled() then
		return
	end
	local w = widthNow
	for _, id in contestedNow do
		drawContested(f, id, w)
	end
	for _, id in targets do
		if id ~= selected then
			drawTarget(f, id, w)
		end
	end
	if hover and hover ~= selected then
		drawHover(f, hover, w)
	end
	if selected then
		drawSelected(f, selected, w, settle * 3)
	end
end

function SelectionMarks.show(island: string?, sailTo: { string }?)
	local changed = island ~= selected
	selected = island
	targets = sailTo or {}
	if changed and island then
		-- the settle: the arcs start 3 studs out and close in, in three steps over 0.15 s, once (three redraws only)
		settleId += 1
		local id = settleId
		settle = 1
		for i, v in { 0.45, 0.15, 0 } do
			task.delay(0.05 * i, function()
				if id == settleId then
					settle = v
					redraw()
				end
			end)
		end
	end
	redraw()
end

function SelectionMarks.setHover(island: string?)
	if island ~= hover then
		hover = island
		redraw()
	end
end

-- `ringRadius(id)` = the owner ring's radius (IslandArt / BoardView sizes); `pick(screenPos)` = the island under a point
function SelectionMarks.init(ringRadius: (string) -> number, pick: (Vector2) -> string?)
	radiusOf = ringRadius
	local acc = 0
	local lastEvents: any = nil
	local lastTurn = -1
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc < 0.25 or not SelectionMarks.enabled() then
			return
		end
		acc = 0
		local turn = if MatchState.board then MatchState.board.turn else 0
		if MatchState.events ~= lastEvents or turn ~= lastTurn then -- a new Tide or turn: the contested marks may change
			lastEvents, lastTurn = MatchState.events, turn
			contestedNow, memory = SelectionMarks.remember(memory, MatchState.match or 0, turn, MatchState.events or {})
			redraw()
		end
		local w = SelectionMarks.width(if StrategyCamera.isActive() then StrategyCamera.distance() else 600)
		if math.abs(w - widthNow) > widthNow * 0.12 then
			widthNow = w
			redraw()
		end
	end)
	-- hover: a mouse only (touch has no hover), checked at most 10 times a second
	local last = 0
	hoverConn = UserInputService.InputChanged:Connect(function(input)
		if input.UserInputType ~= Enum.UserInputType.MouseMovement or not SelectionMarks.enabled() then
			return
		end
		if not StrategyCamera.isActive() then
			SelectionMarks.setHover(nil)
			return
		end
		local now = os.clock()
		if now - last < 0.1 then
			return
		end
		last = now
		SelectionMarks.setHover(pick(Vector2.new(input.Position.X, input.Position.Y)))
	end)
	Workspace:GetAttributeChangedSignal("DevSelectionV3"):Connect(redraw)
	Players.LocalPlayer.AncestryChanged:Connect(function()
		if hoverConn then
			hoverConn:Disconnect()
		end
	end)
end

return SelectionMarks

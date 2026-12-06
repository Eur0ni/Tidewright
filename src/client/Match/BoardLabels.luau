--!strict
-- Island names by zoom (Q24 item 8; development switch DevLabelsV2 = true, TestBuild.devSwitches). Off: every name on.
-- The 21 always-on-top names (tools/BuildWorld "Label", 120 x 18 px) covered each other and sat under the HUD on a
-- phone at full zoom. Now, four times a second while names are shown (BoardView.showLabels):
--   full zoom (380+ studs)   the selected island, where it may sail, and the six home harbors (yours first)
--   regional (160-380)       those, then the great islands, then the coves
--   close (under 160)        every name on screen
-- in that order of importance, a name is drawn only if its box clears every name already drawn and every HUD panel
-- (each visible panel of the match HUD's screen guis, measured on screen). Nothing is removed from the game: a hidden
-- name comes back when you zoom in, pan, or choose that island.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local MatchState = require(script.Parent.MatchState)
local StrategyCamera = require(script.Parent.StrategyCamera)
local TestBuild = require(script.Parent.Parent.TestBuild)

local BoardLabels = {}

BoardLabels.FULL_AT = 380
BoardLabels.CLOSE_AT = 160
BoardLabels.PAD = 4 -- pixels kept between two names
BoardLabels.IGNORE_GUIS = { CameraOverview = true, TestBuildTag = true, Freecam = true }
BoardLabels.SIGN_FOLDERS = { "ClientHarborMarker", "ClientForts" }

type Box = { x: number, y: number, w: number, h: number }

local allowed = false
local selected: string? = nil
local targets: { string } = {}
local labels: { [string]: BillboardGui } = {}
local shownCount = 0

function BoardLabels.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevLabelsV2") == true
end

-- importance of an island's name (bigger first); nil = not shown at this zoom
function BoardLabels.rank(id: string, kind: string, seat: number?, d: number, sel: string?, sailTo: { string }, me: number): number?
	if id == sel then
		return 100
	end
	if table.find(sailTo, id) then
		return 90
	end
	if kind == "home" then
		return if seat == me then 80 else 70
	end
	if d >= BoardLabels.FULL_AT then
		return nil
	end
	if kind == "great" then
		return 50
	end
	if kind == "cove" then
		return 40
	end
	if d >= BoardLabels.CLOSE_AT then
		return nil
	end
	return 30 -- reefs, close in
end

local function overlaps(a: Box, b: Box, pad: number): boolean
	return a.x < b.x + b.w + pad and b.x < a.x + a.w + pad and a.y < b.y + b.h + pad and b.y < a.y + a.h + pad
end

-- greedy: highest rank first, keep a box only if it clears the kept ones and the HUD (pure, for the tests)
function BoardLabels.pick(cands: { { id: string, rank: number, box: Box } }, hud: { Box }, pad: number): { [string]: boolean }
	table.sort(cands, function(a, b)
		if a.rank ~= b.rank then
			return a.rank > b.rank
		end
		return a.id < b.id
	end)
	local kept: { Box } = {}
	local out = {}
	for _, c in cands do
		local ok = true
		for _, h in hud do
			if overlaps(c.box, h, 0) then
				ok = false
				break
			end
		end
		if ok then
			for _, k in kept do
				if overlaps(c.box, k, pad) then
					ok = false
					break
				end
			end
		end
		if ok then
			table.insert(kept, c.box)
			out[c.id] = true
		end
	end
	return out
end

local function findLabels()
	table.clear(labels)
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	if not list then
		return
	end
	for _, model in list:GetChildren() do
		local id = model:GetAttribute("IslandId")
		if type(id) == "string" then
			local g = model:FindFirstChild("Label", true)
			if g and g:IsA("BillboardGui") then
				labels[id] = g
			end
		end
	end
end

-- the HUD panels on screen (viewport pixels, top bar included): every visible panel two levels into each match gui
local function hudBoxes(): { Box }
	local out: { Box } = {}
	local gui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	if not gui then
		return out
	end
	local vp = Workspace.CurrentCamera.ViewportSize
	local function add(o: Instance, depth: number, inset: number)
		if not o:IsA("GuiObject") then
			for _, c in o:GetChildren() do
				add(c, depth + 1, inset)
			end
			return
		end
		if not o.Visible then
			return
		end
		local size, pos = o.AbsoluteSize, o.AbsolutePosition
		local area = size.X * size.Y
		local solid = (o.BackgroundTransparency < 0.95) or (o:IsA("ImageLabel") and o.ImageTransparency < 0.95)
			or (o:IsA("ImageButton") and o.ImageTransparency < 0.95) or o:IsA("TextButton")
		if area > 0 and area < vp.X * vp.Y * 0.5 and solid then
			table.insert(out, { x = pos.X, y = pos.Y + inset, w = size.X, h = size.Y })
			return
		end
		if depth < 3 then
			for _, c in o:GetChildren() do
				add(c, depth + 1, inset)
			end
		end
	end
	-- signs on the board drawn over everything: the "Your harbor" sign (Match/HarborMarker) and the fort badges
	for _, name in BoardLabels.SIGN_FOLDERS do
		local f = Workspace:FindFirstChild(name)
		if f then
			for _, b in f:GetDescendants() do
				if b:IsA("BillboardGui") and b.Enabled and b.Name ~= "Label" then
					-- where it is drawn: centred on its part (plus its offset), its pixel size
					local part = b.Adornee or b.Parent
					if part and part:IsA("BasePart") and b.Size.X.Offset > 0 then
						local p, on = Workspace.CurrentCamera:WorldToViewportPoint(part.Position + b.StudsOffsetWorldSpace)
						if on then
							local w, h = b.Size.X.Offset, b.Size.Y.Offset
							table.insert(out, { x = p.X - w / 2, y = p.Y - h / 2, w = w, h = h })
						end
					end
				end
			end
		end
	end
	for _, sg in gui:GetChildren() do
		if sg:IsA("ScreenGui") and sg.Enabled and not BoardLabels.IGNORE_GUIS[sg.Name] then
			local inset = if sg.IgnoreGuiInset then 0 else sg.AbsolutePosition.Y
			for _, c in sg:GetChildren() do
				add(c, 1, inset)
			end
		end
	end
	return out
end

local function update()
	if not allowed or not BoardLabels.enabled() then
		return
	end
	-- islands stream in after the match starts (Studio Play, 6 Dec: 5 of 21 at first): look again until all are here
	local have = 0
	for _ in labels do
		have += 1
	end
	if have < #Map.ISLANDS then
		findLabels()
	end
	local camera = Workspace.CurrentCamera
	local d = if StrategyCamera.isActive() then StrategyCamera.distance() else 600
	local cands = {}
	for id, g in labels do
		local info = Map.get(id)
		local adornee = g.Parent
		if info and adornee and adornee:IsA("BasePart") then
			local r = BoardLabels.rank(id, info.kind, (info :: any).seat, d, selected, targets, MatchState.mySeat)
			if r then
				local p, onScreen = camera:WorldToViewportPoint(adornee.Position + g.StudsOffsetWorldSpace)
				if onScreen then
					-- the words' own width (the box is 120 px; most names are much shorter), so more names fit on a phone
					local w, h = g.Size.X.Offset, g.Size.Y.Offset
					local text = g:FindFirstChildWhichIsA("TextLabel")
					if text and text.TextBounds.X > 4 then
						w = math.min(w, text.TextBounds.X + 6)
					end
					table.insert(cands, { id = id, rank = r, box = { x = p.X - w / 2, y = p.Y - h / 2, w = w, h = h } })
				end
			end
		end
	end
	local keep = BoardLabels.pick(cands, hudBoxes(), BoardLabels.PAD)
	shownCount = 0
	for id, g in labels do
		local on = keep[id] == true
		g.Enabled = on
		if on then
			shownCount += 1
		end
	end
end

-- BoardView: names are on (a match) or off (the harbor)
function BoardLabels.setAllowed(on: boolean)
	allowed = on
	if on then
		findLabels()
		update()
	end
end

-- BoardView.select: the chosen island and where its ship may sail always get their names first
function BoardLabels.setFocus(island: string?, sailTo: { string }?)
	selected = island
	targets = sailTo or {}
	update()
end

function BoardLabels.shown(): number
	return shownCount
end

function BoardLabels.init()
	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc >= 0.25 then
			acc = 0
			update()
		end
	end)
	Workspace:GetAttributeChangedSignal("DevLabelsV2"):Connect(function()
		if not BoardLabels.enabled() then
			for _, g in labels do
				g.Enabled = allowed
			end
		end
		update()
	end)
end

return BoardLabels

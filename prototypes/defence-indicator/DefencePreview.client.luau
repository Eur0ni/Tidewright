--!strict
-- PROTOTYPE ONLY (Q22 item 3, reef fort): a small defence indicator for an island whose fort is defending. Not in src/:
-- it waits for Jakub's "put it in". Shown in Studio Play as a temporary LocalScript in StarterPlayerScripts (README).
--
-- The rule it shows (Rules fortDef, Balance.FORT_DEFENCE = 1, FORT_EMPTY_DEFENDS = false): a fort adds +1 against
-- every move into the island by another captain, but only while one of the owner's ships started the turn there.
--   active = fort + the owner's ship there -> "+1"
--   idle   = fort, the owner's ship away   -> no badge on the board; in the island panel a grey "+0"
-- Two pieces, both small:
--   1. On the board: a wood-and-brass tag (tower icon, "+1") over the fort, a fixed 44 x 24 px at every zoom (the fort
--      itself is a few pixels at 600 studs). Only active forts get one.
--   2. In the island panel: the same tag at the right of the title, for every fort (+1 brass edge, or +0 grey).
-- Appearing: the tag grows from 60 % with a small overshoot in 0.2 s; going: it fades out in 0.15 s.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local client = Players.LocalPlayer:WaitForChild("PlayerScripts"):WaitForChild("Client")
local MatchState = require(client:WaitForChild("Match"):WaitForChild("MatchState"))
local Orders = require(client.Match:WaitForChild("Orders"))
local Style = require(client:WaitForChild("Ui"):WaitForChild("Style"))
local Icons = require(client.Ui:WaitForChild("Icons"))
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

local W, H = 44, 24

-- Demo hooks for the screenshots (Workspace attributes set by the playtest script): DefenceDemoIdle = an island id
-- shown as an idle fort (the scenario has no fort without its ship); DefenceDemoSelect = an island id to select.
local function fortState(board: any, id: string): string?
	if Workspace:GetAttribute("DefenceDemoIdle") == id and (board.owners[id] or 0) > 0 then
		return "idle"
	end
	if not board.forts[id] then
		return nil
	end
	local owner = board.owners[id] or 0
	if owner == 0 then
		return nil
	end
	if Balance.FORT_EMPTY_DEFENDS then
		return "active"
	end
	for _, s in board.ships do
		if s.at == id and s.owner == owner then
			return "active"
		end
	end
	return "idle"
end

-- the tag: a wood plate with a darker lip under it (the UI's depth recipe), the tower icon, "+1"
local function tag(active: boolean): Frame
	local holder = Instance.new("Frame")
	holder.Name = "DefenceTag"
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(W, H + 3)
	local lip = Instance.new("Frame")
	lip.Name = "Lip"
	lip.BackgroundColor3 = if active then Style.WOOD_DARK else Style.darker(Style.LOCKED)
	lip.BorderSizePixel = 0
	lip.Size = UDim2.fromOffset(W, H)
	lip.Position = UDim2.fromOffset(0, 3)
	Style.corner(lip, 6)
	lip.Parent = holder
	local face = Instance.new("Frame")
	face.Name = "Face"
	face.BackgroundColor3 = if active then Style.WOOD else Style.LOCKED
	face.BorderSizePixel = 0
	face.Size = UDim2.fromOffset(W, H)
	Style.corner(face, 6)
	Style.stroke(face, if active then Style.BRASS else Style.darker(Style.LOCKED), 1.5)
	face.Parent = holder
	local icon = Icons.make("tower", 20)
	icon.Position = UDim2.fromOffset(3, 2)
	icon.Parent = face
	local n = Style.label("N", if active then `+{Balance.FORT_DEFENCE}` else "+0", 16, if active then Style.PARCHMENT else Color3.fromRGB(218, 214, 206))
	n.FontFace = Style.FONT_HEAVY
	n.TextXAlignment = Enum.TextXAlignment.Center
	n.Size = UDim2.fromOffset(20, H)
	n.Position = UDim2.fromOffset(22, 0)
	n.Parent = face
	return holder
end

local function pop(f: Frame)
	local scale = Instance.new("UIScale")
	scale.Scale = 0.6
	scale.Parent = f
	TweenService:Create(scale, TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

-- 1. the board tags
local folder = Instance.new("Folder")
folder.Name = "DefenceTags"
folder.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
local shown: { [string]: BillboardGui } = {}

local function fortTop(id: string): Vector3
	local art = ReplicatedStorage:FindFirstChild("Assets") and ReplicatedStorage.Assets:FindFirstChild("BoardArt")
	local island = art and art:FindFirstChild(id)
	local lod = island and island:FindFirstChild("LOD1")
	local fort = lod and lod:FindFirstChild("Fort")
	if fort and fort:IsA("Model") then
		local cf, size = fort:GetBoundingBox()
		return cf.Position + Vector3.new(0, size.Y / 2, 0)
	end
	local info = Map.get(id) :: any
	return Vector3.new(info.x, 6, info.z)
end

local function refreshBoard()
	local board = MatchState.board
	for id, gui in shown do
		if not board or fortState(board, id) ~= "active" then
			gui:Destroy()
			shown[id] = nil
		end
	end
	if not board then
		return
	end
	for _, island in Map.ISLANDS do
		if fortState(board, island.id) == "active" and not shown[island.id] then
			local anchor = Instance.new("Part")
			anchor.Name = "DefenceTagAnchor_" .. island.id
			anchor.Anchored = true
			anchor.CanCollide = false
			anchor.CanQuery = false
			anchor.CanTouch = false
			anchor.Transparency = 1
			anchor.Size = Vector3.one * 0.2
			anchor.Position = fortTop(island.id) + Vector3.new(0, 2.5, 0)
			anchor.Parent = Workspace
			local gui = Instance.new("BillboardGui")
			gui.Name = island.id
			gui.Size = UDim2.fromOffset(W, H + 3)
			gui.AlwaysOnTop = true
			gui.LightInfluence = 0
			gui.ResetOnSpawn = false
			gui.Adornee = anchor
			local t = tag(true)
			t.Parent = gui
			pop(t)
			gui.Parent = folder
			anchor.Destroying:Connect(function()
				gui:Destroy()
			end)
			gui.Destroying:Connect(function()
				anchor:Destroy()
			end)
			shown[island.id] = gui
		end
	end
end

-- 2. the island panel tag (next to the title)
local panelTag: Frame? = nil
local function findTitle(): TextLabel?
	for _, d in Players.LocalPlayer.PlayerGui:GetDescendants() do
		if d:IsA("TextLabel") and d.Name == "Title" and d.RichText and d.Visible and string.find(d.Text, "·", 1, true) then
			return d
		end
	end
	return nil
end
local function refreshPanel()
	if panelTag then
		panelTag:Destroy()
		panelTag = nil
	end
	local board = MatchState.board
	local id = Orders.selected
	if not board or not id then
		return
	end
	local state = fortState(board, id)
	local title = findTitle()
	if not state or not title then
		return
	end
	local t = tag(state == "active")
	t.AnchorPoint = Vector2.new(1, 0.5)
	t.Position = UDim2.new(1, -6, 0.5, -1)
	t.Parent = title
	pop(t)
	panelTag = t
end

MatchState.onChanged(function()
	refreshBoard()
	task.defer(refreshPanel)
end)
Orders.onChanged(function()
	task.defer(refreshPanel)
end)
Workspace:GetAttributeChangedSignal("DefenceDemoSelect"):Connect(function()
	local id = Workspace:GetAttribute("DefenceDemoSelect")
	Orders.select(if type(id) == "string" then id else nil)
	task.defer(refreshPanel)
end)
refreshBoard()

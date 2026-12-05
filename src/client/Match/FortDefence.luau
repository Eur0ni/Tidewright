--!strict
-- The fort defence badge (prototypes/defence-indicator, approved for the development build in the owners' brief of
-- 5 Dec 2026, "Q23" item 6): a small wood-and-brass tag, the tower icon and "+1", over every fort that defends this
-- turn, and the same tag beside the island panel's title. Development switch: TestBuild.devSwitches() and the
-- Workspace attribute DevFortDefence = true (removing it takes every tag away at once).
--
-- The rule is the game's own (Rules.resolve fortDef; Balance.FORT_DEFENCE, Balance.FORT_EMPTY_DEFENDS), read from the
-- board this client already has; nothing here changes it:
--   active  = the island has a fort and an owner, and (FORT_EMPTY_DEFENDS, or one of the owner's ships is on the
--             island). fortDef reads the start of the Tide; in the Orders and Report phases the board IS the start of
--             the coming Tide, so the tag is exactly what the next Tide will use. The +1 counts against every move
--             into the island by another captain, also on the turn the owner's ship sails out.
--   idle    = a fort, but none of the owner's ships there: no board tag; the panel shows a grey "+0".
--   unknown = a fog turn and the island out of this seat's sight (View.luau: other captains' ships show only on or
--             next to my own islands): no board tag (it would tell whether a hidden ship is there); the panel shows a
--             grey "+1?".
-- Board tags show in the Orders and Report phases only (not while the Tide moves the ships).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local MatchState = require(script.Parent.MatchState)
local TestBuild = require(script.Parent.Parent.TestBuild)
local Style = require(script.Parent.Parent.Ui.Style)
local Icons = require(script.Parent.Parent.Ui.Icons)

local FortDefence = {}

local W, H = 44, 24
local SWITCH = "DevFortDefence"

export type State = "active" | "idle" | "unknown"

function FortDefence.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute(SWITCH) == true
end

-- Can this seat see other captains' ships on `id` this turn? (View.luau: always on clear turns; in fog, only on or next
-- to its own islands.)
local function inSight(board: any, id: string): boolean
	if not MatchState.fog then
		return true
	end
	local me = MatchState.mySeat
	if me == 0 then
		return false
	end
	if board.owners[id] == me then
		return true
	end
	for _, n in Map.neighbours(id) do
		if board.owners[n] == me then
			return true
		end
	end
	return false
end

-- The defence state of island `id` on `board`, or nil when it has no fort (or nobody owns it).
function FortDefence.state(board: any, id: string): State?
	if not board or not board.forts[id] then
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
	if owner ~= MatchState.mySeat and not inSight(board, id) then
		return "unknown"
	end
	return "idle"
end

-- The tag: a wood plate on a darker lip (the UI's depth recipe), the tower icon and the number.
function FortDefence.tag(state: State): Frame
	local active = state == "active"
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
	local text = if active then `+{Balance.FORT_DEFENCE}` elseif state == "unknown" then `+{Balance.FORT_DEFENCE}?` else "+0"
	local n = Style.label("N", text, if state == "unknown" then 14 else 16, if active then Style.PARCHMENT else Color3.fromRGB(218, 214, 206))
	n.FontFace = Style.FONT_HEAVY
	n.TextXAlignment = Enum.TextXAlignment.Center
	n.Size = UDim2.fromOffset(21, H)
	n.Position = UDim2.fromOffset(22, 0)
	n.Parent = face
	return holder
end

local function pop(f: GuiObject, to: number)
	local scale = f:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
	scale.Scale = to * 0.6
	scale.Parent = f
	TweenService:Create(scale, TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = to }):Play()
end

-- where a fort's tag floats: over the fort this client draws (the art island's current LOD, else today's tower)
local function fortTop(id: string): Vector3
	local function top(m: Instance?): Vector3?
		if m and m:IsA("Model") and m:IsDescendantOf(Workspace) then
			local cf, size = m:GetBoundingBox()
			return cf.Position + Vector3.new(0, size.Y / 2, 0)
		end
		return nil
	end
	local art = Workspace:FindFirstChild("ClientIslandArt")
	local island = art and art:FindFirstChild(id)
	if island then
		for _, lod in island:GetChildren() do
			local at = top(lod:FindFirstChild("Fort"))
			if at then
				return at
			end
		end
	end
	local towers = Workspace:FindFirstChild("ClientForts")
	local at = top(towers and towers:FindFirstChild(id))
	if at then
		return at
	end
	local info = Map.get(id) :: any
	return Vector3.new(info.x, 6, info.z)
end

local gui: Folder? = nil
local shown: { [string]: BillboardGui } = {}

local function clearBoard()
	for id, b in shown do
		b:Destroy()
		shown[id] = nil
	end
end

function FortDefence.refresh()
	local board = MatchState.board
	local showPhase = MatchState.phase == "orders" or MatchState.phase == "report"
	if not FortDefence.enabled() or not board or not showPhase then
		clearBoard()
		return
	end
	for id, b in shown do
		if FortDefence.state(board, id) ~= "active" then
			b:Destroy()
			shown[id] = nil
		end
	end
	for _, island in Map.ISLANDS do
		if not shown[island.id] and FortDefence.state(board, island.id) == "active" then
			local anchor = Instance.new("Attachment")
			anchor.Name = "DefenceTag_" .. island.id
			anchor.WorldPosition = fortTop(island.id) + Vector3.new(0, 2.5, 0)
			anchor.Parent = Workspace.Terrain
			local b = Instance.new("BillboardGui")
			b.Name = island.id
			b.Size = UDim2.fromOffset(W, H + 3)
			b.AlwaysOnTop = true
			b.LightInfluence = 0
			b.ResetOnSpawn = false
			b.Adornee = anchor
			local t = FortDefence.tag("active")
			t.Parent = b
			pop(t, 1)
			b.Parent = gui
			b.Destroying:Connect(function()
				anchor:Destroy()
			end)
			shown[island.id] = b
		end
	end
end

-- The island panel: the tag at the right end of the panel's title (MatchHud.refreshPanel calls this every refresh).
-- `scale` lets the HUD size it with the panel (1.3 on a PC screen, 1 on phones).
function FortDefence.panel(title: TextLabel, island: string?, scale: number)
	local old = title:FindFirstChild("DefenceTag")
	local board = MatchState.board
	local state = if FortDefence.enabled() and island and board then FortDefence.state(board, island) else nil
	if old and old:GetAttribute("For") == `{island}:{state}:{scale}` then
		return
	end
	if old then
		old:Destroy()
	end
	if not state then
		return
	end
	local t = FortDefence.tag(state)
	t:SetAttribute("For", `{island}:{state}:{scale}`)
	t.AnchorPoint = Vector2.new(1, 0.5)
	t.Position = UDim2.new(1, -4, 0.5, -1)
	t.Parent = title
	pop(t, scale)
end

function FortDefence.init()
	local f = Instance.new("Folder")
	f.Name = "DefenceTags"
	f.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = f
	MatchState.onChanged(function()
		FortDefence.refresh()
	end)
	Workspace:GetAttributeChangedSignal(SWITCH):Connect(FortDefence.refresh)
	-- the art islands can switch on later and move the forts: place the tags again
	Workspace:GetAttributeChangedSignal("DevIslandArt"):Connect(function()
		task.delay(1, function()
			clearBoard()
			FortDefence.refresh()
		end)
	end)
	FortDefence.refresh()
end

return FortDefence

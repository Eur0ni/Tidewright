--!strict
-- PROTOTYPE ONLY (Q23 item 4): a quieter island selection for the board. Not in src/: it waits for the owners' answer.
-- Shown in Studio Play as a temporary LocalScript in StarterPlayerScripts (README). While it runs, today's selection
-- (the gold filled disc, Workspace.ClientShips.Selection) and target discs (Workspace.ClientTargets) are hidden on this
-- screen only (LocalTransparencyModifier); nothing in the game's code or rules changes.
--
-- The states, from quiet to strong (the ownership ring itself, approved in Q20, stays as it is):
--   owned / free  the ownership ring (owner's colour / pale stone)              unchanged
--   target        where the selected ship can sail: one fine ivory line just outside the ring, half see-through
--   hover         (mouse only) the same fine line, a little stronger
--   selected      a crisp pair of lines just outside the ring: ivory inside, dark slate outside (it reads on light and
--                 dark water and next to every seat colour, also the white and yellow seats), breathing slowly
--                 (see-through 0 <-> 0.3 every 2.4 s) so it is found at a glance on a phone
--   contested     (no such state in the game today; a proposal for the Tide) a short-dash ring in rust, outside the
--                 ownership ring: Workspace attribute SelectionDemoContested = "<island id>" shows it
-- Nothing is filled: the island, its buildings, fort and coast stay fully visible.
-- Lines are the uploaded unit rings (Assets.BoardDress.Torus_thin / Torus_fine) when present, else thin parts.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local client = Players.LocalPlayer:WaitForChild("PlayerScripts"):WaitForChild("Client")
local Orders = require(client:WaitForChild("Match"):WaitForChild("Orders")) :: any
local ArtBerths = require(client.Match:WaitForChild("ArtBerths")) :: any
local Map = require(ReplicatedStorage.Shared.Config.Map)

local IVORY = Color3.fromRGB(239, 230, 207)
local SLATE = Color3.fromRGB(30, 40, 44)
local RUST = Color3.fromRGB(176, 84, 52)
local Y = 0.55 -- over the ownership ring's top (0.25 + 0.7 tube)

local folder = Instance.new("Folder")
folder.Name = "ClientSelectionV2"
folder.Parent = Workspace

local function template(name: string): MeshPart?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	local d = a and a:FindFirstChild("BoardDress")
	local m = d and d:FindFirstChild(name)
	return if m and m:IsA("MeshPart") then m else nil
end

local function ringRadius(id: string): number
	local ok, isl = pcall(ArtBerths.island, id)
	if ok and isl then
		return isl.ring
	end
	local SIZE = { home = 22, great = 19, cove = 14, reef = 13 }
	return SIZE[(Map.get(id) :: any).kind] * 1.12 + 3
end

-- one ring line of radius r and line width w (studs) round island `id`
local function line(id: string, r: number, w: number, colour: Color3, alpha: number, dashed: boolean?): Instance
	local info = Map.get(id) :: any
	local centre = Vector3.new(info.x, Y, info.z)
	local model = Instance.new("Model")
	model.Name = id
	-- the unit rings scale as a whole: their line width is (tube / 10) x the radius; pick the closer one
	local fine = template(if (w / 2) / r * 10 < 0.095 then "Torus_fine" else "Torus_thin")
	if fine and not dashed then
		local p = fine:Clone()
		local d = r * 2
		p.Size = Vector3.new(d + w, w, d + w)
		p.CFrame = CFrame.new(centre)
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.SmoothPlastic
		p.Color = colour
		p.Transparency = alpha
		p.Parent = model
	else
		local n = 56
		for k = 0, n - 1 do
			if not dashed or k % 2 == 0 then
				local a = (k + 0.5) / n * 2 * math.pi
				local at = centre + Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)
				local seg = Instance.new("Part")
				seg.Anchored = true
				seg.CanCollide = false
				seg.CanQuery = false
				seg.CanTouch = false
				seg.CastShadow = false
				seg.Material = Enum.Material.SmoothPlastic
				seg.Size = Vector3.new(w, w * 0.6, 2 * math.pi * r / n * (if dashed then 0.9 else 1.04))
				seg.CFrame = CFrame.lookAt(at, at + Vector3.new(-math.sin(a), 0, math.cos(a)))
				seg.Color = colour
				seg.Transparency = alpha
				seg.Parent = model
			end
		end
	end
	model.Parent = folder
	return model
end

local selected: { Instance } = {}
local targets: { Instance } = {}
local hover: Instance? = nil
local hoverId: string? = nil
local contested: Instance? = nil
local selectedInner: Instance? = nil

local function clear(list: { Instance })
	for _, m in list do
		m:Destroy()
	end
	table.clear(list)
end

local function hideOld()
	local ships = Workspace:FindFirstChild("ClientShips")
	local sel = ships and ships:FindFirstChild("Selection")
	if sel and sel:IsA("BasePart") then
		sel.LocalTransparencyModifier = 1
	end
	local t = Workspace:FindFirstChild("ClientTargets")
	if t then
		for _, p in t:GetChildren() do
			if p:IsA("BasePart") then
				p.LocalTransparencyModifier = 1
			end
		end
	end
end

local function refresh()
	clear(selected)
	clear(targets)
	selectedInner = nil
	local id = Orders.selected
	if id then
		local r = ringRadius(id)
		selectedInner = line(id, r + 1.5, 0.42, IVORY, 0)
		table.insert(selected, selectedInner :: Instance)
		table.insert(selected, line(id, r + 2.15, 0.3, SLATE, 0.25))
	end
	local t = Workspace:FindFirstChild("ClientTargets")
	if t then
		for _, p in t:GetChildren() do
			if p.Name ~= id then
				table.insert(targets, line(p.Name, ringRadius(p.Name) + 1.3, 0.26, IVORY, 0.45))
			end
		end
	end
	hideOld()
end

local function setHover(id: string?)
	if id == hoverId then
		return
	end
	hoverId = id
	if hover then
		hover:Destroy()
		hover = nil
	end
	if id and id ~= Orders.selected then
		hover = line(id, ringRadius(id) + 1.5, 0.3, IVORY, 0.25)
	end
end

local function islandAt(screen: Vector2): string?
	local cam = Workspace.CurrentCamera
	local ray = cam:ViewportPointToRay(screen.X, screen.Y)
	local params = RaycastParams.new()
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	if not list then
		return nil
	end
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { list }
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * 2000, params)
	local inst = hit and hit.Instance
	while inst and inst.Parent ~= list do
		inst = inst.Parent
	end
	return if inst then inst.Name else nil
end

Orders.onChanged(function()
	task.defer(refresh)
end)
Workspace:GetAttributeChangedSignal("SelectionDemoContested"):Connect(function()
	if contested then
		contested:Destroy()
		contested = nil
	end
	local id = Workspace:GetAttribute("SelectionDemoContested")
	if type(id) == "string" and id ~= "" then
		contested = line(id, ringRadius(id) + 1.5, 0.45, RUST, 0, true)
	end
end)

local clock = 0
RunService.RenderStepped:Connect(function(dt)
	clock += dt
	hideOld()
	local inner = selectedInner
	if inner then
		local a = 0.15 - 0.15 * math.cos(clock * 2 * math.pi / 2.4) -- 0 .. 0.3
		for _, p in inner:GetDescendants() do
			if p:IsA("BasePart") then
				p.Transparency = a
			end
		end
	end
	if UserInputService.MouseEnabled and not UserInputService.TouchEnabled then
		local hoverDemo = Workspace:GetAttribute("SelectionDemoHover")
		if type(hoverDemo) == "string" then
			setHover(if hoverDemo ~= "" then hoverDemo else nil)
		else
			setHover(islandAt(UserInputService:GetMouseLocation()))
		end
	end
end)
refresh()

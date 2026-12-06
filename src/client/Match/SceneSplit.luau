--!strict
-- Keeps the spawn harbor out of the strategy board's picture (Q24 item 2). The harbor town is built 430 studs from the
-- bay's middle (tools/BuildWorld: LOBBY), inside the strategy camera's view, so its buildings, ships, trees and the
-- players standing in it showed at the edges of every seat's start view (Q23 sheet q23-2: seat 4 bottom, seat 2 top
-- left, seat 3 left, seat 5 right, seat 6 top right).
--
-- While the strategy camera runs, this client stops DRAWING the harbor scene and the characters; nothing else changes:
--   - parts and decals: LocalTransparencyModifier = 1 (a client-only draw setting; collision, touch, physics,
--     replication and every other player's screen are untouched);
--   - lights, particles, beams, trails, billboard / surface GUIs, highlights and prompts: Enabled = false on this client;
--   - anything that streams in or is added while hidden is hidden too;
--   - leaving the strategy camera (back to the harbor) puts back exactly what was there before.
-- The harbor scene: Workspace.Dock (BuildWorld's town, harbor v2, colliders, moored ship), the client's moored v2 ship
-- (Lobby/HarborShip: MooredShipV2), and anything tagged "HarborScene" (CollectionService) for later lobby pieces.
-- Development switch DevSceneSplit = true (TestBuild.devSwitches). Off: the old behaviour (harbor drawn).

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.TestBuild)

local SceneSplit = {}

SceneSplit.ROOTS = { "Dock", "MooredShipV2" } -- top-level Workspace children that belong to the harbor scene
SceneSplit.TAG = "HarborScene"

local hidden = false
local saved: { [Instance]: { [string]: any } } = {} -- instance -> property -> value before we hid it
local conns: { RBXScriptConnection } = {}
local charConn: RBXScriptConnection? = nil

function SceneSplit.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevSceneSplit") == true
end

local function remember(inst: Instance, prop: string, value: any)
	local s = saved[inst]
	if not s then
		s = {}
		saved[inst] = s
	end
	if s[prop] == nil then
		s[prop] = (inst :: any)[prop]
	end
	(inst :: any)[prop] = value
end

local function hideOne(d: Instance)
	if d:IsA("BasePart") then
		remember(d, "LocalTransparencyModifier", 1)
	elseif d:IsA("Decal") then -- Texture is a Decal too
		remember(d, "LocalTransparencyModifier", 1)
	elseif d:IsA("Light") or d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") or d:IsA("Fire")
		or d:IsA("Smoke") or d:IsA("Sparkles") or d:IsA("Highlight") or d:IsA("ProximityPrompt") then
		remember(d, "Enabled", false)
	elseif d:IsA("BillboardGui") or d:IsA("SurfaceGui") then
		remember(d, "Enabled", false)
	end
end

local function hideTree(root: Instance)
	hideOne(root)
	for _, d in root:GetDescendants() do
		hideOne(d)
	end
	table.insert(conns, root.DescendantAdded:Connect(function(d)
		if hidden then
			hideOne(d)
		end
	end))
end

local function roots(): { Instance }
	local list = {}
	for _, name in SceneSplit.ROOTS do
		for _, child in Workspace:GetChildren() do
			if child.Name == name then
				table.insert(list, child)
			end
		end
	end
	for _, tagged in CollectionService:GetTagged(SceneSplit.TAG) do
		if tagged:IsDescendantOf(Workspace) then
			table.insert(list, tagged)
		end
	end
	return list
end

-- characters move and respawn, and the default camera scripts touch their LocalTransparencyModifier: keep them hidden
-- every frame while the board is shown (a few dozen parts)
local function hideCharacters()
	for _, player in Players:GetPlayers() do
		local char = player.Character
		if char then
			for _, d in char:GetDescendants() do
				if d:IsA("BasePart") or d:IsA("Decal") then
					d.LocalTransparencyModifier = 1
				elseif d:IsA("BillboardGui") then
					d.Enabled = false
					saved[d] = saved[d] or { Enabled = true }
				end
			end
		end
	end
end

local function showCharacters()
	for _, player in Players:GetPlayers() do
		local char = player.Character
		if char then
			for _, d in char:GetDescendants() do
				if d:IsA("BasePart") or d:IsA("Decal") then
					d.LocalTransparencyModifier = 0
				end
			end
		end
	end
end

-- The strategy camera started: stop drawing the harbor and the characters on this screen.
function SceneSplit.enter()
	if hidden or not SceneSplit.enabled() then
		return
	end
	hidden = true
	for _, root in roots() do
		hideTree(root)
	end
	-- a harbor root that appears later (HarborShip makes MooredShipV2 when the ship art switch changes)
	table.insert(conns, Workspace.ChildAdded:Connect(function(child)
		if hidden and (table.find(SceneSplit.ROOTS, child.Name) or CollectionService:HasTag(child, SceneSplit.TAG)) then
			hideTree(child)
		end
	end))
	charConn = RunService.RenderStepped:Connect(hideCharacters)
end

-- Back to the harbor: everything exactly as it was.
function SceneSplit.leave()
	if not hidden then
		return
	end
	hidden = false
	for _, c in conns do
		c:Disconnect()
	end
	table.clear(conns)
	if charConn then
		charConn:Disconnect()
		charConn = nil
	end
	for inst, props in saved do
		if inst.Parent then
			for prop, value in props do
				pcall(function()
					(inst :: any)[prop] = value
				end)
			end
		end
	end
	table.clear(saved)
	showCharacters()
end

function SceneSplit.isHidden(): boolean
	return hidden
end

-- how many instances are hidden now (tests and the probe)
function SceneSplit.count(): number
	local n = 0
	for _ in saved do
		n += 1
	end
	return n
end

return SceneSplit

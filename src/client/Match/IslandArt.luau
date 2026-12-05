--!strict
-- The Blender board islands (Q22 Stage B) for the development build. Workspace attribute DevIslandArt = true (read only
-- in Studio or the private test copy, TestBuild.devSwitches) swaps today's islands for the board art
-- (ReplicatedStorage.Assets.BoardArt, made by tools from art/production/islands/export_board_glb.py); removing it
-- brings today's islands back at once. Purely visual: the rules, the board and the taps never see it.
-- - Today's island models stay in Workspace.Bay.Islands, invisible: their parts still catch taps (StrategyCamera).
-- - Each island shows LOD1 near the camera and LOD2 far away (IslandLod: 300 studs, 25 studs of hysteresis).
-- - Ownership: a painted ring on the water at the art's ring radius (ArtBerthData), in the owner's colour.
-- - Forts: the island's own fort model, its flag in the owner's colour, following the island's LOD.
-- - Q23: with the lines switch (DevLinesV2, Match/BoardDress) the ring is the approved torus instead of 32 flat pieces:
--   one part per island (tube 0.7 in the owner's colour, 0.45 in pale stone when free), as the board v5 renders.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local IslandLod = require(script.Parent.IslandLod)
local ArtBerths = require(script.Parent.ArtBerths)
local BoardDress = require(script.Parent.BoardDress)
local TestBuild = require(script.Parent.Parent.TestBuild)

local IslandArt = {}

local RIM = Color3.fromHex("A39C8F") -- the pale stone of an island nobody owns (as BoardView's Phase 3 rim)
local FREE = Color3.fromHex("B8B8B0") -- board v5's free ring
local RING_SEGMENTS = 32
local RING_WIDTH = 1.3
local LOD_EVERY = 0.25 -- seconds between LOD checks

type Entry = {
	art: Model,
	lods: { [number]: Model },
	forts: { [number]: Model },
	ring: { BasePart },
	torus: { owned: MeshPart, free: MeshPart }?,
	centre: Vector3,
}

local entries: { [string]: Entry } = {}
local lodState: IslandLod.State = {}
local hidden: { [Instance]: { [string]: any } } = {}
local folder: Folder? = nil
local lodConn: RBXScriptConnection? = nil
local lastBoard: any = nil
local onToggle: (() -> ())? = nil

-- Q23: DevIslandTex picks the same islands with baked texture atlases (assets/BoardArtV6, export_board_v6_glb.py)
-- instead of per-corner vertex colours, which looked faceted and blotchy in Studio. Same geometry, same forts.
local function source(): Folder?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	if not assets then
		return nil
	end
	if TestBuild.devSwitches() and Workspace:GetAttribute("DevIslandTex") == true then
		local v6 = assets:FindFirstChild("BoardArtV6")
		if v6 and v6:IsA("Folder") and #v6:GetChildren() >= #Map.ISLANDS then
			return v6
		end
	end
	local art = assets:FindFirstChild("BoardArt")
	return if art and art:IsA("Folder") then art else nil
end

-- Is the art switched on (and are its models there)?
function IslandArt.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevIslandArt") == true and source() ~= nil
end

function IslandArt.active(): boolean
	return folder ~= nil
end

local function islandsFolder(): Instance?
	local bay = Workspace:FindFirstChild("Bay")
	return bay and bay:FindFirstChild("Islands")
end

-- today's island: every visible part goes transparent (taps still hit it), lights and effects off
local function hideOld(model: Instance)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 1 then
			hidden[d] = { Transparency = d.Transparency }
			d.Transparency = 1
		elseif (d:IsA("Light") or d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Fire") or d:IsA("Smoke")) and (d :: any).Enabled then
			hidden[d] = { Enabled = true }
			;(d :: any).Enabled = false
		elseif d:IsA("Decal") and d.Transparency < 1 then
			hidden[d] = { Transparency = d.Transparency }
			d.Transparency = 1
		end
	end
end

local function restoreOld()
	for inst, props in hidden do
		if inst.Parent then
			for k, v in props do
				(inst :: any)[k] = v
			end
		end
	end
	table.clear(hidden)
end

local function makeRing(id: string, parent: Instance): { BasePart }
	local island = ArtBerths.island(id)
	local r = island.ring
	local seg = 2 * math.pi * r / RING_SEGMENTS + 0.35
	local parts = {}
	for k = 0, RING_SEGMENTS - 1 do
		local a = (k + 0.5) / RING_SEGMENTS * 2 * math.pi
		local at = Vector3.new(island.x + math.cos(a) * r, 0.18, island.z + math.sin(a) * r)
		local p = Instance.new("Part")
		p.Name = "Ring"
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.SmoothPlastic
		p.Size = Vector3.new(RING_WIDTH, 0.2, seg)
		p.CFrame = CFrame.lookAt(at, at + Vector3.new(-math.sin(a), 0, math.cos(a)))
		p.Color = RIM
		p.Transparency = 0.75
		p.Parent = parent
		table.insert(parts, p)
	end
	return parts
end

-- the approved torus pair (owned / free) for an island, or nil when the lines switch is off
local function makeTorus(id: string, parent: Instance): { owned: MeshPart, free: MeshPart }?
	local island = ArtBerths.island(id)
	local o, f = BoardDress.ringTemplate(island.kind, true), BoardDress.ringTemplate(island.kind, false)
	if not o or not f then
		return nil
	end
	local pair = {}
	for key, t in { owned = o, free = f } do
		local p = t:Clone()
		p.Name = "Ring"
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.SmoothPlastic
		p.CFrame = CFrame.new(island.x, 0.25, island.z)
		p.Color = if key == "owned" then RIM else FREE
		p.Parent = if key == "free" then parent else nil
		(pair :: any)[key] = p
	end
	return pair :: any
end

local function setLevel(id: string, level: number)
	local e = entries[id]
	if not e then
		return
	end
	for l, m in e.lods do
		m.Parent = if l == level then e.art else nil
	end
end

local function updateLods()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local centres: { [string]: IslandLod.Point } = {}
	for id, e in entries do
		centres[id] = e.centre
	end
	for _, id in IslandLod.update(lodState, camera.CFrame.Position, centres) do
		setLevel(id, lodState[id])
	end
end

-- ownership rings and forts from the board (nil = no match: all neutral, no forts)
function IslandArt.paint(board: any)
	lastBoard = board
	if not folder then
		return
	end
	for id, e in entries do
		local owner = if board then board.owners[id] or 0 else 0
		local hasFort = board ~= nil and board.forts[id] == true
		local colour = if owner > 0 then Seats.color(owner):Lerp(RIM, 0.2) else RIM
		local t = e.torus
		if t then
			t.owned.Parent = if owner > 0 then e.art else nil
			t.free.Parent = if owner > 0 then nil else e.art
			if owner > 0 then
				t.owned.Color = Seats.color(owner)
			end
		end
		for _, p in e.ring do
			p.Color = colour
			p.Transparency = if owner > 0 then 0.1 else 0.75
		end
		for l, fort in e.forts do
			fort.Parent = if hasFort then e.lods[l] else nil
			local flag = fort:FindFirstChild("FortFlag")
			if flag and flag:IsA("BasePart") then
				flag.Color = if owner > 0 then Seats.color(owner) else RIM
			end
		end
	end
end

function IslandArt.start()
	local art = source()
	local list = islandsFolder()
	if folder or not art or not list then
		return
	end
	local f = Instance.new("Folder")
	f.Name = "ClientIslandArt"
	for _, island in Map.ISLANDS do
		local src = art:FindFirstChild(island.id)
		local old = list:FindFirstChild(island.id)
		if src and old then
			hideOld(old)
			local model = src:Clone() :: Model
			local e: Entry = { art = model, lods = {}, forts = {}, ring = {}, torus = nil, centre = Vector3.new(island.x, 0, island.z) }
			for l = 1, 2 do
				local lod = model:FindFirstChild("LOD" .. l)
				if lod and lod:IsA("Model") then
					e.lods[l] = lod
					local fort = lod:FindFirstChild("Fort")
					if fort and fort:IsA("Model") then
						e.forts[l] = fort
						fort.Parent = nil
					end
				end
			end
			e.torus = makeTorus(island.id, model)
			if not e.torus then
				e.ring = makeRing(island.id, model)
			end
			model.Parent = f
			entries[island.id] = e
		end
	end
	table.clear(lodState)
	f.Parent = Workspace
	folder = f
	if RunService:IsStudio() then
		local n = 0
		for _ in entries do
			n += 1
		end
		print(`[IslandArt] on: {n} board islands`)
	end
	updateLods()
	IslandArt.paint(lastBoard)
	local acc = 0
	lodConn = RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc >= LOD_EVERY then
			acc = 0
			updateLods()
		end
	end)
end

function IslandArt.stop()
	if lodConn then
		lodConn:Disconnect()
		lodConn = nil
	end
	if folder then
		folder:Destroy()
		folder = nil
	end
	table.clear(entries)
	table.clear(lodState)
	restoreOld()
end

-- the lines switch flipped (Match/BoardDress): build the islands again with the other ring
function IslandArt.rebuild()
	if folder then
		IslandArt.stop()
		IslandArt.start()
	end
	if onToggle then
		onToggle()
	end
end

-- the art ring's radius, for the selection and target rings (nil when the art is off)
function IslandArt.ringRadius(id: string): number?
	if not folder then
		return nil
	end
	return ArtBerths.island(id).ring
end

-- Starts the art if the switch is on, and follows the switch live; changed() runs after every switch (BoardView
-- repaints its forts and rings).
function IslandArt.init(changed: () -> ())
	onToggle = changed
	local function apply()
		if IslandArt.enabled() then
			IslandArt.start()
		else
			IslandArt.stop()
		end
		if onToggle then
			onToggle()
		end
	end
	Workspace:GetAttributeChangedSignal("DevIslandArt"):Connect(apply)
	Workspace:GetAttributeChangedSignal("DevIslandTex"):Connect(IslandArt.rebuild)
	task.defer(function()
		if not islandsFolder() then
			local bay = Workspace:WaitForChild("Bay", 30)
			if bay then
				bay:WaitForChild("Islands", 30)
			end
		end
		-- today's islands and the art models may still be on their way to this client (Play mode, 6 Dec: the first
		-- start found the folders but not every island in them, and skipped the missing ones)
		if TestBuild.devSwitches() then
			if not game:IsLoaded() then
				game.Loaded:Wait()
			end
			local assets = ReplicatedStorage:WaitForChild("Assets", 30)
			local art = assets and assets:WaitForChild("BoardArt", 30)
			local list = islandsFolder()
			local t0 = os.clock()
			while os.clock() - t0 < 30 do
				local ready = art ~= nil and list ~= nil and #art:GetChildren() >= #Map.ISLANDS
				if ready and list then
					for _, island in Map.ISLANDS do
						if not list:FindFirstChild(island.id) then
							ready = false
							break
						end
					end
				end
				if ready then
					break
				end
				task.wait(0.25)
			end
		end
		apply()
	end)
end

return IslandArt

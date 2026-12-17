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
-- - Q25: DevIslandLod0 = true shows an island's close-up model (a child "LOD0" next to LOD1 / LOD2, with an optional
--   "Triangles" attribute) for at most two islands at a time (one on phones) when the camera comes within 90 studs,
--   dropping it past 120 (IslandLod0). Inert while no island has a LOD0 (none does yet: INTEGRATION-AUDIT section 9).
--   A LOD0 without its own fort borrows the LOD1 fort, which sits on the same attachment point.
-- - Q26 production: the close-up models (tools/IslandCloseup, ReplicatedStorage.BoardCloseup.<id>.LOD0) are templates.
--   An island's copy is made the first time IslandLod0 picks it and destroyed LOD0_KEEP seconds after it last left
--   the screen (at most LOD0_CACHE copies kept off screen), so a match never holds 21 close-up islands.
-- - Q28 fix (the "floating buildings" frame of the Q27 review): a new copy used to be parented at once, so on its first
--   showing the island's own meshes were still downloading (72 of H1's 115 not even requested) while LOD1 was already
--   gone: buildings and the lighthouse stood on empty water, then grey untextured ground came in. Now a copy is
--   prepared off screen (cloned, then ContentProvider:PreloadAsync on it in a background task) and the island keeps
--   its current level until the copy is complete; the swap is then one setLevel call (LOD0 in, LOD1 out, forts moved).
--   The nearest island inside LOD0_PREP studs is prepared ahead, so arriving at ENTER usually swaps immediately.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local IslandLod = require(script.Parent.IslandLod)
local IslandLod0 = require(script.Parent.IslandLod0)
local ArtBerths = require(script.Parent.ArtBerths)
local BoardDress = require(script.Parent.BoardDress)
local TestBuild = require(script.Parent.Parent.TestBuild)

local IslandArt = {}

local RIM = Color3.fromHex("A39C8F") -- the pale stone of an island nobody owns (as BoardView's Phase 3 rim)
local FREE = Color3.fromHex("B8B8B0") -- board v5's free ring
local RING_SEGMENTS = 32
local RING_WIDTH = 1.3
local LOD_EVERY = 0.25 -- seconds between LOD checks
IslandArt.LOD0_KEEP = 20 -- seconds an off-screen close-up copy is kept (coming straight back costs nothing)
IslandArt.LOD0_CACHE = 2 -- off-screen close-up copies kept at most
IslandArt.LOD0_PREP = 150 -- studs: the nearest island with a close-up model inside this is prepared ahead (Q28)
IslandArt.PRELOAD_WAIT = 2 -- Q28: seconds a copy may wait after its preload for meshes still on their way
IslandArt.PREP_BUDGET_MS = 2.5 -- Q28: cloning a copy stops for the frame after this many milliseconds
IslandArt.PREP_SPLIT = 6 -- Q28: groups with more children than this are copied child by child
-- Q29: a copy whose meshes failed to load is never shown (the board island stays, no holes); it is tried again after
-- this many seconds. Studio only: Workspace attribute DevAssetFault = "slow:<seconds>" holds every copy back that long
-- after its preload (a slow connection), "fail" treats every copy's meshes as failed (a failed asset).
IslandArt.RETRY_FAILED = 30
local prepTarget: string? = nil -- Q28: the island being prepared ahead (never released while it is the nearest)

type Entry = {
	art: Model,
	lods: { [number]: Model },
	forts: { [number]: Model },
	ring: { BasePart },
	torus: { owned: MeshPart, free: MeshPart }?,
	centre: Vector3,
	hasFort: boolean,
	shown: number?, -- the level on screen (0, 1 or 2)
	tris0: number, -- LOD0 triangles (0 = this island has no LOD0)
	lod0src: Model?, -- the close-up template (Q26); lods[0] is its copy while one exists
	left0: number?, -- os.clock() when the copy last left the screen
	ready0: boolean?, -- Q28: the copy's meshes and textures are loaded (it may be shown)
	failed0: number?, -- Q29: os.clock() when a copy's meshes last failed to load (not tried again for RETRY_FAILED)
	thin: { BasePart }?, -- Q28: the thin painted ring shown instead of the torus at close zoom (made on demand)
}

local entries: { [string]: Entry } = {}
local lodState: IslandLod.State = {}
local lod0State: IslandLod0.State = IslandLod0.newState()
local hidden: { [Instance]: { [string]: any } } = {}
local readyNow: { [string]: boolean } = {} -- Q28: copies that finished loading since the last LOD check
local ContentProvider = game:GetService("ContentProvider")
IslandArt.swapLog = {} :: { string } -- Q28: what the last swaps did (tests and the Studio probe read it)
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

-- where each fort belongs for the level on screen: its own LOD model, or LOD0 for the LOD1 fort when LOD0 has none
local function placeForts(e: Entry)
	for l, fort in e.forts do
		local home = e.lods[l]
		if l == 1 and e.shown == 0 and e.forts[0] == nil then
			home = e.lods[0]
		end
		fort.Parent = if e.hasFort then home else nil
	end
end

-- the owner's colour on a fort's flag (grey stone colour when nobody owns the island)
local function tintFort(id: string, fort: Instance)
	local flag = fort:FindFirstChild("FortFlag")
	if flag and flag:IsA("BasePart") then
		local owner = if lastBoard then lastBoard.owners[id] or 0 else 0
		flag.Color = if owner > 0 then Seats.color(owner) else RIM
	end
end

-- Q28: make the island's close-up copy off screen and load everything in it; ready0 turns true when it may be shown
local function prepare(id: string, e: Entry)
	if e.lods[0] or not e.lod0src then
		return
	end
	if e.failed0 and os.clock() - e.failed0 < IslandArt.RETRY_FAILED then
		return -- Q29: the last try failed; the board island stays for now
	end
	local src = e.lod0src :: Model
	-- the copy is built a few building groups per frame (it is off screen until complete, so this never shows a
	-- half-built island), then everything in it is loaded
	local copy = Instance.new("Model")
	copy.Name = "LOD0"
	for k, v in src:GetAttributes() do
		copy:SetAttribute(k, v)
	end
	copy.WorldPivot = src.WorldPivot
	e.lods[0] = copy
	e.ready0 = false
	e.left0 = os.clock() -- counts as "just left the screen" for the release timer
	task.spawn(function()
		local cloneMs, frames = 0, 1
		local t0 = os.clock()
		-- Q28 (a 197 ms H1 copy in 6 frames: one building group or the ground model alone took ~30 ms): big groups are
		-- copied part by part into an empty shell, so each frame's share stays near the budget
		local function into(from: Instance, to: Instance): boolean
			for _, child in from:GetChildren() do
				if e.lods[0] ~= copy then
					return false -- released while it was being built
				end
				local c0 = os.clock()
				if (child:IsA("Model") or child:IsA("Folder")) and #child:GetChildren() > IslandArt.PREP_SPLIT then
					local shell = Instance.new(child.ClassName)
					shell.Name = child.Name
					for k, v in child:GetAttributes() do
						shell:SetAttribute(k, v)
					end
					if child:IsA("Model") then
						(shell :: Model).WorldPivot = child.WorldPivot
					end
					shell.Parent = to
					cloneMs += (os.clock() - c0) * 1000
					if not into(child, shell) then
						return false
					end
				else
					child:Clone().Parent = to
					cloneMs += (os.clock() - c0) * 1000
				end
				if (os.clock() - t0) * 1000 > IslandArt.PREP_BUDGET_MS then
					task.wait()
					frames += 1
					t0 = os.clock()
				end
			end
			return true
		end
		if not into(src, copy) then
			return
		end
		if src.PrimaryPart then
			local rel = src.PrimaryPart:GetFullName():sub(#src:GetFullName() + 2)
			local node: Instance? = copy
			for name in string.gmatch(rel, "[^%.]+") do
				node = node and node:FindFirstChild(name)
			end
			if node and node:IsA("BasePart") then
				copy.PrimaryPart = node
			end
		end
		local t1 = os.clock()
		pcall(function()
			ContentProvider:PreloadAsync({ copy })
		end)
		-- Q28: PreloadAsync can return while a mesh another copy asked for is still on its way (G3's picture frames,
		-- seen in Studio): wait until every mesh of this copy has arrived, at most PRELOAD_WAIT seconds
		local ids: { string } = {}
		local seen: { [string]: boolean } = {}
		for _, p in copy:GetDescendants() do
			if p:IsA("MeshPart") and p.MeshId ~= "" and not seen[p.MeshId] then
				seen[p.MeshId] = true
				table.insert(ids, p.MeshId)
			end
		end
		local waitUntil = os.clock() + IslandArt.PRELOAD_WAIT
		while os.clock() < waitUntil and e.lods[0] == copy do
			local pending = false
			for _, mid in ids do
				local st = ContentProvider:GetAssetFetchStatus(mid)
				if st == Enum.AssetFetchStatus.Loading or st == Enum.AssetFetchStatus.None then
					pending = true
					break
				end
			end
			if not pending then
				break
			end
			task.wait()
		end
		-- Q29: a slow or failed load (real, or the Studio test switch): never show a copy with missing meshes
		local fault = if RunService:IsStudio() then Workspace:GetAttribute("DevAssetFault") else nil
		local slow = if type(fault) == "string" then tonumber(string.match(fault, "^slow:([%d%.]+)$")) else nil
		if slow then
			task.wait(slow)
		end
		local failed = 0
		for _, mid in ids do
			if ContentProvider:GetAssetFetchStatus(mid) == Enum.AssetFetchStatus.Failure then
				failed += 1
			end
		end
		if fault == "fail" then
			failed = #ids
		end
		if failed > 0 and e.lods[0] == copy then
			e.lods[0] = nil
			e.ready0 = false
			e.failed0 = os.clock()
			copy:Destroy()
			table.insert(IslandArt.swapLog, string.format("%s failed: %d of %d meshes did not load, the board island stays (retry in %d s)", id, failed, #ids, IslandArt.RETRY_FAILED))
			return
		end
		if e.lods[0] == copy then
			-- Q28: the detailed close-up fort came loaded with the copy: it becomes this island's level-0 fort
			-- (placeForts shows it only where a fort stands, and then the LOD1 fort is not borrowed any more)
			local f0 = copy:FindFirstChild("Fort")
			if f0 and f0:IsA("Model") then
				f0.Parent = nil
				e.forts[0] = f0
				tintFort(id, f0)
			end
			e.ready0 = true
			readyNow[id] = true
			table.insert(IslandArt.swapLog, string.format("%s ready: clone %.1f ms over %d frames, load %.2f s", id, cloneMs, frames, os.clock() - t1))
			if #IslandArt.swapLog > 40 then
				table.remove(IslandArt.swapLog, 1)
			end
		end
	end)
end

local function setLevel(id: string, level: number)
	local e = entries[id]
	if not e then
		return
	end
	if level == 0 and not e.ready0 then
		prepare(id, e)
		level = if e.shown and e.shown ~= 0 then e.shown else (lodState[id] or 2) -- keep what is on screen meanwhile
	end
	if level == 0 and not e.lods[0] then
		level = lodState[id] or 2
	end
	if e.shown == 0 and level ~= 0 then
		e.left0 = os.clock()
	end
	e.shown = level
	for l, m in e.lods do
		m.Parent = if l == level then e.art else nil
	end
	placeForts(e)
end

-- Q26: destroy close-up copies that have been off screen for LOD0_KEEP seconds, and the oldest beyond LOD0_CACHE
local function releaseLod0()
	local now = os.clock()
	local idle: { { id: string, at: number } } = {}
	for id, e in entries do
		if e.lods[0] and e.shown ~= 0 and e.lod0src and not lod0State.active[id] and id ~= prepTarget then
			table.insert(idle, { id = id, at = e.left0 or 0 })
		end
	end
	table.sort(idle, function(a, b)
		return a.at > b.at
	end)
	for i, it in idle do
		local e = entries[it.id]
		if i > IslandArt.LOD0_CACHE or now - it.at > IslandArt.LOD0_KEEP then
			local copy = e.lods[0]
			local f0 = e.forts[0]
			if f0 and e.lod0src then -- the close-up fort goes with its copy
				e.forts[0] = nil
				f0:Destroy()
			end
			for _, fort in e.forts do
				if fort.Parent == copy then
					fort.Parent = nil
				end
			end
			e.lods[0] = nil
			e.ready0 = nil
			copy:Destroy()
			placeForts(e)
		end
	end
end

-- how many close-up copies exist now (tests and the audit probe)
function IslandArt.lod0Copies(): number
	local n = 0
	for _, e in entries do
		if e.lods[0] then
			n += 1
		end
	end
	return n
end

local function lod0On(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevIslandLod0") == true
end

-- Q26: with the close-up detail on, an island's ownership ring quietens as the camera comes in (from RING_FADE.from
-- studs to RING_FADE.to it keeps only RING_FADE.keep of its opacity), so a miniature town is not framed by a thick tube
IslandArt.RING_FADE = { from = 110, to = 35, keep = 0.3 }

function IslandArt.ringOpacity(d: number): number
	local f = IslandArt.RING_FADE
	local t = math.clamp((d - f.to) / (f.from - f.to), 0, 1)
	return f.keep + (1 - f.keep) * t * t * (3 - 2 * t)
end

-- Q28: at close zoom the torus (a thick tube that read as a plastic hoop next to the miniature towns) hands over to a
-- thin flat line painted on the water in the same colour: THIN.from studs it starts, THIN.to it is all thin line. The
-- line is made only for islands that close (at most two or three at once) and removed when the camera leaves.
IslandArt.THIN = { from = 115, to = 70, width = 0.26, segments = 40, opacity = 0.5, drop = 150 }

function IslandArt.thinWeight(d: number): number
	local t = math.clamp((IslandArt.THIN.from - d) / (IslandArt.THIN.from - IslandArt.THIN.to), 0, 1)
	return t * t * (3 - 2 * t)
end

local function makeThin(id: string, parent: Instance): { BasePart }
	local island = ArtBerths.island(id)
	local r = island.ring
	local n = IslandArt.THIN.segments
	local seg = 2 * math.pi * r / n + 0.06
	local parts = {}
	for k = 0, n - 1 do
		local a = (k + 0.5) / n * 2 * math.pi
		local at = Vector3.new(island.x + math.cos(a) * r, 0.13, island.z + math.sin(a) * r)
		local p = Instance.new("Part")
		p.Name = "ThinRing"
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.SmoothPlastic
		p.Size = Vector3.new(IslandArt.THIN.width, 0.04, seg)
		p.CFrame = CFrame.lookAt(at, at + Vector3.new(-math.sin(a), 0, math.cos(a)))
		p.Transparency = 1
		p.Parent = parent
		table.insert(parts, p)
	end
	return parts
end

local function fadeRings(at: Vector3)
	local on = lod0On()
	for id, e in entries do
		local d = (at - e.centre).Magnitude
		local ltm = if on then 1 - IslandArt.ringOpacity(d) else 0
		local w = if on and e.torus then IslandArt.thinWeight(d) else 0
		local t = e.torus
		if t then
			t.owned.LocalTransparencyModifier = 1 - (1 - ltm) * (1 - w)
			t.free.LocalTransparencyModifier = 1 - (1 - ltm) * (1 - w)
		end
		for _, p in e.ring do
			p.LocalTransparencyModifier = ltm
		end
		if w > 0 and t then
			if not e.thin then
				e.thin = makeThin(id, e.art)
			end
			local colour = if t.owned.Parent then t.owned.Color else FREE
			local tr = 1 - IslandArt.THIN.opacity * w * (if t.owned.Parent then 1 else 0.6)
			for _, p in e.thin :: { BasePart } do
				p.Color = colour
				p.Transparency = tr
			end
		elseif e.thin and (not on or d > IslandArt.THIN.drop) then
			for _, p in e.thin :: { BasePart } do
				p:Destroy()
			end
			e.thin = nil
		elseif e.thin then
			for _, p in e.thin :: { BasePart } do
				p.Transparency = 1
			end
		end
	end
end

local function updateLods()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	fadeRings(camera.CFrame.Position)
	local centres: { [string]: IslandLod.Point } = {}
	for id, e in entries do
		centres[id] = e.centre
	end
	local dirty: { [string]: boolean } = {}
	for _, id in IslandLod.update(lodState, camera.CFrame.Position, centres) do
		dirty[id] = true
	end
	-- Q25: the close-up detail for the one or two islands nearest the camera (only islands that have a LOD0)
	local close: { [string]: IslandLod0.Island } = {}
	if lod0On() then
		for id, e in entries do
			if e.tris0 > 0 then
				close[id] = { centre = e.centre, tris = e.tris0 }
			end
		end
	end
	local touch = UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	for _, id in IslandLod0.update(lod0State, camera.CFrame.Position, close, { max = if touch then 1 else 2 }) do
		dirty[id] = true
	end
	-- Q28: copies that finished loading swap in now if their island still wants the close-up
	for id in readyNow do
		if lod0State.active[id] then
			dirty[id] = true
		end
	end
	table.clear(readyNow)
	for id in dirty do
		setLevel(id, if lod0State.active[id] then 0 else lodState[id])
	end
	-- Q28: prepare the single nearest close-up island inside LOD0_PREP ahead of time; it is kept while it stays the
	-- nearest (choosing among islands that have no copy yet made the cache and the prefetch undo each other)
	prepTarget = nil
	if lod0On() then
		local best, bestD = nil, IslandArt.LOD0_PREP
		local camPos = camera.CFrame.Position
		for id, e in entries do
			if e.tris0 > 0 and e.lod0src then
				local d = (e.centre - camPos).Magnitude
				if d < bestD or (d == bestD and best and id < best) then
					best, bestD = id, d
				end
			end
		end
		if best then
			prepTarget = best
			prepare(best, entries[best])
		end
	end
	releaseLod0()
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
		e.hasFort = hasFort
		placeForts(e)
		for _, fort in e.forts do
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
			local e: Entry = {
				art = model,
				lods = {},
				forts = {},
				ring = {},
				torus = nil,
				centre = Vector3.new(island.x, 0, island.z),
				hasFort = false,
				shown = nil,
				tris0 = 0,
			}
			-- Q26: the close-up detail built by tools/IslandCloseup (ReplicatedStorage.BoardCloseup.<id>.LOD0), if any
			local closeups = ReplicatedStorage:FindFirstChild("BoardCloseup")
			local closeup = closeups and closeups:FindFirstChild(island.id)
			local near = closeup and closeup:FindFirstChild("LOD0")
			if near and near:IsA("Model") and not model:FindFirstChild("LOD0") then
				e.lod0src = near -- copied when first needed (setLevel)
				local n = near:GetAttribute("Triangles")
				e.tris0 = if type(n) == "number" then n else IslandLod0.TRIS[ArtBerths.island(island.id).kind] or 12000
			end
			for l = 0, 2 do
				local lod = model:FindFirstChild("LOD" .. l)
				if lod and lod:IsA("Model") then
					e.lods[l] = lod
					local fort = lod:FindFirstChild("Fort")
					if fort and fort:IsA("Model") then
						e.forts[l] = fort
						fort.Parent = nil
					end
					if l == 0 then
						lod.Parent = nil -- shown only when IslandLod0 picks the island
						local n = lod:GetAttribute("Triangles")
						e.tris0 = if type(n) == "number" then n else IslandLod0.TRIS[ArtBerths.island(island.id).kind] or 12000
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
	lod0State = IslandLod0.newState()
	f.Parent = Workspace
	folder = f
	-- Q28: load the far models and the unparented forts now, so a first LOD1/LOD2 switch or a new fort never shows
	-- a mesh that is still downloading
	local pre: { Instance } = {}
	for _, e in entries do
		for _, m in e.lods do
			table.insert(pre, m)
		end
		for _, m in e.forts do
			table.insert(pre, m)
		end
	end
	task.spawn(function()
		pcall(function()
			ContentProvider:PreloadAsync(pre)
		end)
	end)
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
	for _, e in entries do
		if e.lods[0] and e.lod0src then
			e.lods[0]:Destroy() -- off-screen close-up copies are not under the folder
		end
	end
	if folder then
		folder:Destroy()
		folder = nil
	end
	table.clear(entries)
	table.clear(lodState)
	lod0State = IslandLod0.newState()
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

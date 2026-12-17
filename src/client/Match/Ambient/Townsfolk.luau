--!strict
-- Townsfolk (Q28 living settlements): a few harbor people and birds on the one or two close-up islands on screen.
-- Client only and decorative; no pathfinding and no humanoids: each figure follows a fixed little loop from the
-- island's "Folk" spots (tools/IslandCloseup puts them in every close-up template from the Blender facts):
-- - cargo: a carrier walks between a pile of goods on the quay and the pier's landward end (or along the quay),
--   carrying a crate one way and coming back empty;
-- - pier: a fisherman sits at the pier's end, his rod swaying, now and then a small tug;
-- - rack / boat: a net mender stands at a net rack or a beached boat, leaning in to work;
-- - perch: a cormorant on the reef's rocks or the wreck's ribs, now and then holding its wings out to dry;
-- - and a built fort's flag swings a little about its pole in the wind.
-- At most MAX[kind] figures per island; timing from the server clock (every client sees the same) and the spot's
-- index. Everything lives inside the island's close-up copy, so it goes when IslandArt drops the copy.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Townsfolk = {}

Townsfolk.SCAN = 0.5
Townsfolk.MAX = { H = 4, G = 5, C = 3, R = 3 } -- figures per island, by the island id's letter
Townsfolk.WALK = 0.34 -- studs a second (1.5 m/s at the towns' 0.226 studs a metre)
Townsfolk.DRY = { every = 34, hold = 12 } -- a cormorant spreads its wings for `hold` s about every `every` s

type Figure = {
	kind: string,
	model: Model,
	extra: BasePart?, -- the crate or the rod
	extraRel: CFrame?, -- its rest offset from the body
	a: Vector3, -- loop ends (a = the spot)
	b: Vector3,
	dir: Vector3,
	seed: number,
	alt: Model?, -- the cormorant's wings-out pose
	home: Instance?, -- the close-up copy it lives in
}

type Flag = { part: BasePart, rest: CFrame, pole: Vector3, seed: number }
local restOf: { [BasePart]: Flag } = setmetatable({}, { __mode = "k" }) :: any
local flags: { Flag } = {}
local figuresOf: { [Instance]: { Figure } } = setmetatable({}, { __mode = "k" }) :: any
-- Q29: copies whose figures are still being made, one a frame
local jobs: { [Instance]: { co: thread, out: { Figure } } } = setmetatable({}, { __mode = "k" }) :: any
local live: { Figure } = {}
local scanAt = 0

local function asset(name: string): Model?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	local f = a and a:FindFirstChild("Folk")
	local m = f and f:FindFirstChild(name)
	return if m and m:IsA("Model") then m else nil
end

local function prep(m: Model): Model
	for _, p in m:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored = true
			p.CanCollide = false
			p.CanQuery = false
			p.CanTouch = false
			p.CastShadow = false
		end
	end
	return m
end

local PARK = CFrame.new(0, -2000, 0) -- a pose not shown waits here (Parent changes cost ms: lessons/park-pooled-rigs)

local function flat(v: Vector3): Vector3
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else Vector3.zAxis
end

-- the figures for one close-up copy (its spots in island order, so the choice is the same on every client)
local function populate(lod0: Instance, id: string, out: { Figure }): { Figure }
	local spots = {}
	local host = lod0:FindFirstChild(id .. "C_Terrain", true) -- tools/IslandCloseup puts the spots on it
	for _, d in if host then host:GetChildren() else {} do
		if d:IsA("Attachment") and d.Name == "Folk" then
			table.insert(spots, d)
		end
	end
	table.sort(spots, function(x, y)
		return (x:GetAttribute("Index") or 0) < (y:GetAttribute("Index") or 0)
	end)
	local max = Townsfolk.MAX[string.sub(id, 1, 1)] or 2
	local roots: { Vector3 } = {}
	for _, s in spots do
		local r = s:GetAttribute("Root")
		if typeof(r) == "Vector3" then
			table.insert(roots, r)
		end
	end
	local used = { pier = 0, cargo = 0, rack = 0, boat = 0, perch = 0, crane = 0 }
	for _, s in spots do
		if #out >= max then
			break
		end
		local kind = s:GetAttribute("Kind") :: string
		local at = s.WorldPosition
		local dir = flat(s:GetAttribute("Dir") :: Vector3? or Vector3.zAxis)
		local seed = (s:GetAttribute("Index") :: number? or 1) * 17 + string.byte(id, 2)
		local fig: Figure? = nil
		if kind == "pier" and used.pier < 1 and at.Y > -0.2 then
			local t = asset("Folk_Fisher")
			if t then
				local m = prep(t:Clone())
				local rodT = asset("Folk_Rod")
				local rod = rodT and prep(rodT:Clone())
				local base = CFrame.lookAt(at, at + dir)
				m:PivotTo(base)
				local rp = rod and rod.PrimaryPart
				if rod and rp then
					rod:PivotTo(base)
					rp.Parent = m
					rod:Destroy()
				end
				fig = { kind = "fisher", model = m, extra = rp, extraRel = if rp then base:ToObjectSpace(rp.CFrame) else nil,
					a = at, b = at, dir = dir, seed = seed }
				used.pier += 1
			end
		elseif (kind == "cargo" or kind == "crane") and used.cargo < 2 and at.Y > -0.2 then
			local t = asset("Folk_Carrier")
			if t then
				-- walk to the nearest pier root within 6 studs, else 2.4 studs along the quay
				local b = at + Vector3.new(-dir.Z, 0, dir.X) * 2.4
				local best = 6
				for _, r in roots do
					local dd = (r - at).Magnitude
					if dd < best and dd > 0.8 then
						best, b = dd, r
					end
				end
				local m = prep(t:Clone())
				local crateT = asset("Folk_Crate")
				local crate = crateT and prep(crateT:Clone())
				local cp = crate and crate.PrimaryPart
				local base = CFrame.lookAt(at, at + flat(b - at))
				m:PivotTo(base)
				if crate and cp then
					crate:PivotTo(base)
					cp.Parent = m
					crate:Destroy()
				end
				fig = { kind = "carrier", model = m, extra = cp, extraRel = if cp then base:ToObjectSpace(cp.CFrame) else nil,
					a = at, b = Vector3.new(b.X, at.Y, b.Z), dir = dir, seed = seed }
				used.cargo += 1
			end
		elseif (kind == "rack" or kind == "boat") and used.rack < 1 and at.Y > -0.25 then
			local t = asset("Folk_Mender")
			if t then
				local m = prep(t:Clone())
				local side = Vector3.new(-dir.Z, 0, dir.X)
				local p = at + side * 0.42 + Vector3.new(0, math.max(0, -at.Y), 0)
				m:PivotTo(CFrame.lookAt(p, p - side))
				fig = { kind = "mender", model = m, a = p, b = p - side, dir = -side, seed = seed }
				used.rack += 1
			end
		elseif kind == "perch" and used.perch < 3 then
			local t, t2 = asset("Cormorant"), asset("Cormorant_Dry")
			if t then
				local m = prep(t:Clone())
				local look = Vector3.new(math.sin(seed), 0, math.cos(seed))
				m:PivotTo(CFrame.lookAt(at, at + look))
				local alt = t2 and prep(t2:Clone())
				if alt then
					alt:PivotTo(CFrame.lookAt(at, at + look))
				end
				fig = { kind = "bird", model = m, a = at, b = at, dir = look, seed = seed, alt = alt }
				used.perch += 1
			end
		end
		if fig then
			fig.model.Name = "Townsfolk"
			fig.model.Parent = lod0
			fig.home = lod0
			if fig.alt then
				fig.alt.Name = "Townsfolk"
				fig.alt:PivotTo(PARK)
				fig.alt.Parent = lod0
			end
			table.insert(out, fig)
			if coroutine.isyieldable() then
				coroutine.yield() -- Q29: one figure a frame (a whole harbor at once was 3-4.5 ms)
			end
		end
	end
	return out
end

local function step(f: Figure, now: number)
	local t = now + f.seed * 3.1
	if f.kind == "carrier" then
		local len = (f.b - f.a).Magnitude
		local legT = len / Townsfolk.WALK
		local pause = 2.2
		local cycle = (legT + pause) * 2
		local ph = t % cycle
		local outward = ph < legT + pause
		local k = if outward then math.clamp(ph / legT, 0, 1) else math.clamp((ph - legT - pause) / legT, 0, 1)
		local from, to = if outward then f.a else f.b, if outward then f.b else f.a
		local walking = k > 0 and k < 1
		local p = from:Lerp(to, k)
		local bob = if walking then 0.012 * math.abs(math.sin(t * 5.6)) else 0
		local sway = if walking then math.rad(3) * math.sin(t * 2.8) else 0
		local face = flat(to - from)
		if not walking then
			face = flat(if k >= 1 then to - from else from - to) -- turned toward where it goes next
		end
		local cf = CFrame.lookAt(p + Vector3.new(0, bob, 0), p + Vector3.new(0, bob, 0) + face) * CFrame.Angles(0, 0, sway)
		f.model:PivotTo(cf)
		if f.extra and f.extraRel then
			-- carried from the pile to the pier, then he walks back empty
			f.extra.Transparency = if outward and (k < 1) then 0 else 1
			f.extra.CFrame = cf * f.extraRel
		end
	elseif f.kind == "fisher" then
		if f.extra and f.extraRel then
			local tug = math.max(0, math.sin(t * 0.31)) ^ 12 -- now and then a small strike
			local sway = math.rad(2.5) * math.sin(t * 0.9) - math.rad(12) * tug
			local base = f.model:GetPivot()
			f.extra.CFrame = base * CFrame.Angles(sway, math.rad(1.5) * math.sin(t * 0.6), 0) * f.extraRel
		end
	elseif f.kind == "mender" then
		local lean = math.rad(6) * (0.5 + 0.5 * math.sin(t * 0.8))
		f.model:PivotTo(CFrame.lookAt(f.a, f.a + f.dir) * CFrame.Angles(-lean, math.rad(8) * math.sin(t * 0.23), 0))
	elseif f.kind == "bird" then
		local ph = t % Townsfolk.DRY.every
		local drying = ph < Townsfolk.DRY.hold and f.alt ~= nil
		local turn = math.rad(25) * math.sin(math.floor(t / 4.5) * 2.17) -- small head-and-body turns, held
		local cf = CFrame.lookAt(f.a, f.a + f.dir) * CFrame.Angles(0, turn, 0)
		local show = if drying then f.alt else f.model
		local hide = if drying then f.model else f.alt
		if hide and hide:GetPivot().Y > -1000 then
			hide:PivotTo(PARK)
		end
		if show then
			show:PivotTo(cf)
		end
	end
end

function Townsfolk.update(now: number)
	if now >= scanAt then
		scanAt = now + Townsfolk.SCAN
		live = {}
		flags = {}
		for lod0 in jobs do -- a copy that left while its figures were being made (they went with it)
			if not lod0.Parent then
				jobs[lod0] = nil
			end
		end
		local art = Workspace:FindFirstChild("ClientIslandArt")
		local made = 0
		if art then
			for _, island in art:GetChildren() do
				local lod0 = island:FindFirstChild("LOD0")
				if lod0 then
					local list = figuresOf[lod0]
					if not list and made < 1 then
						made += 1
						local job = jobs[lod0]
						if not job then
							job = { co = coroutine.create(populate), out = {} }
							jobs[lod0] = job
						end
						local ok, err = coroutine.resume(job.co, lod0, island.Name, job.out)
						if not ok then
							warn("[Townsfolk] " .. tostring(err))
						end
						if coroutine.status(job.co) == "dead" then
							jobs[lod0] = nil
							list = job.out
							figuresOf[lod0] = list
						else
							scanAt = now -- more figures to make: go on next frame
						end
					elseif not list then
						scanAt = now -- another copy still waits: look again next frame
					end
					for _, f in (list or {}) :: { Figure } do
						table.insert(live, f)
					end
					local fort = lod0:FindFirstChild("Fort")
					local flag = fort and fort:FindFirstChild("FortFlag")
					local pole = flag and flag:FindFirstChild("Pole")
					if flag and flag:IsA("BasePart") and pole and pole:IsA("Attachment") then
						local fl = restOf[flag]
						if not fl then
							fl = { part = flag, rest = flag.CFrame, pole = pole.WorldPosition, seed = string.byte(island.Name, 2) }
							restOf[flag] = fl
						end
						table.insert(flags, fl :: Flag)
					end
				end
			end
		end
	end
	for _, f in live do
		step(f, now)
	end
	for _, fl in flags do -- a slow swing and a quicker flutter about the pole
		local t = now + fl.seed
		local a = math.rad(7) * math.sin(t * 0.7) + math.rad(2.5) * math.sin(t * 2.9)
		fl.part.CFrame = CFrame.new(fl.pole) * CFrame.Angles(0, a, 0) * CFrame.new(-fl.pole) * fl.rest
	end
end

function Townsfolk.stats(): { [string]: number }
	return { folk = #live }
end

function Townsfolk.stop()
	for _, job in jobs do
		for _, f in job.out do
			f.model:Destroy()
			if f.alt then
				f.alt:Destroy()
			end
		end
	end
	jobs = setmetatable({}, { __mode = "k" }) :: any
	for _, list in figuresOf do
		for _, f in list do
			f.model:Destroy()
			if f.alt then
				f.alt:Destroy()
			end
		end
	end
	figuresOf = setmetatable({}, { __mode = "k" }) :: any
	for part, fl in restOf do
		if part.Parent then
			part.CFrame = fl.rest
		end
	end
	restOf = setmetatable({}, { __mode = "k" }) :: any
	flags = {}
	live = {}
	scanAt = 0
end

return Townsfolk

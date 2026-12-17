--!strict
-- Studio test probe (never in the game): added to StarterPlayerScripts in Edit mode for one playtest, removed before
-- saving. It lets a server test script (run through the Studio MCP) drive and read the client:
--   Workspace attribute ProbeSelect = "<island id>" selects that island like a tap ("" clears);
--   Workspace attribute ProbeAudit = <any new number> sends a report of what this client really draws.
--   Workspace attribute ProbeCam = <CFrame> holds the camera there (nil gives it back);
--   Workspace attribute ProbeHud = "art" hides the HUD and every BillboardGui (art-only pictures), "all" shows them.
--   Workspace attribute ProbeLocal = "Name=value;Name=value" sets Workspace attributes on this client only (nil, true,
--     false, numbers, other text as text): switches on/off for the performance comparison.
--   Q23: FORT / EV lines every phase (the badge's state for every fort, the board tags shown, the moves into fort
--     islands with the badge each mover faced); LABELS (island names enabled); ProbeWhale = <n> compares the running
--     whale with a fresh computation from the server clock (what a late joiner builds).
--   Workspace attribute ProbePerf = "<label>:<seconds>:<n>" samples every frame for that long and sends frame time,
--     render CPU / GPU time (median, p95), memory by tag and instance counts.
--   Workspace attribute ProbeWhaleCam = <studs> follows this client's whale from the board side at that distance and
--     sends "WHALE tracks [..]" (clip lengths: 4 Swim, 10 Surface, 8 Dive) whenever its clip changes (nil stops).
--   Workspace attribute ProbeKill = "Name;Name" removes Workspace objects of those names on this client (a cost split).
--   Q24: Workspace attribute ProbeIntrude = "<label>" lists every drawn thing inside the camera view that is not part
--     of the board (by top-level Workspace object, with examples): the harbor intrusion check. Characters count too.
-- Lines go to ReplicatedStorage.StageEReport (a RemoteEvent the test script creates and prints).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")
local Stats = game:GetService("Stats")

local client = Players.LocalPlayer:WaitForChild("PlayerScripts"):WaitForChild("Client")
local Orders = require(client:WaitForChild("Match"):WaitForChild("Orders")) :: any

local remote = ReplicatedStorage:WaitForChild("StageEReport", 60) :: RemoteEvent?

local function send(line: string)
	if remote then
		remote:FireServer(line)
	end
end

local function count(root: Instance): { [string]: number }
	local c = { parts = 0, mesh = 0, union = 0, decal = 0, texture = 0, particle = 0, beam = 0, sa = 0, light = 0, gui = 0 }
	local function add(d: Instance)
		if d:IsA("MeshPart") then
			c.mesh += 1
			c.parts += 1
		elseif d:IsA("UnionOperation") then
			c.union += 1
			c.parts += 1
		elseif d:IsA("BasePart") then
			c.parts += 1
		elseif d:IsA("Texture") then
			c.texture += 1
		elseif d:IsA("Decal") then
			c.decal += 1
		elseif d:IsA("ParticleEmitter") then
			c.particle += 1
		elseif d:IsA("Beam") then
			c.beam += 1
		elseif d:IsA("SurfaceAppearance") then
			c.sa += 1
		elseif d:IsA("Light") then
			c.light += 1
		elseif d:IsA("BillboardGui") or d:IsA("SurfaceGui") then
			c.gui += 1
		end
	end
	add(root)
	for _, d in root:GetDescendants() do
		add(d)
	end
	return c
end

local function fmt(name: string, c: { [string]: number }): string
	local s = name
	for _, k in { "parts", "mesh", "union", "decal", "texture", "particle", "beam", "sa", "light", "gui" } do
		if c[k] > 0 then
			s ..= ` {k}={c[k]}`
		end
	end
	return s
end

local function audit()
	send(`AUDIT begin primitives={Stats.PrimitivesCount} mem={math.round(Stats:GetTotalMemoryUsageMb())}MB tex={math.round(Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.GraphicsTexture))}MB meshes={math.round(Stats:GetMemoryUsageMbForTag(Enum.DeveloperMemoryTag.GraphicsMeshParts))}MB`)
	for _, child in Workspace:GetChildren() do
		if child:IsA("Folder") or child:IsA("Model") then
			send("AUDIT ws " .. fmt(child.Name, count(child)))
			if child.Name == "Bay" or child.Name == "Lobby" or child.Name == "Harbor" then
				for _, sub in child:GetChildren() do
					send("AUDIT ws   " .. fmt(child.Name .. "/" .. sub.Name, count(sub)))
				end
			end
		end
	end
	local art = Workspace:FindFirstChild("ClientIslandArt")
	if art then
		for _, island in art:GetChildren() do
			local lod = "?"
			local rings = 0
			local fort = "-"
			local mesh = ""
			for _, c in island:GetChildren() do
				if c.Name:match("^LOD") then
					lod = c.Name
					local land = c:FindFirstChild("Island")
					if land and land:IsA("MeshPart") then
						mesh = `{land.MeshId:match("%d+$") or "?"} {land.Material.Name} vc`
					end
					if c:FindFirstChild("Fort") then
						fort = "fort"
					end
				elseif c.Name == "Ring" then
					rings += 1
				end
			end
			send(`AUDIT island {island.Name} {lod} mesh={mesh} ringParts={rings} {fort}`)
		end
	else
		send("AUDIT island art OFF")
	end
	local ships = Workspace:FindFirstChild("ClientShips")
	if ships then
		for _, m in ships:GetChildren() do
			if m:IsA("Model") then
				local c = count(m)
				local kind = if m:GetAttribute("ShipLook") then tostring(m:GetAttribute("ShipLook")) else (if m:FindFirstChild("LOD1") then "v2" else "v1")
				send(`AUDIT ship {m.Name} {kind} parts={c.parts} mesh={c.mesh} particle={c.particle}`)
				break -- one ship is enough to know the per-ship cost
			end
		end
	end
	local water = Workspace:FindFirstChild("Bay") and (Workspace :: any).Bay:FindFirstChild("Sea") and (Workspace :: any).Bay.Sea:FindFirstChild("Water")
	if water then
		send(`AUDIT water {water.Material.Name} {water.Color:ToHex()} refl={water.Reflectance} tex={#water:GetChildren()}`)
	end
	send("AUDIT end")
end

Workspace:GetAttributeChangedSignal("ProbeSelect"):Connect(function()
	local id = Workspace:GetAttribute("ProbeSelect")
	Orders.select(if type(id) == "string" and id ~= "" then id else nil)
end)
Workspace:GetAttributeChangedSignal("ProbeAudit"):Connect(audit)

local RunService = game:GetService("RunService")
Workspace:GetAttributeChangedSignal("ProbeCam"):Connect(function()
	local cf = Workspace:GetAttribute("ProbeCam")
	pcall(function()
		RunService:UnbindFromRenderStep("ProbeCam")
	end)
	if typeof(cf) == "CFrame" then
		RunService:BindToRenderStep("ProbeCam", Enum.RenderPriority.Last.Value + 5, function()
			local cam = Workspace.CurrentCamera
			cam.CameraType = Enum.CameraType.Scriptable
			cam.CFrame = cf
			cam.FieldOfView = 50
		end)
	else
		Workspace.CurrentCamera.CameraType = Enum.CameraType.Custom
	end
end)

local hiddenGuis: { [Instance]: boolean } = {}
Workspace:GetAttributeChangedSignal("ProbeHud"):Connect(function()
	local mode = Workspace:GetAttribute("ProbeHud")
	if mode == "art" then
		for _, g in Players.LocalPlayer:WaitForChild("PlayerGui"):GetChildren() do
			if g:IsA("ScreenGui") and g.Enabled then
				hiddenGuis[g] = true
				g.Enabled = false
			end
		end
		local all = Workspace:GetDescendants()
		for _, g in Players.LocalPlayer.PlayerGui:GetDescendants() do
			table.insert(all, g)
		end
		for _, g in all do
			if g:IsA("BillboardGui") and g.Enabled then
				hiddenGuis[g] = true
				g.Enabled = false
			end
		end
	else
		for g in hiddenGuis do
			if g.Parent then
				(g :: any).Enabled = true
			end
		end
		table.clear(hiddenGuis)
	end
end)
Workspace:GetAttributeChangedSignal("ProbeLocal"):Connect(function()
	local spec = Workspace:GetAttribute("ProbeLocal")
	if type(spec) ~= "string" then
		return
	end
	for pair in string.gmatch(spec, "[^;]+") do
		local k, v = string.match(pair, "^%s*([%w_]+)%s*=%s*(.-)%s*$")
		if k then
			local value: any = v
			if v == "nil" then
				value = nil
			elseif v == "true" then
				value = true
			elseif v == "false" then
				value = false
			elseif tonumber(v) then
				value = tonumber(v)
			end
			Workspace:SetAttribute(k, value)
		end
	end
	send("LOCAL set " .. spec)
end)

local RunService = game:GetService("RunService")
local function stat(list: { number }, q: number): number
	if #list == 0 then
		return 0
	end
	local c = table.clone(list)
	table.sort(c)
	return c[math.clamp(math.ceil(#c * q), 1, #c)]
end
Workspace:GetAttributeChangedSignal("ProbePerf"):Connect(function()
	local spec = Workspace:GetAttribute("ProbePerf")
	if type(spec) ~= "string" then
		return
	end
	local label, secs = string.match(spec, "^([^:]+):([%d%.]+)")
	local seconds = tonumber(secs) or 10
	local dts, cpu, gpu, frame, amb = {}, {}, {}, {}, {}
	local t0 = os.clock()
	-- Q29: the ambient script's own time every frame (AmbientLive.lastMs), so its percentiles sit beside render's
	local ambM = client.Match:FindFirstChild("Ambient") and client.Match.Ambient:FindFirstChild("AmbientLive")
	local okAm, AmbL = pcall(require, ambM :: ModuleScript)
	local conn = RunService.RenderStepped:Connect(function(dt)
		table.insert(dts, dt * 1000)
		if okAm and AmbL and type(AmbL.lastMs) == "number" then
			table.insert(amb, AmbL.lastMs)
		end
		local st = Stats :: any
		local okC, c = pcall(function()
			return st.RenderCPUFrameTime
		end)
		local okG, g = pcall(function()
			return st.RenderGPUFrameTime
		end)
		local okF, fr = pcall(function()
			return st.FrameTime
		end)
		if okC and type(c) == "number" then
			table.insert(cpu, c * 1000)
		end
		if okG and type(g) == "number" then
			table.insert(gpu, g * 1000)
		end
		if okF and type(fr) == "number" then
			table.insert(frame, fr * 1000)
		end
	end)
	while os.clock() - t0 < seconds do
		task.wait(0.25)
	end
	conn:Disconnect()
	local function line(name: string, list: { number }): string
		return string.format("%s med %.2f p95 %.2f p99 %.2f max %.2f", name, stat(list, 0.5), stat(list, 0.95), stat(list, 0.99), stat(list, 1))
	end
	local parts, meshes, all = 0, 0, 0
	for _, d in Workspace:GetDescendants() do
		all += 1
		if d:IsA("BasePart") then
			parts += 1
			if d:IsA("MeshPart") then
				meshes += 1
			end
		end
	end
	local function tag(t: Enum.DeveloperMemoryTag): number
		local ok, v = pcall(function()
			return Stats:GetMemoryUsageMbForTag(t)
		end)
		return if ok then v else -1
	end
	send(string.format("PERF %s frames %d | %s | %s | %s | %s", label, #dts, line("dt", dts), line("renderCPU", cpu), line("renderGPU", gpu), line("frameTime", frame)))
	send(string.format("PERF %s %s | frames over 33 ms %d, over 50 ms %d", label, line("ambientMs", amb),
		(function() local n = 0 for _, v in dts do if v > 33.4 then n += 1 end end return n end)(),
		(function() local n = 0 for _, v in dts do if v > 50 then n += 1 end end return n end)()))
	send(string.format("PERF %s memory total %.0f MB, textures %.0f, meshparts %.0f, instances %.0f, particles %.0f, gui %.0f | workspace %d instances, %d parts (%d meshparts)",
		label, Stats:GetTotalMemoryUsageMb(), tag(Enum.DeveloperMemoryTag.GraphicsTexture), tag(Enum.DeveloperMemoryTag.GraphicsMeshParts),
		tag(Enum.DeveloperMemoryTag.Instances), tag(Enum.DeveloperMemoryTag.GraphicsParticles), tag(Enum.DeveloperMemoryTag.Gui), all, parts, meshes))
	local ok, prim = pcall(function()
		return (Stats :: any).PrimitivesCount
	end)
	local ok2, mov = pcall(function()
		return (Stats :: any).MovingPrimitivesCount
	end)
	send(string.format("PERF %s primitives %s moving %s", label, tostring(if ok then prim else "?"), tostring(if ok2 then mov else "?")))
	-- Q26: close-up copies alive (on screen + kept off screen) and the ones on screen
	local okA, IslandArt = pcall(require, client.Match:FindFirstChild("IslandArt") :: ModuleScript)
	local shown = {}
	for _, d in Workspace:GetDescendants() do
		if d.Name == "LOD0" and d:IsA("Model") and d.Parent then
			table.insert(shown, d.Parent.Name)
		end
	end
	table.sort(shown)
	send(string.format("PERF %s lod0 copies %s shown [%s]", label,
		tostring(if okA and IslandArt.lod0Copies then IslandArt.lod0Copies() else "?"), table.concat(shown, ",")))	-- Q27: the living world (Match/Ambient/AmbientLive): what is alive and its update cost since the last report
	local ambMod = client.Match:FindFirstChild("Ambient") and client.Match.Ambient:FindFirstChild("AmbientLive")
	local okB, Amb = pcall(require, ambMod :: ModuleScript)
	if okB and Amb and Amb.stats then
		local s = Amb.stats()
		send(string.format("PERF %s ambient run %s pod %s dolphins %d colonies %d gulls %d schools %d lamps %d smokes %d boats %d visitor %s myth %s dev %s | update ms avg %.3f max %.3f | parts %d", label,
			tostring(s.running), tostring(s.pod), s.dolphins, s.colonies, s.gulls, s.schools, s.lamps or 0, s.smokes or 0, s.boats or 0,
			tostring(s.visitor), tostring(s.myth), tostring(s.dev), s.msAvg, s.msMax,
			(function() local f = Workspace:FindFirstChild("AmbientLife") local n = 0 if f then for _, d in f:GetDescendants() do if d:IsA("BasePart") then n += 1 end end end return n end)()))
	end
end)
-- Q23 checks ------------------------------------------------------------------------------------------------
local MatchState = require(client.Match:WaitForChild("MatchState")) :: any
local FortDefence = require(client.Match:WaitForChild("FortDefence")) :: any
local WhaleSchedule = require(client.Match.Whale:WaitForChild("WhaleSchedule")) :: any
local WhaleBrain = require(client.Match.Whale:WaitForChild("WhaleBrain")) :: any
local WhalePath = require(client.Match.Whale:WaitForChild("WhalePath")) :: any

local function labels(): string
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	local on, all = 0, 0
	if list then
		for _, d in list:GetDescendants() do
			if d:IsA("BillboardGui") and d.Name == "Label" then
				all += 1
				if d.Enabled then
					on += 1
				end
			end
		end
	end
	return `LABELS {on}/{all} enabled (phase {MatchState.phase}, in match {tostring(MatchState.inMatch())})`
end

local function tags(): string
	local folder = Players.LocalPlayer.PlayerGui:FindFirstChild("DefenceTags")
	local names = {}
	if folder then
		for _, g in folder:GetChildren() do
			if g:IsA("BillboardGui") and g.Enabled then
				local label = g:FindFirstChildWhichIsA("TextLabel", true)
				table.insert(names, g.Name .. "=" .. (if label then label.Text else "?"))
			end
		 end
	end
	table.sort(names)
	return table.concat(names, " ")
end

local lastKey = ""
MatchState.onChanged(function()
	local board = MatchState.board
	if not board then
		return
	end
	local key = `{MatchState.match}:{board.turn}:{MatchState.phase}`
	if key == lastKey then
		return
	end
	lastKey = key
	task.delay(0.6, function() -- after FortDefence.refresh ran for this state
		local parts = {}
		for id, has in board.forts do
			if has then
				local st = FortDefence.state(board, id)
				local owner = board.owners[id] or 0
				local occ = "-"
				for sid, sh in board.ships do
					if sh.at == id then
						occ = `{sid}/s{sh.owner}`
					end
				end
				table.insert(parts, `{id}:o{owner}:occ{occ}:{tostring(st)}`)
			end
		end
		table.sort(parts)
		send(`FORT m{MatchState.match} t{board.turn} {MatchState.phase} fog={tostring(MatchState.fog)} me={MatchState.mySeat} | {table.concat(parts, " ")} | tags: {tags()}`)
		if MatchState.phase == "report" and MatchState.before then
			local before = MatchState.before
			for _, e in MatchState.events do
				local to = e.to or e.island
				if to and before.forts[to] then
					local badge = FortDefence.state(before, to)
					send(`EV t{board.turn} {e.kind} ship {tostring(e.ship)} seat {tostring(e.seat)} {tostring(e.from)}->{to} amount {tostring(e.amount)} power {tostring(e.power)} by {tostring(e.by)} | fort owner {tostring(before.owners[to])} badge {tostring(badge)}`)
				elseif e.kind == "fort" or e.kind == "fortBuilt" or e.kind == "built" then
					send(`EV t{board.turn} {e.kind} {tostring(e.island)} seat {tostring(e.seat)}`)
				end
			end
		end
	end)
end)

Workspace:GetAttributeChangedSignal("ProbeLabels"):Connect(function()
	send(labels())
end)

Workspace:GetAttributeChangedSignal("ProbePanel"):Connect(function()
	-- the island panel's defence tag (FortDefence.panel marks it with the attribute "For")
	local found = {}
	for _, d in Players.LocalPlayer.PlayerGui:GetDescendants() do
		if d:GetAttribute("For") ~= nil then
			local label = d:FindFirstChildWhichIsA("TextLabel", true)
			table.insert(found, `{tostring(d:GetAttribute("For"))}={if label then label.Text else "?"} visible={tostring((d :: any).Visible)}`)
		end
	end
	send(`PANEL selected {tostring(Orders.selected)}: {table.concat(found, " ")}`)
end)

Workspace:GetAttributeChangedSignal("ProbeWhale"):Connect(function()
	local art = Workspace:FindFirstChild("WhaleArt")
	local whale = art and art:FindFirstChildWhichIsA("Model")
	if not whale then
		send("WHALE none running")
		return
	end
	local skip = Workspace:GetAttribute("DevWhaleSkip")
	local now = Workspace:GetServerTimeNow() + (if type(skip) == "number" then skip else 0)
	local fresh = WhaleSchedule.at(now, MatchState.match, function(seed: number, t: number)
		local rng = Random.new(seed)
		return WhaleBrain.atTime({ path = WhalePath, random = function()
			return rng:NextNumber()
		end }, t)
	end)
	local pivot = whale:GetPivot().Position
	local shown = false
	for _, d in whale:GetDescendants() do
		if d:IsA("BasePart") and d.LocalTransparencyModifier < 1 and string.match(d.Name, "^Whale_LOD") then
			shown = true
		end
	end
	local gap = (Vector3.new(fresh.brain.x, 0, fresh.brain.z) - Vector3.new(pivot.X, 0, pivot.Z)).Magnitude
	send(string.format("WHALE watch %d state %s fresh (%.2f, %.2f) running (%.2f, %.2f) gap %.3f studs | fresh shown %s, running shown %s",
		fresh.k, fresh.brain.state, fresh.brain.x, fresh.brain.z, pivot.X, pivot.Z, gap, tostring(fresh.brain.state ~= "Under"), tostring(shown)))
end)
-- a fort capture and the badge's states, on the live scenario board through the real rules engine (Rules.resolve):
-- the helpfort scenario's "kept" variant (seat 2 keeps its help promise: 3 against 1 + fort, seat 1 takes G1)
Workspace:GetAttributeChangedSignal("ProbeFortCapture"):Connect(function()
	local Rules = require(ReplicatedStorage.Shared.Rules) :: any
	local board = MatchState.board
	if not board or not board.forts.G1 then
		send("CAPTURE no helpfort board")
		return
	end
	local offer = { id = 1, kind = "help", from = 1, to = 2, turn = board.turn, ship = 1, island = "G1" }
	local pacted = Rules.addPact(Rules.copy(board), offer)
	local kept = { moves = { [1] = { kind = "move", to = "G1" }, [2] = { kind = "support", ship = 1 }, [3] = { kind = "support", ship = 1, to = "G1" } }, builds = {}, forts = {} }
	local alone = { moves = { [1] = { kind = "move", to = "G1" }, [2] = { kind = "support", ship = 1 } }, builds = {}, forts = {} }
	local function line(label: string, b: any, evs: { any }?)
		local ev = {}
		for _, e in evs or {} do
			if e.to == "G1" or e.island == "G1" then
				table.insert(ev, `{e.kind} ship {tostring(e.ship)} amount {tostring(e.amount)} power {tostring(e.power)} by {tostring(e.by)}`)
			end
		end
		local occ = "-"
		for sid, sh in b.ships do
			if sh.at == "G1" then
				occ = `{sid}/s{sh.owner}`
			end
		end
		send(`CAPTURE {label}: G1 owner {tostring(b.owners.G1)} fort {tostring(b.forts.G1)} occ {occ} badge {tostring(FortDefence.state(b, "G1"))} | {table.concat(ev, "; ")}`)
	end
	line("before", board)
	local a1, e1 = Rules.resolve(pacted, kept)
	line("kept (3 vs 1+fort)", a1, e1)
	local a2, e2 = Rules.resolve(Rules.copy(board), alone)
	line("alone (2 vs 1+fort)", a2, e2)
	local empty = Rules.copy(board)
	for sid, sh in empty.ships do
		if sh.at == "G1" then
			empty.ships[sid] = nil
		end
	end
	line("owner's ship gone", empty)
	local a3, e3 = Rules.resolve(empty, { moves = { [1] = { kind = "move", to = "G1" } }, builds = {}, forts = {} })
	line("1 vs empty fort", a3, e3)
	for _, st in { "active", "idle", "unknown" } do
		local tag = FortDefence.tag(st)
		local label = tag:FindFirstChildWhichIsA("TextLabel", true)
		send(`TAG {st} = {if label then label.Text else "?"}`)
		tag:Destroy()
	end
end)
-- whale camera and cost split ------------------------------------------------------------------------------
Workspace:GetAttributeChangedSignal("ProbeWhaleCam"):Connect(function()
	local d = Workspace:GetAttribute("ProbeWhaleCam")
	pcall(function()
		RunService:UnbindFromRenderStep("ProbeWhaleCam")
	end)
	if type(d) ~= "number" then
		Workspace.CurrentCamera.CameraType = Enum.CameraType.Custom
		return
	end
	local last = "?"
	RunService:BindToRenderStep("ProbeWhaleCam", Enum.RenderPriority.Last.Value + 6, function()
		local folder = Workspace:FindFirstChild("WhaleArt")
		local m = folder and folder:FindFirstChildWhichIsA("Model")
		if not m then
			return
		end
		local p = m:GetPivot().Position
		local look = Vector3.new(p.X, 0, p.Z)
		local inward = if look.Magnitude > 1 then -look.Unit else Vector3.new(0, 0, 1)
		local cam = Workspace.CurrentCamera
		cam.CameraType = Enum.CameraType.Scriptable
		cam.CFrame = CFrame.lookAt(look + inward * d + Vector3.new(0, d * 0.45, 0), look)
		cam.FieldOfView = 50
		local names = {}
		local an = m:FindFirstChildWhichIsA("Animator", true)
		if an then
			for _, t in (an :: Animator):GetPlayingAnimationTracks() do
				if t.WeightCurrent > 0.5 then
					table.insert(names, string.format("%.0f", t.Length))
				end
			end
		end
		table.sort(names)
		local sNames = table.concat(names, ",")
		if sNames ~= last then
			last = sNames
			send(string.format("WHALE tracks [%s] at %d y %.1f", sNames, DateTime.now().UnixTimestampMillis, p.Y))
		end
	end)
end)
Workspace:GetAttributeChangedSignal("ProbeKill"):Connect(function()
	local spec = Workspace:GetAttribute("ProbeKill")
	if type(spec) ~= "string" then
		return
	end
	local n = 0
	for name in string.gmatch(spec, "[^;]+") do
		for _, d in Workspace:GetDescendants() do
			if d.Name == name then
				d:Destroy()
				n += 1
			end
		end
	end
	send("KILL " .. spec .. " removed " .. n)
end)
-- Q24: what is drawn in view that does not belong to the board
local BOARD = {
	Bay = true, ClientIslandArt = true, ClientSeaV2 = true, ClientShips = true, ClientOrders = true, ClientTargets = true,
	ClientForts = true, ClientFog = true, ClientHarborMarker = true, ClientSelection = true, WhaleArt = true, Terrain = true,
	Camera = true, BoardLanes = true, BoardLanes_far = true, BoardLanes_mid = true, BoardLanes_near = true,
}
Workspace:GetAttributeChangedSignal("ProbeIntrude"):Connect(function()
	local label = Workspace:GetAttribute("ProbeIntrude")
	if type(label) ~= "string" then
		return
	end
	task.wait(0.3)
	local camera = Workspace.CurrentCamera
	local vp = camera.ViewportSize
	local function inView(p: Vector3): boolean
		local s, on = camera:WorldToViewportPoint(p)
		return on and s.Z > 0 and s.X >= 0 and s.Y >= 0 and s.X <= vp.X and s.Y <= vp.Y
	end
	local byRoot: { [string]: { n: number, ex: { string } } } = {}
	local function note(root: string, what: string)
		local r = byRoot[root]
		if not r then
			r = { n = 0, ex = {} }
			byRoot[root] = r
		end
		r.n += 1
		if #r.ex < 6 and not table.find(r.ex, what) then
			table.insert(r.ex, what)
		end
	end
	for _, top in Workspace:GetChildren() do
		if not BOARD[top.Name] then
			local list = top:GetDescendants()
			table.insert(list, top)
			for _, d in list do
				if d:IsA("BasePart") and d.Transparency < 0.98 and d.LocalTransparencyModifier < 0.98 then
					local cf, size = d.CFrame, d.Size / 2
					local seen = inView(cf.Position)
					if not seen then
						for _, sx in { -1, 1 } do
							for _, sy in { -1, 1 } do
								for _, sz in { -1, 1 } do
									if not seen and inView(cf * Vector3.new(size.X * sx, size.Y * sy, size.Z * sz)) then
										seen = true
									end
								end
							end
						end
					end
					-- the sea part is part of the board even though it is huge
					if seen then
						local model = d:FindFirstAncestorOfClass("Model")
						note(top.Name, (if model and model ~= top then model.Name .. "/" else "") .. d.Name)
					end
				elseif (d:IsA("BillboardGui") or d:IsA("SurfaceGui")) and d.Enabled then
					local a = d.Parent
					if a and a:IsA("BasePart") and inView(a.Position) then
						note(top.Name, "gui:" .. d.Name)
					end
				elseif (d:IsA("ParticleEmitter") or d:IsA("Light") or d:IsA("Beam")) and (d :: any).Enabled then
					local a = d.Parent
					if a and a:IsA("BasePart") and inView(a.Position) then
						note(top.Name, d.ClassName .. ":" .. d.Name)
					end
				end
			end
		end
	end
	local parts = {}
	local total = 0
	for root, r in byRoot do
		total += r.n
		table.insert(parts, `{root}={r.n} [{table.concat(r.ex, ", ")}]`)
	end
	table.sort(parts)
	local v1, v1n = 0, 0
	local dock = Workspace:FindFirstChild("Dock")
	local ms = dock and dock:FindFirstChild("MooredShip")
	if ms then
		for _, p in ms:GetDescendants() do
			if p:IsA("BasePart") and p.Name ~= "Root" and p.Transparency < 0.98 then
				v1n += 1
				if p.LocalTransparencyModifier < 0.98 then
					v1 += 1
				end
			end
		end
	end
	table.insert(parts, `v1ship drawn {v1}/{v1n}, v2 {tostring(Workspace:FindFirstChild("MooredShipV2") ~= nil)}`)
	local cf = camera.CFrame
	send(`INTRUDE {label} total={total} cam=({math.floor(cf.X)},{math.floor(cf.Y)},{math.floor(cf.Z)}) {table.concat(parts, " | ")}`)
end)
-- Q24: the new modules' state on this client
Workspace:GetAttributeChangedSignal("ProbeDiag"):Connect(function()
	local out = {}
	for _, name in { "SceneSplit", "SelectionMarks", "BoardLabels", "BoardDress", "StrategyCamera", "ShipArt" } do
		local ok, m = pcall(require, client.Match:FindFirstChild(name))
		if not ok then
			table.insert(out, name .. " ERR " .. tostring(m))
		else
			local bits = {}
			for _, fn in { "enabled", "seaQ24Enabled", "lanesQ24Enabled", "seaEnabled", "linesEnabled", "shown", "count", "distance", "isHidden", "closeCount" } do
				if type(m[fn]) == "function" then
					local ok2, v = pcall(m[fn])
					table.insert(bits, fn .. "=" .. tostring(if ok2 then v else "err"))
				end
			end
			table.insert(out, name .. " " .. table.concat(bits, ","))
		end
	end
	local sel = Workspace:FindFirstChild("ClientSelection")
	table.insert(out, "ClientSelection " .. tostring(sel and #sel:GetChildren()))
	local ships = Workspace:FindFirstChild("ClientShips")
	local ring = ships and ships:FindFirstChild("Selection")
	table.insert(out, "disc " .. tostring(ring and (ring :: any).Transparency))
	local sea = Workspace:FindFirstChild("ClientSeaV2")
	if sea then
		local t = sea:FindFirstChild("SeaQ24_1")
		table.insert(out, "seaQ24 attr " .. tostring(sea:GetAttribute("Q24")) .. " tile " .. tostring(t and (t :: any).Color))
	end
	for _, k in { "DevSelectionV3", "DevLabelsV2", "DevSeaQ24", "DevLanesQ24", "DevCameraV2", "DevSceneSplit" } do
		table.insert(out, k .. "=" .. tostring(Workspace:GetAttribute(k)))
	end
	send("DIAG " .. table.concat(out, " | "))
end)
-- Q28: watch close-up swaps. ProbeLodWatch = true reports, for every close-up copy that appears in an island, what
-- else that island shows at that moment and whether its meshes have arrived (ContentProvider fetch status), then how
-- long until every mesh of the copy is loaded.
local watchConn: RBXScriptConnection? = nil
Workspace:GetAttributeChangedSignal("ProbeLodWatch"):Connect(function()
	if watchConn then
		watchConn:Disconnect()
		watchConn = nil
	end
	if Workspace:GetAttribute("ProbeLodWatch") ~= true then
		return
	end
	local CP = game:GetService("ContentProvider")
	local art = Workspace:WaitForChild("ClientIslandArt", 10)
	if not art then
		send("LODW no ClientIslandArt")
		return
	end
	watchConn = art.DescendantAdded:Connect(function(d)
		if not (d:IsA("Model") and d.Name == "LOD0") then
			return
		end
		local island = d.Parent
		local t0 = os.clock()
		local others = {}
		for _, c in (island :: Instance):GetChildren() do
			if c ~= d and c:IsA("Model") then
				table.insert(others, c.Name)
			end
		end
		local function status(): (number, number, number, string)
			local ok, pend, total, firstBad = 0, 0, 0, ""
			for _, p in d:GetDescendants() do
				if p:IsA("MeshPart") and p.MeshId ~= "" then
					total += 1
					local st = CP:GetAssetFetchStatus(p.MeshId)
					if st == Enum.AssetFetchStatus.Success then
						ok += 1
					else
						pend += 1
						if firstBad == "" then
							firstBad = p.Name .. "=" .. st.Name
						end
					end
				end
			end
			return ok, pend, total, firstBad
		end
		local ok, pend, total, bad = status()
		send(string.format("LODW %s shown: meshes %d/%d loaded, %d not (%s); island also shows [%s]", island.Name, ok, total, pend, bad, table.concat(others, ",")))
		task.spawn(function()
			while d.Parent and os.clock() - t0 < 15 do
				local o2, p2 = status()
				if p2 == 0 then
					send(string.format("LODW %s all %d meshes loaded after %.2f s", island.Name, o2, os.clock() - t0))
					return
				end
				task.wait(0.05)
			end
			send(string.format("LODW %s still loading after %.2f s (or gone)", island.Name, os.clock() - t0))
		end)
	end)
	send("LODW watching")
end)
-- Q28: ProbeSwapLog = <any new value> prints what IslandArt's close-up preparation did (clone time, load time)
Workspace:GetAttributeChangedSignal("ProbeSwapLog"):Connect(function()
	local ok, IA = pcall(require, client.Match:FindFirstChild("IslandArt") :: ModuleScript)
	if ok and IA and IA.swapLog then
		send("SWAPLOG " .. table.concat(IA.swapLog, " | "))
	end
end)
send(labels())
send("PROBE ready")

-- Q28: ProbeAmbient = <any new value> sends AmbientLive's stats and what the close-up copies on screen hold
Workspace:GetAttributeChangedSignal("ProbeAmbient"):Connect(function()
	local ok, AL = pcall(require, client.Match.Ambient.AmbientLive)
	local bits = {}
	if ok then
		for k, v in AL.stats() do
			table.insert(bits, k .. "=" .. tostring(v))
		end
		table.sort(bits)
	end
	local art = Workspace:FindFirstChild("ClientIslandArt")
	local c = { Townsfolk = 0, HarborSound = 0, Folk = 0, Fort = 0, Sound = 0, HarborBoat = 0 }
	if art then
		for _, d in art:GetDescendants() do
			if c[d.Name] then
				c[d.Name] += 1
			end
			if d:IsA("Sound") and d.IsPlaying then
				c.Sound += 1
			end
		end
	end
	local cs = {}
	for k, v in c do
		table.insert(cs, k .. "=" .. v)
	end
	send("AMBIENT " .. table.concat(bits, " ") .. " | " .. table.concat(cs, " "))
end)

-- Q28: client errors and warnings go to the test script too (Studio Play logs only show the server)
game:GetService("LogService").MessageOut:Connect(function(msg, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		send("CLIENT " .. kind.Name .. " " .. msg:sub(1, 400))
	end
end)
do
	local hist = game:GetService("LogService"):GetLogHistory()
	for _, h in hist do
		if h.messageType == Enum.MessageType.MessageError then
			send("CLIENT earlier error " .. tostring(h.message):sub(1, 400))
		end
	end
end

-- Q28: ProbeMarks reports the board marks for a deterministic scenario: which islands show the contested zigzag (Zig
-- parts grouped by nearest island), the defence badges, and per island near the camera the thin ring's strength
-- (1 - transparency of its pieces) next to the torus's (owned or free ring part shown).
Workspace:GetAttributeChangedSignal("ProbeMarks"):Connect(function()
	local MapC = require(game:GetService("ReplicatedStorage").Shared.Config.Map) :: any
	local function nearest(p: Vector3): string
		local best, bd = "?", math.huge
		for _, isl in MapC.ISLANDS do
			local d = (Vector3.new(isl.x, 0, isl.z) - Vector3.new(p.X, 0, p.Z)).Magnitude
			if d < bd then
				best, bd = isl.id, d
			end
		end
		return best
	end
	local zig: { [string]: number } = {}
	local sel = Workspace:FindFirstChild("ClientSelection")
	if sel then
		for _, p in sel:GetChildren() do
			if p:IsA("BasePart") and p.Name == "Zig" then
				local id = nearest(p.Position)
				zig[id] = (zig[id] or 0) + 1
			end
		end
	end
	local zl = {}
	for id, n in zig do
		table.insert(zl, id .. ":" .. n)
	end
	table.sort(zl)
	local cam = Workspace.CurrentCamera
	local df = Workspace:GetAttribute("DevCameraFocus")
	local focus = if typeof(df) == "Vector3" then df else cam.Focus.Position
	local rings = {}
	local art = Workspace:FindFirstChild("ClientIslandArt")
	if art then
		for _, island in art:GetChildren() do
			local isl = MapC.get(island.Name)
			if isl and (Vector3.new(isl.x, 0, isl.z) - Vector3.new(focus.X, 0, focus.Z)).Magnitude < 60 then
				local thin, n, torus = 0, 0, "-"
				for _, d in island:GetDescendants() do
					if d:IsA("BasePart") and d.Name == "ThinRing" then
						thin += 1 - d.Transparency
						n += 1
					elseif d:IsA("BasePart") and d.Name == "Ring" then
						torus = string.format("%.2f", 1 - d.LocalTransparencyModifier)
					end
				end
				table.insert(rings, string.format("%s thin=%s torus=%s", island.Name, if n > 0 then string.format("%.2f", thin / n) else "-", torus))
			end
		end
	end
	table.sort(rings)
	local ev = {}
	for _, e in MatchState.events or {} do
		table.insert(ev, tostring(e.kind) .. (if e.to then ">" .. tostring(e.to) else ""))
	end
	local selOn = Workspace:GetAttribute("DevSelectionV3")
	send(string.format("MARKS cam=%.0f zig=[%s] tags=[%s] rings=[%s] sel=%s ev=[%s]", (cam.CFrame.Position - focus).Magnitude,
		table.concat(zl, " "), tags(), table.concat(rings, "; "), tostring(selOn), table.concat(ev, " "):sub(1, 200)))
end)

-- Q28: ProbeFortVis = true checks, 1 s after every phase change, that the forts the client draws match the board:
-- every island with a fort shows exactly one Fort model (at the level on screen), no island without one shows any, and
-- each shown flag has its owner's colour. Sends "FORTVIS t<turn> <phase> ok=<n> bad=[...] shown=[id:LOD:flag]".
local SeatsCfg = require(ReplicatedStorage.Shared.Config.Seats) :: any
local function fortVis()
	local board = MatchState.board
	local art = Workspace:FindFirstChild("ClientIslandArt")
	if not board or not art then
		send("FORTVIS no board or art")
		return
	end
	local bad, shown, ok = {}, {}, 0
	for _, island in art:GetChildren() do
		local id = island.Name
		local forts = {}
		for _, d in island:GetDescendants() do
			if d.Name == "Fort" and d:IsA("Model") then
				table.insert(forts, d)
			end
		end
		local want = board.forts[id] == true
		if want ~= (#forts > 0) or #forts > 1 then
			table.insert(bad, `{id}:want={tostring(want)}:shown={#forts}`)
		else
			ok += 1
		end
		for _, f in forts do
			local flag = f:FindFirstChild("FortFlag")
			local owner = board.owners[id] or 0
			local flagOk = "-"
			if flag and flag:IsA("BasePart") and owner > 0 then
				local c, w = flag.Color, SeatsCfg.color(owner)
				flagOk = if math.abs(c.R - w.R) + math.abs(c.G - w.G) + math.abs(c.B - w.B) < 0.03 then "ok" else "WRONG"
				if flagOk == "WRONG" then
					table.insert(bad, `{id}:flag`)
				end
			end
			table.insert(shown, `{id}:{(f.Parent :: Instance).Name}:o{owner}:{flagOk}`)
		end
	end
	table.sort(shown)
	send(`FORTVIS t{board.turn} {MatchState.phase} ok={ok} bad=[{table.concat(bad, " ")}] shown=[{table.concat(shown, " ")}]`)
end
local lastVis = ""
MatchState.onChanged(function()
	if Workspace:GetAttribute("ProbeFortVis") ~= true or not MatchState.board then
		return
	end
	local key = `{MatchState.match}:{MatchState.board.turn}:{MatchState.phase}`
	if key == lastVis then
		return
	end
	lastVis = key
	task.delay(1, fortVis)
end)
Workspace:GetAttributeChangedSignal("ProbeFortVisNow"):Connect(fortVis)

-- Q28 review clips only: ProbeFollow = "dolphin" / "humpback" / "shark" keeps the dev camera's focus on that animal
-- (models in Workspace.AmbientLife whose name contains the word, not parked under the map); nil stops. A test-camera
-- helper for recordings: the game itself never moves the camera toward an animal.
local followConn: RBXScriptConnection? = nil
Workspace:GetAttributeChangedSignal("ProbeFollow"):Connect(function()
	if followConn then
		followConn:Disconnect()
		followConn = nil
	end
	local word = Workspace:GetAttribute("ProbeFollow")
	if type(word) ~= "string" then
		return
	end
	word = string.lower(word)
	local smooth: Vector3? = nil
	followConn = RunService.RenderStepped:Connect(function(dt)
		local f = Workspace:FindFirstChild("AmbientLife")
		if not f then
			return
		end
		local sum, n = Vector3.zero, 0
		for _, d in f:GetDescendants() do
			if d:IsA("Model") and string.find(string.lower(d.Name), word, 1, true) then
				local p = d:GetPivot().Position
				if p.Y > -500 then
					sum += Vector3.new(p.X, 0, p.Z)
					n += 1
				end
			end
		end
		if n > 0 then
			local target = sum / n
			smooth = if smooth then smooth:Lerp(target, math.min(1, dt * 2)) else target
			Workspace:SetAttribute("DevCameraFocus", smooth)
		end
	end)
end)

-- Q28 review clips only: ProbeCloseCam = "dolphin" / "gull" / "fish" / "shark" / "humpback" puts the camera a few
-- studs from ONE such animal (the first not parked under the map) and keeps it there, after the strategy camera each
-- frame; ProbeCloseDist sets the distance (default 5). nil gives the camera back. Test-only: the game never does this.
local CLOSE_STEP = "ProbeCloseCam"
Workspace:GetAttributeChangedSignal("ProbeCloseCam"):Connect(function()
	pcall(RunService.UnbindFromRenderStep, RunService, CLOSE_STEP)
	local word = Workspace:GetAttribute("ProbeCloseCam")
	if type(word) ~= "string" then
		return
	end
	word = string.lower(word)
	local target: Model? = nil
	local eye: Vector3? = nil
	local spin = 0
	-- Q29: "cormorant" finds a perched cormorant on a close-up reef (Townsfolk models: matched by the bird's mesh)
	local birdMesh: string? = nil
	if word == "cormorant" then
		local t = game:GetService("ReplicatedStorage"):FindFirstChild("Assets")
		local b = t and t:FindFirstChild("Folk") and t.Folk:FindFirstChild("Cormorant") and t.Folk.Cormorant:FindFirstChild("Body")
		birdMesh = if b and b:IsA("MeshPart") then b.MeshId else nil
	end
	RunService:BindToRenderStep(CLOSE_STEP, Enum.RenderPriority.Last.Value + 5, function(dt)
		local f = Workspace:FindFirstChild(if birdMesh then "ClientIslandArt" else "AmbientLife")
		if not f then
			return
		end
		if not target or not target.Parent or target:GetPivot().Position.Y < -500 then
			target = nil
			for _, d in f:GetDescendants() do
				local body = birdMesh and d:IsA("Model") and d:FindFirstChild("Body")
				local isBird = if body then body:IsA("MeshPart") and (body :: MeshPart).MeshId == birdMesh else false
				if d:IsA("Model") and (isBird or (not birdMesh and string.find(string.lower(d.Name), word, 1, true))) and d:GetPivot().Position.Y > -500 then
					target = d
					break
				end
			end
		end
		if not target then
			return
		end
		local p = target:GetPivot().Position
		local look = Vector3.new(p.X, math.max(p.Y, -0.4), p.Z)
		local dist = Workspace:GetAttribute("ProbeCloseDist")
		local r = if type(dist) == "number" then dist else 5
		spin += dt * 0.12
		local want = look + Vector3.new(math.cos(spin) * r, r * 0.45, math.sin(spin) * r)
		eye = if eye then eye:Lerp(want, math.min(1, dt * 3)) else want
		Workspace.CurrentCamera.CFrame = CFrame.lookAt(eye :: Vector3, look)
	end)
end)

-- Q28 review clips only: ProbePair = "serpent" / "kraken" frames that legend and the nearest ship together (a scale
-- check): the dev camera's focus goes to their midpoint and its distance fits both. nil stops. Test-only.
local pairConn: RBXScriptConnection? = nil
Workspace:GetAttributeChangedSignal("ProbePair"):Connect(function()
	if pairConn then
		pairConn:Disconnect()
		pairConn = nil
	end
	local word = Workspace:GetAttribute("ProbePair")
	if type(word) ~= "string" then
		return
	end
	word = string.lower(word)
	local smooth: Vector3? = nil
	pairConn = RunService.RenderStepped:Connect(function(dt)
		local life, ships = Workspace:FindFirstChild("AmbientLife"), Workspace:FindFirstChild("ClientShips")
		if not life or not ships then
			return
		end
		local m: Vector3? = nil
		for _, d in life:GetDescendants() do
			if d:IsA("Model") and string.find(string.lower(d.Name), word, 1, true) and d:GetPivot().Position.Y > -500 then
				m = d:GetPivot().Position
				break
			end
		end
		if not m then
			return
		end
		local best: Vector3?, bestD = nil, math.huge
		for _, s in ships:GetChildren() do
			if s:IsA("Model") then
				local p = s:GetPivot().Position
				local d = (Vector3.new(p.X, 0, p.Z) - Vector3.new(m.X, 0, m.Z)).Magnitude
				if d < bestD then
					best, bestD = p, d
				end
			end
		end
		if not best then
			return
		end
		local mid = (Vector3.new(m.X, 0, m.Z) + Vector3.new(best.X, 0, best.Z)) / 2
		smooth = if smooth then smooth:Lerp(mid, math.min(1, dt * 2)) else mid
		Workspace:SetAttribute("DevCameraFocus", smooth)
		Workspace:SetAttribute("DevCameraDistance", math.clamp(bestD * 2.6, 70, 240))
	end)
end)
-- Q29: Workspace attribute ProbeBright = "<x>,<z>,<radius>" lists the solid, larger parts this client draws high
-- (above 9.5 studs) near that point, not island art: finds a stray box on a ship's mast at close zoom
Workspace:GetAttributeChangedSignal("ProbeBright"):Connect(function()
	local spec = Workspace:GetAttribute("ProbeBright")
	if type(spec) ~= "string" then
		return
	end
	local x, z, r = string.match(spec, "^([%-%d%.]+),([%-%d%.]+),([%d%.]+)")
	local at, rad = Vector3.new(tonumber(x) or 0, 0, tonumber(z) or 0), tonumber(r) or 40
	local found = {}
	for _, d in Workspace:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 0.4 and math.max(d.Size.X, d.Size.Y, d.Size.Z) > 0.4 then
			local c = d.Color
			local flat = Vector3.new(d.Position.X, 0, d.Position.Z)
			if (flat - at).Magnitude < rad and d.Position.Y > 9.5
				and not d:IsDescendantOf(Workspace:FindFirstChild("ClientIslandArt") or game) then
				table.insert(found, string.format("%s [%s] size %.2f,%.2f,%.2f y %.1f col %d,%d,%d tex %s", d:GetFullName(), d.ClassName,
					d.Size.X, d.Size.Y, d.Size.Z, d.Position.Y, c.R * 255, c.G * 255, c.B * 255,
					if d:IsA("MeshPart") then d.MeshId .. (if d:FindFirstChildWhichIsA("SurfaceAppearance") then " SA" else " noSA") else "-"))
			end
		end
	end
	send(string.format("BRIGHT %d: %s", #found, table.concat(found, " || ", 1, math.min(#found, 30))))
end)

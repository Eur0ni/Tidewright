--!strict
-- The Tide, sailed (Phase 3, 28 Nov 2026: Jakub put it in; prototypes/tide-sailing/README.md). ON by default; the
-- Workspace attribute "TideSailing" = false brings back the old straight glides (to compare).
--   * a move: the ship turns its bow to the target, sails out of its harbor round the island's edge, along a smooth
--     curve across the lane, round the target island and comes about into its berth; it bobs and heels in the turns
--     and leaves a foam wake
--   * a blocked move (bounce): sails out, meets the other side with puffs of cannon smoke, and turns back home
--   * pushed out: a jolt and a puff, then it limps off to its retreat island
--   * sunk: a puff, it heels over and goes down with a splash
-- Used by BoardView.playMoves / playTide; BoardView keeps the berths, the timings and the end-of-Tide snap.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)

local TideSailing = {}

local SIZE = { home = 22, great = 19, cove = 14, reef = 13 } -- same as tools/BuildWorld
-- studs of water kept between a ship's path and an island's edge: the same as a berth's (BoardView.berth, 8), or the
-- path wiggles out and in as the ship leaves (the wake drew a little loop at 11)
local CLEAR = 8
local SMOKE = "rbxasset://textures/particles/smoke_main.dds" -- Roblox's own smoke picture
local Y = 1.5 -- the ship model's pivot (its Hull box) sits this high: BoardView.berth

function TideSailing.enabled(): boolean
	return Workspace:GetAttribute("TideSailing") ~= false
end

local function centre(id: string): (Vector3, number)
	local island = Map.get(id) :: Map.Island
	return Vector3.new(island.x, Y, island.z), SIZE[island.kind] + CLEAR
end

-- Points round an island at `radius`, from angle a to angle b the short way, every ~25 degrees (not the ends).
local function arc(c: Vector3, radius: number, a: number, b: number): { Vector3 }
	local d = math.atan2(math.sin(b - a), math.cos(b - a))
	local steps = math.floor(math.abs(d) / math.rad(25))
	local points = {}
	for i = 1, steps do
		local t = a + d * i / (steps + 1)
		table.insert(points, c + Vector3.new(math.cos(t), 0, math.sin(t)) * radius)
	end
	return points
end

local function angleOf(c: Vector3, p: Vector3): number
	return math.atan2(p.Z - c.Z, p.X - c.X)
end

-- The waypoints from berth A to berth B: round A's edge to the side facing B, across, round B's edge to its berth.
function TideSailing.waypoints(from: CFrame, fromId: string, to: CFrame, toId: string): { Vector3 }
	local ca, ra = centre(fromId)
	local cb, rb = centre(toId)
	local dir = (cb - ca).Unit
	local exitA = ca + dir * ra
	local entryB = cb - dir * rb
	local points = { from.Position }
	for _, p in arc(ca, ra, angleOf(ca, from.Position), angleOf(ca, exitA)) do
		table.insert(points, p)
	end
	table.insert(points, exitA)
	table.insert(points, entryB)
	for _, p in arc(cb, rb, angleOf(cb, entryB), angleOf(cb, to.Position)) do
		table.insert(points, p)
	end
	table.insert(points, to.Position)
	return points
end

-- A dense, smooth polyline through the waypoints (Catmull-Rom), with the distance along it at every sample.
local function smooth(points: { Vector3 }): ({ Vector3 }, { number })
	local out: { Vector3 } = {}
	local n = #points
	for i = 1, n - 1 do
		local p0, p1, p2, p3 = points[math.max(1, i - 1)], points[i], points[i + 1], points[math.min(n, i + 2)]
		for s = 0, 7 do
			local t = s / 8
			local t2, t3 = t * t, t * t * t
			table.insert(out, 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
		end
	end
	table.insert(out, points[n])
	local lengths = { 0 }
	for i = 2, #out do
		lengths[i] = lengths[i - 1] + (out[i] - out[i - 1]).Magnitude
	end
	return out, lengths
end

-- Where along the path (0..1 of its length): position and heading.
local function sample(path: { Vector3 }, lengths: { number }, f: number): (Vector3, Vector3)
	local total = lengths[#lengths]
	local d = math.clamp(f, 0, 1) * total
	local i = 1
	while i < #path - 1 and lengths[i + 1] < d do
		i += 1
	end
	local span = math.max(lengths[i + 1] - lengths[i], 1e-6)
	local t = (d - lengths[i]) / span
	local pos = path[i]:Lerp(path[i + 1], t)
	local ahead = path[math.min(#path, i + 2)] - path[i]
	return pos, if ahead.Magnitude > 1e-3 then ahead.Unit else Vector3.new(0, 0, -1)
end

local function easeInOut(t: number): number
	return 0.5 - 0.5 * math.cos(math.pi * math.clamp(t, 0, 1))
end

-- The foam wake: two attachments at the stern and a Trail between them, on while the ship sails.
local function wake(model: Model): Trail?
	local root = model:FindFirstChild("Root") :: BasePart?
	if not root then
		return nil
	end
	local existing = root:FindFirstChild("Wake")
	if existing and existing:IsA("Trail") then
		return existing
	end
	local a0 = Instance.new("Attachment")
	a0.Name = "WakeL"
	a0.Position = Vector3.new(-1.7, 0.15, 7.4)
	a0.Parent = root
	local a1 = Instance.new("Attachment")
	a1.Name = "WakeR"
	a1.Position = Vector3.new(1.7, 0.15, 7.4)
	a1.Parent = root
	local trail = Instance.new("Trail")
	trail.Name = "Wake"
	trail.Attachment0 = a0
	trail.Attachment1 = a1
	trail.Lifetime = 1.4
	trail.Color = ColorSequence.new(Color3.fromRGB(226, 232, 236))
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1) })
	trail.WidthScale = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 2.2) })
	trail.LightInfluence = 0.6
	trail.Enabled = false
	trail.Parent = root
	return trail
end

-- A burst of grey smoke (and, for `splash`, white spray) at a point; cleaned up by itself.
function TideSailing.puff(at: Vector3, count: number, splash: boolean?)
	local holder = Instance.new("Part")
	holder.Name = "TidePuff"
	holder.Anchored = true
	holder.CanCollide = false
	holder.CanQuery = false
	holder.CanTouch = false
	holder.Transparency = 1
	holder.Size = Vector3.new(0.2, 0.2, 0.2)
	holder.CFrame = CFrame.new(at)
	local smoke = Instance.new("ParticleEmitter")
	smoke.Texture = SMOKE
	smoke.Color = ColorSequence.new(if splash then Color3.fromRGB(232, 238, 242) else Color3.fromRGB(196, 190, 182))
	smoke.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 2.5), NumberSequenceKeypoint.new(1, 8) })
	smoke.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1) })
	smoke.Lifetime = NumberRange.new(1.0, 1.6)
	smoke.Speed = NumberRange.new(3, 7)
	smoke.SpreadAngle = Vector2.new(180, 180)
	smoke.Drag = 2
	smoke.Acceleration = Vector3.new(0, if splash then -6 else 3, 0)
	smoke.LightInfluence = 0.8
	smoke.Rate = 0
	smoke.Parent = holder
	holder.Parent = Workspace
	smoke:Emit(count)
	task.delay(2.5, function()
		holder:Destroy()
	end)
end

export type Run = { alive: () -> boolean }

-- Moves `model` along a path over `seconds`, bow forward, bobbing and heeling; the first and last bits turn it from
-- and into the given start / end orientations. Calls `done` at the end (if still alive).
local function run(model: Model, path: { Vector3 }, lengths: { number }, seconds: number, startCF: CFrame, endCF: CFrame?, alive: () -> boolean, done: (() -> ())?, from: number?, to: number?)
	local f0, f1 = from or 0, to or 1
	local trail = wake(model)
	if trail then
		trail.Enabled = true
	end
	local t0 = os.clock()
	local lastLook: Vector3? = nil
	local heel = 0
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function(dt)
		if not alive() or not model.Parent then
			conn:Disconnect()
			if trail then
				trail.Enabled = false
			end
			return
		end
		local t = math.clamp((os.clock() - t0) / seconds, 0, 1)
		local f = f0 + (f1 - f0) * easeInOut(t)
		local pos, look = sample(path, lengths, f)
		if f1 < f0 then
			look = -look -- sailing a path backwards
		end
		-- heel into turns (how fast the heading swings), bob on the swell
		if lastLook then
			local turn = lastLook:Cross(look).Y / math.max(dt, 1 / 240)
			heel += (math.clamp(-turn * 0.18, -0.2, 0.2) - heel) * math.min(1, dt * 4)
		end
		lastLook = look
		local clock = os.clock()
		local cf = CFrame.lookAt(pos + Vector3.new(0, math.sin(clock * 2.4) * 0.25, 0), pos + look)
			* CFrame.Angles(math.sin(clock * 1.7) * 0.025, 0, heel)
		-- turn out of the berth at the start, into the end orientation at the end
		local blendIn = math.clamp(t / 0.15, 0, 1)
		if blendIn < 1 then
			cf = startCF:Lerp(cf, easeInOut(blendIn))
		end
		if endCF then
			local blendOut = math.clamp((t - 0.85) / 0.15, 0, 1)
			if blendOut > 0 then
				cf = cf:Lerp(endCF, easeInOut(blendOut))
			end
		end
		model:PivotTo(cf)
		if t >= 1 then
			conn:Disconnect()
			if trail then
				trail.Enabled = false
			end
			if done and alive() then
				done()
			end
		end
	end)
end

-- A move: sail from berth to berth.
function TideSailing.move(model: Model, fromId: string, from: CFrame, toId: string, to: CFrame, seconds: number, alive: () -> boolean)
	local path, lengths = smooth(TideSailing.waypoints(from, fromId, to, toId))
	run(model, path, lengths, seconds, from, to, alive)
end

-- A blocked move: out to where the lanes meet near the target, smoke, and back to its own berth.
function TideSailing.bounce(model: Model, fromId: string, from: CFrame, toId: string, to: CFrame, seconds: number, alive: () -> boolean)
	local path, lengths = smooth(TideSailing.waypoints(from, fromId, to, toId))
	local reach = 0.55
	run(model, path, lengths, seconds * 0.45, from, nil, alive, function()
		local pos, look = sample(path, lengths, reach)
		TideSailing.puff(pos + look * 6 + Vector3.new(0, 3, 0), 14)
		task.delay(seconds * 0.1, function()
			if alive() then
				run(model, path, lengths, seconds * 0.45, model:GetPivot(), from, alive, nil, reach, 0)
			end
		end)
	end, 0, reach)
end

-- Pushed out: a jolt and a puff where it lay, then sail to the retreat island's berth.
function TideSailing.pushed(model: Model, fromId: string, from: CFrame, toId: string, to: CFrame, seconds: number, alive: () -> boolean)
	TideSailing.puff(from.Position + Vector3.new(0, 3, 0), 16)
	model:PivotTo(from * CFrame.Angles(0, math.rad(22), math.rad(10)))
	local path, lengths = smooth(TideSailing.waypoints(from, fromId, to, toId))
	run(model, path, lengths, seconds, model:GetPivot(), to, alive)
end

-- Sunk: a puff, then it heels over and goes down with a splash.
function TideSailing.sink(model: Model, seconds: number, alive: () -> boolean)
	local start = model:GetPivot()
	TideSailing.puff(start.Position + Vector3.new(0, 3, 0), 16)
	task.delay(seconds * 0.35, function()
		if alive() then
			TideSailing.puff(start.Position, 18, true)
		end
	end)
	local t0 = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function()
		if not alive() or not model.Parent then
			conn:Disconnect()
			return
		end
		local t = math.clamp((os.clock() - t0) / seconds, 0, 1)
		local e = t * t
		model:PivotTo(start * CFrame.new(0, -7 * e, 0) * CFrame.Angles(math.rad(12) * e, 0, math.rad(70) * easeInOut(t)))
		if t >= 1 then
			conn:Disconnect()
		end
	end)
end

return TideSailing

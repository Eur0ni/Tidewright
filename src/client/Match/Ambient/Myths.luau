--!strict
-- Myths (Q27 Phase 6, DEVELOPMENT ONLY): a glimpse of the Kraken or the Sea Serpent far out at the bay's edge
-- (MythPlan). AmbientLive runs this only when the dev switches are on AND Workspace.DevMyths == true (off by default,
-- even in dev builds); public players never see it. Studio: DevMythNow = "kraken" / "serpent" starts one now at the
-- clear edge spot toward the camera's focus.
-- What it may do: rise, move a little, sink again, with splashes. What it never does: attack, come near a lane, ring,
-- island or ship, move or lock the camera, show a cutscene or any text, or reveal anything about the match.
--
-- Kraken v2 (Q28 redesign, code-driven bones, Rig): the animal stays under the water, lying flat. One by one, five of
-- its eight arms rise in low heavy arches (one only curls its tip out), writhe slowly and sink again; the two long
-- tentacles never surface. The mantle stays under the surface (Q28: its hump inside a ring of arms read as a spider).
-- Sea Serpent v2: swims through the water, not over it: a travelling wave runs back along its body, slower than it
-- swims, so its head and two or three curved body sections rise out of the water and slide back under.

local Workspace = game:GetService("Workspace")

local MythPlan = require(script.Parent.MythPlan)

local Myths = {}
Myths.__index = Myths

local SEA_Y = 0
Myths.RISE = 3.5 -- seconds to surface and to sink

local function ease(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- rig: a pooled Rig of ReplicatedStorage.Assets.Myths.Kraken / Serpent; fx: AmbientLive's splash emitter
function Myths.new(s: MythPlan.Sighting, start: number, rig: any, folder: Instance, fx: any)
	local self = setmetatable({}, Myths) :: any
	self.s = s
	self.start = start
	self.stop = start + s.dur
	self.rig = rig
	self.fx = fx
	self.splashed = { rise = false, sink = false }
	rig.model.Parent = folder
	-- the kraken's arms: their outward directions in the body frame, read from the rest pose (the rig is new and still
	-- unposed here), so the import's axes cannot turn an arm the wrong way
	self.arms = {}
	if s.kind == "kraken" then
		local pivot = rig.model:GetPivot()
		-- which arms surface, in what order (by arm number from the rest pose), and how far: 1 = a full arch, 0.45 = a
		-- tip curling out. The sighting's seed turns the choice so no two look the same.
		local seed = math.floor((s.x * 7 + s.z * 13) % 8)
		local order = { 2, 3, 6, 1, 7, 4, 5, 8 } -- Q28: mostly one side (1-4 right, 5-8 left), never a ring
		local plan: { [number]: { at: number, amount: number } } = {}
		for i = 1, 4 do
			local arm = order[((i - 1 + seed) % 8) + 1]
			plan[arm] = { at = 1.5 + (i - 1) * 1.7, amount = if i == 4 then 0.45 else 1 - 0.08 * (i % 2) }
		end
		for a = 1, 10 do
			local base = rig.bones[string.format("Krk_A%02d_1", a)]
			local tip = rig.bones[string.format("Krk_A%02d_4", a)]
			if not (base and tip) then
				continue
			end
			local p = rig.bodyInv * pivot:PointToObjectSpace(tip.WorldPosition)
			local b0 = rig.bodyInv * pivot:PointToObjectSpace(base.WorldPosition)
			local d = p - b0
			local rad = Vector3.new(d.X, 0, d.Z).Unit
			local bend = Vector3.yAxis:Cross(rad) -- turning about this tips the arm down (+) or up (-)
			local pl = plan[a]
			table.insert(self.arms, { name = string.format("Krk_A%02d_", a), rad = rad, bend = bend, k = a, long = a > 8,
				at = if pl then pl.at else nil, amount = if pl then pl.amount else 0, splashed = false, root = b0 })
		end
	end
	return self
end

function Myths.alive(self: any, now: number): boolean
	return now <= self.stop
end

-- the arch an arm makes out of the water, joint by joint (radians, + = down); SUNK is its pose under the surface
-- Q28: the v3 rest pose already curves each arm up about 24 degrees at the root, so the lift is smaller than the
-- Q27 one (-58 stood the roots upright: a spider-leg look) and the sunk pose turns the root down to cancel the curve
Myths.ARCH = { math.rad(-22), math.rad(-4), math.rad(34), math.rad(52) }
Myths.SUNK = { math.rad(30), math.rad(8), math.rad(4), math.rad(2) }
Myths.ARM_RISE = 5.5 -- seconds an arm takes to come up (and to go down)
Myths.KRAKEN_DEPTH = -2.6 -- the head's centre under the surface (arm roots there too; low arches just break it)

local function kraken(self: any, now: number, t: number, fade: number)
	local s = self.s
	local rig = self.rig
	local left = self.stop - now
	-- the body: deep while arriving and leaving; mid-sighting the mantle rises a little but stays under
	local mid = s.dur * 0.5
	local hump = ease(1 - math.abs(t - mid) / 4.5)
	local y = Myths.KRAKEN_DEPTH - 5 * (1 - fade) + 0.2 * hump -- Q28: the mantle stays under (no spider silhouette)
	local pos = Vector3.new(s.x, SEA_Y + y + 0.08 * math.sin(t * 0.6), s.z)
	local fwd = Vector3.new(math.sin(s.heading), 0, math.cos(s.heading))
	local yaw = math.rad(6) * math.sin(t * 0.21)
	rig:place(CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(math.rad(-3) * hump, yaw, math.rad(2) * math.sin(t * 0.33)))
	for _, arm in self.arms do
		-- how far up this arm is: 0 under water, 1 its full arch; it sinks before the sighting ends
		local up = 0
		if arm.at then
			local rise = ease((t - arm.at) / Myths.ARM_RISE)
			local sink = ease((left - 1.5 - (arm.k % 3) * 0.8) / Myths.ARM_RISE)
			up = math.min(rise, sink) * arm.amount
		end
		for j = 1, 4 do
			-- slow, heavy writhing, a wave running out along the arm; more at the tip
			local w = math.sin(t * 0.85 - j * 0.7 + arm.k * 1.7) * math.rad(4 + 3 * j) * (0.35 + 0.65 * up)
			local side = math.sin(t * 0.5 + arm.k * 2.3 + j * 0.5) * math.rad(3 + 2 * j)
			local target = if arm.amount < 0.6 and j <= 2 then Myths.SUNK[j] else Myths.ARCH[j]
			local ang = Myths.SUNK[j] + (target - Myths.SUNK[j]) * up + w
			if arm.amount < 0.6 then -- the tip that curls out: the outer joints curl up and over
				ang += up * (if j == 3 then math.rad(-70) elseif j == 4 then math.rad(-40) else math.rad(-25))
			end
			rig:pose(arm.name .. j, CFrame.fromAxisAngle(arm.bend, ang) * CFrame.fromAxisAngle(arm.rad, side))
		end
		-- a restrained swirl of water where an arm breaks the surface (once, as it comes up)
		if arm.at and not arm.splashed and up > 0.35 then
			arm.splashed = true
			local root = rig.model:GetPivot() -- an approximate surface point a few studs out along the arm
			local dir = (CFrame.lookAt(pos, pos + fwd)):VectorToWorldSpace(arm.rad)
			self.fx.emit("armrise", Vector3.new(pos.X, SEA_Y + 0.05, pos.Z) + dir * 3.2, Vector3.yAxis)
			local _ = root
		end
	end
end

-- the serpent's body as a curve: height of the centre line at s studs behind the head, at time t
Myths.SERPENT = { speed = 2.2, wave = 1.35, length = 9.5, amp = 1.45, depth = -0.75, head = 1.1 }

local function serpentHeight(s_: number, t: number, fade: number): number
	local p = Myths.SERPENT
	local k = 2 * math.pi / p.length
	local h = p.depth + p.amp * math.sin(k * s_ + p.wave * k * t) -- the wave runs back along the body as it swims
	h += p.head * math.exp(-(s_ / 3.2) ^ 2) * (0.5 + 0.5 * math.sin(t * 0.55)) -- the head rises and dips now and then
	h -= (1 - fade) * 5 -- under water while arriving and leaving
	h -= math.max(0, s_ - 20) * 0.08 -- the tail runs a little deeper
	return h
end

local function serpent(self: any, now: number, t: number, fade: number)
	local s = self.s
	local rig = self.rig
	local fwd = Vector3.new(math.sin(s.heading), 0, math.cos(s.heading))
	local along = (now - self.start) * Myths.SERPENT.speed
	local head = Vector3.new(s.x, 0, s.z) + fwd * (along - s.dur * Myths.SERPENT.speed * 0.5) -- mid-sighting at its spot
	local hy = serpentHeight(0, t, fade)
	local pos = Vector3.new(head.X, SEA_Y + hy, head.Z)
	rig:place(CFrame.lookAt(pos, pos + fwd))
	-- each bone's pitch follows the curve's slope; a bone's turn is relative to its parent's
	local SEG = { 1.8 } -- the head bone, then the body bones (Blender: 30 studs, 18 body bones)
	for _ = 1, 18 do
		table.insert(SEG, 1.43)
	end
	local prev = 0
	local dist = 0
	local names = { "Srp_Head" }
	for j = 1, 18 do
		table.insert(names, string.format("Srp_%02d", j))
	end
	for j, name in names do
		local h0 = serpentHeight(dist, t, fade)
		local h1 = serpentHeight(dist + SEG[j], t, fade)
		local pitch = math.atan2(h1 - h0, SEG[j]) -- + : the body behind is higher (the segment points down-forward)
		local yawj = math.sin(t * 0.9 - j * 0.45) * math.rad(3)
		rig:pose(name, CFrame.Angles(pitch - prev, yawj, 0))
		prev = pitch
		dist += SEG[j]
	end
end

function Myths.update(self: any, now: number)
	local t = now - self.start
	local left = self.stop - now
	local fade = ease(math.min(t, left) / Myths.RISE)
	if self.s.kind == "kraken" then
		kraken(self, now, t, fade)
	else
		serpent(self, now, t, fade)
	end
	local at = Vector3.new(self.s.x, SEA_Y + 0.05, self.s.z)
	if self.s.kind == "kraken" then
		return -- its arms make their own small swirls; no big splash for something that never leaves the water
	end
	if not self.splashed.rise and t > Myths.RISE * 0.45 then
		self.splashed.rise = true
		self.fx.emit("breach", at, Vector3.zAxis)
	end
	if not self.splashed.sink and left < Myths.RISE * 0.6 then
		self.splashed.sink = true
		self.fx.emit("breach", at, Vector3.zAxis)
	end
end

-- a ship near the spot: the sighting waits (MythLive checks before it starts)
function Myths.shipNear(x: number, z: number): boolean
	local ships = Workspace:FindFirstChild("ClientShips")
	if not ships then
		return false
	end
	for _, m in ships:GetChildren() do
		if m:IsA("Model") then
			local p = m:GetPivot().Position
			if (p.X - x) ^ 2 + (p.Z - z) ^ 2 < MythPlan.SHIP_CLEAR ^ 2 then
				return true
			end
		end
	end
	return false
end

function Myths.where(self: any): Vector3
	return Vector3.new(self.s.x, 0, self.s.z)
end

function Myths.destroy(self: any)
	self.rig.model:Destroy()
end

return Myths

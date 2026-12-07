--!strict
-- Myths (Q27 Phase 6, DEVELOPMENT ONLY): a glimpse of the Kraken or the Sea Serpent far out at the bay's edge
-- (MythPlan). AmbientLive runs this only when the dev switches are on AND Workspace.DevMyths == true (off by default,
-- even in dev builds); public players never see it. Studio: DevMythNow = "kraken" / "serpent" starts one now at the
-- clear edge spot toward the camera's focus.
-- What it may do: rise, move a little, sink again, with splashes. What it never does: attack, come near a lane, ring,
-- island or ship, move or lock the camera, show a cutscene or any text, or reveal anything about the match.
--
-- Kraken (code-driven bones, Rig): the mantle rises out of the water with its arms around it; the arms sway and curl
-- in slow travelling waves, the two long tentacles reach higher; then it all sinks.
-- Sea Serpent: swims along the bay's edge with its head raised; travelling humps roll back along its body.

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
		for a = 1, 10 do
			local base = rig.bones[string.format("Krk_A%02d_1", a)]
			local tip = rig.bones[string.format("Krk_A%02d_4", a)]
			if not (base and tip) then
				continue
			end
			local p = rig.bodyInv * pivot:PointToObjectSpace(tip.WorldPosition)
			local rad = Vector3.new(p.X, 0, p.Z).Unit
			local bend = Vector3.yAxis:Cross(rad) -- turning about this tips the arm outward and down (+) or up (-)
			table.insert(self.arms, { name = string.format("Krk_A%02d_", a), rad = rad, bend = bend, k = a, long = a > 8 })
		end
	end
	return self
end

function Myths.alive(self: any, now: number): boolean
	return now <= self.stop
end

local function kraken(self: any, now: number, t: number, fade: number)
	local s = self.s
	local rig = self.rig
	local y = -9 + 7.4 * fade -- surfaced: the arm roots under water, the mantle's top ~4.8 studs above it
	local bob = 0.15 * math.sin(t * 0.9)
	local tilt = math.rad(4) * math.sin(t * 0.5)
	local pos = Vector3.new(s.x, SEA_Y + y + bob, s.z)
	local fwd = Vector3.new(math.sin(s.heading), 0, math.cos(s.heading))
	rig:place(CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(tilt, 0, tilt * 0.6))
	local REST = { math.rad(16), math.rad(6), math.rad(-8), math.rad(-14) } -- arched out low over the water, tips curling up
	for _, arm in self.arms do
		local amp = if arm.long then math.rad(9) else math.rad(12)
		local curl = (1 - fade) * math.rad(28) -- curled down while rising and sinking
		for j = 1, 4 do
			local w = math.sin(t * 1.4 - j * 0.75 + arm.k * 1.3) * amp
			local side = math.sin(t * 0.8 + arm.k * 2.1 + j * 0.4) * math.rad(5)
			local r = CFrame.fromAxisAngle(arm.bend, REST[j] + w + curl - (if arm.long then math.rad(4) else 0))
				* CFrame.fromAxisAngle(arm.rad, side)
			rig:pose(arm.name .. j, r)
		end
	end
end

local function serpent(self: any, now: number, t: number, fade: number)
	local s = self.s
	local rig = self.rig
	local fwd = Vector3.new(math.sin(s.heading), 0, math.cos(s.heading))
	local along = (now - self.start) * 2.4
	local head = Vector3.new(s.x, 0, s.z) + fwd * (along - s.dur * 1.2) -- crosses its spot at mid-sighting
	local y = -4.5 + 5.9 * fade -- surfaced: the head about 1.4 studs up, the body's humps rolling through the surface
	local pos = Vector3.new(head.X, SEA_Y + y, head.Z)
	rig:place(CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(math.rad(8), 0, 0))
	rig:pose("Srp_Head", CFrame.Angles(math.rad(-6) + math.rad(4) * math.sin(t * 0.7), math.rad(5) * math.sin(t * 0.45), 0))
	rig:pose("Srp_01", CFrame.Angles(math.rad(-16), 0, 0)) -- the neck down to the water
	for j = 2, 14 do
		local wave = math.sin(t * 2.2 - j * 0.85) * math.rad(14) * (1 - (j / 18))
		local sway = math.sin(t * 1.1 - j * 0.6) * math.rad(4)
		rig:pose(string.format("Srp_%02d", j), CFrame.Angles(wave, sway, 0))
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

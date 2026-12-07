--!strict
-- WhaleRoblox: the thin Roblox side of the living whale (client only, decorative).
-- Q22 Stage D (5 Dec): copied from art/production/ambient-whale/controller and run in Studio. The whale is
-- assets/WhaleV2/Whale (Import 3D of ambient-whale/export_whale_glb.py: Whale_LOD0..2 skinned to the Whale_* bones,
-- ATT_Spout a bone on Whale_Head). The clips were built from the Blender actions as KeyframeSequences
-- (tools/WhaleImport.luau, ambient-whale/anim/roblox) and uploaded under Eur0ni. Only one detail level shows, chosen by
-- the camera's distance (phones and tablets never the closest). Started by Match/WhaleLive (DevWhale).
--
-- Q22 (6 Dec, owner): one synced whale per match. Q23 (5 Dec audit): it needs no new server value. The clock is the
-- server's (workspace:GetServerTimeNow(), the same on every client) and the seed comes from the match number every
-- client already gets; WhaleSchedule turns those into the same whale on every screen, late joiners and reconnects
-- included. The visuals stay local and nothing is sent back.
--
--   local whale = WhaleRoblox.start({ model = whaleModel, seaY = 0, match = MatchState.match,
--                                     clock = function() return workspace:GetServerTimeNow() end,
--                                     quality = if touch then 0.5 else 1 })
--   whale:stop()   -- leaving the match

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhalePath = require(script.Parent.WhalePath)
local WhaleFx = require(script.Parent.WhaleFx)
local WhaleSchedule = require(script.Parent.WhaleSchedule)

-- uploaded 5 Dec under Eur0ni (Save to Roblox of ambient-whale/anim/roblox/Whale_*.rbxm); a group-owned game needs
-- them uploaded by the group (an animation only plays in games of the account that owns it)
local CLIP_IDS = {
	Swim = "rbxassetid://123906321108046",
	Surface = "rbxassetid://77535188586457",
	Dive = "rbxassetid://107407417854993",
}
-- the model's front after import: check once in Studio (the head must lead); turn it here if it swims backwards
local FACING = CFrame.identity

export type Options = {
	model: Model, -- the whale: an AnimationController with an Animator, its meshes, ATT_Spout on the Head bone
	seaY: number, -- the sea surface height (the clips move the whale up and down from here)
	match: number, -- the match number (MatchState.match: the same on every client)
	clock: () -> number, -- the server's time (workspace:GetServerTimeNow(); Studio may add DevWhaleSkip)
	quality: number?, -- 1 on computers and consoles, 0.5 on phones and tablets (effects only)
}

local WhaleRoblox = {}
WhaleRoblox.__index = WhaleRoblox

local function seq(points: { { number } }): NumberSequence
	local k = {}
	for _, p in points do
		table.insert(k, NumberSequenceKeypoint.new(p[1], p[2]))
	end
	return NumberSequence.new(k)
end

-- one ParticleEmitter for a WhaleFx spec, every property set before the caller parents it
local function emitter(name: string, quality: number): ParticleEmitter
	local s = WhaleFx.SPECS[name]
	local e = Instance.new("ParticleEmitter")
	e.Name = "WhaleFx_" .. name
	e.Texture = WhaleFx.TEXTURES[s.texture]
	e.Enabled = s.rate ~= nil
	e.Rate = (s.rate or 0) * quality
	e.Lifetime = NumberRange.new(s.lifetime[1], s.lifetime[2])
	e.Speed = NumberRange.new(s.speed[1], s.speed[2])
	e.SpreadAngle = Vector2.new(s.spread[1], s.spread[2])
	e.Size = seq(s.size)
	e.Transparency = seq(s.transparency)
	e.Acceleration = Vector3.new(s.accel[1], s.accel[2], s.accel[3])
	e.Drag = s.drag
	e.LightEmission = s.light
	e.LightInfluence = 1 -- lit by the scene: warm in the afternoon sun, not glowing
	e.Color = ColorSequence.new(Color3.fromRGB(s.color[1], s.color[2], s.color[3]))
	e.RotSpeed = NumberRange.new(s.rot[1], s.rot[2])
	e.Rotation = if s.upright then NumberRange.new(-8, 8) else NumberRange.new(0, 360)
	e.EmissionDirection = Enum.NormalId.Top
	-- flat ones lie on the water: emitted straight up, VelocityPerpendicular turns them to face the sky
	e.Orientation = if s.flat then Enum.ParticleOrientation.VelocityPerpendicular
		elseif s.upright then Enum.ParticleOrientation.FacingCameraWorldUp
		else Enum.ParticleOrientation.FacingCamera
	if s.squash then
		e.Squash = seq(s.squash)
	end
	e.LockedToPart = false
	e.ZOffset = 0 -- (not negative: at the board's view that pushes flat foam under the sea)
	return e
end

local function decorative(model: Model)
	-- nothing on the whale can be clicked, touched, hit or block a ray (ship selection, the camera)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Anchored = true
		end
	end
end

-- the detail levels (parts Whale_LOD0..2): one shows at a time, by the camera's distance to the whale
local LOD_NEAR, LOD_MID = 90, 260 -- studs: LOD0 nearer than LOD_NEAR, LOD1 nearer than LOD_MID, else LOD2
type LodState = { visible: boolean, lod: number, minLod: number }
local lodState: { [Model]: LodState } = {}

local function applyLod(model: Model)
	local s = lodState[model]
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local n = tonumber(string.match(d.Name, "^Whale_LOD(%d)$"))
			d.LocalTransparencyModifier = if s and s.visible and n == s.lod then 0 else 1
		end
	end
end

local function setVisible(model: Model, on: boolean)
	local s = lodState[model]
	if s then
		s.visible = on
	end
	applyLod(model)
end

local function lodFor(distance: number, minLod: number): number
	return math.max(if distance < LOD_NEAR then 0 elseif distance < LOD_MID then 1 else 2, minLod)
end

-- Studio checks (Q25, DevWhaleSeek): the server time of this match's next surfacing after `now` (WhaleSchedule.nextShow
-- with the same whale every client builds below), or nil
function WhaleRoblox.nextShow(now: number, match: number): number?
	return WhaleSchedule.nextShow(now, match, function(seed: number, t: number): WhaleBrain.Brain
		local rng = Random.new(seed)
		return WhaleBrain.atTime({
			path = WhalePath,
			random = function()
				return rng:NextNumber()
			end,
		}, t)
	end)
end

function WhaleRoblox.start(o: Options)
	local animator = o.model:FindFirstChildWhichIsA("Animator", true)
	assert(animator, "WhaleRoblox: the whale needs an AnimationController with an Animator")
	local q = o.quality or 1
	lodState[o.model] = { visible = false, lod = 2, minLod = if q < 1 then 1 else 0 }
	decorative(o.model)
	setVisible(o.model, false)
	local tracks: { [string]: AnimationTrack } = {}
	for name, id in CLIP_IDS do
		local anim = Instance.new("Animation")
		anim.AnimationId = id
		local track = (animator :: Animator):LoadAnimation(anim)
		track.Looped = name == "Swim"
		track.Priority = Enum.AnimationPriority.Core
		tracks[name] = track
	end

	-- the effects: the spout on the blowhole; foam, wake and splash on an invisible anchor at the waterline that
	-- follows the whale (outside the model, so the model's FACING turn does not move it)
	local spoutAt = o.model:FindFirstChild("ATT_Spout", true)
	local spout: ParticleEmitter? = nil
	if spoutAt then
		spout = emitter("spout", q)
		spout.Parent = spoutAt
	else
		warn("WhaleRoblox: no ATT_Spout in the whale; no spout")
	end
	local anchor = Instance.new("Part")
	anchor.Name = "WhaleFxAnchor"
	anchor.Size = Vector3.new(0.2, 0.2, 0.2)
	anchor.Transparency = 1
	anchor.Anchored, anchor.CanCollide, anchor.CanTouch, anchor.CanQuery = true, false, false, false
	local fx: { [string]: ParticleEmitter } = {}
	for _, name in { "foam", "wake", "splash" } do
		local at = Instance.new("Attachment")
		at.Name = "FX_" .. name
		at.Position = Vector3.new(0, 0.25, WhaleFx.SPECS[name].back) -- +Z is behind (CFrame.lookAlong faces -Z)
		local e = emitter(name, q)
		e.Parent = at
		at.Parent = anchor
		fx[name] = e
	end
	anchor.Parent = o.model.Parent
	-- Q28: the tail splash where the flukes really go under, and drops falling off the flukes while the dive lifts them
	local flukes = o.model:FindFirstChild("Whale_Flukes", true) :: Bone?
	local dripAt = 0
	local dripAtt = Instance.new("Attachment")
	dripAtt.Name = "FX_drip"
	local drip = fx.splash:Clone()
	drip.Name = "WhaleFx_drip"
	drip.Speed = NumberRange.new(0.2, 0.6)
	drip.SpreadAngle = Vector2.new(180, 180)
	drip.Lifetime = NumberRange.new(0.5, 0.8)
	drip.Size = NumberSequence.new(0.16, 0.08)
	drip.Parent = dripAtt
	dripAtt.Parent = anchor

	-- one watch's whale: a fresh Random from its seed, wound on to t seconds (WhaleSchedule)
	local function build(seed: number, t: number): WhaleBrain.Brain
		local rng = Random.new(seed)
		return WhaleBrain.atTime({
			path = WhalePath,
			random = function()
				return rng:NextNumber()
			end,
		}, t)
	end
	local watch = WhaleSchedule.at(o.clock(), o.match, build) -- a late joiner starts where everyone else is
	local brain = watch.brain
	local last = o.clock()
	local self = setmetatable({ model = o.model, tracks = tracks, playing = nil :: AnimationTrack?, spout = spout, anchor = anchor }, WhaleRoblox)

	-- show the brain's clip as it is now (at the start, and when a new watch takes over)
	local function showNow()
		local clip, pos, shown = WhaleBrain.clipNow(brain)
		if self.playing then
			self.playing:Stop(0)
			self.playing = nil
		end
		setVisible(o.model, shown)
		if shown and clip then
			local t = tracks[clip]
			t:Play(0)
			t.TimePosition = pos
			self.playing = t
		end
	end
	showNow()

	local function place()
		local dir = Vector3.new(math.sin(brain.heading), 0, math.cos(brain.heading))
		local cf = CFrame.lookAlong(Vector3.new(brain.x, o.seaY, brain.z), dir)
		o.model:PivotTo(cf * FACING)
		anchor.CFrame = cf
	end
	place()

	self.conn = RunService.PreRender:Connect(function()
		local now = o.clock() -- locked to the server's clock, not the sum of frame times: no drift between players
		local dt = math.max(0, now - last)
		last = now
		local nextWatch, events, swapped = WhaleSchedule.step(watch, now, dt, o.match, build)
		for _, e in events do
			if e.kind == "show" then
				setVisible(o.model, true)
			elseif e.kind == "hide" then
				setVisible(o.model, false)
				if self.playing then
					self.playing:Stop(0)
					self.playing = nil
				end
			elseif e.kind == "play" and e.clip then
				local t = tracks[e.clip]
				if self.playing and self.playing ~= t then
					self.playing:Stop(e.fade or 0)
				end
				t:Play(e.fade or 0)
				self.playing = t
			elseif e.kind == "spout" and spout then
				local sp = spout
				sp:Emit(WhaleFx.count("spout", q))
				task.delay(WhaleFx.SECOND_PUFF.delay, function()
					if sp.Parent then
						sp:Emit(WhaleFx.count("spout", q * WhaleFx.SECOND_PUFF.share))
					end
				end)
			elseif e.kind == "foam" then
				fx.foam:Emit(WhaleFx.count("foam", q))
			elseif e.kind == "splash" then
				if flukes then
					local p = flukes.TransformedWorldCFrame.Position
					local at = fx.splash.Parent :: Attachment
					at.WorldPosition = Vector3.new(p.X, o.seaY + 0.25, p.Z)
				end
				fx.splash:Emit(WhaleFx.count("splash", q))
				fx.foam:Emit(WhaleFx.count("foam", q * 0.5))
			end
		end
		-- drops off the lifted flukes (Dive clip, about 3.5-4.6 s, while the flukes are above the sea)
		local dive = tracks.Dive
		if flukes and dive and self.playing == dive and dive.TimePosition > 3.5 and dive.TimePosition < 4.6 and now >= dripAt then
			local p = flukes.TransformedWorldCFrame.Position
			if p.Y > o.seaY + 0.6 then
				dripAt = now + 0.12
				dripAtt.WorldPosition = p - Vector3.new(0, 0.3, 0)
				drip:Emit(math.max(1, math.floor(3 * q)))
			end
		end
		if swapped then -- the old whale is under water; the next watch's whale takes over
			watch = nextWatch
			brain = watch.brain
			showNow()
		end
		fx.wake.Rate = WhaleFx.WAKE[brain.state] * q
		fx.wake.Enabled = fx.wake.Rate > 0
		local cam = Workspace.CurrentCamera
		local s = lodState[o.model]
		if cam and s then
			local want = lodFor((cam.CFrame.Position - Vector3.new(brain.x, o.seaY, brain.z)).Magnitude, s.minLod)
			if want ~= s.lod then
				s.lod = want
				applyLod(o.model)
			end
		end
		place()
	end)
	return self
end

function WhaleRoblox.stop(self: any)
	self.conn:Disconnect()
	for _, t in self.tracks do
		t:Stop(0)
		t:Destroy()
	end
	if self.spout then
		self.spout:Destroy()
	end
	self.anchor:Destroy()
	setVisible(self.model, false)
	lodState[self.model] = nil
end

return WhaleRoblox

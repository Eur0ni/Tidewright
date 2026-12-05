--!strict
-- WhaleRoblox: the thin Roblox side of the living whale (client only, decorative).
-- NOT RUN YET: it needs Studio, the imported whale (rig + LOD meshes) and the three clips uploaded through Studio's
-- animation import under the game's owner (the person does the clicks; ids go into CLIP_IDS), and the four effect
-- textures (WhaleFx.TEXTURES). First test: watch one full cycle (about 1.5 minutes) from the start camera: the head
-- leads, the spout comes as the blowhole clears the water, foam where it breaks the surface and slides under, the
-- splash as the flukes go down, nothing can be clicked or blocks a ship. Then join late from a second client
-- (Studio's Test > Clients and Servers, 2 players, the second started later): both must show the same whale.
-- Development-only preparation; not in src/.
--
-- Q22 (6 Dec, owner): one synced whale per match. The server puts two numbers where every client can read them (for
-- example attributes on the match folder): the match seed and the match start (workspace:GetServerTimeNow() when the
-- match began). Each client then shows exactly the same whale, late joiners and reconnects included; the visuals
-- stay local and nothing is sent back.
--
--   local whale = WhaleRoblox.start({ model = whaleModel, seaY = 0, seed = matchSeed, matchStart = startTime,
--                                     quality = if touch then 0.5 else 1 })
--   whale:stop()   -- leaving the match

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhalePath = require(script.Parent.WhalePath)
local WhaleFx = require(script.Parent.WhaleFx)

-- filled in after the upload (Studio: Avatar > Import 3D for the rig; the clips through the Animation Editor's import)
local CLIP_IDS = { Swim = "rbxassetid://0", Surface = "rbxassetid://0", Dive = "rbxassetid://0" }
-- the model's front after import: check once in Studio (the head must lead); turn it here if it swims backwards
local FACING = CFrame.identity

export type Options = {
	model: Model, -- the whale: an AnimationController with an Animator, its meshes, ATT_Spout on the Head bone
	seaY: number, -- the sea surface height (the clips move the whale up and down from here)
	seed: number, -- the match seed (the same on every client)
	matchStart: number, -- workspace:GetServerTimeNow() when the match began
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
	e.Rotation = NumberRange.new(0, 360)
	e.EmissionDirection = Enum.NormalId.Top
	-- flat ones lie on the water: emitted straight up, VelocityPerpendicular turns them to face the sky
	e.Orientation = if s.flat then Enum.ParticleOrientation.VelocityPerpendicular else Enum.ParticleOrientation.FacingCamera
	e.LockedToPart = false
	e.ZOffset = if s.flat then -1 else 0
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

local function setVisible(model: Model, on: boolean)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = if on then 0 else 1
		end
	end
end

function WhaleRoblox.start(o: Options)
	local animator = o.model:FindFirstChildWhichIsA("Animator", true)
	assert(animator, "WhaleRoblox: the whale needs an AnimationController with an Animator")
	local q = o.quality or 1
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
		at.Position = Vector3.new(0, 0.15, WhaleFx.SPECS[name].back) -- +Z is behind (CFrame.lookAlong faces -Z)
		local e = emitter(name, q)
		e.Parent = at
		at.Parent = anchor
		fx[name] = e
	end
	anchor.Parent = o.model.Parent

	local rng = Random.new(o.seed)
	local config: WhaleBrain.Config = {
		path = WhalePath,
		random = function()
			return rng:NextNumber()
		end,
	}
	local function matchTime(): number
		return math.max(0, Workspace:GetServerTimeNow() - o.matchStart)
	end
	local brain = WhaleBrain.atTime(config, matchTime()) -- a late joiner starts where everyone else is
	local last = matchTime()
	local self = setmetatable({ model = o.model, tracks = tracks, playing = nil :: AnimationTrack?, spout = spout, anchor = anchor }, WhaleRoblox)

	local clip, pos, shown = WhaleBrain.clipNow(brain)
	if shown and clip then
		setVisible(o.model, true)
		local t = tracks[clip]
		t:Play(0)
		t.TimePosition = pos
		self.playing = t
	end

	local function place()
		local dir = Vector3.new(math.sin(brain.heading), 0, math.cos(brain.heading))
		local cf = CFrame.lookAlong(Vector3.new(brain.x, o.seaY, brain.z), dir)
		o.model:PivotTo(cf * FACING)
		anchor.CFrame = cf
	end
	place()

	self.conn = RunService.PreRender:Connect(function()
		local now = matchTime() -- locked to the server's clock, not the sum of frame times: no drift between players
		local dt = now - last
		last = now
		for _, e in WhaleBrain.step(brain, dt) do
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
				fx.splash:Emit(WhaleFx.count("splash", q))
				fx.foam:Emit(WhaleFx.count("foam", q * 0.5))
			end
		end
		fx.wake.Rate = WhaleFx.WAKE[brain.state] * q
		fx.wake.Enabled = fx.wake.Rate > 0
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
end

return WhaleRoblox

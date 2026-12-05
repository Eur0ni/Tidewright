--!strict
-- WhaleBrain: what the living whale does, as the owner directed (6 Dec): the uploaded skeletal clips (Swim, Surface,
-- Dive) played by a light client controller that moves the whale, changes clips, surfaces at random intervals and
-- fires the spout in step with the Surface clip. Pure Luau (no Roblox calls, randomness injected), tested offline:
-- WhaleBrain.spec.luau. Copied from art/production/ambient-whale/controller for Q22 Stage D (DevWhale). Purely decorative: nothing here
-- touches ships, selection, rings or the rules.
--
-- The cycle: Under (hidden, travelling) -> Surface (10 s clip, the spout at 4 s) -> Swim at the surface (2-4 loops
-- of the 4 s clip) -> Dive (8 s clip) -> Under (30-75 s) -> ... The clips are in place (whale-motion.json): they hold
-- the whale's height; the game only moves it along the route.
--
-- Q22 (6 Dec, owner): one whale per match, the same on every screen. The server shares a match seed and the match's
-- start time; each client builds the brain from Random.new(seed) and WhaleBrain.atTime(config, matchTime), so a
-- late joiner or a reconnect sees the whale exactly where everyone else does. That needs a step that does not depend
-- on the frame rate (step splits dt at every state change) and no ship check (canSurface nil: the exterior route is
-- clear of ships by construction). Water cues for the effects (WhaleFx.luau): "foam" as it breaks the surface and as
-- it slides under, "spout", "splash" as the flukes go down.

local WhaleBrain = {}

export type Point = { x: number, z: number }
export type Event = {
	kind: string, -- "show" | "hide" | "play" | "spout" | "foam" | "splash"
	clip: string?, -- "Swim" | "Surface" | "Dive" (kind "play")
	looped: boolean?,
	fade: number?, -- seconds of crossfade from the clip before
}
export type Config = {
	path: { Point }, -- a closed loop (WhalePath.luau)
	random: () -> number, -- 0 <= x < 1 (Random.new(seed):NextNumber in the game; a fixed sequence in tests)
	canSurface: ((x: number, z: number) -> boolean)?, -- e.g. no ship close by; when false the whale stays under longer
	firstSurface: number?, -- seconds until the first surfacing (default 8-20, random)
}
export type Brain = {
	config: Config,
	state: "Under" | "Surface" | "Swim" | "Dive",
	timer: number, -- seconds in this state
	duration: number, -- seconds this state lasts
	cue: number, -- the next water cue of this state (WhaleBrain.CUES)
	s: number, -- distance along the route
	x: number,
	z: number,
	heading: number, -- direction of travel: atan2(dx, dz) (0 = +Z, pi/2 = +X)
	cum: { number }, -- route distance at each point
	total: number,
}

-- the uploaded clips (30 fps: 120, 300 and 240 frames), and the spout's frame in Surface (120)
WhaleBrain.CLIPS = { Swim = 4, Surface = 10, Dive = 8 }
WhaleBrain.SPOUT_AT = 4
-- water cues per clip (seconds into it): foam when the back breaks the surface and when it slides under; the spout;
-- the tail splash as the flukes go down (Dive frame 140 of 240)
WhaleBrain.CUES = {
	Surface = { { t = 0, kind = "foam" }, { t = 4, kind = "spout" } },
	Dive = { { t = 3.0, kind = "foam" }, { t = 4.65, kind = "splash" } },
} :: { [string]: { { t: number, kind: string } } }
-- studs per second at the approved 1.5x board scale (the whale is about 10 studs long); tune in Studio
WhaleBrain.SPEED = { Under = 6, Surface = 3, Swim = 4.5, Dive = 4 } :: { [string]: number }
WhaleBrain.SWIM_LOOPS = { 2, 4 }
WhaleBrain.UNDER = { 30, 75 } -- seconds under water between a dive and the next surfacing
WhaleBrain.FADE = 0.5 -- crossfade between clips
WhaleBrain.RETRY = 4 -- seconds more under water when the place is not clear
WhaleBrain.LOOK_AHEAD = 14 -- studs: the whale heads for a point this far along the route (turns smoothly)
WhaleBrain.TURN_RATE = math.rad(20) -- at most 20 degrees a second

local function between(r: () -> number, range: { number }): number
	return range[1] + (range[2] - range[1]) * r()
end

local function pointAt(b: Brain, s: number): (number, number)
	local p = b.config.path
	s %= b.total
	local lo, hi = 1, #p
	while hi - lo > 1 do -- the last point with cum <= s
		local mid = (lo + hi) // 2
		if b.cum[mid] <= s then
			lo = mid
		else
			hi = mid
		end
	end
	if b.cum[hi] <= s then
		lo = hi
	end
	local a, c = p[lo], p[lo % #p + 1]
	local seg = (if lo == #p then b.total else b.cum[lo + 1]) - b.cum[lo]
	local t = if seg > 0 then (s - b.cum[lo]) / seg else 0
	return a.x + (c.x - a.x) * t, a.z + (c.z - a.z) * t
end

local function aim(b: Brain): number
	local ax, az = pointAt(b, b.s + WhaleBrain.LOOK_AHEAD)
	return math.atan2(ax - b.x, az - b.z)
end

-- s0: where on the route the whale starts (studs)
function WhaleBrain.new(config: Config, s0: number?): Brain
	local p = config.path
	assert(#p >= 3, "the route needs at least 3 points")
	local cum, total = { 0 }, 0
	for i = 1, #p do
		local a, c = p[i], p[i % #p + 1]
		total += math.sqrt((c.x - a.x) ^ 2 + (c.z - a.z) ^ 2)
		if i < #p then
			cum[i + 1] = total
		end
	end
	local b: Brain = {
		config = config,
		state = "Under",
		timer = 0,
		duration = config.firstSurface or between(config.random, { 8, 20 }),
		cue = 1,
		s = (s0 or 0) % total,
		x = 0,
		z = 0,
		heading = 0,
		cum = cum,
		total = total,
	}
	b.x, b.z = pointAt(b, b.s)
	b.heading = aim(b)
	return b
end

local function enter(b: Brain, events: { Event })
	local r = b.config.random
	if b.state == "Under" then
		local can = b.config.canSurface
		if can and not can(b.x, b.z) then
			b.duration += WhaleBrain.RETRY -- not here: a little further on
			return
		end
		b.timer -= b.duration
		b.state, b.duration, b.cue = "Surface", WhaleBrain.CLIPS.Surface, 1
		table.insert(events, { kind = "show" })
		table.insert(events, { kind = "play", clip = "Surface", looped = false, fade = 0 })
		return
	end
	b.timer -= b.duration
	b.cue = 1
	if b.state == "Surface" then
		local loops = math.floor(between(r, { WhaleBrain.SWIM_LOOPS[1], WhaleBrain.SWIM_LOOPS[2] + 1 - 1e-9 }))
		b.state, b.duration = "Swim", loops * WhaleBrain.CLIPS.Swim
		table.insert(events, { kind = "play", clip = "Swim", looped = true, fade = WhaleBrain.FADE })
	elseif b.state == "Swim" then
		b.state, b.duration = "Dive", WhaleBrain.CLIPS.Dive
		table.insert(events, { kind = "play", clip = "Dive", looped = false, fade = WhaleBrain.FADE })
	else -- Dive
		b.state, b.duration = "Under", between(r, WhaleBrain.UNDER)
		table.insert(events, { kind = "hide" })
	end
end

local function cues(b: Brain, events: { Event })
	local list = WhaleBrain.CUES[b.state]
	while list and b.cue <= #list and b.timer >= list[b.cue].t do
		table.insert(events, { kind = list[b.cue].kind })
		b.cue += 1
	end
end

-- advance by dt seconds; returns what the Roblox side must do this frame, in order. dt is cut at every state change
-- (each part at its own state's speed), so any frame rate gives the same whale (Q22: synced across clients).
function WhaleBrain.step(b: Brain, dt: number): { Event }
	local events: { Event } = {}
	if dt <= 0 then
		return events
	end
	local rest, guard = dt, 0
	while rest > 0 and guard < 64 do
		guard += 1
		local seg = math.min(rest, math.max(b.duration - b.timer, 0))
		b.s = (b.s + WhaleBrain.SPEED[b.state] * seg) % b.total
		b.timer += seg
		rest -= seg
		cues(b, events)
		if b.timer >= b.duration then
			enter(b, events)
			cues(b, events)
		end
	end
	b.x, b.z = pointAt(b, b.s)
	local want = aim(b)
	local d = (want - b.heading + math.pi) % (2 * math.pi) - math.pi
	local maxTurn = WhaleBrain.TURN_RATE * dt
	b.heading = (b.heading + math.clamp(d, -maxTurn, maxTurn) + math.pi) % (2 * math.pi) - math.pi
	return events
end

-- Q22: the whale at match time t (seconds since the match began) for a shared seed: what a late joiner or a
-- reconnecting player builds. config.random must be a fresh Random.new(seed) sequence; no ship check.
function WhaleBrain.atTime(config: Config, t: number): Brain
	assert(config.canSurface == nil, "a synced whale keeps its schedule: no canSurface (late joiners cannot replay ships)")
	local b = WhaleBrain.new(config)
	b.s = config.random() * b.total -- where on the route it starts (the same on every client)
	b.x, b.z = pointAt(b, b.s)
	b.heading = aim(b)
	local left = t
	while left > 1e-9 do
		local d = math.min(left, 1)
		WhaleBrain.step(b, d)
		left -= d
	end
	return b
end

-- what to show now: the clip, how far into it (seconds), and whether the whale is above the water
function WhaleBrain.clipNow(b: Brain): (string?, number, boolean)
	if b.state == "Under" then
		return nil, 0, false
	end
	local pos = if b.state == "Swim" then b.timer % WhaleBrain.CLIPS.Swim else b.timer
	return b.state, pos, true
end

-- a canSurface helper: clear of every circle (ships: their position and about 30 studs; rings: the ring + 20)
function WhaleBrain.clearOf(circles: () -> { { x: number, z: number, r: number } }): (x: number, z: number) -> boolean
	return function(x: number, z: number): boolean
		for _, c in circles() do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < c.r * c.r then
				return false
			end
		end
		return true
	end
end

return WhaleBrain

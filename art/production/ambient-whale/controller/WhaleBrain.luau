--!strict
-- WhaleBrain: what the living whale does, as the owner directed (6 Dec): the uploaded skeletal clips (Swim, Surface,
-- Dive) played by a light client controller that moves the whale, changes clips, surfaces at random intervals and
-- fires the spout in step with the Surface clip. Pure Luau (no Roblox calls, randomness injected), tested offline:
-- WhaleBrain.spec.luau. Development-only preparation (Q20, priority 6); not in src/. Purely decorative: nothing here
-- touches ships, selection, rings or the rules.
--
-- The cycle: Under (hidden, travelling) -> Surface (10 s clip, the spout at 4 s) -> Swim at the surface (2-4 loops
-- of the 4 s clip) -> Dive (8 s clip) -> Under (30-75 s) -> ... The clips are in place (whale-motion.json): they hold
-- the whale's height; the game only moves it along the route.

local WhaleBrain = {}

export type Point = { x: number, z: number }
export type Event = {
	kind: string, -- "show" | "hide" | "play" | "spout"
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
	spouted: boolean,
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
		spouted = false,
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
		b.state, b.duration, b.spouted = "Surface", WhaleBrain.CLIPS.Surface, false
		table.insert(events, { kind = "show" })
		table.insert(events, { kind = "play", clip = "Surface", looped = false, fade = 0 })
		return
	end
	b.timer -= b.duration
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

-- advance by dt seconds; returns what the Roblox side must do this frame, in order
function WhaleBrain.step(b: Brain, dt: number): { Event }
	local events: { Event } = {}
	if dt <= 0 then
		return events
	end
	b.s = (b.s + WhaleBrain.SPEED[b.state] * dt) % b.total
	b.x, b.z = pointAt(b, b.s)
	local want = aim(b)
	local d = (want - b.heading + math.pi) % (2 * math.pi) - math.pi
	local maxTurn = WhaleBrain.TURN_RATE * dt
	b.heading = (b.heading + math.clamp(d, -maxTurn, maxTurn) + math.pi) % (2 * math.pi) - math.pi
	b.timer += dt
	local guard = 0
	while b.timer >= b.duration and guard < 16 do
		guard += 1
		enter(b, events)
		if b.state == "Surface" and not b.spouted and b.timer >= WhaleBrain.SPOUT_AT then
			b.spouted = true
			table.insert(events, { kind = "spout" })
		end
	end
	if b.state == "Surface" and not b.spouted and b.timer >= WhaleBrain.SPOUT_AT then
		b.spouted = true
		table.insert(events, { kind = "spout" })
	end
	return events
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

--!strict
-- WhaleSchedule: one whale for every player, with only what every client already has (Q23 audit, 5 Dec 2026).
-- Pure Luau (WhaleBrain only, randomness injected through `build`), tested offline: WhaleSchedule.spec.luau.
-- Copied from art/production/ambient-whale/controller (its spec lives there; change both together).
--
-- Why: Q22 planned the whale on two match-state values the server does not send yet (whaleSeed, startedAt). Until then
-- each client used the moment IT first saw the match as the start, so a late joiner or a reconnect saw another whale.
-- This needs neither: the clock is the server's (workspace:GetServerTimeNow(), the same on every client) and the seed
-- is the match number (MatchState.raw.match, a server counter every client gets).
--
-- How: server time is cut into watches of PERIOD seconds. Watch k has its own whale (seed from match and k), whose
-- clock starts at k * PERIOD. At a watch boundary the old whale keeps the sea until it is first under water (it never
-- vanishes in plain sight); then the new watch's whale takes over (it starts under water, WhaleBrain.new). A client
-- that arrives in that moment replays the old whale from the boundary to see which one shows, so it agrees too.

local WhaleBrain = require(script.Parent.WhaleBrain)

local WhaleSchedule = {}

WhaleSchedule.PERIOD = 600 -- seconds of server time per watch
WhaleSchedule.HOLD = 40 -- the old whale may stay at the surface this long into the next watch (its longest stay is
-- Surface 10 + Swim 4 x 4 + Dive 8 = 34 s; WhaleSchedule.spec checks it never runs out)
WhaleSchedule.REPLAY_STEP = 0.1 -- seconds, when a late client replays the old whale past the boundary

export type Build = (seed: number, t: number) -> WhaleBrain.Brain
export type Watch = { k: number, brain: WhaleBrain.Brain }

-- the seed of watch k in match `match`: a whole number from 1 to 2^31 - 1 (Random.new takes it)
function WhaleSchedule.seed(match: number, k: number): number
	return ((match % 100003) * 7919 + (k % 1000003) * 104729) % 2147483646 + 1
end

local function watch(k: number, now: number, match: number, build: Build): Watch
	return { k = k, brain = build(WhaleSchedule.seed(match, k), now - k * WhaleSchedule.PERIOD) }
end

-- the whale every client shows at server time `now`
function WhaleSchedule.at(now: number, match: number, build: Build): Watch
	local P = WhaleSchedule.PERIOD
	local k = math.floor(now / P)
	local into = now - k * P
	if into < WhaleSchedule.HOLD then
		local old = watch(k - 1, k * P, match, build) -- the old whale at the boundary
		local t = 0
		while old.brain.state ~= "Under" and t < into do
			local d = math.min(WhaleSchedule.REPLAY_STEP, into - t)
			WhaleBrain.step(old.brain, d)
			t += d
		end
		if old.brain.state ~= "Under" then
			return old
		end
	end
	return watch(k, now, match, build)
end

-- one frame (dt seconds, ending at server time `now`): the brain's events, and the watch to show from now on. When it
-- is a new watch, the caller shows or hides the whale from WhaleBrain.clipNow (the old one is under water by then).
function WhaleSchedule.step(w: Watch, now: number, dt: number, match: number, build: Build): (Watch, { WhaleBrain.Event }, boolean)
	local events = WhaleBrain.step(w.brain, dt)
	local nextStart = (w.k + 1) * WhaleSchedule.PERIOD
	if now >= nextStart and (w.brain.state == "Under" or now >= nextStart + WhaleSchedule.HOLD) then
		return watch(math.floor(now / WhaleSchedule.PERIOD), now, match, build), events, true
	end
	return w, events, false
end

-- Dev checks (Q25): the server time of this match's next "show" (the whale breaking the surface) after `now`, found
-- by playing the schedule forward exactly as a client does (a hand-over to a whale that is already up is not a
-- surfacing: only the brain's own show event counts) (steps of `step` seconds, default 0.25), or nil within
-- `horizon` seconds (default two watches). Studio's DevWhaleSeek uses it to wind the clock to just before a surfacing,
-- so the whale, its foam, spout and splash timing can be checked on demand instead of waiting up to ten minutes.
function WhaleSchedule.nextShow(now: number, match: number, build: Build, horizon: number?, step: number?): number?
	local dt = step or 0.25
	local limit = now + (horizon or 2 * WhaleSchedule.PERIOD)
	local w = WhaleSchedule.at(now, match, build)
	local t = now
	while t < limit do
		t += dt
		local events
		w, events = WhaleSchedule.step(w, t, dt, match, build)
		for _, e in events do
			if e.kind == "show" then
				return t
			end
		end
	end
	return nil
end

return WhaleSchedule

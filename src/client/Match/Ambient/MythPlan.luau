--!strict
-- MythPlan (Q27 Phase 6): when and where a legendary creature (the Kraken or the Sea Serpent) may be glimpsed. Pure Luau
-- (no Roblox calls), tested offline (test/client/MythPlan.spec). DEVELOPMENT ONLY: MythLive runs nothing for public
-- players (TestBuild dev switches and DevMyths must be on), and Studio's DevMythNow trigger is the normal way to see one.
--
-- Rules from the brief, all checked here or in the spec:
-- - extremely rare, at most one sighting in a match: ONE roll per match for either legend (CHANCE is the combined
--   chance, Q29: about 5%), and only then which of the two; never repeated;
-- - far out at the bay's edge: clear of every island (and its ring) and every sea lane by CLEAR studs, so it is never
--   near a ship's path, a ring or a harbor; MythLive also waits if any ship is within SHIP_CLEAR of the spot;
-- - it never attacks, never takes the camera, never shows a cutscene and reveals nothing (no fog, ships or orders);
-- - its timing comes from the match number and the server's own phase clock (endsAt), so every client that sees the
--   sighting sees it at the same moment in the same place.

local MythPlan = {}

export type Island = { id: string, x: number, z: number, r: number }
export type Segment = { x1: number, z1: number, x2: number, z2: number }
export type Sighting = {
	kind: string, -- "kraken" or "serpent"
	turn: number, -- the orders phase it happens in
	lead: number, -- seconds before that phase ends that it begins
	dur: number, -- seconds it lasts
	x: number,
	z: number,
	heading: number, -- radians, 0 = +Z (the serpent swims this way; the kraken faces the bay's middle)
	seed: number,
}

MythPlan.CHANCE = 0.05 -- Q29 (provisional): about one match in twenty for either legend, combined, not 5% each
MythPlan.EDGE_MIN = 385 -- studs from the bay's middle (islands sit within ~315)
MythPlan.EDGE_MAX = 440
MythPlan.CLEAR = 45 -- studs from every island edge and every lane
MythPlan.SHIP_CLEAR = 60
MythPlan.TURNS = { 3, 10 } -- never on the first turns (learning) nor at the decisive end

local function rng(seed: number): () -> number
	local s = math.floor(math.abs(seed)) % 2147483646 + 1
	return function(): number
		s = (s * 16807) % 2147483647
		return s / 2147483647
	end
end

MythPlan.rng = rng -- Q29: Myths draws the serpent's path from the sighting's seed (the same on every screen)

local function segDist(x: number, z: number, s: Segment): number
	local dx, dz = s.x2 - s.x1, s.z2 - s.z1
	local len2 = dx * dx + dz * dz
	local t = if len2 > 0 then math.clamp(((x - s.x1) * dx + (z - s.z1) * dz) / len2, 0, 1) else 0
	local px, pz = s.x1 + dx * t, s.z1 + dz * t
	return math.sqrt((x - px) ^ 2 + (z - pz) ^ 2)
end

-- the lanes as segments between island centres (lanes: Map.LANES, pairs of island ids)
function MythPlan.segments(islands: { Island }, lanes: { { string } }): { Segment }
	local at: { [string]: Island } = {}
	for _, i in islands do
		at[i.id] = i
	end
	local out = {}
	for _, l in lanes do
		local a, b = at[l[1]], at[l[2]]
		if a and b then
			table.insert(out, { x1 = a.x, z1 = a.z, x2 = b.x, z2 = b.z })
		end
	end
	return out
end

-- how far (x, z) is from the nearest island edge or lane
function MythPlan.clearance(x: number, z: number, islands: { Island }, segs: { Segment }): number
	local best = math.huge
	for _, i in islands do
		best = math.min(best, math.sqrt((x - i.x) ^ 2 + (z - i.z) ^ 2) - i.r)
	end
	for _, s in segs do
		best = math.min(best, segDist(x, z, s))
	end
	return best
end

local function spot(r: () -> number, islands: { Island }, segs: { Segment }, aim: number?): (number?, number?)
	for k = 1, 40 do
		local a = if aim then aim + (r() - 0.5) * 0.5 * math.min(k, 8) else r() * math.pi * 2
		local d = MythPlan.EDGE_MIN + r() * (MythPlan.EDGE_MAX - MythPlan.EDGE_MIN)
		local x, z = math.sin(a) * d, math.cos(a) * d
		if MythPlan.clearance(x, z, islands, segs) >= MythPlan.CLEAR then
			return x, z
		end
	end
	return nil, nil
end

local function make(kind: string, r: () -> number, x: number, z: number): Sighting
	local toMiddle = math.atan2(-x, -z)
	return {
		kind = kind,
		turn = MythPlan.TURNS[1] + math.floor(r() * (MythPlan.TURNS[2] - MythPlan.TURNS[1] + 1)),
		lead = 20 + r() * 25,
		dur = if kind == "kraken" then 32 + r() * 6 else 22 + r() * 8, -- Q29: the kraken's encounter comes in stages
		x = x,
		z = z,
		-- the serpent swims along the bay's edge (a quarter turn from the middle), the kraken faces in
		heading = if kind == "serpent" then toMiddle + (if r() < 0.5 then 1 else -1) * math.pi / 2 else toMiddle,
		seed = math.floor(r() * 1e6),
	}
end

-- the one sighting this match may have, or nil (most matches)
function MythPlan.forMatch(match: number, islands: { Island }, segs: { Segment }): Sighting?
	local r = rng(match * 15485863 + 77)
	if r() > MythPlan.CHANCE then
		return nil
	end
	local kind = if r() < 0.5 then "kraken" else "serpent"
	local x, z = spot(r, islands, segs, nil)
	if not x or not z then
		return nil
	end
	return make(kind, r, x, z)
end

-- when it shows, in server time, from the end of its orders phase (MatchState.endsAt, the same for every client)
function MythPlan.window(s: Sighting, endsAt: number): (number, number)
	local start = endsAt - s.lead
	return start, start + s.dur
end

-- Studio: a sighting of `kind` starting now, at the clear edge spot nearest the direction the camera looks from
function MythPlan.devNow(kind: string, now: number, focusX: number, focusZ: number, islands: { Island }, segs: { Segment }): Sighting?
	local r = rng(math.floor(now * 10))
	local aim = if focusX * focusX + focusZ * focusZ > 1 then math.atan2(focusX, focusZ) else r() * math.pi * 2
	local x, z = spot(r, islands, segs, aim)
	if not x or not z then
		return nil
	end
	local s = make(kind, r, x, z)
	s.lead = 0
	return s
end

return MythPlan

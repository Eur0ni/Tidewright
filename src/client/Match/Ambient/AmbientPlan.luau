--!strict
-- AmbientPlan (Q27 living world): where and when the decorative animals appear, from the match number and the server's
-- clock only, so every client sees the same pods at the same time (late joiners and reconnects included) with no
-- server change and nothing sent back. Pure Luau (no Roblox calls): tested offline (test/client/AmbientPlan.spec).
-- Nothing here touches the rules: animals never block, select, fight or change anything.
--
--   local islands = { { id = "H1", x = 0, z = -300, r = 13 }, ... }
--   local pod = AmbientPlan.podAt(match, islands, now)          -- nil, or the dolphin pod swimming at this moment
--   local p, heading = AmbientPlan.routeAt(pod, now)             -- where the pod's lead is (x, z) and its heading
--   local colonies = AmbientPlan.colonies(match, islands)        -- gull groups (fixed for the match)
--   local schools = AmbientPlan.schools(match, islands)          -- fish schools in the shallows (fixed for the match)
--   local v = AmbientPlan.visitorAt(match, islands, now)          -- nil, or the humpback / basking shark passing now

local AmbientPlan = {}

export type Island = { id: string, x: number, z: number, r: number }
export type Pod = {
	start: number, -- server time the pod surfaces into view
	stop: number,
	x: number, -- the route's start
	z: number,
	heading: number, -- radians, 0 = +Z, turning toward +X
	turn: number, -- radians per stud (a gentle arc)
	speed: number, -- studs a second
	count: number, -- dolphins in the pod
	seed: number, -- for each animal's own rhythm
	playful: number, -- 0..1: how often they jump
}
export type Visitor = {
	kind: string, -- "humpback" or "shark"
	start: number,
	stop: number,
	x: number,
	z: number,
	heading: number,
	turn: number,
	speed: number,
	count: number, -- always 1 (routeAt reads a Pod's fields)
	seed: number,
	playful: number,
	breach: number, -- server time of the humpback's one breach, 0 = none this visit
}
export type Colony = { island: string, x: number, z: number, r: number, count: number, seed: number }
export type School = { island: string, x: number, z: number, seed: number }

AmbientPlan.SLOT = 300 -- seconds: at most one dolphin encounter in each five-minute slot
AmbientPlan.POD_CHANCE = 0.6
AmbientPlan.BAY = 360 -- the open sea the animals use (islands sit within ~315 studs of the middle)

-- Park-Miller: small, exact in doubles, the same everywhere
function AmbientPlan.rng(seed: number): () -> number
	local s = math.floor(math.abs(seed)) % 2147483646 + 1
	return function(): number
		s = (s * 16807) % 2147483647
		return s / 2147483647
	end
end

local function mixSeed(match: number, k: number, salt: number): number
	return (match * 7919 + k * 104729 + salt * 1299709) % 2147483646
end

function AmbientPlan.openWater(x: number, z: number, islands: { Island }, margin: number): boolean
	if x * x + z * z > AmbientPlan.BAY * AmbientPlan.BAY then
		return false
	end
	for _, i in islands do
		local dx, dz = x - i.x, z - i.z
		if dx * dx + dz * dz < (i.r + margin) ^ 2 then
			return false
		end
	end
	return true
end

-- the pod's lead at distance s along its arc
local function along(pod: Pod, s: number): (number, number, number)
	local h0, c = pod.heading, pod.turn
	if math.abs(c) < 1e-5 then
		return pod.x + math.sin(h0) * s, pod.z + math.cos(h0) * s, h0
	end
	local h = h0 + c * s
	return pod.x + (math.cos(h0) - math.cos(h)) / c, pod.z + (math.sin(h) - math.sin(h0)) / c, h
end

function AmbientPlan.routeAt(pod: Pod, now: number): (number, number, number)
	local s = math.max(0, now - pod.start) * pod.speed
	return along(pod, s)
end

local function podInSlot(match: number, islands: { Island }, k: number): Pod?
	local r = AmbientPlan.rng(mixSeed(match, k, 1))
	if r() > AmbientPlan.POD_CHANCE then
		return nil
	end
	local dur = 60 + r() * 30
	local start = k * AmbientPlan.SLOT + 10 + r() * (AmbientPlan.SLOT - dur - 20)
	local speed = 2.0 + r() * 1.0
	for _ = 1, 30 do -- a route that keeps clear of every island the whole way
		local a, rad = r() * math.pi * 2, 40 + r() * 300
		local pod: Pod = {
			start = start,
			stop = start + dur,
			x = math.sin(a) * rad,
			z = math.cos(a) * rad,
			heading = r() * math.pi * 2,
			turn = (r() - 0.5) * 0.012,
			speed = speed,
			count = 3 + math.floor(r() * 3), -- 3 to 5
			seed = math.floor(r() * 1e6),
			playful = r(),
		}
		local ok = true
		local len = dur * speed
		for s = 0, len, 8 do
			local x, z = along(pod, s)
			if not AmbientPlan.openWater(x, z, islands, 7) then
				ok = false
				break
			end
		end
		if ok then
			return pod
		end
	end
	return nil
end

function AmbientPlan.podAt(match: number, islands: { Island }, now: number): Pod?
	local k = math.floor(now / AmbientPlan.SLOT)
	local pod = podInSlot(match, islands, k)
	if pod and now >= pod.start and now <= pod.stop then
		return pod
	end
	return nil
end

-- the next pod after `now` (Studio's "show me the dolphins" seek)
function AmbientPlan.nextPod(match: number, islands: { Island }, now: number): Pod?
	local k = math.floor(now / AmbientPlan.SLOT)
	for j = k, k + 12 do
		local pod = podInSlot(match, islands, j)
		if pod and pod.stop > now then
			return pod
		end
	end
	return nil
end

-- Uncommon visitors (a humpback or a basking shark): at most one in each ten-minute slot, a slow route through open
-- water kept further from the islands (bigger animals). A humpback may breach once, never in its first or last 25 s.
AmbientPlan.VISIT_SLOT = 600
AmbientPlan.VISIT_CHANCE = 0.35

local function visitorInSlot(match: number, islands: { Island }, k: number): Visitor?
	local r = AmbientPlan.rng(mixSeed(match, k, 4))
	if r() > AmbientPlan.VISIT_CHANCE then
		return nil
	end
	local kind = if r() < 0.55 then "humpback" else "shark"
	local dur = 80 + r() * 40
	local start = k * AmbientPlan.VISIT_SLOT + 20 + r() * (AmbientPlan.VISIT_SLOT - dur - 40)
	local speed = if kind == "humpback" then 1.5 + r() * 0.5 else 0.9 + r() * 0.3
	local breach = if kind == "humpback" and r() < 0.4 then start + 25 + r() * (dur - 50) else 0
	for _ = 1, 30 do
		local a, rad = r() * math.pi * 2, 60 + r() * 270
		local v: Visitor = {
			kind = kind,
			start = start,
			stop = start + dur,
			x = math.sin(a) * rad,
			z = math.cos(a) * rad,
			heading = r() * math.pi * 2,
			turn = (r() - 0.5) * 0.008,
			speed = speed,
			count = 1,
			seed = math.floor(r() * 1e6),
			playful = 0,
			breach = breach,
		}
		local ok = true
		for s = 0, dur * speed, 8 do
			local x, z = along(v :: any, s)
			if not AmbientPlan.openWater(x, z, islands, 14) then
				ok = false
				break
			end
		end
		if ok then
			return v
		end
	end
	return nil
end

function AmbientPlan.visitorAt(match: number, islands: { Island }, now: number): Visitor?
	local k = math.floor(now / AmbientPlan.VISIT_SLOT)
	local v = visitorInSlot(match, islands, k)
	if v and now >= v.start and now <= v.stop then
		return v
	end
	return nil
end

function AmbientPlan.visitorInSlot(match: number, islands: { Island }, k: number): Visitor?
	return visitorInSlot(match, islands, k)
end

local GULLS = { G = 5, C = 4, H = 3, R = 2 }

function AmbientPlan.colonies(match: number, islands: { Island }): { Colony }
	local out = {}
	for _, i in islands do
		local n = GULLS[string.sub(i.id, 1, 1)]
		if n then
			table.insert(out, { island = i.id, x = i.x, z = i.z, r = i.r, count = n, seed = mixSeed(match, #out + 1, 2) })
		end
	end
	return out
end

-- one school off each cove and reef, in its shallows on the open-sea side
function AmbientPlan.schools(match: number, islands: { Island }): { School }
	local out = {}
	for _, i in islands do
		local kind = string.sub(i.id, 1, 1)
		if kind == "C" or kind == "R" then
			local r = AmbientPlan.rng(mixSeed(match, #out + 1, 3))
			local away = math.atan2(i.x, i.z) + (r() - 0.5) * 2.2
			local d = i.r + 2.5 + r() * 2
			table.insert(out, { island = i.id, x = i.x + math.sin(away) * d, z = i.z + math.cos(away) * d, seed = math.floor(r() * 1e6) })
		end
	end
	return out
end

-- Harbor boats (Phase 5): the quiet side of an island, the middle of the widest gap between the directions of its
-- lanes, so a little boat rowing there stays away from the ships that sail in and berth along the lanes.
-- Returns the angle (radians, 0 = +Z, turning toward +X, like the pods' heading) and the gap's width.
function AmbientPlan.quietSide(id: string, at: { [string]: { x: number, z: number } }, lanes: { { string } }): (number, number)
	local me = at[id]
	local angs = {}
	if me then
		for _, lane in lanes do
			local other = if lane[1] == id then lane[2] elseif lane[2] == id then lane[1] else nil
			local o = other and at[other]
			if o then
				table.insert(angs, math.atan2(o.x - me.x, o.z - me.z) % (2 * math.pi))
			end
		end
	end
	if #angs == 0 then
		return 0, 2 * math.pi
	end
	table.sort(angs)
	local best, bestGap = 0, -1
	for i, a in angs do
		local nxt = if i < #angs then angs[i + 1] else angs[1] + 2 * math.pi
		if nxt - a > bestGap then
			best, bestGap = a + (nxt - a) / 2, nxt - a
		end
	end
	return best % (2 * math.pi), bestGap
end

return AmbientPlan

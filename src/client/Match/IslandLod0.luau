--!strict
-- Copied from art/production/islands/integration (its spec lives there; change both together).
-- IslandLod0: which islands may show their close-up detail (LOD0) right now. Development only (Q25 brief, 6 Dec 2026):
-- prepared for the Phase B close camera (30 studs), behind DevIslandLod0, and inert until LOD0 models exist for the
-- 21 board islands (see art/production/INTEGRATION-AUDIT.md section 9: they were never generated for the seeded
-- board variants; only the four Q20 benchmark islands have one).
--
-- Rules (all distances from the camera to the island's centre, 3D):
-- - an island becomes a candidate inside ENTER studs and keeps LOD0 until it is past EXIT (hysteresis: a camera
--   resting near the edge never flickers);
-- - at most MAX islands at once (2 on PC, 1 on phones: the caller passes it) and at most BUDGET triangles of LOD0
--   together (Q26: the H1 close-up benchmark is about 110k with its approved buildings; two great ports fit, two
--   homes do not);
-- - when the limit is full, a new candidate replaces the farthest shown island only if it is closer by MARGIN studs
--   (no ping-pong between two islands at almost the same distance);
-- - ties are broken by island id, so the same camera always gives the same answer.
-- Everything else stays on IslandLod's LOD1 / LOD2. Pure logic (numbers in, ids out), tested offline:
-- IslandLod0.spec.luau with node art/production/islands/integration/test_offline.js.

local IslandLod0 = {}

IslandLod0.ENTER = 90 -- studs: at the 30 / 60 zoom the island under the screen centre qualifies, at 140 none does
IslandLod0.EXIT = 120
IslandLod0.MAX = 2
IslandLod0.BUDGET = 200000 -- LOD0 triangles shown together (Q26 estimate; tune from the Studio measurements)
IslandLod0.MARGIN = 15 -- studs a newcomer must beat the farthest shown island by

-- close-up triangles per island kind when a model has no "Triangles" attribute: the H1 benchmark (Q26) and estimates
-- for the other kinds from their building and tree counts
IslandLod0.TRIS = { home = 115000, great = 100000, cove = 40000, reef = 20000 }

export type Point = { X: number, Y: number, Z: number }
export type Island = { centre: Point, tris: number }
export type State = { active: { [string]: boolean } }
export type Options = { max: number?, budget: number?, enter: number?, exit: number?, margin: number? }

function IslandLod0.newState(): State
	return { active = {} }
end

local function dist(a: Point, b: Point): number
	local dx, dy, dz = a.X - b.X, a.Y - b.Y, a.Z - b.Z
	return math.sqrt(dx * dx + dy * dy + dz * dz)
end

-- Updates `state` for this camera position; returns the ids that changed (sorted): each one either gained or lost LOD0.
function IslandLod0.update(state: State, camera: Point, islands: { [string]: Island }, opts: Options?): { string }
	local o = opts or {}
	local maxN = o.max or IslandLod0.MAX
	local budget = o.budget or IslandLod0.BUDGET
	local enter, exit, margin = o.enter or IslandLod0.ENTER, o.exit or IslandLod0.EXIT, o.margin or IslandLod0.MARGIN

	local d: { [string]: number } = {}
	for id, island in islands do
		d[id] = dist(camera, island.centre)
	end
	local function closer(a: string, b: string): boolean
		if d[a] ~= d[b] then
			return d[a] < d[b]
		end
		return a < b
	end

	-- 1. shown islands stay while inside EXIT (and while they still exist)
	local keep: { string } = {}
	for id in state.active do
		if d[id] and d[id] <= exit then
			table.insert(keep, id)
		end
	end
	table.sort(keep, closer)
	local function total(list: { string }): number
		local n = 0
		for _, id in list do
			n += islands[id].tris
		end
		return n
	end
	while #keep > maxN or (#keep > 0 and total(keep) > budget) do -- the limits were lowered (say a phone): drop the farthest
		table.remove(keep)
	end

	-- 2. newcomers inside ENTER, nearest first
	local cands: { string } = {}
	for id in islands do
		if not table.find(keep, id) and d[id] <= enter then
			table.insert(cands, id)
		end
	end
	table.sort(cands, closer)
	for _, id in cands do
		local tris = islands[id].tris
		if #keep < maxN and total(keep) + tris <= budget then
			table.insert(keep, id)
		elseif #keep > 0 then
			local far = keep[#keep]
			if d[id] + margin < d[far] and total(keep) - islands[far].tris + tris <= budget then
				keep[#keep] = id
			end
		end
		table.sort(keep, closer)
	end

	-- 3. what changed
	local now: { [string]: boolean } = {}
	for _, id in keep do
		now[id] = true
	end
	local changed = {}
	for id in state.active do
		if not now[id] then
			table.insert(changed, id)
		end
	end
	for id in now do
		if not state.active[id] then
			table.insert(changed, id)
		end
	end
	table.sort(changed)
	state.active = now
	return changed
end

return IslandLod0

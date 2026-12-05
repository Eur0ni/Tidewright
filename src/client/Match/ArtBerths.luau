--!strict
-- ArtBerths: where ships rest and where order arrows start and end once the island art is in (Q22 item 3).
-- Development-only preparation: not in src/, nothing in the game uses it until the owners approve the step.
-- Pure Luau (tested offline: ArtBerths.spec.luau). Purely visual: it never looks at the board, the rules or the
-- orders, so nodes, lanes, rules and outcomes cannot change. The game's state still says "ship 7 is at R3"; this
-- only answers "where on the water is R3's berth".
--
-- - berth(id, slot): the island's harbor mouth (ArtBerthData, from the board v5 manifest). Slot 0 is the berth; slot 1
--   and 2 moor 7 and 14 studs further out at the same mouth, parallel (the rules allow one ship per island, but during
--   a Tide two can meet there for a moment: an arrival before the leaver is gone, a bounce, a push-out). The ship lies
--   along the coast like today; at the reefs it is turned 15 degrees out to sea so its bow keeps off the arrows.
-- - arrow(a, b, fraction): the order arrow along the lane, from just outside a's ring to just outside b's, so it never
--   crosses an island however the harbors are turned. fraction < 1 stops it part-way (the blockade arrow: 0.6).
--   Either end is trimmed back along the lane until the whole arrow, head included, keeps CLEARANCE of water from
--   the ships moored at a and b (Play-mode check, 6 Dec: the head touched the stern of the ship at Low Reef).
-- - edgePoint(id, towardId): where a lane leaves an island's ring (TideSailing's first and last waypoint).

local Data = require(script.Parent.ArtBerthData)

local ArtBerths = {}

ArtBerths.ARROW_GAP = 2 -- studs between the ownership ring and an arrow's end
ArtBerths.SLOT_STEP = 7 -- studs further out per extra ship at one island (beam 5 + 2 of water)
ArtBerths.SHIP_LENGTH = 17 -- the ship model, bow to stern (studs)
ArtBerths.SHIP_BEAM = 5
ArtBerths.ARROW_HALF = 0.7 -- half the move arrow's width (BoardView.drawOrders: 1.4)
ArtBerths.HEAD_LENGTH = 6 -- BoardView.arrow's head: two 6-stud bars meeting at the tip, 35 degrees off the shaft
ArtBerths.HEAD_ANGLE = 35
ArtBerths.CLEARANCE = 1 -- studs of water between an arrow's edge and a moored ship's side
ArtBerths.MAX_TRIM = 10 -- studs an end may be pulled back

export type Point = { x: number, z: number }
export type Berth = { x: number, z: number, lookX: number, lookZ: number } -- look: the bow's direction (along the coast)

local byId: { [string]: Data.Island } = {}
for _, island in Data.islands do
	byId[island.id] = island
end

function ArtBerths.island(id: string): Data.Island
	local island = byId[id]
	assert(island, "ArtBerths: no island " .. tostring(id))
	return island
end

-- slot 0 = the harbor mouth; slot n moors n x 7 studs further out, parallel
function ArtBerths.berth(id: string, slot: number?): Berth
	local island = ArtBerths.island(id)
	local d = (slot or 0) * ArtBerths.SLOT_STEP
	return {
		x = island.berth.x + island.out.x * d,
		z = island.berth.z + island.out.z * d,
		lookX = island.look.x,
		lookZ = island.look.z,
	}
end

function ArtBerths.edgePoint(id: string, towardId: string): Point
	local a, b = ArtBerths.island(id), ArtBerths.island(towardId)
	local dx, dz = b.x - a.x, b.z - a.z
	local len = math.sqrt(dx * dx + dz * dz)
	local r = a.ring + ArtBerths.ARROW_GAP
	return { x = a.x + dx / len * r, z = a.z + dz / len * r }
end

-- the ship's hull as a segment (stern to bow) at a berth: for the clearance checks
function ArtBerths.hull(b: Berth): (Point, Point)
	local h = ArtBerths.SHIP_LENGTH / 2
	return { x = b.x - b.lookX * h, z = b.z - b.lookZ * h }, { x = b.x + b.lookX * h, z = b.z + b.lookZ * h }
end

local function pointSeg(p: Point, a: Point, b: Point): number
	local abx, abz = b.x - a.x, b.z - a.z
	local len2 = abx * abx + abz * abz
	local t = if len2 > 0 then math.clamp(((p.x - a.x) * abx + (p.z - a.z) * abz) / len2, 0, 1) else 0
	return math.sqrt((p.x - a.x - t * abx) ^ 2 + (p.z - a.z - t * abz) ^ 2)
end

local function cross(o: Point, a: Point, b: Point): number
	return (a.x - o.x) * (b.z - o.z) - (a.z - o.z) * (b.x - o.x)
end

local function sign(v: number): number
	return if v > 0 then 1 elseif v < 0 then -1 else 0
end

-- the shortest distance between two segments (0 when they cross)
function ArtBerths.segSeg(p1: Point, p2: Point, q1: Point, q2: Point): number
	if sign(cross(p1, p2, q1)) ~= sign(cross(p1, p2, q2)) and sign(cross(q1, q2, p1)) ~= sign(cross(q1, q2, p2)) then
		return 0
	end
	return math.min(pointSeg(p1, q1, q2), pointSeg(p2, q1, q2), pointSeg(q1, p1, p2), pointSeg(q2, p1, p2))
end

-- the arrow's centre lines: the shaft and the head's two bars (BoardView.arrow)
function ArtBerths.arrowParts(from: Point, to: Point): { { Point } }
	local dx, dz = to.x - from.x, to.z - from.z
	local len = math.sqrt(dx * dx + dz * dz)
	local bx, bz = -dx / len, -dz / len -- from the tip back along the shaft
	local c, s = math.cos(math.rad(ArtBerths.HEAD_ANGLE)), math.sin(math.rad(ArtBerths.HEAD_ANGLE))
	local parts = { { from, to } }
	for _, side in { -1, 1 } do
		local rx, rz = bx * c - bz * s * side, bx * s * side + bz * c
		table.insert(parts, { to, { x = to.x + rx * ArtBerths.HEAD_LENGTH, z = to.z + rz * ArtBerths.HEAD_LENGTH } })
	end
	return parts
end

-- water between the arrow's edge and the side of the ship moored at a berth (negative = they overlap)
function ArtBerths.clearance(from: Point, to: Point, berth: Berth): number
	local s, b = ArtBerths.hull(berth)
	local best = math.huge
	for _, p in ArtBerths.arrowParts(from, to) do
		best = math.min(best, ArtBerths.segSeg(s, b, p[1], p[2]))
	end
	return best - ArtBerths.SHIP_BEAM / 2 - ArtBerths.ARROW_HALF
end

-- the arrow for an order from island a toward island b (a move, a support, a blockade at 0.6)
function ArtBerths.arrow(a: string, b: string, fraction: number?): (Point, Point)
	local from = ArtBerths.edgePoint(a, b)
	local full = ArtBerths.edgePoint(b, a)
	local f = fraction or 1
	local to = { x = from.x + (full.x - from.x) * f, z = from.z + (full.z - from.z) * f }
	local dx, dz = full.x - from.x, full.z - from.z
	local len = math.sqrt(dx * dx + dz * dz)
	local ux, uz = dx / len, dz / len
	local step = 0.25
	local berthA, berthB = ArtBerths.berth(a), ArtBerths.berth(b)
	local function long(): boolean
		return (to.x - from.x) * ux + (to.z - from.z) * uz > ArtBerths.HEAD_LENGTH + 4
	end
	local trimmed = 0
	while trimmed < ArtBerths.MAX_TRIM and long() and ArtBerths.clearance(from, to, berthB) < ArtBerths.CLEARANCE do
		to = { x = to.x - ux * step, z = to.z - uz * step }
		trimmed += step
	end
	trimmed = 0
	while trimmed < ArtBerths.MAX_TRIM and long() and ArtBerths.clearance(from, to, berthA) < ArtBerths.CLEARANCE do
		from = { x = from.x + ux * step, z = from.z + uz * step }
		trimmed += step
	end
	return from, to
end

ArtBerths.ISLANDS = Data.islands
ArtBerths.LANES = Data.lanes

return ArtBerths

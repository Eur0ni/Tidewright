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
-- - edgePoint(id, towardId): where a lane leaves an island's ring (TideSailing's first and last waypoint).

local Data = require(script.Parent.ArtBerthData)

local ArtBerths = {}

ArtBerths.ARROW_GAP = 2 -- studs between the ownership ring and an arrow's end
ArtBerths.SLOT_STEP = 7 -- studs further out per extra ship at one island (beam 5 + 2 of water)
ArtBerths.SHIP_LENGTH = 17 -- the ship model, bow to stern (studs)
ArtBerths.SHIP_BEAM = 5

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

-- the arrow for an order from island a toward island b (a move, a support, a blockade at 0.6)
function ArtBerths.arrow(a: string, b: string, fraction: number?): (Point, Point)
	local from = ArtBerths.edgePoint(a, b)
	local to = ArtBerths.edgePoint(b, a)
	local f = fraction or 1
	return from, { x = from.x + (to.x - from.x) * f, z = from.z + (to.z - from.z) * f }
end

-- the ship's hull as a segment (stern to bow) at a berth: for the clearance checks
function ArtBerths.hull(b: Berth): (Point, Point)
	local h = ArtBerths.SHIP_LENGTH / 2
	return { x = b.x - b.lookX * h, z = b.z - b.lookZ * h }, { x = b.x + b.lookX * h, z = b.z + b.lookZ * h }
end

ArtBerths.ISLANDS = Data.islands
ArtBerths.LANES = Data.lanes

return ArtBerths

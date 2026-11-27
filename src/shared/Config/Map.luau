--!strict
-- The bay: 21 islands and the sea lanes between them (docs/DESIGN.md 2.1). Pure data, no Roblox calls, so the rules
-- engine and its tests can use it anywhere. Positions are studs on the water (x, z), the bay's centre is (0, 0).
--
-- Layout, six-fold round the centre:
--   H1-H6 home harbors on the edge (radius 300), one per seat
--   C1-C6 coves between two neighbouring homes (radius 300): shared, so contested early
--   R1-R6 reefs in front of each home (radius 170): your first, safe island
--   G1-G3 great ports in the middle (radius 60): 2 coin a turn, built at like a home

export type Kind = "home" | "cove" | "reef" | "great"

export type Island = {
	id: string,
	name: string,
	kind: Kind,
	x: number,
	z: number,
	seat: number?, -- homes only: which seat starts here
}

local Map = {}

local HOME_NAMES = { "Saltmere", "Greyhaven", "Kettle Bay", "Wrackport", "Lanternfall", "Deepmoor" }
local COVE_NAMES = { "Gull Cove", "Tar Rock", "Widow's Step", "Brine Hollow", "Cutter's Cove", "Mistle Point" }
local REEF_NAMES = { "Low Reef", "Shingle Isle", "Kelp Bank", "Heron Rock", "Ashen Shoal", "Driftmouth" }
local GREAT_NAMES = { "Old Light", "Customs House", "Bellwether" }

local RADIUS_HOME = 300
local RADIUS_COVE = 300
local RADIUS_REEF = 170
local RADIUS_GREAT = 60

local function place(radius: number, degrees: number): (number, number)
	local a = math.rad(degrees)
	-- Rounded to a tenth so the numbers are the same on every machine.
	return math.round(math.sin(a) * radius * 10) / 10, math.round(-math.cos(a) * radius * 10) / 10
end

local ISLANDS: { Island } = {}
for k = 1, 6 do
	local hx, hz = place(RADIUS_HOME, (k - 1) * 60)
	table.insert(ISLANDS, { id = `H{k}`, name = HOME_NAMES[k], kind = "home", x = hx, z = hz, seat = k })
	local cx, cz = place(RADIUS_COVE, (k - 1) * 60 + 30)
	table.insert(ISLANDS, { id = `C{k}`, name = COVE_NAMES[k], kind = "cove", x = cx, z = cz })
	local rx, rz = place(RADIUS_REEF, (k - 1) * 60)
	table.insert(ISLANDS, { id = `R{k}`, name = REEF_NAMES[k], kind = "reef", x = rx, z = rz })
end
for g = 1, 3 do
	local gx, gz = place(RADIUS_GREAT, (g - 1) * 120 + 30)
	table.insert(ISLANDS, { id = `G{g}`, name = GREAT_NAMES[g], kind = "great", x = gx, z = gz })
end

local function wrap(k: number): number
	return (k - 1) % 6 + 1
end

local LANES: { { string } } = {}
for k = 1, 6 do
	table.insert(LANES, { `H{k}`, `R{k}` })
	table.insert(LANES, { `H{k}`, `C{k}` })
	table.insert(LANES, { `H{k}`, `C{wrap(k - 1)}` })
	table.insert(LANES, { `R{k}`, `C{k}` })
	table.insert(LANES, { `R{k}`, `C{wrap(k - 1)}` })
	table.insert(LANES, { `R{k}`, `R{wrap(k + 1)}` })
end
for g = 1, 3 do
	-- Great port g sits between reefs 2g-1 and 2g.
	table.insert(LANES, { `G{g}`, `R{2 * g - 1}` })
	table.insert(LANES, { `G{g}`, `R{2 * g}` })
	table.insert(LANES, { `G{g}`, `G{g % 3 + 1}` })
end

local byId: { [string]: Island } = {}
local neighbours: { [string]: { string } } = {}
for _, island in ISLANDS do
	byId[island.id] = island
	neighbours[island.id] = {}
end
for _, lane in LANES do
	table.insert(neighbours[lane[1]], lane[2])
	table.insert(neighbours[lane[2]], lane[1])
end
for _, list in neighbours do
	table.sort(list)
end

Map.ISLANDS = ISLANDS
Map.LANES = LANES

function Map.get(id: string): Island?
	return byId[id]
end

-- The islands one lane away, sorted by id.
function Map.neighbours(id: string): { string }
	return neighbours[id] or {}
end

function Map.adjacent(a: string, b: string): boolean
	local list = neighbours[a]
	return list ~= nil and table.find(list, b) ~= nil
end

function Map.home(seat: number): string
	return `H{seat}`
end

function Map.reef(seat: number): string
	return `R{seat}`
end

return Map

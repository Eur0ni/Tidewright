--!strict
-- Island detail level for the board art: development-only, NOT wired into the game (art/blender-production, Q19).
--
-- Decision C (owner, 6 Dec 2026): LOD1 (the closest-zoom detail, about 3-5k triangles) for an island within 300 studs
-- of the camera, LOD2 (the full-board detail, about 600-1,500) beyond, with hysteresis so an island near the
-- threshold does not flicker between the two: it drops to LOD2 only past SWITCH + BAND and comes back to LOD1 only
-- inside SWITCH - BAND. 300 is provisional: tune SWITCH and BAND in Studio performance and visual tests.
--
-- Distance = from the camera to the island's centre (3D). With the strategy camera (52 degrees down, 140-760 studs)
-- that gives: start view (600) all LOD2; at the 300 zoom the island under the screen centre sits at the threshold;
-- at the closest zoom (140) the islands around the focus are LOD1 and the far side of the bay stays LOD2.
--
-- Pure logic (numbers in, levels out, no Roblox calls), so it is tested offline (IslandLod.spec.luau,
-- test_offline.js). A small client controller would own the models; for example, every few frames:
--     local changed = IslandLod.update(state, camera.CFrame.Position, centres)
--     for _, id in changed do lod1[id].Parent = if state[id] == 1 then board else nil; lod2[id].Parent = ... end
-- Forts follow their island's level (each fort has a LOD1 and a LOD2 object; shown only where the game has a fort).

local IslandLod = {}

IslandLod.SWITCH = 300 -- studs from the camera
IslandLod.BAND = 25 -- hysteresis: LOD2 beyond 325, back to LOD1 inside 275

export type Level = number -- 1 or 2
export type State = { [string]: Level }
export type Point = { X: number, Y: number, Z: number } -- a Vector3 or any table with X, Y, Z

-- The next level for one island, given its current level (nil on the first frame) and its distance from the camera.
function IslandLod.nextLevel(current: Level?, distance: number, switch: number?, band: number?): Level
	local s = switch or IslandLod.SWITCH
	local b = band or IslandLod.BAND
	if current == 1 then
		return if distance > s + b then 2 else 1
	elseif current == 2 then
		return if distance < s - b then 1 else 2
	end
	return if distance < s then 1 else 2 -- no history yet: the plain threshold
end

function IslandLod.distance(a: Point, b: Point): number
	local dx, dy, dz = a.X - b.X, a.Y - b.Y, a.Z - b.Z
	return math.sqrt(dx * dx + dy * dy + dz * dz)
end

-- Updates `state` in place for every island; returns the ids whose level changed (sorted, so it repeats).
function IslandLod.update(state: State, camera: Point, centres: { [string]: Point }): { string }
	local changed = {}
	for id, centre in centres do
		local level = IslandLod.nextLevel(state[id], IslandLod.distance(camera, centre))
		if level ~= state[id] then
			state[id] = level
			table.insert(changed, id)
		end
	end
	table.sort(changed)
	return changed
end

return IslandLod

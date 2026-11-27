--!strict
-- Argument checks for remotes (docs/PHASE2-SPEC.md 7.1). Every client -> server handler checks its limiter, then
-- these, then the seat and phase.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Map = require(ReplicatedStorage.Shared.Config.Map)

local Check = {}

-- A whole number in [lo, hi]. Rejects NaN, inf and non-numbers.
function Check.int(v: unknown, lo: number, hi: number): boolean
	return type(v) == "number" and v == v and v % 1 == 0 and lo <= v and v <= hi
end

-- A real island id (short string).
function Check.islandId(v: unknown): boolean
	return type(v) == "string" and #v <= 4 and Map.get(v) ~= nil
end

return Check

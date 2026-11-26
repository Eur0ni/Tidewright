--!strict
-- The six captains' colours (colour-blind-safe Okabe-Ito set, plus ivory). Seat k starts at home harbor Hk.
-- Phase 3 adds a crest shape per seat so colour is never the only sign.

local Seats = {}

Seats.LIST = {
	{ name = "Red", color = Color3.fromRGB(213, 94, 0) },
	{ name = "Blue", color = Color3.fromRGB(86, 180, 233) },
	{ name = "Yellow", color = Color3.fromRGB(240, 228, 66) },
	{ name = "Green", color = Color3.fromRGB(0, 158, 115) },
	{ name = "Purple", color = Color3.fromRGB(204, 121, 167) },
	{ name = "White", color = Color3.fromRGB(237, 230, 214) },
}

Seats.NOBODY = Color3.fromRGB(120, 116, 106) -- an island no one owns

function Seats.color(seat: number): Color3
	local entry = Seats.LIST[seat]
	return if entry then entry.color else Seats.NOBODY
end

return Seats

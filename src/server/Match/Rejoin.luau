--!strict
-- Leaving and coming back during a match (docs/DESIGN.md 4.2: "A player who leaves: an AI captain takes the seat
-- (and gives it back if they rejoin)"). Pure: it only changes the seats table, so it is tested offline (Rejoin.spec).
-- The AI keeps the seat's ships, islands, coin and pacts; a rejoining captain gets all of it back as it stands.

local Rejoin = {}

export type Seat = {
	kind: string, -- "human" | "bot"
	name: string,
	userId: number, -- 0 for a seat that was always an AI captain
	player: any, -- the Player while a human sits there
	ready: boolean,
}

local SUFFIX = " (AI)"

-- The human in this seat left: an AI captain plays it from now on (the userId stays, so they can come back).
function Rejoin.takeOver(seat: Seat)
	seat.kind, seat.player, seat.ready = "bot", nil, true
	if string.sub(seat.name, -#SUFFIX) ~= SUFFIX then
		seat.name ..= SUFFIX
	end
end

-- A player joined: the seat they left in this match, given back to them. Returns its number, or nil.
function Rejoin.reclaim(seats: { Seat }, userId: number, player: any, displayName: string): number?
	if userId == 0 then
		return nil
	end
	for i, seat in seats do
		if seat.kind == "bot" and seat.userId == userId then
			seat.kind, seat.player, seat.ready, seat.name = "human", player, false, displayName
			return i
		end
	end
	return nil
end

return Rejoin

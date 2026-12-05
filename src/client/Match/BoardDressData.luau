--!strict
-- Picture ids for Match/BoardDress (Import 3D of art/production/roblox_export/board_dress/board_dress.glb, Creator
-- Eur0ni). Filled in after the upload; empty means the sea switch stays off.
export type Square = { x: number, z: number, side: number, turn: number }

local Data = {
	mottle = "",
	swell = "",
	shallow = {} :: { [string]: string },
	foam = {} :: { [string]: string },
	squares = {} :: { [string]: Square },
}

return Data

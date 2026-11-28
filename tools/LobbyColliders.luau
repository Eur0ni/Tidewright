--!strict
-- Made by prototypes/harbor-town/lobby.py: don't edit by hand, change lobby.py and run it again.
-- The harbor town's colliders round the town's origin (the water under the quay's middle), Roblox axes, the
-- front (towards the bay) at -Z. tools/BuildWorld builds them as invisible parts. size = Roblox x, y, z;
-- yaw = degrees about Y. A Wedge is low at its -Z side; a Cylinder stands upright (size x = z = diameter).
-- name: the part's name (Chair1..6, in the seats' colours: src/client/Lobby/Chairs); the rest are Collider.

export type Solid = { name: string?, shape: string, size: Vector3, at: Vector3, yaw: number }

local SOLIDS: { Solid } = {
	{ shape = "Block", size = Vector3.new(64, 5, 46), at = Vector3.new(0, 1.5, 0), yaw = 0 },
	{ shape = "Block", size = Vector3.new(7, 1, 1.2), at = Vector3.new(0, 3.4, -23.6), yaw = 0 },
	{ shape = "Block", size = Vector3.new(7, 1, 1.2), at = Vector3.new(0, 2.4, -24.8), yaw = 0 },
	{ shape = "Block", size = Vector3.new(7, 1, 1.2), at = Vector3.new(0, 1.4, -26), yaw = 0 },
	{ shape = "Block", size = Vector3.new(7, 1, 1.2), at = Vector3.new(0, 0.4, -27.2), yaw = 0 },
	{ shape = "Block", size = Vector3.new(9, 5.2, 6.5), at = Vector3.new(26, 6.6, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(9.8, 2.795, 3.65), at = Vector3.new(26, 10.598, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(9.8, 2.795, 3.65), at = Vector3.new(26, 10.598, 20.425), yaw = 180 },
	{ shape = "Block", size = Vector3.new(8, 6.6, 6.5), at = Vector3.new(15.5, 7.3, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(8.8, 2.795, 3.65), at = Vector3.new(15.5, 11.997, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(8.8, 2.795, 3.65), at = Vector3.new(15.5, 11.997, 20.425), yaw = 180 },
	{ shape = "Block", size = Vector3.new(9, 4.8, 6.5), at = Vector3.new(5.5, 6.4, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(9.8, 2.795, 3.65), at = Vector3.new(5.5, 10.198, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(9.8, 2.795, 3.65), at = Vector3.new(5.5, 10.198, 20.425), yaw = 180 },
	{ shape = "Block", size = Vector3.new(8, 6.2, 6.5), at = Vector3.new(-5.5, 7.1, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(8.8, 2.795, 3.65), at = Vector3.new(-5.5, 11.598, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(8.8, 2.795, 3.65), at = Vector3.new(-5.5, 11.598, 20.425), yaw = 180 },
	{ shape = "Block", size = Vector3.new(10, 5, 6.5), at = Vector3.new(-16.5, 6.5, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(10.8, 2.795, 3.65), at = Vector3.new(-16.5, 10.398, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(10.8, 2.795, 3.65), at = Vector3.new(-16.5, 10.398, 20.425), yaw = 180 },
	{ shape = "Block", size = Vector3.new(7, 4.4, 6.5), at = Vector3.new(-27, 6.2, 18.6), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(7.8, 2.795, 3.65), at = Vector3.new(-27, 9.797, 16.775), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(7.8, 2.795, 3.65), at = Vector3.new(-27, 9.797, 20.425), yaw = 180 },
	{ shape = "Cylinder", size = Vector3.new(8.6, 3, 8.6), at = Vector3.new(0, 5.5, -6), yaw = 0 },
	{ name = "Chair1", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-3.15, 4.875, -11.456), yaw = 210 },
	{ name = "Chair2", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-6.3, 4.875, -6), yaw = 270 },
	{ name = "Chair3", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-3.15, 4.875, -0.544), yaw = 330 },
	{ name = "Chair4", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(3.15, 4.875, -0.544), yaw = 390 },
	{ name = "Chair5", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(6.3, 4.875, -6), yaw = 450 },
	{ name = "Chair6", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(3.15, 4.875, -11.456), yaw = 510 },
	{ shape = "Block", size = Vector3.new(0.5, 6.4, 0.5), at = Vector3.new(-8.9, 7.2, -9.5), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6.4, 0.5), at = Vector3.new(-12.1, 7.2, -9.5), yaw = 0 },
	{ shape = "Block", size = Vector3.new(2, 1.7, 2), at = Vector3.new(-10.5, 8.95, -9.5), yaw = 0 },
	{ shape = "Block", size = Vector3.new(4.2, 4.6, 0.4), at = Vector3.new(10.5, 6.3, -9), yaw = 0 },
	{ name = "Chandler", shape = "Block", size = Vector3.new(5.2, 4.2, 3), at = Vector3.new(19, 6.1, 6.5), yaw = 12 },
	{ shape = "Block", size = Vector3.new(5.2, 4.2, 3), at = Vector3.new(-19, 6.1, 6), yaw = -12 },
	{ shape = "Block", size = Vector3.new(5.6, 4.2, 0.4), at = Vector3.new(25, 6.1, -4), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.7, 7, 0.7), at = Vector3.new(-24, 7.5, -21.6), yaw = 0 },
}

return SOLIDS

--!strict
-- Made by prototypes/spawn-harbor/town.py: don't edit by hand, change town.py and run it again.
-- The reworked spawn harbor's colliders (a PROTOTYPE, not in the game) round the town's origin (the water under
-- the quay's middle), Roblox axes, the front (towards the bay) at -Z. size = Roblox x, y, z; yaw = degrees about
-- Y. A Wedge is low at its -Z side; a Cylinder stands upright (size x = z = diameter). name: Chair1..6 (the seats'
-- colours, src/client/Lobby/Chairs) and Chandler (the shop's prompt, src/client/Lobby/Chandler); the rest Collider.

export type Solid = { name: string?, shape: string, size: Vector3, at: Vector3, yaw: number }

local SOLIDS: { Solid } = {
	{ shape = "Block", size = Vector3.new(72, 5, 48), at = Vector3.new(0, 1.5, 0), yaw = 0 },
	{ shape = "Block", size = Vector3.new(8, 1, 1.2), at = Vector3.new(0, 3.4, -24.6), yaw = 0 },
	{ shape = "Block", size = Vector3.new(8, 1, 1.2), at = Vector3.new(0, 2.4, -25.8), yaw = 0 },
	{ shape = "Block", size = Vector3.new(8, 1, 1.2), at = Vector3.new(0, 1.4, -27), yaw = 0 },
	{ shape = "Block", size = Vector3.new(8, 1, 1.2), at = Vector3.new(0, 0.4, -28.2), yaw = 0 },
	{ shape = "Block", size = Vector3.new(11, 8.2, 7.6), at = Vector3.new(28.5, 8.1, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(28.5, 13.91, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(28.5, 13.91, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(11, 9, 7.6), at = Vector3.new(17.5, 8.5, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(17.5, 14.71, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(17.5, 14.71, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(11.5, 8.4, 7.6), at = Vector3.new(6.25, 8.2, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(12.4, 3.42, 4.25), at = Vector3.new(6.25, 14.11, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(12.4, 3.42, 4.25), at = Vector3.new(6.25, 14.11, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(10.5, 9.4, 7.6), at = Vector3.new(-4.75, 8.7, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.4, 3.42, 4.25), at = Vector3.new(-4.75, 15.11, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.4, 3.42, 4.25), at = Vector3.new(-4.75, 15.11, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(11.5, 8.6, 7.6), at = Vector3.new(-15.75, 8.3, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(12.4, 3.42, 4.25), at = Vector3.new(-15.75, 14.31, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(12.4, 3.42, 4.25), at = Vector3.new(-15.75, 14.31, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(11, 8, 7.6), at = Vector3.new(-27, 8, 19.8), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(-27, 13.71, 17.675), yaw = 0 },
	{ shape = "Wedge", size = Vector3.new(11.9, 3.42, 4.25), at = Vector3.new(-27, 13.71, 21.925), yaw = 180 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(5.2, 7, 5.8), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(-5.2, 7, 5.8), yaw = 0 },
	{ shape = "Cylinder", size = Vector3.new(8.6, 3, 8.6), at = Vector3.new(0, 5.5, -6.72), yaw = 0 },
	{ name = "Chair1", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-3.15, 4.875, -12.176), yaw = 210 },
	{ name = "Chair2", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-6.3, 4.875, -6.72), yaw = 270 },
	{ name = "Chair3", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(-3.15, 4.875, -1.264), yaw = 330 },
	{ name = "Chair4", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(3.15, 4.875, -1.264), yaw = 390 },
	{ name = "Chair5", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(6.3, 4.875, -6.72), yaw = 450 },
	{ name = "Chair6", shape = "Block", size = Vector3.new(2.2, 1.75, 2.2), at = Vector3.new(3.15, 4.875, -12.176), yaw = 510 },
	{ shape = "Block", size = Vector3.new(0.8, 9.2, 0.8), at = Vector3.new(9.2, 8.6, 1.88), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.8, 9.2, 0.8), at = Vector3.new(-9.2, 8.6, 1.88), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.8, 9.2, 0.8), at = Vector3.new(-9.2, 8.6, -15.32), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.8, 9.2, 0.8), at = Vector3.new(9.2, 8.6, -15.32), yaw = 0 },
	{ shape = "Block", size = Vector3.new(6, 4.4, 3.2), at = Vector3.new(17.28, 6.2, 2.88), yaw = 14 },
	{ name = "Chandler", shape = "Block", size = Vector3.new(6, 4.6, 3.4), at = Vector3.new(-18, 6.3, 2.88), yaw = -14 },
	{ shape = "Block", size = Vector3.new(4.6, 1.8, 1.6), at = Vector3.new(16.56, 4.9, -15.84), yaw = 0 },
	{ shape = "Block", size = Vector3.new(4.6, 1.8, 1.6), at = Vector3.new(-16.56, 4.9, -15.84), yaw = 0 },
	{ shape = "Block", size = Vector3.new(5.6, 4.2, 0.6), at = Vector3.new(-26.64, 6.1, -7.68), yaw = -8 },
	{ shape = "Block", size = Vector3.new(4.2, 4.6, 0.4), at = Vector3.new(-8.64, 6.3, 11.04), yaw = 0 },
	{ shape = "Block", size = Vector3.new(11.9, 1.2, 3.6), at = Vector3.new(-40.35, 2.85, -4.8), yaw = 0 },
	{ shape = "Block", size = Vector3.new(28.56, 1.2, 3.6), at = Vector3.new(-44.5, 2.85, 7.68), yaw = 90 },
	{ shape = "Cylinder", size = Vector3.new(7, 5.8, 7), at = Vector3.new(-45.5, 2.4, 27), yaw = 0 },
	{ shape = "Cylinder", size = Vector3.new(5, 13, 5), at = Vector3.new(-45.5, 11.3, 27), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(33.84, 7, -22.08), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(-33.84, 7, -22.08), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(33.84, 7, 3.84), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(-33.84, 7, 0), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(8.64, 7, -21.6), yaw = 0 },
	{ shape = "Block", size = Vector3.new(0.5, 6, 0.5), at = Vector3.new(-8.64, 7, -21.6), yaw = 0 },
	{ shape = "Block", size = Vector3.new(2.4, 4.6, 2.4), at = Vector3.new(30.24, 6.3, 0), yaw = 0 },
	{ shape = "Block", size = Vector3.new(4.6, 5, 2.4), at = Vector3.new(7.24, 6.5, 13.44), yaw = 0 },
	{ shape = "Block", size = Vector3.new(4.6, 1.8, 1.6), at = Vector3.new(-27.36, 4.9, 9.12), yaw = 0 },
}

return SOLIDS

--!strict
-- Written by prototypes/blender-ship/export_roblox.py: what the Roblox import of the v2 ship must contain.
-- The model's frame: studs, the origin midship on the waterline, front (the bow) at -Z, starboard at +X.
-- Do not edit by hand: run the export again.

return {
	scale = 0.426126, -- studs per Blender metre
	attachments = {
		Figurehead = Vector3.new(-0.0000, 1.6619, -6.4594),
		LanternStern = Vector3.new(-0.0000, 2.4161, 6.0510),
		LanternStarboard = Vector3.new(0.7898, 2.2617, 6.0084),
		LanternPort = Vector3.new(-0.7898, 2.2617, 6.0084),
		Banner = Vector3.new(-0.0000, 13.1163, 0.0464),
		CaptainPennant = Vector3.new(-0.0000, 12.1513, -3.4569),
	},
	-- attachments that are turned: CFrame.fromMatrix(position, right, up) (the others face the ship's way)
	-- (added 30 Nov to match the updated export, which writes this table; Blender ATT_Figurehead is -25 deg about X)
	axes = {
		Figurehead = { right = Vector3.new(1.0000, 0.0000, 0.0000), up = Vector3.new(0.0000, 0.9063, 0.4226) },
	},
	lods = {
		[0] = {
			min = Vector3.new(-3.5276, -1.4978, -10.9021),
			max = Vector3.new(3.4332, 13.1627, 6.1575),
			parts = {
				Banner = { tris = 56, centre = Vector3.new(0.1006, 12.9192, -1.1127), size = Vector3.new(0.2321, 0.4794, 2.2159), material = "Banner" },
				Boat_Wood = { tris = 1568, centre = Vector3.new(0.0000, 1.3905, -1.8963), size = Vector3.new(0.7445, 0.3775, 2.2159), material = "Boat_Wood" },
				Brass = { tris = 836, centre = Vector3.new(-0.0000, 2.3916, 0.7501), size = Vector3.new(2.8676, 1.2038, 10.8149), material = "Brass" },
				Bulwark_Inner = { tris = 980, centre = Vector3.new(0.0000, 1.5341, 0.1491), size = Vector3.new(2.8465, 1.1932, 11.5834), material = "Bulwark_Inner" },
				Captain = { tris = 72, centre = Vector3.new(0.1012, 11.9542, -5.1273), size = Vector3.new(0.2341, 0.6925, 3.2386), material = "Captain_Colour" },
				Deadeye = { tris = 1152, centre = Vector3.new(0.0000, 1.5821, -0.1986), size = Vector3.new(3.4817, 0.5168, 7.3468), material = "Deadeye" },
				Deck = { tris = 912, centre = Vector3.new(0.0000, 1.1974, 0.0519), size = Vector3.new(2.8465, 0.5199, 11.3235), material = "Deck" },
				Fitting_Wood = { tris = 6902, centre = Vector3.new(0.0000, 1.5683, -0.2912), size = Vector3.new(3.1067, 1.3202, 10.0851), material = "Fitting_Wood" },
				Glass = { tris = 72, centre = Vector3.new(-0.0000, 1.3932, 0.2702), size = Vector3.new(1.6789, 0.7078, 10.9231), material = "Glass" },
				Hull_Bottom = { tris = 2198, centre = Vector3.new(0.0000, -0.4400, 0.1082), size = Vector3.new(3.0679, 2.1157, 11.1883), material = "Hull_Bottom" },
				Hull_Planks = { tris = 3136, centre = Vector3.new(0.0000, 1.1825, 0.1450), size = Vector3.new(3.0681, 1.8963, 11.7098), material = "Hull_Planks" },
				Iron = { tris = 1096, centre = Vector3.new(0.0000, 0.5589, -0.1649), size = Vector3.new(3.4669, 3.2015, 10.9266), material = "Iron" },
				Lantern_Glass = { tris = 20, centre = Vector3.new(-0.0000, 2.7016, 6.0510), size = Vector3.new(0.1329, 0.2131, 0.1534), material = "Lantern_Glass" },
				Rope_Running = { tris = 898, centre = Vector3.new(-0.0821, 7.0985, -0.1082), size = Vector3.new(6.8174, 11.1808, 11.9816), material = "Rope_Running" },
				Rope_Standing = { tris = 6086, centre = Vector3.new(-0.1100, 6.4918, -3.5660), size = Vector3.new(6.8265, 12.1437, 14.6671), material = "Rope_Standing" },
				Sail = { tris = 3006, centre = Vector3.new(-0.1100, 6.8327, -2.8890), size = Vector3.new(6.8049, 9.2138, 12.5373), material = "Sail" },
				Spar_Dark = { tris = 2888, centre = Vector3.new(-0.0472, 7.9895, -2.5020), size = Vector3.new(6.9608, 10.3464, 12.0459), material = "Spar_Dark" },
				Spar_Wood = { tris = 640, centre = Vector3.new(0.0000, 6.9557, -3.8072), size = Vector3.new(0.2812, 12.3069, 14.1899), material = "Spar_Wood" },
				Trim = { tris = 5312, centre = Vector3.new(0.0000, 0.5786, -0.1914), size = Vector3.new(3.4946, 3.6633, 12.5786), material = "Trim" },
			},
			looks = { "Sail.plain", "Sail.crimson", "Sail.striped", "Sail.night", "Sail.charter", "Sail.gull", "Hull_Planks.tarred", "Hull_Planks.white", "Hull_Planks.green", "Hull_Planks.copper", "Hull_Planks.blue", "Hull_Planks.ember", "Hull_Bottom.tarred", "Hull_Bottom.white", "Hull_Bottom.green", "Hull_Bottom.copper", "Hull_Bottom.blue", "Hull_Bottom.ember", "Trim.tarred", "Trim.white", "Trim.green", "Trim.copper", "Trim.blue", "Trim.ember" },
		},
		[1] = {
			min = Vector3.new(-3.5276, -1.4978, -10.9021),
			max = Vector3.new(3.4332, 13.1627, 6.1575),
			parts = {
				Banner = { tris = 24, centre = Vector3.new(0.1032, 12.9192, -1.1127), size = Vector3.new(0.2301, 0.4794, 2.2159), material = "Banner" },
				Boat_Wood = { tris = 252, centre = Vector3.new(0.0000, 1.3905, -1.8963), size = Vector3.new(0.6925, 0.3775, 2.2159), material = "Boat_Wood" },
				Brass = { tris = 140, centre = Vector3.new(-0.0000, 2.3607, 5.0240), size = Vector3.new(0.1845, 1.1420, 2.2670), material = "Brass" },
				Bulwark_Inner = { tris = 348, centre = Vector3.new(0.0000, 1.5341, 0.1491), size = Vector3.new(2.8461, 1.1931, 11.5834), material = "Bulwark_Inner" },
				Captain = { tris = 40, centre = Vector3.new(0.1012, 11.9542, -5.1273), size = Vector3.new(0.2315, 0.6925, 3.2386), material = "Captain_Colour" },
				Deck = { tris = 280, centre = Vector3.new(0.0000, 1.1975, 0.0519), size = Vector3.new(2.8461, 0.5198, 11.3235), material = "Deck" },
				Fitting_Wood = { tris = 798, centre = Vector3.new(0.0000, 1.5752, -0.3043), size = Vector3.new(3.1165, 1.2754, 10.0687), material = "Fitting_Wood" },
				Glass = { tris = 52, centre = Vector3.new(-0.0000, 1.4031, 4.5278), size = Vector3.new(1.6789, 0.6881, 2.4079), material = "Glass" },
				Hull_Bottom = { tris = 954, centre = Vector3.new(0.0000, -0.4400, 0.1082), size = Vector3.new(3.0656, 2.1157, 11.1883), material = "Hull_Bottom" },
				Hull_Planks = { tris = 1224, centre = Vector3.new(0.0000, 1.1825, 0.1450), size = Vector3.new(3.0656, 1.8963, 11.7098), material = "Hull_Planks" },
				Iron = { tris = 104, centre = Vector3.new(0.0000, 0.9403, -5.1684), size = Vector3.new(2.7925, 1.0370, 0.8181), material = "Iron" },
				Lantern_Glass = { tris = 20, centre = Vector3.new(-0.0000, 2.7016, 6.0510), size = Vector3.new(0.1329, 0.2131, 0.1534), material = "Lantern_Glass" },
				Rope_Running = { tris = 126, centre = Vector3.new(-0.0818, 3.6091, -0.2318), size = Vector3.new(6.8167, 4.2020, 11.7344), material = "Rope_Running" },
				Rope_Standing = { tris = 380, centre = Vector3.new(0.0000, 6.4918, -3.5696), size = Vector3.new(3.4796, 12.1437, 14.6599), material = "Rope_Standing" },
				Sail = { tris = 1242, centre = Vector3.new(-0.1100, 6.8327, -2.8890), size = Vector3.new(6.8049, 9.2138, 12.5373), material = "Sail" },
				Spar_Dark = { tris = 1312, centre = Vector3.new(-0.0472, 7.9875, -2.5035), size = Vector3.new(6.9608, 10.3503, 12.0508), material = "Spar_Dark" },
				Spar_Wood = { tris = 384, centre = Vector3.new(0.0000, 6.9557, -3.8072), size = Vector3.new(0.2812, 12.3069, 14.1899), material = "Spar_Wood" },
				Trim = { tris = 1768, centre = Vector3.new(0.0000, 0.5786, -0.1914), size = Vector3.new(3.4946, 3.6633, 12.5786), material = "Trim" },
			},
			looks = { "Sail.plain", "Sail.crimson", "Sail.striped", "Sail.night", "Sail.charter", "Sail.gull", "Hull_Planks.tarred", "Hull_Planks.white", "Hull_Planks.green", "Hull_Planks.copper", "Hull_Planks.blue", "Hull_Planks.ember", "Hull_Bottom.tarred", "Hull_Bottom.white", "Hull_Bottom.green", "Hull_Bottom.copper", "Hull_Bottom.blue", "Hull_Bottom.ember", "Trim.tarred", "Trim.white", "Trim.green", "Trim.copper", "Trim.blue", "Trim.ember" },
		},
		[2] = {
			min = Vector3.new(-3.5282, -1.4978, -10.9021),
			max = Vector3.new(3.4339, 13.1589, 6.0979),
			parts = {
				Body = { tris = 1854, centre = Vector3.new(-0.0472, 5.8305, -2.4021), size = Vector3.new(6.9620, 14.6567, 17.0000), material = "Body_LOD2.tarred" },
				Captain = { tris = 24, centre = Vector3.new(0.1032, 11.9542, -5.1273), size = Vector3.new(0.2301, 0.6925, 3.2386), material = "Captain_Flat" },
				Sail = { tris = 309, centre = Vector3.new(-0.1100, 6.8327, -2.8890), size = Vector3.new(6.8049, 9.2138, 12.5373), material = "SailFlat.plain" },
			},
			looks = { "Body_LOD2.tarred", "Body_LOD2.white", "Body_LOD2.green", "Body_LOD2.copper", "Body_LOD2.blue", "Body_LOD2.ember", "Sail.plain", "Sail.crimson", "Sail.striped", "Sail.night", "Sail.charter", "Sail.gull" },
		},
	},
}

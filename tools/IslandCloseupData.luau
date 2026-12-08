--!strict
-- Made by art/production/islands/closeup/closeup_data.js from closeup/islands/<ID>-facts.json and the export reports: do
-- not edit by hand. The Q26 close-inspection islands (development only): per island, where each approved harbor
-- building stands (its LOD1 mesh-box centre in world studs, yaw about Y in radians, scale times the true-scale
-- building in tools/HarborV2Art, colourway: IslandCloseup.PALETTES) and the new Blender meshes
-- (assets/BoardCloseup/<id>Ground.rbxm, their centres). Used by tools/IslandCloseup.luau.

export type Building = { building: string, centre: Vector3, yaw: number, scale: number, variant: number }
export type Ground = { name: string, centre: Vector3, triangles: number }
export type Fort = { kind: string, at: Vector3, yaw: number, skirt: string, skirtCentre: Vector3 } -- Q28 close-up fort
export type FortKind = { body: string, flag: string, bodyCentre: Vector3, flagCentre: Vector3, pole: Vector3, triangles: number }
export type Spot = { kind: string, at: Vector3, dir: Vector3, root: Vector3? } -- Q28: where harbor folk and birds can be
export type Island = { kind: string, buildings: { Building }, ground: { Ground }, triangles: { [string]: number }, life: { Spot }?, fort: Fort? }

local Data = {}

Data.ISLANDS = {
	H1 = {
		kind = "home",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(-6.5213, 2.6017, -301.4438), yaw = 1.600454, scale = 0.079273, variant = 0 }, -- plot 0 (warehouse)
			{ building = "ChandlerShop", centre = Vector3.new(2.6433, 2.9756, -305.0096), yaw = 4.490784, scale = 0.080678, variant = 0 }, -- plot 1 (cottage)
			{ building = "Tavern", centre = Vector3.new(1.4368, 2.9764, -300.5451), yaw = 4.494585, scale = 0.075, variant = 0 }, -- plot 2 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(5.4217, 5.0266, -302.3578), yaw = 4.005102, scale = 0.106316, variant = 0 }, -- plot 3 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(5.8424, 3.6338, -307.9043), yaw = 3.643295, scale = 0.115, variant = 0 }, -- plot 4 (house)
			{ building = "HarborHouse", centre = Vector3.new(-7.521, 4.6168, -296.6787), yaw = 3.881156, scale = 0.092608, variant = 0 }, -- plot 5 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(6.1175, 7.5482, -298.0739), yaw = 3.82824, scale = 0.115, variant = 0 }, -- plot 6 (town)
			{ building = "MerchantHouse", centre = Vector3.new(9.7921, 5.2759, -304.5698), yaw = 3.084101, scale = 0.075, variant = 0 }, -- plot 7 (town)
			{ building = "FishermanCottage", centre = Vector3.new(-6.4093, 6.1144, -291.0166), yaw = 4.739279, scale = 0.101957, variant = 1 }, -- plot 8 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(9.3582, 6.9642, -299.8524), yaw = 2.019634, scale = 0.104286, variant = 1 }, -- plot 9 (cottage)
			{ building = "Lighthouse", centre = Vector3.new(7.2976, 5.8634, -315.7603), yaw = 5.616494, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H1C_Terrain", centre = Vector3.new(1.1684, 3.2789, -299.5178), triangles = 7725 },
			{ name = "H1C_Dress", centre = Vector3.new(1.3678, 4.5126, -298.9793), triangles = 13388 },
			{ name = "H1C_Pines_NeedleCards", centre = Vector3.new(1.2599, 7.5985, -293.8321), triangles = 6152 },
			{ name = "H1C_Pines_Trunk_v4", centre = Vector3.new(1.2246, 6.1266, -293.8647), triangles = 2148 },
			{ name = "H1C_Pines_NeedleCore", centre = Vector3.new(1.2, 7.3641, -293.8425), triangles = 6528 },
		},
		triangles = { ground = 35941, buildings = 73943, total = 109884 },
		life = {
			{ kind = "pier", at = Vector3.new(-7.654, 0.75, -308.5397), dir = Vector3.new(-0.6, 0, -0.8), root = Vector3.new(-5.5253, 0.75, -305.6987) },
			{ kind = "cargo", at = Vector3.new(-0.6998, 0.93, -307.7049), dir = Vector3.new(-0.551, 0, 0.835) },
			{ kind = "cargo", at = Vector3.new(-6.5471, 0.93, -304.4114), dir = Vector3.new(-1, 0, 0.03) },
		},
		fort = { kind = "home", at = Vector3.new(0.9359, 7.0568, -290.379), yaw = 1.82165, skirt = "H1C_FortSkirt", skirtCentre = Vector3.new(1.355, 6.2233, -290.2463) },
	},
	H2 = {
		kind = "home",
		buildings = {
			{ building = "TownhouseNarrow", centre = Vector3.new(263.1733, 3.4373, -146.2937), yaw = 2.688256, scale = 0.115, variant = 0 }, -- plot 0 (town)
			{ building = "HarborHouse", centre = Vector3.new(260.4229, 3.1953, -152.44), yaw = 0.996172, scale = 0.115, variant = 0 }, -- plot 1 (town)
			{ building = "MerchantHouse", centre = Vector3.new(261.0734, 3.9184, -156.8172), yaw = 1.310318, scale = 0.075, variant = 0 }, -- plot 2 (town)
			{ building = "ChandlerShop", centre = Vector3.new(267.2784, 2.4281, -145.0277), yaw = 2.759109, scale = 0.091821, variant = 0 }, -- plot 3 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(261.7997, 4.1372, -141.4145), yaw = 1.34136, scale = 0.098957, variant = 0 }, -- plot 4 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(255.8119, 7.2742, -155.7957), yaw = 1.201275, scale = 0.115, variant = 1 }, -- plot 5 (town)
			{ building = "FishermanCottage", centre = Vector3.new(262.896, 2.4539, -160.3273), yaw = 1.701515, scale = 0.088412, variant = 0 }, -- plot 6 (cottage)
			{ building = "Tavern", centre = Vector3.new(257.2132, 5.9883, -140.655), yaw = 0.991142, scale = 0.075, variant = 0 }, -- plot 7 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(257.7696, 5.7817, -159.6782), yaw = 2.118721, scale = 0.115, variant = 1 }, -- plot 8 (town)
			{ building = "Lighthouse", centre = Vector3.new(268.5243, 5.7807, -165.0175), yaw = 5.989945, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H2C_Terrain", centre = Vector3.new(259.2144, 3.2993, -149.8448), triangles = 7822 },
			{ name = "H2C_Dress", centre = Vector3.new(259.1654, 4.5129, -150.2607), triangles = 13294 },
			{ name = "H2C_Pines_NeedleCards", centre = Vector3.new(254.3768, 7.0166, -149.0345), triangles = 9524 },
			{ name = "H2C_Pines_Trunk_v4", centre = Vector3.new(253.7819, 5.9168, -148.9505), triangles = 2846 },
			{ name = "H2C_Pines_NeedleCore", centre = Vector3.new(254.3161, 6.8171, -149.1395), triangles = 10248 },
		},
		triangles = { ground = 43734, buildings = 61287, total = 105021 },
		life = {
			{ kind = "pier", at = Vector3.new(271.1854, 0.75, -148.6284), dir = Vector3.new(0.999, 0, 0.032), root = Vector3.new(267.6373, 0.75, -148.7425) },
			{ kind = "cargo", at = Vector3.new(266.5129, 0.93, -153.8461), dir = Vector3.new(0.368, 0, -0.93) },
		},
		fort = { kind = "home", at = Vector3.new(251.3821, 7.089, -145.2483), yaw = 0.36002, skirt = "H2C_FortSkirt", skirtCentre = Vector3.new(252.7546, 4.1392, -144.7746) },
	},
	H3 = {
		kind = "home",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(263.3542, 2.5682, 144.59), yaw = 5.963777, scale = 0.077668, variant = 0 }, -- plot 0 (warehouse)
			{ building = "TownhouseNarrow", centre = Vector3.new(263.6439, 3.5584, 153.5163), yaw = 2.580252, scale = 0.115, variant = 0 }, -- plot 1 (town)
			{ building = "TownhouseWide", centre = Vector3.new(259.4824, 4.4897, 152.744), yaw = 2.520149, scale = 0.112092, variant = 0 }, -- plot 2 (house)
			{ building = "HarborHouse", centre = Vector3.new(259.0843, 4.7771, 141.3009), yaw = 1.900113, scale = 0.108411, variant = 0 }, -- plot 3 (house)
			{ building = "MerchantHouse", centre = Vector3.new(260.8339, 5.5576, 158.0116), yaw = 1.468094, scale = 0.075, variant = 0 }, -- plot 4 (town)
			{ building = "FishermanCottage", centre = Vector3.new(264.1681, 3.0364, 159.7701), yaw = 1.430918, scale = 0.094224, variant = 0 }, -- plot 5 (cottage)
			{ building = "ChandlerShop", centre = Vector3.new(256.4043, 7.0046, 157.3793), yaw = 5.554325, scale = 0.080009, variant = 0 }, -- plot 6 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(254.7464, 6.5188, 139.8055), yaw = 2.64603, scale = 0.115, variant = 1 }, -- plot 7 (town)
			{ building = "TownhouseWide", centre = Vector3.new(256.1055, 6.1351, 161.6472), yaw = 6.251981, scale = 0.113632, variant = 1 }, -- plot 8 (house)
			{ building = "Lighthouse", centre = Vector3.new(272.1139, 5.5696, 162.2478), yaw = 3.696632, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H3C_Terrain", centre = Vector3.new(259.0444, 3.2487, 150.7387), triangles = 7837 },
			{ name = "H3C_Dress", centre = Vector3.new(259.5378, 4.5582, 148.7185), triangles = 13164 },
			{ name = "H3C_Pines_NeedleCards", centre = Vector3.new(252.3748, 6.8488, 150.1113), triangles = 6764 },
			{ name = "H3C_Pines_Trunk_v4", centre = Vector3.new(252.228, 5.8555, 150.0137), triangles = 2238 },
			{ name = "H3C_Pines_NeedleCore", centre = Vector3.new(252.4833, 6.5794, 150.2159), triangles = 7296 },
		},
		triangles = { ground = 37299, buildings = 64713, total = 102012 },
		life = {
			{ kind = "pier", at = Vector3.new(270.4425, 0.75, 145.7283), dir = Vector3.new(0.957, 0, -0.29), root = Vector3.new(267.0448, 0.75, 146.7569) },
			{ kind = "cargo", at = Vector3.new(267.2796, 0.93, 151.9776), dir = Vector3.new(-0.596, 0, -0.803) },
			{ kind = "cargo", at = Vector3.new(266.1846, 0.93, 145.3565), dir = Vector3.new(0.314, 0, -0.949) },
		},
		fort = { kind = "home", at = Vector3.new(250.4391, 6.9963, 147.5889), yaw = 6.18497, skirt = "H3C_FortSkirt", skirtCentre = Vector3.new(250.0729, 6.1152, 147.4339) },
	},
	H4 = {
		kind = "home",
		buildings = {
			{ building = "ChandlerShop", centre = Vector3.new(1.2888, 2.6137, 301.821), yaw = 4.928476, scale = 0.081654, variant = 0 }, -- plot 0 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(-5.7765, 3.1393, 300.8602), yaw = 0.413926, scale = 0.110381, variant = 0 }, -- plot 1 (house)
			{ building = "Tavern", centre = Vector3.new(-9.2752, 2.5797, 302.5994), yaw = 0.226068, scale = 0.078071, variant = 0 }, -- plot 2 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(4.4426, 4.7388, 304.0653), yaw = 5.450239, scale = 0.115, variant = 0 }, -- plot 3 (town)
			{ building = "FishermanCottage", centre = Vector3.new(-4.9293, 5.0127, 296.3622), yaw = 6.208256, scale = 0.100968, variant = 0 }, -- plot 4 (cottage)
			{ building = "MerchantHouse", centre = Vector3.new(7.2668, 6.3086, 301.1733), yaw = 5.526979, scale = 0.075, variant = 0 }, -- plot 5 (ell)
			{ building = "TownhouseWide", centre = Vector3.new(7.4177, 3.1019, 307.8334), yaw = 6.088551, scale = 0.103234, variant = 1 }, -- plot 6 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(-10.1025, 3.9006, 297.5439), yaw = 5.106066, scale = 0.111099, variant = 0 }, -- plot 7 (ell)
			{ building = "FishermanCottage", centre = Vector3.new(-8.3857, 4.8902, 293.4644), yaw = 5.060749, scale = 0.105809, variant = 1 }, -- plot 8 (cottage)
			{ building = "Lighthouse", centre = Vector3.new(7.2976, 5.851, 315.7603), yaw = 3.808283, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H4C_Terrain", centre = Vector3.new(1.4774, 3.1434, 299.1821), triangles = 8062 },
			{ name = "H4C_Dress", centre = Vector3.new(1.9126, 4.5456, 299.4437), triangles = 13676 },
			{ name = "H4C_Pines_NeedleCards", centre = Vector3.new(1.9591, 6.6534, 294.378), triangles = 8788 },
			{ name = "H4C_Pines_Trunk_v4", centre = Vector3.new(1.9814, 5.9037, 294.3842), triangles = 2736 },
			{ name = "H4C_Pines_NeedleCore", centre = Vector3.new(1.7442, 6.4266, 294.4751), triangles = 9480 },
		},
		triangles = { ground = 42742, buildings = 61022, total = 103764 },
		life = {
			{ kind = "pier", at = Vector3.new(-7.654, 0.75, 308.5397), dir = Vector3.new(-0.6, 0, 0.8), root = Vector3.new(-5.5253, 0.75, 305.6987) },
			{ kind = "cargo", at = Vector3.new(-6.5472, 0.93, 304.4114), dir = Vector3.new(1, 0, 0.03) },
			{ kind = "cargo", at = Vector3.new(-0.6998, 0.93, 307.7049), dir = Vector3.new(0.551, 0, 0.835) },
		},
		fort = { kind = "home", at = Vector3.new(0.9359, 6.776, 290.379), yaw = 4.46154, skirt = "H4C_FortSkirt", skirtCentre = Vector3.new(1.385, 5.9467, 290.2243) },
	},
	H5 = {
		kind = "home",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(-258.3773, 2.5126, 156.7407), yaw = 3.607582, scale = 0.075, variant = 0 }, -- plot 0 (warehouse)
			{ building = "ChandlerShop", centre = Vector3.new(-265.2828, 2.2955, 150.2236), yaw = 0.274623, scale = 0.083344, variant = 0 }, -- plot 1 (cottage)
			{ building = "Tavern", centre = Vector3.new(-260.4899, 3.1648, 148.314), yaw = 6.279736, scale = 0.076567, variant = 0 }, -- plot 2 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(-269.9679, 3.083, 148.6645), yaw = 5.884407, scale = 0.105181, variant = 0 }, -- plot 3 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(-267.3546, 4.755, 145.7042), yaw = 5.659218, scale = 0.10732, variant = 0 }, -- plot 4 (house)
			{ building = "TownhouseWide", centre = Vector3.new(-261.4538, 6.1007, 144.7075), yaw = 6.163196, scale = 0.10137, variant = 1 }, -- plot 5 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(-253.7129, 5.3962, 152.7729), yaw = 5.570372, scale = 0.102665, variant = 0 }, -- plot 6 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(-265.6119, 6.3267, 142.9837), yaw = 5.667322, scale = 0.099891, variant = 1 }, -- plot 7 (cottage)
			{ building = "MerchantHouse", centre = Vector3.new(-252.4447, 3.7348, 158.8115), yaw = 0.328565, scale = 0.075, variant = 0 }, -- plot 8 (house)
			{ building = "TownhouseNarrow", centre = Vector3.new(-249.595, 6.5951, 153.6011), yaw = 0.070881, scale = 0.115, variant = 0 }, -- plot 9 (town)
			{ building = "Lighthouse", centre = Vector3.new(-277.1677, 5.7429, 150.0467), yaw = 1.340437, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H5C_Terrain", centre = Vector3.new(-260.0426, 3.0882, 148.7686), triangles = 7750 },
			{ name = "H5C_Dress", centre = Vector3.new(-260.4937, 4.5384, 149.4449), triangles = 13206 },
			{ name = "H5C_Pines_NeedleCards", centre = Vector3.new(-257.3539, 7.243, 146.4148), triangles = 6684 },
			{ name = "H5C_Pines_Trunk_v4", centre = Vector3.new(-257.4535, 6.173, 146.388), triangles = 2188 },
			{ name = "H5C_Pines_NeedleCore", centre = Vector3.new(-257.4432, 6.9588, 146.3991), triangles = 7104 },
		},
		triangles = { ground = 36932, buildings = 74647, total = 111579 },
		life = {
			{ kind = "pier", at = Vector3.new(-264.3048, 0.75, 160.5459), dir = Vector3.new(-0.472, 0, 0.882), root = Vector3.new(-262.6296, 0.75, 157.416) },
			{ kind = "cargo", at = Vector3.new(-266.4872, 0.93, 153.8905), dir = Vector3.new(0.989, 0, 0.147) },
			{ kind = "cargo", at = Vector3.new(-261.0311, 0.93, 157.7981), dir = Vector3.new(0.449, 0, 0.893) },
		},
		fort = { kind = "home", at = Vector3.new(-251.4759, 6.6476, 145.0858), yaw = 3.82877, skirt = "H5C_FortSkirt", skirtCentre = Vector3.new(-251.9126, 5.9507, 145.1928) },
	},
	H6 = {
		kind = "home",
		buildings = {
			{ building = "ChandlerShop", centre = Vector3.new(-258.37, 2.23, -156.9756), yaw = 4.582648, scale = 0.079916, variant = 0 }, -- plot 0 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(-265.0389, 3.5783, -151.361), yaw = 2.596515, scale = 0.115, variant = 0 }, -- plot 1 (town)
			{ building = "FishermanCottage", centre = Vector3.new(-261.2083, 2.7184, -149.2625), yaw = 2.817729, scale = 0.104752, variant = 0 }, -- plot 2 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(-255.1906, 3.5824, -154.96), yaw = 4.015995, scale = 0.100285, variant = 0 }, -- plot 3 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(-255.2513, 2.5645, -160.3331), yaw = 4.706814, scale = 0.094458, variant = 0 }, -- plot 4 (cottage)
			{ building = "Tavern", centre = Vector3.new(-264.9426, 5.4491, -146.8513), yaw = 3.059578, scale = 0.080782, variant = 0 }, -- plot 5 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(-270.5374, 2.7201, -150.164), yaw = 3.928022, scale = 0.106338, variant = 1 }, -- plot 6 (cottage)
			{ building = "MerchantHouse", centre = Vector3.new(-251.1429, 5.0473, -152.7592), yaw = 2.791115, scale = 0.075, variant = 0 }, -- plot 7 (house)
			{ building = "TownhouseWide", centre = Vector3.new(-262.4306, 7.2531, -143.7158), yaw = 3.260369, scale = 0.113458, variant = 1 }, -- plot 8 (ell)
			{ building = "HarborHouse", centre = Vector3.new(-269.5027, 5.6825, -144.7873), yaw = 4.381013, scale = 0.115, variant = 1 }, -- plot 9 (house)
			{ building = "Lighthouse", centre = Vector3.new(-276.5638, 5.8876, -154.5402), yaw = 1.539356, scale = 0.12, variant = 0 }, -- plot lighthouse (lighthouse)
		},
		ground = {
			{ name = "H6C_Terrain", centre = Vector3.new(-260.3983, 3.1545, -149.3765), triangles = 8047 },
			{ name = "H6C_Dress", centre = Vector3.new(-260.4454, 4.5348, -149.4127), triangles = 13318 },
			{ name = "H6C_Pines_NeedleCards", centre = Vector3.new(-258.0958, 6.8276, -144.7784), triangles = 7832 },
			{ name = "H6C_Pines_Trunk_v4", centre = Vector3.new(-258.0783, 6.0631, -144.6767), triangles = 2602 },
			{ name = "H6C_Pines_NeedleCore", centre = Vector3.new(-258.0083, 6.6385, -144.7841), triangles = 8304 },
		},
		triangles = { ground = 40103, buildings = 64239, total = 104342 },
		life = {
			{ kind = "pier", at = Vector3.new(-261.4219, 0.75, -161.3525), dir = Vector3.new(-0.228, 0, -0.974), root = Vector3.new(-260.6138, 0.75, -157.8957) },
			{ kind = "cargo", at = Vector3.new(-265.2524, 0.93, -155.4887), dir = Vector3.new(-0.993, 0, -0.114) },
		},
		fort = { kind = "home", at = Vector3.new(-253.0314, 6.8001, -143.0988), yaw = 2.19261, skirt = "H6C_FortSkirt", skirtCentre = Vector3.new(-252.9983, 5.9486, -143.5997) },
	},
	G1 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(36.201, 2.5126, -55.9394), yaw = 0.219779, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(31.585, 2.5126, -55.3826), yaw = 6.215916, scale = 0.075, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(25.3873, 2.5681, -57.1116), yaw = 5.911189, scale = 0.078003, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(36.0092, 5.3387, -50.3766), yaw = 6.245919, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(33.6557, 5.3387, -50.4643), yaw = 6.245919, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(31.5267, 4.3461, -50.5437), yaw = 6.245919, scale = 0.0809, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(39.2689, 4.7612, -44.3539), yaw = 4.625123, scale = 0.113044, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(39.4574, 3.8903, -46.5087), yaw = 4.625123, scale = 0.086491, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(39.6499, 4.0752, -48.7095), yaw = 4.625123, scale = 0.094215, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(40.0772, 3.0362, -53.3171), yaw = 2.625347, scale = 0.115, variant = 0 }, -- plot 5 (town)
		},
		ground = {
			{ name = "G1C_Terrain", centre = Vector3.new(29.7691, 2.8993, -53.3503), triangles = 6760 },
			{ name = "G1C_Dress", centre = Vector3.new(30.198, 3.3357, -53.1897), triangles = 11202 },
			{ name = "G1C_Pines_NeedleCards", centre = Vector3.new(36.6719, 6.3153, -45.6012), triangles = 2156 },
			{ name = "G1C_Pines_Trunk_v4", centre = Vector3.new(36.7205, 5.4109, -45.7406), triangles = 608 },
			{ name = "G1C_Pines_NeedleCore", centre = Vector3.new(36.7873, 6.0496, -45.7897), triangles = 2256 },
		},
		triangles = { ground = 22982, buildings = 65396, total = 88378 },
		life = {
			{ kind = "pier", at = Vector3.new(33.9929, 0.75, -63.9943), dir = Vector3.new(0.137, 0, -0.991), root = Vector3.new(33.6714, 0.75, -61.6664) },
			{ kind = "pier", at = Vector3.new(27.1565, 0.75, -64.4262), dir = Vector3.new(-0.032, 0, -0.999), root = Vector3.new(27.232, 0.75, -62.0775) },
			{ kind = "cargo", at = Vector3.new(32.7045, 0.93, -59.3006), dir = Vector3.new(-0.998, 0, -0.067) },
			{ kind = "crane", at = Vector3.new(30.3598, 0.9, -60.7018), dir = Vector3.new(-0.773, 0, -0.634) },
		},
		fort = { kind = "great", at = Vector3.new(20.9223, 6.2961, -45.7675), yaw = 0.92161, skirt = "G1C_FortSkirt", skirtCentre = Vector3.new(20.8626, 5.1642, -46.3518) },
	},
	G2 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(25.0852, 2.5126, 57.2644), yaw = 3.600856, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(32.1997, 2.5126, 55.2586), yaw = 3.296128, scale = 0.075, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(37.1129, 2.5319, 56.0953), yaw = 3.00908, scale = 0.076257, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(31.4479, 5.3959, 50.4094), yaw = 3.266126, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(33.663, 5.3959, 50.1321), yaw = 3.266126, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(35.9459, 4.5368, 49.8464), yaw = 3.266126, scale = 0.089769, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(39.3138, 4.4072, 47.8096), yaw = 4.886922, scale = 0.115, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(38.9191, 3.4895, 45.5708), yaw = 4.886922, scale = 0.085879, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(38.5561, 3.5295, 43.512), yaw = 4.886922, scale = 0.084438, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(40.8783, 3.2068, 51.341), yaw = 1.269438, scale = 0.115, variant = 0 }, -- plot 5 (town)
		},
		ground = {
			{ name = "G2C_Terrain", centre = Vector3.new(29.3613, 2.8585, 53.9078), triangles = 6449 },
			{ name = "G2C_Dress", centre = Vector3.new(29.4185, 3.4575, 53.6566), triangles = 11142 },
			{ name = "G2C_Pines_NeedleCards", centre = Vector3.new(33.8942, 6.688, 43.0294), triangles = 2064 },
			{ name = "G2C_Pines_Trunk_v4", centre = Vector3.new(33.766, 5.8923, 43.0667), triangles = 316 },
			{ name = "G2C_Pines_NeedleCore", centre = Vector3.new(33.8816, 6.5119, 43.1456), triangles = 2352 },
		},
		triangles = { ground = 22323, buildings = 65396, total = 87719 },
		life = {
			{ kind = "pier", at = Vector3.new(35.0231, 0.75, 63.6007), dir = Vector3.new(0.223, 0, 0.975), root = Vector3.new(34.5, 0.75, 61.3097) },
			{ kind = "pier", at = Vector3.new(28.2503, 0.75, 64.6268), dir = Vector3.new(0.055, 0, 0.998), root = Vector3.new(28.1209, 0.75, 62.2804) },
			{ kind = "cargo", at = Vector3.new(32.9282, 0.93, 59.0998), dir = Vector3.new(0.988, 0, -0.154) },
			{ kind = "crane", at = Vector3.new(31.1168, 0.9, 60.6373), dir = Vector3.new(0.715, 0, -0.699) },
		},
		fort = { kind = "great", at = Vector3.new(20.4136, 6.1813, 46.5824), yaw = 5.44884, skirt = "G2C_FortSkirt", skirtCentre = Vector3.new(20.3746, 3.7118, 47.0008) },
	},
	G3 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(-66.9001, 2.5126, -2.3499), yaw = 2.488707, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(-63.7244, 2.5297, 1.0995), yaw = 2.201659, scale = 0.075821, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(-60.9336, 2.5564, 6.9135), yaw = 1.896931, scale = 0.077436, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(-62.7374, 5.373, -5.7991), yaw = 2.231661, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(-61.3359, 5.373, -3.9965), yaw = 2.231661, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(-59.9098, 4.4584, -2.1623), yaw = 2.231661, scale = 0.086088, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(-60.1621, 4.3983, -11.9722), yaw = 0.610865, scale = 0.115, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(-62.0358, 3.5434, -10.6602), yaw = 0.610865, scale = 0.090056, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(-63.784, 3.5007, -9.4361), yaw = 0.610865, scale = 0.083183, variant = 0 }, -- plot 4 (row)
		},
		ground = {
			{ name = "G3C_Terrain", centre = Vector3.new(-59.0421, 2.8931, 0.3492), triangles = 6985 },
			{ name = "G3C_Dress", centre = Vector3.new(-59.2252, 3.5018, -0.0574), triangles = 11142 },
			{ name = "G3C_Pines_NeedleCards", centre = Vector3.new(-60.4909, 6.7509, -7.5246), triangles = 2284 },
			{ name = "G3C_Pines_Trunk_v4", centre = Vector3.new(-60.5199, 5.237, -7.3857), triangles = 508 },
			{ name = "G3C_Pines_NeedleCore", centre = Vector3.new(-60.4772, 6.5173, -7.4576), triangles = 2472 },
		},
		triangles = { ground = 23391, buildings = 62179, total = 85570 },
		life = {
			{ kind = "pier", at = Vector3.new(-71.7548, 0.75, 4.6511), dir = Vector3.new(-0.847, 0, 0.532), root = Vector3.new(-69.7649, 0.75, 3.401) },
			{ kind = "pier", at = Vector3.new(-67.6913, 0.75, 10.1657), dir = Vector3.new(-0.745, 0, 0.667), root = Vector3.new(-65.9406, 0.75, 8.598) },
			{ kind = "cargo", at = Vector3.new(-67.3311, 0.93, 2.621), dir = Vector3.new(0.59, 0, 0.808) },
			{ kind = "crane", at = Vector3.new(-66.8972, 0.9, 5.3178), dir = Vector3.new(0.011, 0, 1) },
		},
		fort = { kind = "great", at = Vector3.new(-49.3905, 6.2877, 2.9478), yaw = 3.19054, skirt = "G3C_FortSkirt", skirtCentre = Vector3.new(-48.7963, 4.6555, 2.8549) },
	},
	C1 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(148.9966, 3.104, -253.1326), yaw = 2.359138, scale = 0.081267, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(143.1981, 3.6438, -261.5124), yaw = 5.944316, scale = 0.09253, variant = 0 }, -- plot 1 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(153.3454, 3.6248, -253.4955), yaw = 2.800564, scale = 0.074668, variant = 1 }, -- plot 2 (hut)
		},
		ground = {
			{ name = "C1C_Terrain", centre = Vector3.new(151.1042, 2.1835, -261.0827), triangles = 4747 },
			{ name = "C1C_Dress", centre = Vector3.new(150.7556, 4.5681, -261.0049), triangles = 5908 },
			{ name = "C1C_Sails", centre = Vector3.new(144.8649, 9.4462, -256.2743), triangles = 228 },
			{ name = "C1C_Pines_NeedleCards", centre = Vector3.new(146.5878, 5.544, -259.1912), triangles = 1780 },
			{ name = "C1C_Pines_Trunk_v4", centre = Vector3.new(146.6052, 4.3677, -258.8634), triangles = 554 },
			{ name = "C1C_Pines_NeedleCore", centre = Vector3.new(146.6267, 5.3938, -259.0615), triangles = 1968 },
		},
		triangles = { ground = 15185, buildings = 8243, total = 23428 },
		life = {
			{ kind = "pier", at = Vector3.new(150.4823, 0.75, -265.4409), dir = Vector3.new(0.64, 0, -0.768), root = Vector3.new(148.4662, 0.75, -263.0207) },
			{ kind = "rack", at = Vector3.new(149.6989, -0.1938, -257.9808), dir = Vector3.new(-0.716, 0, -0.698) },
			{ kind = "rack", at = Vector3.new(147.5654, -0.1504, -260.3679), dir = Vector3.new(-0.521, 0, -0.853) },
			{ kind = "boat", at = Vector3.new(151.5673, -0.6946, -258.2433), dir = Vector3.new(-0.639, 0, 0.769) },
			{ kind = "boat", at = Vector3.new(150.074, -1.25, -260.6453), dir = Vector3.new(-0.81, 0, 0.587) },
			{ kind = "boat", at = Vector3.new(152.2647, 0.0616, -256.4787), dir = Vector3.new(-0.474, 0, 0.881) },
		},
		fort = { kind = "cove", at = Vector3.new(158.9232, 0.35, -256.322), yaw = 2.90477, skirt = "C1C_FortSkirt", skirtCentre = Vector3.new(158.5587, -0.585, -256.0039) },
	},
	C2 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(297.3169, 3.0989, 5.5013), yaw = 2.802057, scale = 0.075577, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(292.5892, 3.8286, -3.4541), yaw = 3.928418, scale = 0.097724, variant = 0 }, -- plot 1 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(300.6459, 3.5125, 7.2536), yaw = 1.583515, scale = 0.098558, variant = 1 }, -- plot 2 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(296.7226, 2.9533, 8.2679), yaw = 5.707453, scale = 0.081767, variant = 2 }, -- plot 3 (hut)
		},
		ground = {
			{ name = "C2C_Terrain", centre = Vector3.new(299.6749, 2.3019, -0.5278), triangles = 4882 },
			{ name = "C2C_Dress", centre = Vector3.new(299.3247, 4.6418, -0.2919), triangles = 6048 },
			{ name = "C2C_Sails", centre = Vector3.new(294.1665, 9.5936, 2.1842), triangles = 228 },
			{ name = "C2C_Pines_NeedleCards", centre = Vector3.new(298.3542, 5.4544, 0.2563), triangles = 1924 },
			{ name = "C2C_Pines_Trunk_v4", centre = Vector3.new(298.2687, 3.5361, 0.2672), triangles = 388 },
			{ name = "C2C_Pines_NeedleCore", centre = Vector3.new(298.3547, 5.0251, 0.2162), triangles = 2208 },
		},
		triangles = { ground = 15678, buildings = 10756, total = 26434 },
		life = {
			{ kind = "pier", at = Vector3.new(304.8975, 0.75, 2.8404), dir = Vector3.new(0.996, 0, -0.084), root = Vector3.new(301.7585, 0.75, 3.1038) },
			{ kind = "rack", at = Vector3.new(298.3371, -0.1938, -0.7968), dir = Vector3.new(0.161, 0, 0.987) },
			{ kind = "rack", at = Vector3.new(299.0688, -0.1291, 2.3201), dir = Vector3.new(0.4, 0, 0.916) },
			{ kind = "boat", at = Vector3.new(299.6238, -0.6946, -2.1768), dir = Vector3.new(-0.997, 0, 0.083) },
			{ kind = "boat", at = Vector3.new(300.7348, -1.25, 0.4243), dir = Vector3.new(-0.945, 0, 0.326) },
			{ kind = "boat", at = Vector3.new(298.5783, 0.1167, -3.7602), dir = Vector3.new(-0.993, 0, -0.117) },
		},
		fort = { kind = "cove", at = Vector3.new(302.2692, 0.35, -9.3043), yaw = 4.33835, skirt = "C2C_FortSkirt", skirtCentre = Vector3.new(302.647, -0.585, -8.8993) },
	},
	C3 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(154.0088, 3.1104, 254.3095), yaw = 4.614206, scale = 0.073582, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(143.9897, 3.9773, 258.0318), yaw = 1.816314, scale = 0.099809, variant = 0 }, -- plot 1 (cottage)
		},
		ground = {
			{ name = "C3C_Terrain", centre = Vector3.new(151.3408, 2.1552, 259.9416), triangles = 4742 },
			{ name = "C3C_Dress", centre = Vector3.new(150.8064, 4.5213, 259.8693), triangles = 5946 },
			{ name = "C3C_Sails", centre = Vector3.new(148.4433, 9.3527, 253.7687), triangles = 228 },
			{ name = "C3C_Pines_NeedleCards", centre = Vector3.new(149.7325, 5.8893, 256.8466), triangles = 2316 },
			{ name = "C3C_Pines_Trunk_v4", centre = Vector3.new(149.7278, 4.0704, 256.4564), triangles = 682 },
			{ name = "C3C_Pines_NeedleCore", centre = Vector3.new(149.8163, 5.4798, 256.8984), triangles = 2568 },
		},
		triangles = { ground = 16482, buildings = 5730, total = 22212 },
		life = {
			{ kind = "pier", at = Vector3.new(155.1358, 0.75, 262.1826), dir = Vector3.new(0.503, 0, 0.864), root = Vector3.new(153.5511, 0.75, 259.4602) },
			{ kind = "rack", at = Vector3.new(148.3935, -0.1938, 258.8948), dir = Vector3.new(0.901, 0, -0.434) },
			{ kind = "rack", at = Vector3.new(151.3663, -0.1504, 257.7064), dir = Vector3.new(0.98, 0, -0.198) },
			{ kind = "boat", at = Vector3.new(148.0011, -0.6946, 260.7404), dir = Vector3.new(-0.504, 0, -0.864) },
			{ kind = "boat", at = Vector3.new(150.769, -1.25, 260.1586), dir = Vector3.new(-0.275, 0, -0.962) },
			{ kind = "boat", at = Vector3.new(146.1044, 0.0882, 260.7922), dir = Vector3.new(-0.666, 0, -0.746) },
		},
		fort = { kind = "cove", at = Vector3.new(143.6799, 0.35, 266.9955), yaw = 7.26809, skirt = "C3C_FortSkirt", skirtCentre = Vector3.new(143.6731, -0.585, 266.5559) },
	},
	C4 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(-144.2607, 3.3656, 256.7562), yaw = 4.524564, scale = 0.083892, variant = 1 }, -- plot 0 (hut)
			{ building = "FishermanCottage", centre = Vector3.new(-154.8217, 3.1752, 256.075), yaw = 1.236433, scale = 0.104339, variant = 0 }, -- plot 1 (cottage)
		},
		ground = {
			{ name = "C4C_Terrain", centre = Vector3.new(-150.4044, 2.2685, 259.1081), triangles = 4862 },
			{ name = "C4C_Dress", centre = Vector3.new(-149.8724, 4.5953, 259.7949), triangles = 5784 },
			{ name = "C4C_Sails", centre = Vector3.new(-150.0574, 9.5006, 253.5713), triangles = 228 },
			{ name = "C4C_Pines_NeedleCards", centre = Vector3.new(-150.1228, 5.5768, 254.9154), triangles = 2484 },
			{ name = "C4C_Pines_Trunk_v4", centre = Vector3.new(-150.156, 4.4867, 254.6904), triangles = 730 },
			{ name = "C4C_Pines_NeedleCore", centre = Vector3.new(-150.188, 5.3825, 254.9761), triangles = 2688 },
		},
		triangles = { ground = 16776, buildings = 5026, total = 21802 },
		life = {
			{ kind = "pier", at = Vector3.new(-154.3441, 0.75, 263.4306), dir = Vector3.new(-0.262, 0, 0.965), root = Vector3.new(-153.518, 0.75, 260.3909) },
			{ kind = "rack", at = Vector3.new(-148.6825, -0.1938, 258.5099), dir = Vector3.new(-0.983, 0, -0.186) },
			{ kind = "rack", at = Vector3.new(-151.8616, -0.1504, 258.1314), dir = Vector3.new(-0.998, 0, 0.063) },
			{ kind = "boat", at = Vector3.new(-147.8258, -0.6946, 260.191), dir = Vector3.new(0.263, 0, -0.965) },
			{ kind = "boat", at = Vector3.new(-150.65, -1.25, 260.3454), dir = Vector3.new(0.016, 0, -1) },
			{ kind = "boat", at = Vector3.new(-145.9804, 0.0674, 259.7501), dir = Vector3.new(0.45, 0, -0.893) },
		},
		fort = { kind = "cove", at = Vector3.new(-142.0329, 0.35, 265.1146), yaw = 8.70167, skirt = "C4C_FortSkirt", skirtCentre = Vector3.new(-142.3434, -0.585, 265.0319) },
	},
	C5 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(-293.002, 3.2365, -2.5105), yaw = 2.756862, scale = 0.073014, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(-298.5897, 3.6268, 6.0005), yaw = 2.929233, scale = 0.101205, variant = 0 }, -- plot 1 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(-294.3056, 3.6529, -5.4613), yaw = 0.914494, scale = 0.084433, variant = 1 }, -- plot 2 (hut)
		},
		ground = {
			{ name = "C5C_Terrain", centre = Vector3.new(-299.8042, 2.1957, -0.8985), triangles = 4739 },
			{ name = "C5C_Dress", centre = Vector3.new(-300.1872, 4.5089, -0.6761), triangles = 5690 },
			{ name = "C5C_Sails", centre = Vector3.new(-294.1665, 9.3277, 2.1842), triangles = 228 },
			{ name = "C5C_Pines_NeedleCards", centre = Vector3.new(-299.852, 5.2369, 1.8265), triangles = 1136 },
			{ name = "C5C_Pines_Trunk_v4", centre = Vector3.new(-299.139, 3.4026, 1.3847), triangles = 402 },
			{ name = "C5C_Pines_NeedleCore", centre = Vector3.new(-299.8094, 4.7742, 1.665), triangles = 1224 },
		},
		triangles = { ground = 13419, buildings = 8243, total = 21662 },
		life = {
			{ kind = "pier", at = Vector3.new(-304.8975, 0.75, 2.8404), dir = Vector3.new(-0.996, 0, -0.084), root = Vector3.new(-301.7585, 0.75, 3.1038) },
			{ kind = "rack", at = Vector3.new(-298.3371, -0.1938, -0.7968), dir = Vector3.new(-0.161, 0, 0.987) },
			{ kind = "rack", at = Vector3.new(-299.0688, -0.1504, 2.3201), dir = Vector3.new(-0.4, 0, 0.916) },
			{ kind = "boat", at = Vector3.new(-299.6238, -0.6946, -2.1768), dir = Vector3.new(0.997, 0, 0.083) },
			{ kind = "boat", at = Vector3.new(-300.7348, -1.25, 0.4243), dir = Vector3.new(0.945, 0, 0.326) },
			{ kind = "boat", at = Vector3.new(-298.5783, 0.0786, -3.7602), dir = Vector3.new(0.993, 0, -0.117) },
		},
		fort = { kind = "cove", at = Vector3.new(-302.2692, 0.35, -9.3043), yaw = 5.08643, skirt = "C5C_FortSkirt", skirtCentre = Vector3.new(-302.6359, -0.585, -8.902) },
	},
	C6 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(-144.6464, 3.3122, -263.7758), yaw = 4.838684, scale = 0.080957, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(-148.7547, 3.9634, -252.2748), yaw = 5.96903, scale = 0.100468, variant = 0 }, -- plot 1 (cottage)
			{ building = "HarborHouse", centre = Vector3.new(-142.3361, 4.1251, -259.6827), yaw = 2.64346, scale = 0.100317, variant = 1 }, -- plot 2 (cottage)
		},
		ground = {
			{ name = "C6C_Terrain", centre = Vector3.new(-150.6007, 2.2439, -261.4364), triangles = 4720 },
			{ name = "C6C_Dress", centre = Vector3.new(-151.1933, 4.5708, -261.2358), triangles = 5988 },
			{ name = "C6C_Sails", centre = Vector3.new(-144.8649, 9.4515, -256.2743), triangles = 228 },
			{ name = "C6C_Pines_NeedleCards", centre = Vector3.new(-147.8578, 5.2311, -258.3631), triangles = 1640 },
			{ name = "C6C_Pines_Trunk_v4", centre = Vector3.new(-147.6665, 4.05, -258.1534), triangles = 354 },
			{ name = "C6C_Pines_NeedleCore", centre = Vector3.new(-147.8596, 5.0582, -258.4463), triangles = 1872 },
		},
		triangles = { ground = 14802, buildings = 8947, total = 23749 },
		life = {
			{ kind = "pier", at = Vector3.new(-150.4823, 0.75, -265.4409), dir = Vector3.new(-0.64, 0, -0.768), root = Vector3.new(-148.4662, 0.75, -263.0207) },
			{ kind = "rack", at = Vector3.new(-149.6989, -0.1938, -257.9808), dir = Vector3.new(0.716, 0, -0.698) },
			{ kind = "rack", at = Vector3.new(-147.5654, -0.1504, -260.3679), dir = Vector3.new(0.521, 0, -0.853) },
			{ kind = "boat", at = Vector3.new(-151.5673, -0.6946, -258.2433), dir = Vector3.new(0.639, 0, 0.769) },
			{ kind = "boat", at = Vector3.new(-150.074, -1.25, -260.6453), dir = Vector3.new(0.81, 0, 0.587) },
			{ kind = "boat", at = Vector3.new(-152.2647, 0.0763, -256.4787), dir = Vector3.new(0.474, 0, 0.881) },
		},
		fort = { kind = "cove", at = Vector3.new(-158.9232, 0.35, -256.322), yaw = 6.52001, skirt = "C6C_FortSkirt", skirtCentre = Vector3.new(-158.5675, -0.585, -256.0303) },
	},
	R1 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R1C_Terrain", centre = Vector3.new(-1.7797, 1.4106, -168.9508), triangles = 3253 },
			{ name = "R1C_Dress", centre = Vector3.new(-1.6756, 2.3852, -168.7205), triangles = 6608 },
			{ name = "R1C_Pines_NeedleCards", centre = Vector3.new(3.73, 2.888, -173.156), triangles = 204 },
			{ name = "R1C_Pines_Trunk_v4", centre = Vector3.new(4.2992, 2.0857, -172.9914), triangles = 210 },
			{ name = "R1C_Pines_NeedleCore", centre = Vector3.new(3.7972, 2.7128, -173.2238), triangles = 216 },
		},
		triangles = { ground = 10491, buildings = 0, total = 10491 },
		life = {
			{ kind = "perch", at = Vector3.new(-6.4674, 0.73, -161.4424), dir = Vector3.new(-0.934, 0, 0.358) },
			{ kind = "perch", at = Vector3.new(-3.7999, -0.3647, -160.9553), dir = Vector3.new(0.7, 0, 0.714) },
			{ kind = "perch", at = Vector3.new(-4.5377, 0.9448, -163.643), dir = Vector3.new(0.208, 0, -0.978) },
			{ kind = "perch", at = Vector3.new(4.2703, 0.962, -169.4843), dir = Vector3.new(-0.661, 0, 0.751) },
			{ kind = "perch", at = Vector3.new(2.017, 1.226, -169.7091), dir = Vector3.new(-0.661, 0, 0.751) },
			{ kind = "perch", at = Vector3.new(3.3982, 1.226, -168.4935), dir = Vector3.new(-0.661, 0, 0.751) },
		},
		fort = { kind = "reef", at = Vector3.new(-3.6054, 1.4593, -169.9648), yaw = 1.91986, skirt = "R1C_FortSkirt", skirtCentre = Vector3.new(-3.0835, 0.087, -170.3177) },
	},
	R2 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R2C_Terrain", centre = Vector3.new(147.2065, 1.4307, -84.14), triangles = 3392 },
			{ name = "R2C_Dress", centre = Vector3.new(146.6812, 2.541, -84.4516), triangles = 6468 },
			{ name = "R2C_Pines_NeedleCards", centre = Vector3.new(149.5868, 2.5866, -90.1996), triangles = 204 },
			{ name = "R2C_Pines_Trunk_v4", centre = Vector3.new(148.9241, 1.7761, -90.1314), triangles = 210 },
			{ name = "R2C_Pines_NeedleCore", centre = Vector3.new(149.4843, 2.3999, -90.1803), triangles = 216 },
		},
		triangles = { ground = 10490, buildings = 0, total = 10490 },
		life = {
			{ kind = "perch", at = Vector3.new(141.4031, 0.269, -79.3839), dir = Vector3.new(0.002, 0, -1) },
			{ kind = "perch", at = Vector3.new(140.2244, 1.5294, -76.9054), dir = Vector3.new(-0.828, 0, 0.56) },
			{ kind = "perch", at = Vector3.new(142.6771, 1.1793, -76.7343), dir = Vector3.new(0.798, 0, 0.603) },
			{ kind = "perch", at = Vector3.new(146.8697, 0.962, -87.9543), dir = Vector3.new(-0.479, 0, 0.878) },
			{ kind = "perch", at = Vector3.new(144.6221, 1.226, -87.678), dir = Vector3.new(-0.479, 0, 0.878) },
			{ kind = "perch", at = Vector3.new(146.2368, 1.226, -86.7959), dir = Vector3.new(-0.479, 0, 0.878) },
		},
		fort = { kind = "reef", at = Vector3.new(148.4, 1.5774, -81.6), yaw = 0, skirt = "R2C_FortSkirt", skirtCentre = Vector3.new(148.7618, 0.1752, -81.5571) },
	},
	R3 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R3C_Terrain", centre = Vector3.new(148.9966, 1.4189, 84.231), triangles = 3176 },
			{ name = "R3C_Dress", centre = Vector3.new(148.9908, 2.5625, 83.9665), triangles = 6508 },
			{ name = "R3C_Pines_NeedleCards", centre = Vector3.new(147.2611, 3.0248, 89.2587), triangles = 204 },
			{ name = "R3C_Pines_Trunk_v4", centre = Vector3.new(146.6397, 2.2224, 89.631), triangles = 210 },
			{ name = "R3C_Pines_NeedleCore", centre = Vector3.new(147.1812, 2.8495, 89.2121), triangles = 216 },
		},
		triangles = { ground = 10314, buildings = 0, total = 10314 },
		life = {
			{ kind = "perch", at = Vector3.new(144.6704, 1.4015, 74.8518), dir = Vector3.new(0.309, 0, -0.951) },
			{ kind = "perch", at = Vector3.new(142.5391, -0.3629, 76.4451), dir = Vector3.new(-0.986, 0, 0.167) },
			{ kind = "perch", at = Vector3.new(145.2284, -0.0259, 77.6597), dir = Vector3.new(0.547, 0, 0.837) },
			{ kind = "perch", at = Vector3.new(144.0601, 0.962, 87.9398), dir = Vector3.new(-0.15, 0, -0.989) },
			{ kind = "perch", at = Vector3.new(145.6807, 1.226, 86.3581), dir = Vector3.new(-0.15, 0, -0.989) },
			{ kind = "perch", at = Vector3.new(143.8616, 1.226, 86.6348), dir = Vector3.new(-0.15, 0, -0.989) },
		},
		fort = { kind = "reef", at = Vector3.new(149.4905, 1.6134, 82.2155), yaw = 5.93412, skirt = "R3C_FortSkirt", skirtCentre = Vector3.new(149.8992, 0.1026, 81.7532) },
	},
	R4 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R4C_Terrain", centre = Vector3.new(-1.0261, 1.4368, 169.604), triangles = 3400 },
			{ name = "R4C_Dress", centre = Vector3.new(-1.221, 2.4771, 169.1906), triangles = 6408 },
			{ name = "R4C_Pines_NeedleCards", centre = Vector3.new(4.5391, 3.0641, 174.2146), triangles = 204 },
			{ name = "R4C_Pines_Trunk_v4", centre = Vector3.new(4.9342, 2.2484, 173.6562), triangles = 210 },
			{ name = "R4C_Pines_NeedleCore", centre = Vector3.new(4.5997, 2.8748, 174.1472), triangles = 216 },
		},
		triangles = { ground = 10438, buildings = 0, total = 10438 },
		life = {
			{ kind = "perch", at = Vector3.new(-3.5311, 1.2711, 162.8151), dir = Vector3.new(0.87, 0, 0.493) },
			{ kind = "perch", at = Vector3.new(-5.0307, 1.0872, 160.4455), dir = Vector3.new(-0.096, 0, -0.995) },
			{ kind = "perch", at = Vector3.new(-6.2528, -0.3922, 163.3138), dir = Vector3.new(-0.737, 0, 0.675) },
			{ kind = "perch", at = Vector3.new(2.8891, 0.962, 170.7), dir = Vector3.new(-0.661, 0, -0.751) },
			{ kind = "perch", at = Vector3.new(3.3982, 1.226, 168.4935), dir = Vector3.new(-0.661, 0, -0.751) },
			{ kind = "perch", at = Vector3.new(2.017, 1.226, 169.7091), dir = Vector3.new(-0.661, 0, -0.751) },
		},
		fort = { kind = "reef", at = Vector3.new(-3.6054, 1.5878, 169.9648), yaw = 4.36332, skirt = "R4C_FortSkirt", skirtCentre = Vector3.new(-3.366, 0.156, 170.3873) },
	},
	R5 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R5C_Terrain", centre = Vector3.new(-146.161, 1.4184, 87.2339), triangles = 3025 },
			{ name = "R5C_Dress", centre = Vector3.new(-146.0815, 2.1466, 86.8663), triangles = 6408 },
			{ name = "R5C_Pines_NeedleCards", centre = Vector3.new(-151.5257, 2.7398, 84.2145), triangles = 204 },
			{ name = "R5C_Pines_Trunk_v4", centre = Vector3.new(-151.8445, 1.9724, 83.5472), triangles = 210 },
			{ name = "R5C_Pines_NeedleCore", centre = Vector3.new(-151.4613, 2.5965, 84.122), triangles = 216 },
		},
		triangles = { ground = 10063, buildings = 0, total = 10063 },
		life = {
			{ kind = "perch", at = Vector3.new(-136.3268, 0.2105, 84.3936), dir = Vector3.new(0.907, 0, 0.421) },
			{ kind = "perch", at = Vector3.new(-137.7169, -0.4179, 81.9892), dir = Vector3.new(0.157, 0, -0.988) },
			{ kind = "perch", at = Vector3.new(-139.1698, -0.3633, 84.6326), dir = Vector3.new(-0.764, 0, 0.645) },
			{ kind = "perch", at = Vector3.new(-149.5499, 0.962, 81.3973), dir = Vector3.new(1, 0, 0.024) },
			{ kind = "perch", at = Vector3.new(-148.2737, 1.226, 83.2679), dir = Vector3.new(1, 0, 0.024) },
			{ kind = "perch", at = Vector3.new(-148.2303, 1.226, 81.4284), dir = Vector3.new(1, 0, 0.024) },
		},
		fort = { kind = "reef", at = Vector3.new(-144.8555, 1.5851, 87.7392), yaw = 4.18879, skirt = "R5C_FortSkirt", skirtCentre = Vector3.new(-144.617, 0.1323, 88.2297) },
	},
	R6 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R6C_Terrain", centre = Vector3.new(-146.7757, 1.3668, -87.0627), triangles = 3300 },
			{ name = "R6C_Dress", centre = Vector3.new(-147.1682, 2.3721, -86.8425), triangles = 6268 },
			{ name = "R6C_Pines_NeedleCards", centre = Vector3.new(-152.7773, 3.0483, -82.6366), triangles = 204 },
			{ name = "R6C_Pines_Trunk_v4", centre = Vector3.new(-152.3561, 2.2326, -82.017), triangles = 210 },
			{ name = "R6C_Pines_NeedleCore", centre = Vector3.new(-152.7918, 2.859, -82.5152), triangles = 216 },
		},
		triangles = { ground = 10198, buildings = 0, total = 10198 },
		life = {
			{ kind = "perch", at = Vector3.new(-139.2897, -0.3637, -84.8949), dir = Vector3.new(-0.758, 0, 0.653) },
			{ kind = "perch", at = Vector3.new(-136.2072, 0.5861, -85.7186), dir = Vector3.new(0.981, 0, 0.194) },
			{ kind = "perch", at = Vector3.new(-138.2456, 0.3255, -87.476), dir = Vector3.new(-0.213, 0, -0.977) },
			{ kind = "perch", at = Vector3.new(-149.0554, 0.962, -82.6774), dir = Vector3.new(0.96, 0, -0.282) },
			{ kind = "perch", at = Vector3.new(-147.2708, 1.226, -81.2835), dir = Vector3.new(0.96, 0, -0.282) },
			{ kind = "perch", at = Vector3.new(-147.7888, 1.226, -83.0491), dir = Vector3.new(0.96, 0, -0.282) },
		},
		fort = { kind = "reef", at = Vector3.new(-145.6444, 1.3627, -88.2527), yaw = 2.35619, skirt = "R6C_FortSkirt", skirtCentre = Vector3.new(-145.8788, 0.06, -88.5088) },
	},
} :: { [string]: Island }

-- Q28: the shared detailed forts (closeup/build_forts_close.py; assets/BoardCloseup/Forts.rbxm), centres in the fort's
-- own frame (origin at the fort pad's centre, gate toward +X)
Data.FORTS = {
	home = { body = "HomeFort_Body", flag = "HomeFort_Flag", bodyCentre = Vector3.new(-0.5309, 4.3117, 0), flagCentre = Vector3.new(-0.0075, 8.7583, -2.055), pole = Vector3.new(0, 7.8433, -1.25), triangles = 3069 },
	great = { body = "GreatFort_Body", flag = "GreatFort_Flag", bodyCentre = Vector3.new(-0.5882, 4.6467, 0), flagCentre = Vector3.new(-0.0075, 9.4283, -2.205), pole = Vector3.new(0, 8.5133, -1.4), triangles = 3119 },
	cove = { body = "CoveFort_Body", flag = "CoveFort_Flag", bodyCentre = Vector3.new(-0.3972, 4.2, 0), flagCentre = Vector3.new(-0.0075, 8.535, -1.705), pole = Vector3.new(0, 7.62, -0.9), triangles = 2959 },
	reef = { body = "ReefFort_Body", flag = "ReefFort_Flag", bodyCentre = Vector3.new(-0.4163, 4.2, 0), flagCentre = Vector3.new(-0.0075, 8.535, -1.755), pole = Vector3.new(0, 7.62, -0.95), triangles = 2959 },
} :: { [string]: FortKind }

return Data

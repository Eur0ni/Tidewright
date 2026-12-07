--!strict
-- Made by art/production/islands/closeup/closeup_data.js from closeup/islands/<ID>-facts.json and the export reports: do
-- not edit by hand. The Q26 close-inspection islands (development only): per island, where each approved harbor
-- building stands (its LOD1 mesh-box centre in world studs, yaw about Y in radians, scale times the true-scale
-- building in tools/HarborV2Art, colourway: IslandCloseup.PALETTES) and the new Blender meshes
-- (assets/BoardCloseup/<id>Ground.rbxm, their centres). Used by tools/IslandCloseup.luau.

export type Building = { building: string, centre: Vector3, yaw: number, scale: number, variant: number }
export type Ground = { name: string, centre: Vector3, triangles: number }
export type Island = { kind: string, buildings: { Building }, ground: { Ground }, triangles: { [string]: number } }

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
			{ name = "H1C_Dress", centre = Vector3.new(1.3678, 4.5126, -298.9793), triangles = 8308 },
			{ name = "H1C_Pines_NeedleCards", centre = Vector3.new(1.2599, 7.5985, -293.8321), triangles = 6152 },
			{ name = "H1C_Pines_Trunk_v4", centre = Vector3.new(1.2246, 6.1266, -293.8647), triangles = 2148 },
			{ name = "H1C_Pines_NeedleCore", centre = Vector3.new(1.2, 7.3641, -293.8425), triangles = 6528 },
		},
		triangles = { ground = 30861, buildings = 73943, total = 104804 },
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
			{ name = "H2C_Dress", centre = Vector3.new(259.1654, 4.5129, -150.2607), triangles = 8208 },
			{ name = "H2C_Pines_NeedleCards", centre = Vector3.new(254.3768, 7.0166, -149.0345), triangles = 9524 },
			{ name = "H2C_Pines_Trunk_v4", centre = Vector3.new(253.7819, 5.9168, -148.9505), triangles = 2846 },
			{ name = "H2C_Pines_NeedleCore", centre = Vector3.new(254.3161, 6.8171, -149.1395), triangles = 10248 },
		},
		triangles = { ground = 38648, buildings = 61287, total = 99935 },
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
			{ name = "H3C_Dress", centre = Vector3.new(259.5378, 4.5582, 148.7185), triangles = 8028 },
			{ name = "H3C_Pines_NeedleCards", centre = Vector3.new(252.3748, 6.8488, 150.1113), triangles = 6764 },
			{ name = "H3C_Pines_Trunk_v4", centre = Vector3.new(252.228, 5.8555, 150.0137), triangles = 2238 },
			{ name = "H3C_Pines_NeedleCore", centre = Vector3.new(252.4833, 6.5794, 150.2159), triangles = 7296 },
		},
		triangles = { ground = 32163, buildings = 64713, total = 96876 },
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
			{ name = "H4C_Dress", centre = Vector3.new(1.9126, 4.5456, 299.4437), triangles = 8578 },
			{ name = "H4C_Pines_NeedleCards", centre = Vector3.new(1.9591, 6.6534, 294.378), triangles = 8788 },
			{ name = "H4C_Pines_Trunk_v4", centre = Vector3.new(1.9814, 5.9037, 294.3842), triangles = 2736 },
			{ name = "H4C_Pines_NeedleCore", centre = Vector3.new(1.7442, 6.4266, 294.4751), triangles = 9480 },
		},
		triangles = { ground = 37644, buildings = 61022, total = 98666 },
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
			{ name = "H5C_Dress", centre = Vector3.new(-260.4937, 4.5384, 149.4449), triangles = 8228 },
			{ name = "H5C_Pines_NeedleCards", centre = Vector3.new(-257.3539, 7.243, 146.4148), triangles = 6684 },
			{ name = "H5C_Pines_Trunk_v4", centre = Vector3.new(-257.4535, 6.173, 146.388), triangles = 2188 },
			{ name = "H5C_Pines_NeedleCore", centre = Vector3.new(-257.4432, 6.9588, 146.3991), triangles = 7104 },
		},
		triangles = { ground = 31954, buildings = 74647, total = 106601 },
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
			{ name = "H6C_Dress", centre = Vector3.new(-260.4454, 4.5348, -149.4127), triangles = 8198 },
			{ name = "H6C_Pines_NeedleCards", centre = Vector3.new(-258.0958, 6.8276, -144.7784), triangles = 7832 },
			{ name = "H6C_Pines_Trunk_v4", centre = Vector3.new(-258.0783, 6.0631, -144.6767), triangles = 2602 },
			{ name = "H6C_Pines_NeedleCore", centre = Vector3.new(-258.0083, 6.6385, -144.7841), triangles = 8304 },
		},
		triangles = { ground = 34983, buildings = 64239, total = 99222 },
	},
	G1 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(36.201, 2.5126, -55.9394), yaw = 0.219779, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(31.585, 2.5126, -55.3826), yaw = 6.215916, scale = 0.075, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(25.3873, 2.5681, -57.1116), yaw = 5.911189, scale = 0.078003, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(36.064, 5.3387, -50.3745), yaw = 6.245919, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(33.78, 5.3387, -50.4597), yaw = 6.245919, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(31.5963, 4.4217, -50.5411), yaw = 6.245919, scale = 0.085927, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(39.2731, 4.7988, -44.4022), yaw = 4.625123, scale = 0.115, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(39.4592, 3.8078, -46.5297), yaw = 4.625123, scale = 0.081007, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(39.6475, 4.1136, -48.6822), yaw = 4.625123, scale = 0.096647, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(40.0772, 3.0362, -53.3171), yaw = 2.625347, scale = 0.115, variant = 0 }, -- plot 5 (town)
		},
		ground = {
			{ name = "G1C_Terrain", centre = Vector3.new(29.7691, 2.8993, -53.3503), triangles = 6760 },
			{ name = "G1C_Dress", centre = Vector3.new(30.198, 3.3357, -53.1897), triangles = 9262 },
			{ name = "G1C_Pines_NeedleCards", centre = Vector3.new(36.6719, 6.3153, -45.6012), triangles = 2156 },
			{ name = "G1C_Pines_Trunk_v4", centre = Vector3.new(36.7205, 5.4109, -45.7406), triangles = 608 },
			{ name = "G1C_Pines_NeedleCore", centre = Vector3.new(36.7873, 6.0496, -45.7897), triangles = 2256 },
		},
		triangles = { ground = 21042, buildings = 65396, total = 86438 },
	},
	G2 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(25.0852, 2.5126, 57.2644), yaw = 3.600856, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(32.1997, 2.5126, 55.2586), yaw = 3.296128, scale = 0.075, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(37.1129, 2.5319, 56.0953), yaw = 3.00908, scale = 0.076257, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(31.4608, 5.3959, 50.4078), yaw = 3.266126, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(33.6911, 5.3959, 50.1286), yaw = 3.266126, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(35.9611, 4.5201, 49.8444), yaw = 3.266126, scale = 0.08866, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(39.3101, 4.4072, 47.7884), yaw = 4.886922, scale = 0.115, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(38.9267, 3.3952, 45.614), yaw = 4.886922, scale = 0.079606, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(38.5674, 3.6209, 43.5764), yaw = 4.886922, scale = 0.090234, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(40.8783, 3.2068, 51.341), yaw = 1.269438, scale = 0.115, variant = 0 }, -- plot 5 (town)
		},
		ground = {
			{ name = "G2C_Terrain", centre = Vector3.new(29.3613, 2.8585, 53.9078), triangles = 6449 },
			{ name = "G2C_Dress", centre = Vector3.new(29.4185, 3.4575, 53.6566), triangles = 9082 },
			{ name = "G2C_Pines_NeedleCards", centre = Vector3.new(33.8942, 6.688, 43.0294), triangles = 2064 },
			{ name = "G2C_Pines_Trunk_v4", centre = Vector3.new(33.766, 5.8923, 43.0667), triangles = 316 },
			{ name = "G2C_Pines_NeedleCore", centre = Vector3.new(33.8816, 6.5119, 43.1456), triangles = 2352 },
		},
		triangles = { ground = 20263, buildings = 65396, total = 85659 },
	},
	G3 = {
		kind = "great",
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(-66.9001, 2.5126, -2.3499), yaw = 2.488707, scale = 0.075, variant = 1 }, -- plot 0 (gwh)
			{ building = "Warehouse", centre = Vector3.new(-63.7244, 2.5297, 1.0995), yaw = 2.201659, scale = 0.075821, variant = 0 }, -- plot 1 (gwh)
			{ building = "MerchantHouse", centre = Vector3.new(-60.9336, 2.5564, 6.9135), yaw = 1.896931, scale = 0.077436, variant = 0 }, -- plot 2 (custom)
			{ building = "TownhouseNarrow", centre = Vector3.new(-62.7963, 5.373, -5.8749), yaw = 2.231661, scale = 0.115, variant = 1 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(-61.4751, 5.373, -4.1755), yaw = 2.231661, scale = 0.115, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseWide", centre = Vector3.new(-59.9901, 4.6005, -2.2655), yaw = 2.231661, scale = 0.095529, variant = 0 }, -- plot 3 (row)
			{ building = "TownhouseNarrow", centre = Vector3.new(-60.0917, 4.3374, -12.0215), yaw = 0.610865, scale = 0.111833, variant = 2 }, -- plot 4 (row)
			{ building = "TownhouseWide", centre = Vector3.new(-61.8682, 3.5078, -10.7775), yaw = 0.610865, scale = 0.087688, variant = 1 }, -- plot 4 (row)
			{ building = "HarborHouse", centre = Vector3.new(-63.6868, 3.6668, -9.5041), yaw = 0.610865, scale = 0.093711, variant = 0 }, -- plot 4 (row)
		},
		ground = {
			{ name = "G3C_Terrain", centre = Vector3.new(-59.0421, 2.8931, 0.3492), triangles = 6985 },
			{ name = "G3C_Dress", centre = Vector3.new(-59.2252, 3.5018, -0.0574), triangles = 9062 },
			{ name = "G3C_Pines_NeedleCards", centre = Vector3.new(-60.4909, 6.7509, -7.5246), triangles = 2284 },
			{ name = "G3C_Pines_Trunk_v4", centre = Vector3.new(-60.5199, 5.237, -7.3857), triangles = 508 },
			{ name = "G3C_Pines_NeedleCore", centre = Vector3.new(-60.4772, 6.5173, -7.4576), triangles = 2472 },
		},
		triangles = { ground = 21311, buildings = 62179, total = 83490 },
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
			{ name = "C1C_Dress", centre = Vector3.new(150.7556, 5.5596, -261.0049), triangles = 4224 },
			{ name = "C1C_Pines_NeedleCards", centre = Vector3.new(146.5878, 5.544, -259.1912), triangles = 1780 },
			{ name = "C1C_Pines_Trunk_v4", centre = Vector3.new(146.6052, 4.3677, -258.8634), triangles = 554 },
			{ name = "C1C_Pines_NeedleCore", centre = Vector3.new(146.6267, 5.3938, -259.0615), triangles = 1968 },
		},
		triangles = { ground = 13273, buildings = 8243, total = 21516 },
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
			{ name = "C2C_Dress", centre = Vector3.new(299.3247, 5.6333, -0.2919), triangles = 4220 },
			{ name = "C2C_Pines_NeedleCards", centre = Vector3.new(298.3542, 5.4544, 0.2563), triangles = 1924 },
			{ name = "C2C_Pines_Trunk_v4", centre = Vector3.new(298.2687, 3.5361, 0.2672), triangles = 388 },
			{ name = "C2C_Pines_NeedleCore", centre = Vector3.new(298.3547, 5.0251, 0.2162), triangles = 2208 },
		},
		triangles = { ground = 13622, buildings = 10756, total = 24378 },
	},
	C3 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(154.0088, 3.1104, 254.3095), yaw = 4.614206, scale = 0.073582, variant = 0 }, -- plot 0 (hut)
			{ building = "HarborHouse", centre = Vector3.new(143.9897, 3.9773, 258.0318), yaw = 1.816314, scale = 0.099809, variant = 0 }, -- plot 1 (cottage)
		},
		ground = {
			{ name = "C3C_Terrain", centre = Vector3.new(151.3408, 2.1552, 259.9416), triangles = 4742 },
			{ name = "C3C_Dress", centre = Vector3.new(150.8064, 5.5129, 259.8693), triangles = 4102 },
			{ name = "C3C_Pines_NeedleCards", centre = Vector3.new(149.7325, 5.8893, 256.8466), triangles = 2316 },
			{ name = "C3C_Pines_Trunk_v4", centre = Vector3.new(149.7278, 4.0704, 256.4564), triangles = 682 },
			{ name = "C3C_Pines_NeedleCore", centre = Vector3.new(149.8163, 5.4798, 256.8984), triangles = 2568 },
		},
		triangles = { ground = 14410, buildings = 5730, total = 20140 },
	},
	C4 = {
		kind = "cove",
		buildings = {
			{ building = "FishermanCottage", centre = Vector3.new(-144.2607, 3.3656, 256.7562), yaw = 4.524564, scale = 0.083892, variant = 1 }, -- plot 0 (hut)
			{ building = "FishermanCottage", centre = Vector3.new(-154.8217, 3.1752, 256.075), yaw = 1.236433, scale = 0.104339, variant = 0 }, -- plot 1 (cottage)
		},
		ground = {
			{ name = "C4C_Terrain", centre = Vector3.new(-150.4044, 2.2685, 259.1081), triangles = 4862 },
			{ name = "C4C_Dress", centre = Vector3.new(-149.8724, 5.5869, 259.7949), triangles = 4060 },
			{ name = "C4C_Pines_NeedleCards", centre = Vector3.new(-150.1228, 5.5768, 254.9154), triangles = 2484 },
			{ name = "C4C_Pines_Trunk_v4", centre = Vector3.new(-150.156, 4.4867, 254.6904), triangles = 730 },
			{ name = "C4C_Pines_NeedleCore", centre = Vector3.new(-150.188, 5.3825, 254.9761), triangles = 2688 },
		},
		triangles = { ground = 14824, buildings = 5026, total = 19850 },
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
			{ name = "C5C_Dress", centre = Vector3.new(-300.1872, 5.5004, -0.6761), triangles = 4002 },
			{ name = "C5C_Pines_NeedleCards", centre = Vector3.new(-299.852, 5.2369, 1.8265), triangles = 1136 },
			{ name = "C5C_Pines_Trunk_v4", centre = Vector3.new(-299.139, 3.4026, 1.3847), triangles = 402 },
			{ name = "C5C_Pines_NeedleCore", centre = Vector3.new(-299.8094, 4.7742, 1.665), triangles = 1224 },
		},
		triangles = { ground = 11503, buildings = 8243, total = 19746 },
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
			{ name = "C6C_Dress", centre = Vector3.new(-151.1933, 5.5623, -261.2358), triangles = 4268 },
			{ name = "C6C_Pines_NeedleCards", centre = Vector3.new(-147.8578, 5.2311, -258.3631), triangles = 1640 },
			{ name = "C6C_Pines_Trunk_v4", centre = Vector3.new(-147.6665, 4.05, -258.1534), triangles = 354 },
			{ name = "C6C_Pines_NeedleCore", centre = Vector3.new(-147.8596, 5.0582, -258.4463), triangles = 1872 },
		},
		triangles = { ground = 12854, buildings = 8947, total = 21801 },
	},
	R1 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R1C_Terrain", centre = Vector3.new(-1.7797, 1.4106, -168.9508), triangles = 3253 },
			{ name = "R1C_Dress", centre = Vector3.new(-1.6756, 2.4364, -168.7205), triangles = 5420 },
			{ name = "R1C_Pines_NeedleCards", centre = Vector3.new(3.73, 2.888, -173.156), triangles = 204 },
			{ name = "R1C_Pines_Trunk_v4", centre = Vector3.new(4.2992, 2.0857, -172.9914), triangles = 210 },
			{ name = "R1C_Pines_NeedleCore", centre = Vector3.new(3.7972, 2.7128, -173.2238), triangles = 216 },
		},
		triangles = { ground = 9303, buildings = 0, total = 9303 },
	},
	R2 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R2C_Terrain", centre = Vector3.new(147.2065, 1.4307, -84.14), triangles = 3392 },
			{ name = "R2C_Dress", centre = Vector3.new(146.6812, 2.5972, -84.4516), triangles = 5500 },
			{ name = "R2C_Pines_NeedleCards", centre = Vector3.new(149.5868, 2.5866, -90.1996), triangles = 204 },
			{ name = "R2C_Pines_Trunk_v4", centre = Vector3.new(148.9241, 1.7761, -90.1314), triangles = 210 },
			{ name = "R2C_Pines_NeedleCore", centre = Vector3.new(149.4843, 2.3999, -90.1803), triangles = 216 },
		},
		triangles = { ground = 9522, buildings = 0, total = 9522 },
	},
	R3 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R3C_Terrain", centre = Vector3.new(148.9966, 1.4189, 84.231), triangles = 3176 },
			{ name = "R3C_Dress", centre = Vector3.new(148.9908, 2.5625, 83.9665), triangles = 5340 },
			{ name = "R3C_Pines_NeedleCards", centre = Vector3.new(147.2611, 3.0248, 89.2587), triangles = 204 },
			{ name = "R3C_Pines_Trunk_v4", centre = Vector3.new(146.6397, 2.2224, 89.631), triangles = 210 },
			{ name = "R3C_Pines_NeedleCore", centre = Vector3.new(147.1812, 2.8495, 89.2121), triangles = 216 },
		},
		triangles = { ground = 9146, buildings = 0, total = 9146 },
	},
	R4 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R4C_Terrain", centre = Vector3.new(-1.0261, 1.4368, 169.604), triangles = 3400 },
			{ name = "R4C_Dress", centre = Vector3.new(-1.221, 2.5224, 169.1906), triangles = 5320 },
			{ name = "R4C_Pines_NeedleCards", centre = Vector3.new(4.5391, 3.0641, 174.2146), triangles = 204 },
			{ name = "R4C_Pines_Trunk_v4", centre = Vector3.new(4.9342, 2.2484, 173.6562), triangles = 210 },
			{ name = "R4C_Pines_NeedleCore", centre = Vector3.new(4.5997, 2.8748, 174.1472), triangles = 216 },
		},
		triangles = { ground = 9350, buildings = 0, total = 9350 },
	},
	R5 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R5C_Terrain", centre = Vector3.new(-146.161, 1.4184, 87.2339), triangles = 3025 },
			{ name = "R5C_Dress", centre = Vector3.new(-146.0815, 2.2528, 86.8663), triangles = 5320 },
			{ name = "R5C_Pines_NeedleCards", centre = Vector3.new(-151.5257, 2.7398, 84.2145), triangles = 204 },
			{ name = "R5C_Pines_Trunk_v4", centre = Vector3.new(-151.8445, 1.9724, 83.5472), triangles = 210 },
			{ name = "R5C_Pines_NeedleCore", centre = Vector3.new(-151.4613, 2.5965, 84.122), triangles = 216 },
		},
		triangles = { ground = 8975, buildings = 0, total = 8975 },
	},
	R6 = {
		kind = "reef",
		buildings = {
		},
		ground = {
			{ name = "R6C_Terrain", centre = Vector3.new(-146.7757, 1.3668, -87.0627), triangles = 3300 },
			{ name = "R6C_Dress", centre = Vector3.new(-147.1682, 2.4161, -86.8425), triangles = 5200 },
			{ name = "R6C_Pines_NeedleCards", centre = Vector3.new(-152.7773, 3.0483, -82.6366), triangles = 204 },
			{ name = "R6C_Pines_Trunk_v4", centre = Vector3.new(-152.3561, 2.2326, -82.017), triangles = 210 },
			{ name = "R6C_Pines_NeedleCore", centre = Vector3.new(-152.7918, 2.859, -82.5152), triangles = 216 },
		},
		triangles = { ground = 9130, buildings = 0, total = 9130 },
	},
} :: { [string]: Island }

return Data

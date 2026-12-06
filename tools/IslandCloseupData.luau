--!strict
-- Made by art/production/islands/closeup/closeup_data.js from closeup/H1-closeup-facts.json and the export report: do
-- not edit by hand. The Q26 close-inspection islands (development only): per island, where each approved harbor
-- building stands (its LOD1 mesh-box centre in world studs, yaw about Y in radians, scale times the true-scale
-- building in tools/HarborV2Art) and the new Blender meshes (assets/BoardCloseup/<id>Ground.rbxm, their centres).
-- Used by tools/IslandCloseup.luau.

export type Building = { building: string, centre: Vector3, yaw: number, scale: number }
export type Ground = { name: string, centre: Vector3, triangles: number }
export type Island = { buildings: { Building }, ground: { Ground }, triangles: { [string]: number } }

local Data = {}

Data.ISLANDS = {
	H1 = {
		buildings = {
			{ building = "Warehouse", centre = Vector3.new(-6.5213, 2.6017, -301.4438), yaw = 1.600454, scale = 0.079273 }, -- plot 0 (warehouse)
			{ building = "ChandlerShop", centre = Vector3.new(2.6433, 2.9756, -305.0096), yaw = 4.490784, scale = 0.080678 }, -- plot 1 (cottage)
			{ building = "Tavern", centre = Vector3.new(1.4368, 2.9764, -300.5451), yaw = 4.494585, scale = 0.075 }, -- plot 2 (cottage)
			{ building = "FishermanCottage", centre = Vector3.new(5.4217, 5.0266, -302.3578), yaw = 4.005102, scale = 0.106316 }, -- plot 3 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(5.8424, 3.6338, -307.9043), yaw = 3.643295, scale = 0.115 }, -- plot 4 (house)
			{ building = "HarborHouse", centre = Vector3.new(-7.521, 4.6168, -296.6787), yaw = 3.881156, scale = 0.092608 }, -- plot 5 (cottage)
			{ building = "TownhouseNarrow", centre = Vector3.new(6.1175, 7.5482, -298.0739), yaw = 3.82824, scale = 0.115 }, -- plot 6 (town)
			{ building = "MerchantHouse", centre = Vector3.new(9.7921, 5.2759, -304.5698), yaw = 3.084101, scale = 0.075 }, -- plot 7 (town)
			{ building = "FishermanCottage", centre = Vector3.new(-6.4093, 6.1144, -291.0166), yaw = 4.739279, scale = 0.101957 }, -- plot 8 (cottage)
			{ building = "TownhouseWide", centre = Vector3.new(9.3582, 6.9642, -299.8524), yaw = 2.019634, scale = 0.104286 }, -- plot 9 (cottage)
			{ building = "Lighthouse", centre = Vector3.new(7.2976, 5.8634, -315.7603), yaw = 5.616494, scale = 0.12 }, -- plot lighthouse
		},
		ground = {
			{ name = "H1C_Terrain", centre = Vector3.new(1.1684, 3.2789, -299.5178), triangles = 7725 },
			{ name = "H1C_Dress", centre = Vector3.new(-2.613, 4.5126, -299.4582), triangles = 5518 },
			{ name = "H1C_Pines_NeedleCards", centre = Vector3.new(1.2599, 7.6394, -293.8321), triangles = 6152 },
			{ name = "H1C_Pines_Trunk_v4", centre = Vector3.new(1.2246, 6.214, -293.8647), triangles = 2148 },
			{ name = "H1C_Pines_NeedleCore", centre = Vector3.new(1.2, 7.4049, -293.8425), triangles = 6528 },
		},
		triangles = { terrain = 16000, dress = 5518, pines = 14828, buildings = 73943, total = 110289 },
	},
} :: { [string]: Island }

return Data

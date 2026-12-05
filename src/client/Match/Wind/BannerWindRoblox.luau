--!strict
-- BannerWindRoblox: the thin Roblox side of the script-driven banner wind (client only, cosmetic).
-- Q22 Stage D: copied from art/production/banners/wind-script and adapted to the imported cosmetic banners
-- (assets/CosmeticsV2/banner-*: skinned MeshParts next to a RootPart that holds the bones "<name>_Hoist",
-- "<name>_Fly1".."<name>_Fly6"; the name prefix keeps six rigs apart). Driven by Match/BannerWindLive.
--
-- The wind numbers are rotations in Blender's bone frame (X first, then Y, then Z). Roblox bones get other local
-- axes on import, so this rebuilds Blender's frame from the rest pose, which does not depend on the import axes:
--   Y = along the bone (towards the next bone), Z = up (the banner flies level), X = Y x Z (right-handed, as Blender).
-- Q = (bone's rest rotation)^-1 * (that frame) turns a Blender-frame rotation into Bone.Transform.
--
--   local wind = BannerWindRoblox.start({ banners = BannerWindData })        -- once, on the client
--   wind:add(bannerModel, "anchor", "Breeze", "anchor")                       -- when a ship with a banner appears
--   wind:setState(nil, "Fresh")                                              -- the weather changes
--   wind:stop()                                                              -- leaving the match: bones back to rest

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BannerWind = require(script.Parent.BannerWind)
local Driver = require(script.Parent.BannerWindDriver)

local BONE_NAMES = { "Hoist", "Fly1", "Fly2", "Fly3", "Fly4", "Fly5", "Fly6" }

type Rig = {
	part: BasePart,
	bones: { Bone }, -- Fly1..Fly6
	q: { CFrame }, -- Blender frame -> bone local, per bone
	down: { Vector3 }, -- world down in each bone's local frame
	length: number, -- cloth length in studs (hoist to the last bone)
	gone: RBXScriptConnection,
}

local BannerWindRoblox = {}
BannerWindRoblox.__index = BannerWindRoblox

local function rig(container: Instance, prefix: string): Rig?
	local bones: { Bone } = {}
	for _, n in BONE_NAMES do
		local b = container:FindFirstChild(prefix .. n, true)
		if not (b and b:IsA("Bone")) then
			warn("BannerWind: no bone " .. prefix .. n .. " in " .. container:GetFullName())
			return nil
		end
		b.Transform = CFrame.identity
		table.insert(bones, b)
	end
	local part = bones[1].Parent
	if not (part and part:IsA("BasePart")) then
		return nil
	end
	local q, down = {}, {}
	for k = 2, #bones do
		local b = bones[k]
		local nextPos = if k < #bones then bones[k + 1].WorldPosition else b.WorldPosition + (b.WorldPosition - bones[k - 1].WorldPosition)
		local along = (nextPos - b.WorldPosition).Unit
		local up = Vector3.yAxis - along * Vector3.yAxis:Dot(along)
		up = if up.Magnitude > 1e-3 then up.Unit else Vector3.zAxis
		local frame = CFrame.fromMatrix(Vector3.zero, along:Cross(up), along, up)
		local restRot = b.WorldCFrame.Rotation
		table.insert(q, restRot:Inverse() * frame)
		table.insert(down, restRot:VectorToObjectSpace(-Vector3.yAxis))
	end
	return {
		part = part,
		bones = table.move(bones, 2, #bones, 1, {}),
		q = q,
		down = down,
		length = (bones[#bones].WorldPosition - bones[1].WorldPosition).Magnitude,
		gone = nil :: any,
	}
end

function BannerWindRoblox.start(options: { banners: { [string]: any }, maxActive: number? })
	local self = setmetatable({ rigs = {} :: { [string]: Rig }, banners = {} :: { [string]: BannerWind.Banner }, count = 0 }, BannerWindRoblox)
	for name, wind in options.banners do
		self.banners[name] = BannerWind.fromWind(wind)
	end
	self.driver = Driver.new({
		maxActive = options.maxActive,
		apply = function(id: string, k: number, lift: number, twist: number, side: number, drop: number)
			local r = self.rigs[id]
			if not r then
				return
			end
			-- Blender XYZ euler: X (lift) first, then Y (twist), then Z (side)
			local rot = CFrame.fromAxisAngle(Vector3.zAxis, side) * CFrame.fromAxisAngle(Vector3.yAxis, twist) * CFrame.fromAxisAngle(Vector3.xAxis, lift)
			local q = r.q[k]
			r.bones[k].Transform = CFrame.new(r.down[k] * (drop * r.length)) * (q * rot * q:Inverse())
		end,
		rest = function(id: string)
			local r = self.rigs[id]
			if r then
				for _, b in r.bones do
					b.Transform = CFrame.identity
				end
			end
		end,
	})
	self.conn = RunService.PreRender:Connect(function(dt: number)
		local cam = Workspace.CurrentCamera
		if cam then
			for id, r in self.rigs do
				self.driver:setPosition(id, r.part.Position)
			end
			self.driver:update(dt, cam.CFrame.Position)
		end
	end)
	return self
end

-- container: the banner (its model, holding the bones); name: its wind data (e.g. "compass-rose"); prefix: the bones'
-- name prefix ("compass_"); returns an id for remove()
function BannerWindRoblox.add(self: any, container: Instance, name: string, state: string, prefix: string?): string?
	local banner = self.banners[name]
	local r = banner and rig(container, prefix or "")
	if not r then
		return nil
	end
	local part = r.part
	r.length *= banner.lengthRatio -- bone span -> the whole cloth
	self.count += 1
	local id = name .. "#" .. self.count
	r.gone = part.Destroying:Connect(function()
		self:remove(id)
	end)
	self.rigs[id] = r
	-- each banner starts at its own place in the wave (banners side by side must not move in step)
	self.driver:add(id, banner, part.Position, state, math.random() * 3)
	return id
end

function BannerWindRoblox.remove(self: any, id: string)
	self.driver:remove(id)
	local r = self.rigs[id]
	if r then
		r.gone:Disconnect()
		self.rigs[id] = nil
	end
end

function BannerWindRoblox.setState(self: any, id: string?, state: string, blendTime: number?)
	self.driver:setState(id, state, blendTime)
end

function BannerWindRoblox.stop(self: any)
	self.conn:Disconnect()
	self.driver:destroy()
	for _, r in self.rigs do
		r.gone:Disconnect()
	end
	table.clear(self.rigs)
end

return BannerWindRoblox

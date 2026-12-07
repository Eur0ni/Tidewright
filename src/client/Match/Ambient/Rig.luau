--!strict
-- Rig (Q27 living world): turns an imported skinned animal's bones from code, in the animal's own frame, so no
-- animation has to be uploaded. Import 3D may turn each bone about its own axis; this works the rest frames out once:
-- for a bone with rest rotation qb (in the model's pivot frame) and the body frame B (x right, y up, looking along the
-- animal's front), a turn r given in the body frame becomes Bone.Transform = (B^-1 qb)^-1 * r * (B^-1 qb).
--
--   local rig = Rig.new(model, "Dol_Head", "Dol_Fluke", "Dol_Root")
--   rig:place(CFrame.lookAt(pos, pos + heading))           -- the body's origin and facing
--   rig:pose("Dol_Fluke", CFrame.Angles(0.3, 0, 0))         -- pitch the flukes up 0.3 rad (x = right, nose up +)

local Rig = {}
Rig.__index = Rig

export type Rig = {
	model: Model,
	bones: { [string]: Bone },
	m: { [string]: CFrame },
	mi: { [string]: CFrame },
	bodyInv: CFrame,
	part: BasePart?,
	last: { [string]: CFrame },
	offsetInv: CFrame,
	place: (self: Rig, world: CFrame) -> (),
	pose: (self: Rig, name: string, r: CFrame) -> (),
}

-- restForward (optional): the animal's front as a world direction in the template's rest pose, when no two bones show it
function Rig.new(model: Model, front: string, back: string, originBone: string?, restForward: Vector3?): Rig
	local pivot = model:GetPivot()
	local bones: { [string]: Bone } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Bone") then
			bones[d.Name] = d
			d.Transform = CFrame.identity
		end
	end
	local f = pivot:PointToObjectSpace(bones[front].WorldPosition)
	local b = pivot:PointToObjectSpace(bones[back].WorldPosition)
	local dir = if restForward then pivot:VectorToObjectSpace(restForward) else f - b
	local fwd = Vector3.new(dir.X, 0, dir.Z).Unit
	local o = if originBone and bones[originBone] then pivot:PointToObjectSpace(bones[originBone].WorldPosition) else (f + b) / 2
	local B = CFrame.lookAt(o, o + fwd, Vector3.yAxis)
	local m, mi = {}, {}
	for name, bone in bones do
		local qb = pivot:ToObjectSpace(bone.WorldCFrame).Rotation
		local M = B.Rotation:Inverse() * qb
		m[name] = M
		mi[name] = M:Inverse()
	end
	local parts = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	local part = if #parts == 1 and model.PrimaryPart == parts[1] then parts[1] else nil
	return (setmetatable({ model = model, bones = bones, m = m, mi = mi, bodyInv = B:Inverse(), part = part, last = {},
		offsetInv = if part then part.PivotOffset:Inverse() else CFrame.identity }, Rig) :: any) :: Rig
end

function Rig.place(self: Rig, world: CFrame)
	local p = self.part
	if p then
		p.CFrame = world * self.bodyInv * self.offsetInv -- one part: no PivotTo walk
	else
		self.model:PivotTo(world * self.bodyInv)
	end
end

-- unchanged turns are skipped: a Bone write is the costly part (gliding wings and resting birds hold still)
function Rig.pose(self: Rig, name: string, r: CFrame)
	local bone = self.bones[name]
	if bone then
		local last = self.last[name]
		if last and last:FuzzyEq(r, 0.003) then
			return
		end
		self.last[name] = r
		bone.Transform = self.mi[name] * r * self.m[name]
	end
end

return Rig

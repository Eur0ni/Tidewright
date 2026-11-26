--!strict
-- Placing props from a props library folder (e.g. ServerStorage.Props) the same way every time.
-- Library convention: each prop is a Model that faces -Z at yaw 0, has its pivot at the bottom
-- center, and stores its height in studs in a "Height" attribute. `prepare` makes a new prop
-- follow it. Used by builder scripts in tools/ (and by the server, for props placed at runtime).
-- From roblox-brain/modules/PropKit (HauntedHouseBLOX's BuildKit prop helpers).

local PropKit = {}

-- Turns a freshly vetted model into a library prop: optional yaw fix so it faces -Z, pivot at
-- the bottom center, "Height" attribute, every part anchored. Run once, in Studio, before
-- moving it into the library.
function PropKit.prepare(model: Model, yawFixDegrees: number?)
	if yawFixDegrees and yawFixDegrees ~= 0 then
		model:PivotTo(model:GetPivot() * CFrame.Angles(0, math.rad(yawFixDegrees), 0))
	end
	model.WorldPivot = CFrame.new(model:GetPivot().Position) -- axis-aligned, so the box is too
	local box, size = model:GetBoundingBox()
	model.WorldPivot = CFrame.new(box.Position - Vector3.new(0, size.Y / 2, 0))
	model:SetAttribute("Height", size.Y)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
		end
	end
end

-- A copy of `name` from `library`, scaled by `scale` (relative to its stored size: ScaleTo is
-- measured from the import size), standing on `bottom`, turned `yawDegrees`. Parented last.
function PropKit.place(library: Instance, parent: Instance, name: string, bottom: Vector3, scale: number?, yawDegrees: number?): Model
	local source = library:FindFirstChild(name)
	assert(source and source:IsA("Model"), `{library:GetFullName()} has no prop "{name}"`)
	local m = source:Clone()
	if scale and scale ~= 1 then
		m:ScaleTo(m:GetScale() * scale)
	end
	m:PivotTo(CFrame.new(bottom) * CFrame.Angles(0, math.rad(yawDegrees or 0), 0))
	m.Parent = parent
	return m
end

-- The same, scaled so the prop is `height` studs tall.
function PropKit.placeSized(library: Instance, parent: Instance, name: string, bottom: Vector3, height: number, yawDegrees: number?): Model
	local source = library:FindFirstChild(name)
	assert(source, `{library:GetFullName()} has no prop "{name}"`)
	local stored = source:GetAttribute("Height")
	assert(type(stored) == "number" and stored > 0, `Prop "{name}" has no Height attribute (run PropKit.prepare)`)
	return PropKit.place(library, parent, name, bottom, height / stored, yawDegrees)
end

-- A decoration: placed like placeSized, but nothing in it collides, is hit by raycasts or
-- fires Touched (cheaper, and players can't get stuck on it).
function PropKit.deco(library: Instance, parent: Instance, name: string, bottom: Vector3, height: number, yawDegrees: number?): Model
	local m = PropKit.placeSized(library, parent, name, bottom, height, yawDegrees)
	for _, part in m:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
		end
	end
	return m
end

return PropKit

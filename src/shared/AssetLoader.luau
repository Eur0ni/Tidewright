--!strict
-- Gives a model by category and id: a custom model from ReplicatedStorage.Assets.<Category>.<Id>
-- when one exists, otherwise the placeholder the game builds in code. Artists can drop in real
-- models later (as .rbxm files in the repo's assets/ folder) with no code changes.
-- From roblox-brain/modules/AssetLoader (first used in Airplanes for planes and targets).
--
--   local model = AssetLoader.get("Planes", "scribble", function()
--       return PlaneModel.build("scribble", 1) -- the game's own code-built placeholder
--   end, { moving = true, longest = 6, attachments = { Grip = Vector3.zero } })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ASSETS_FOLDER = "Assets"

export type Options = {
	-- true: unanchor every part, make it massless and weld it to the PrimaryPart (things that are
	-- held or move, like a tool or a flying item). false/nil: anchor every part (props).
	moving: boolean?,
	collide: boolean?, -- default false: decorations never collide
	longest: number?, -- scale the model so its longest side is this many studs
	-- Attachments the game needs, added to the PrimaryPart if the model doesn't have them yet
	-- (position relative to the PrimaryPart).
	attachments: { [string]: Vector3 }?,
}

local AssetLoader = {}

-- The custom model (not cloned), or nil. Warns when it exists but can't be used.
function AssetLoader.find(category: string, id: string): Model?
	local assets = ReplicatedStorage:FindFirstChild(ASSETS_FOLDER)
	local folder = assets and assets:FindFirstChild(category)
	local model = folder and folder:FindFirstChild(id)
	if model and model:IsA("Model") and model.PrimaryPart then
		return model
	end
	if model then
		warn(`[AssetLoader] {ASSETS_FOLDER}.{category}.{id} must be a Model with a PrimaryPart; using the placeholder`)
	end
	return nil
end

local function prepare(model: Model, options: Options)
	if options.longest then
		local _, size = model:GetBoundingBox()
		local longest = math.max(size.X, size.Y, size.Z)
		if longest > 0 then
			model:ScaleTo(model:GetScale() * options.longest / longest) -- relative to GetScale()
		end
	end
	local root = model.PrimaryPart :: BasePart
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = options.collide == true
			part.CanQuery = options.collide == true
			part.CanTouch = false
			if options.moving then
				part.Anchored = false
				part.Massless = true
				if part ~= root then
					local weld = Instance.new("WeldConstraint")
					weld.Part0 = root
					weld.Part1 = part
					weld.Parent = part
				end
			else
				part.Anchored = true
			end
		elseif part:IsA("Script") or part:IsA("LocalScript") then
			part:Destroy() -- models never bring their own code
		end
	end
	for name, position in options.attachments or {} do
		if not model:FindFirstChild(name, true) then
			local attachment = Instance.new("Attachment")
			attachment.Name = name
			attachment.Position = position
			attachment.Parent = root
		end
	end
end

-- A ready-to-use copy of the custom model, or placeholder() when there is none.
-- The placeholder is returned as it is: the game builds it correctly already.
function AssetLoader.get(category: string, id: string, placeholder: () -> Model, options: Options?): Model
	local source = AssetLoader.find(category, id)
	if not source then
		return placeholder()
	end
	local model = source:Clone()
	model:SetAttribute("AssetId", id)
	prepare(model, options or {})
	return model
end

return AssetLoader

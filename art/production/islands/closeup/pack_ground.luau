-- Q26: after Import 3D of closeup_<batch>.glb files (Edit mode), split every imported MeshPart named <ID>C_* into
-- ReplicatedStorage.Assets.BoardCloseup.<ID>Ground and post each pack to receive_rbxm.js (port 8775).
local HttpService = game:GetService("HttpService")
local SerializationService = game:GetService("SerializationService")
local RS = game:GetService("ReplicatedStorage")
local PORT = 8775
local assets = RS:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name = "Assets"
assets.Parent = RS
local packs = assets:FindFirstChild("BoardCloseup") or Instance.new("Folder")
packs.Name = "BoardCloseup"
packs.Parent = assets

local found: { [string]: { MeshPart } } = {}
for _, d in workspace:GetDescendants() do
	if d:IsA("MeshPart") then
		local holder = d.Parent
		local name = d.Name
		if not name:match("^%u%dC_") and holder and holder.Name:match("^%u%dC_") then
			name = holder.Name
		end
		name = name:gsub("%.%d+$", "")
		local id = name:match("^(%u%d)C_")
		if id then
			d.Name = name
			found[id] = found[id] or {}
			table.insert(found[id], d)
		end
	end
end
local out = {}
for id, list in found do
	local old = packs:FindFirstChild(id .. "Ground")
	if old then
		old:Destroy()
	end
	local m = Instance.new("Model")
	m.Name = id .. "Ground"
	for _, p in list do
		p.Anchored = true
		p.Parent = m
	end
	m.Parent = packs
	local buf = SerializationService:SerializeInstancesAsync({ m })
	local s = buffer.tostring(buf)
	local hex = s:gsub(".", function(c)
		return string.format("%02x", string.byte(c))
	end)
	local n = math.ceil(#hex / 800000)
	local url = `http://127.0.0.1:{PORT}/save?name={id}Ground.rbxm`
	for k = 0, n - 1 do
		HttpService:PostAsync(url .. "&part=" .. k .. "&parts=" .. n, hex:sub(k * 800000 + 1, (k + 1) * 800000))
	end
	table.insert(out, `{id}:{#list} parts {#s // 1024} KB`)
end
table.sort(out)
-- empty import models left in workspace
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and (c.Name:match("^closeup_") or c.Name == "Scene") and #c:GetDescendants() == 0 then
		c:Destroy()
	end
end
for _, c in workspace:GetChildren() do
	if c:IsA("Model") and (c.Name:match("^closeup_") or c.Name == "Scene") then
		local any = false
		for _, d in c:GetDescendants() do
			if d:IsA("BasePart") then
				any = true
			end
		end
		if not any then
			c:Destroy()
		end
	end
end
return table.concat(out, ", ")

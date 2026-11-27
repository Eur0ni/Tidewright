--!strict
-- Fixed text the game shows (docs/PHASE2-SPEC.md 5.3 and 5.4). Pure data.
--
-- CALLOUTS: the phone quick lines, a preset system under Roblox's rules: no end marks, no greetings, questions or
-- social pressure, 12 or fewer per universe, filtered on every send, one send per 10 s. The island is game data
-- (a pennant on the map), never part of the text.
--
-- CAPTAIN: what AI captains say (game characters, developer text, moderation-safe, never "!"). `{to}` and
-- `{captain}` become a captain's name, `{island}` an island's name; the server only ever sends seat numbers and
-- island ids, the client builds the text.

local Lines = {}

export type Callout = { id: string, text: string }

Lines.CALLOUTS = {
	{ id = "sail", text = "Sailing here" },
	{ id = "stay", text = "Stay out" },
	{ id = "help", text = "Need help here" },
	{ id = "hold", text = "Holding here" },
	{ id = "attack", text = "Attack here" },
} :: { Callout }

-- Who hears a line: "private" = only the captain it is said to, "public" = the whole table.
export type CaptainLine = { text: string, to: string }

Lines.CAPTAIN = {
	offer_peace = { text = "Peace for three turns, {to}?", to = "private" },
	renew = { text = "Our peace ends this turn. Keep it?", to = "private" },
	accept_peace = { text = "Agreed. Three turns of peace.", to = "private" },
	decline = { text = "Not this tide.", to = "private" },
	decline_oath = { text = "You broke your word once. No pacts.", to = "private" },
	ask_help = { text = "Help me take {island}?", to = "private" },
	accept_help = { text = "My ship will be there.", to = "private" },
	decline_help = { text = "I can't spare a ship.", to = "private" },
	thanks_kept = { text = "Good sailing, {to}.", to = "private" },
	betrayed = { text = "{captain} broke their word to me.", to = "public" },
	broke_peace = { text = "Nothing personal. The tide turns.", to = "public" },
	broke_help = { text = "Sorry. I needed that ship at home.", to = "private" },
	leader = { text = "{captain} grows too strong. Who sails with me?", to = "public" },
	fog = { text = "Fog's rolling in. Mind your harbors.", to = "public" },
} :: { [string]: CaptainLine }

function Lines.callout(id: any): Callout?
	for _, line in Lines.CALLOUTS do
		if line.id == id then
			return line
		end
	end
	return nil
end

-- Fill a captain line. `names` maps the slots ("to", "captain", "island") to the text shown.
function Lines.fill(key: string, names: { [string]: string }): string?
	local line = Lines.CAPTAIN[key]
	if not line then
		return nil
	end
	local text = string.gsub(line.text, "{(%a+)}", function(slot: string): string
		return names[slot] or "?"
	end)
	return text
end

-- Checked at load: presets follow Roblox's rules (no end marks, at most 12), and no AI line shouts.
do
	assert(#Lines.CALLOUTS <= 12, "at most 12 presets")
	for _, line in Lines.CALLOUTS do
		assert(not string.find(line.text, "[%?%!%.]"), `preset "{line.id}" has an end mark`)
	end
	for key, line in Lines.CAPTAIN do
		assert(not string.find(line.text, "!", 1, true), `captain line "{key}" has a "!"`)
		assert(line.to == "private" or line.to == "public", `captain line "{key}" needs to = private or public`)
	end
end

return Lines

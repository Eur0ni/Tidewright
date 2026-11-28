# The chart-table HUD (Jakub's ChatGPT mockups, 28 Nov 2026)

Jakub gave ChatGPT the prompt in `Check when back/ui-now/chatgpt-prompt.txt` and brought back two pictures (in
`reference/`): the PC HUD (1844x853) and a style sheet. ChatGPT made no phone picture, so the phone layout is ours.
Rule: the pictures are the source of truth, rebuilt part by part (memory "Reference UI means match it").

## How it was rebuilt
1. **Textures cut from the style sheet** (`tools/cut.js`, Node + ffmpeg, no Python): the wood plate, the parchment
   card (a torn, darkened edge drawn by the script), the wax seal (made light grey so code can tint it in a captain's
   colour), the five button states with their words taken out (the left and right ends kept, the middle a smooth blend,
   so the 9-slice stretches cleanly) and the ten icons with the paper background keyed out (by colour family: warm,
   pale, not very saturated; holes like the padlock's shackle too). `tools/tall.js` bakes `plate-tall.png` (seamless
   wood under the frame) because a short plate stretched tall blurs the grain. 9-slice numbers: `textures/slices.json`.
2. **Figma** ("Tidewright HUD" in the RobloxUI team: https://www.figma.com/design/gGaphc0SqmA5rsYnnbMaSd): the textures
   as a kit of components (Plate, PlateTall, Card, Seal, Dot, Divider, Button with 5 states, ButtonStacked,
   CaptainRow, 10 icons). A 9-slice in Figma = 9 rectangles with CROP image fills and constraints, so the plates resize
   like in Roblox. Screens: the PC at the mockup's own size (for side-by-side), PC 1366x768, phone 844x390.
3. **Compared** part by part (`compare/1-mockup-vs-figma-parts.png`: mockup left, ours right).
4. **Roblox** (`src/client/Ui/Skin.luau`): the same textures uploaded from Studio, drawn as 9-slices; `Style.plate` and
   `Style.button` use them, so every menu changed at once. `MatchHud` / `PactCards` / `RulesCard` follow the mockup's
   places. `compare/4-roblox-studio-mock.jpg` is the PC layout drawn in Studio from the real Style/Skin code.

## Places
- **PC** (as in the mockup): the clock top left over the captains list, the peace offer top middle, coin and islands top
  right with Rules at its end, the island panel bottom middle, the gold Ready bottom right.
- **Phone** (`Layout.compact`, screens under 600 HUD pixels tall): the clock top middle, the offer card in the right
  column under the coin plate, the island buttons with the icon over the word; smallest phones shrink these
  (`Layout.k`). Narrow PCs and consoles keep the PC places but the offer card goes to the right column.

## Differences from the mockup, on purpose
- The wax seal is in the offering captain's colour (Vane is yellow), not the mockup's red: the colour says who offers.
- The island panel keeps one small line under its name (what to tap next, or what the island pays): new players need it.
- The captains list keeps a small "AI" after AI captains and a green tick for people who pressed Ready.
- The real game's island buttons change with the situation (Ask for help, Offer peace, Fort, Callout...), not always
  the mockup's four; icons: Hold anchor, Support oars, Ask for help wax seal, Blockade chain, Launch ship, Peace knot.

## Remake the textures
`node tools/cut.js <repo folder>` then `node tools/tall.js`; upload the changed PNGs (Studio MCP `upload_image` through
`node tools/serve.js <textures folder> <port>`) and put the new ids in `Skin.IMAGE`.

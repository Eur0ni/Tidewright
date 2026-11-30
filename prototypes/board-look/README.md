# The board look (PROTOTYPE, not in the game)

Jakub (28 Nov): "the playing board is very one color like and bland the sea could move there could be like sperm
whales". ChatGPT's bay concept is `art/TIDEWRIGHT_Art_Pack/08_Board/bay_overview_concept.png` (not in Git).

## The idea
- **A painted sea** (`make-sea.js` -> `out/sea-paint.png`, 1024 x 1024, one pixel per stud, made from Config/Map's real
  island positions): deep teal over the board with slow lighter and darker patches, darker water towards the edge,
  turquoise shallows, a ring of sand and broken white foam round every island, kelp beds, sandbars and rocks with
  foam, never on a sea lane. It's one flat picture on one big part, so it's drawn even when low graphics quality hides
  the far islands (that was half of the "names only, no islands, no sea" view).
- **Moving water**: two seamless wave textures (`out/waves-a.png` soft crests, `out/waves-b.png` fine ripples and
  sun glints) scrolled the opposite ways over the whole sea.
- **Sea life and details** (`tools/Prototypes/BoardLook.luau`): three sperm whales made of plain parts (they read
  from the high camera) that surface, swim, spout spray and dive with their tail up, in open water away from the
  lanes; rocks breaking the surface where the paint has them; a wreck lying on a sandbar; three small fishing boats
  (no sails, so nobody takes them for a captain's ship) drifting out past the harbors; a ring of red buoys.

## Look at it in Studio
The pictures must be uploaded first (their ids go in `BoardLook.luau`: `B.SEA_PAINT`, `B.WAVES_A`, `B.WAVES_B`).
Edit mode, Command Bar (Rojo connected):
`local B = require(game.ServerStorage.Tools.Prototypes.BoardLook:Clone()) print(B.build()) B.view(1)`
(1 = the game's camera as a match starts, 2 = zoomed in on a harbor, 3 = from the far side). Run mode (F8) makes the
waves move and the whales swim. Before saving the place: `B.remove()` (it puts the water back).

## Changing it
`node prototypes/board-look/make-sea.js` repaints the pictures and writes `tools/Prototypes/BoardLookData.luau` (where
the rocks, the wreck and the whales' open water are). Upload the new pictures again.

## To put it in (after Jakub's "put it in")
- `tools/BuildWorld`: the SeaPaint and Waves parts, rocks and the wreck in the Persistent `Sea` model; the water a
  little lower and darker.
- A client module (`src/client/Match/SeaLife.luau`) for what moves: the waves, whales, boats, buoys.
- With the dark-view fix (lighter fog haze in a match, tested at low graphics quality).

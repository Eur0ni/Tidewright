# The Chandler's Ledger (shop prototype, NOT in the game yet)

Jakub picked idea 1 (a shop book on the counter) on 28 Nov 2026 and brought ChatGPT's 4 pictures (`reference/`): the
PC shop, the phone shop, 4 opening-animation frames, and a parts sheet on flat grey (the prompt:
`Check when back/chandler-shop/chatgpt-prompt.txt`).

## What is here
- `tools/cut-shop.js` cuts every piece out of the parts sheet (23 pieces, found by `tools/find-parts.js`): the closed and
  open book, 6 ribbons, 3 cards, the "Yours" wax seal, the price tag, the page corner, the close X, the Buy button, 5
  category icons. `tools/derive.js` makes a blank card, the OWNED label alone and a Buy button without the word. The
  item pictures are cut from the PC picture (stand-ins). All uploaded from Jakub's Studio (ids in `ChandlerShop.luau`).
- `ChandlerShop.luau`: the shop as Roblox UI, built from those textures (laid out at 1366 x 768, scaled to fit): the
  plates on top, the ribbons, the left page (the chosen item big, price, Buy), the right page (6 cards: owned with
  OWNED + seal, can buy with the purple price, locked in grey with a padlock and the reason), the page corners.
  `open()` plays the opening (the closed book rises, the cover folds over the spine and lands on the left, the ribbons
  drop in); `buy()` (demo) stamps the seal on the card.
- `compare/shop-reference-vs-game.jpg`: the reference left, Roblox right (drawn in Studio from this module).

## To put it in (after Jakub's "put it in")
- Move `ChandlerShop.luau` to `src/client/Ui/`, open it from the Chandler in the lobby (a prompt on his counter).
- Real data needs Zrzy69's side: Silver, the cosmetics list, `Owned`, the `BuyCosmetic` remote (docs/DESIGN.md 5).
- The big preview: the player's own ship wearing the item (a ViewportFrame) instead of a painting, or one painting
  per item. Ask Jakub.
- After buying: the left page could offer "Wear" / "Wearing" instead of Buy.
- Phone: the reference has 4 cards (2 x 2); test the sizes in the device simulator.

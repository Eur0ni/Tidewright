# Tidewright art production tracker

One row per asset. **Stages:** Not started > Modeling > Geometry review ready > Geometry approved > Texturing >
Material review ready > Export ready.
- Each asset lives in its own folder here, with its .blend, build script, references, renders and a README.
- Visual references: `art/TIDEWRIGHT_Art_Pack` (not in Git, 182 MB).
- The approved ship (`prototypes/blender-ship`) is the quality bar and is never rebuilt.

| Asset | Folder | Stage | Triangles | Notes / decisions needed |
|---|---|---|---:|---|
| Ambient sperm whale | `ambient-whale/` | **Geometry review ready** (v2) | 4,820 | Side profile measured from a scale chart. Decide: true scale (6.8 studs) or bigger on the board |
| Figurehead: Plain Bow | `figureheads/plain-bow/` | **Geometry review ready** | 3,016 | Swept scroll on the stem head; rigging clear, seated |
| Figurehead: The Gull | `figureheads/gull/` | **Geometry review ready** (pass 3) | 4,312 | On a coiled scroll; wings do not show feather layers yet |
| Figurehead: Sea Serpent | `figureheads/sea-serpent/` | Not started | | |
| Figurehead: The Whale | `figureheads/whale/` | **Geometry review ready** | 3,800 | Open toothed jaw, fins; rigging clear, seated |
| Figurehead: Lady of the Lantern | `figureheads/lady-of-the-lantern/` | Not started | | |
| Figurehead: The Kraken | `figureheads/kraken/` | Not started | | |
| Lanterns (6) | `lanterns/` | Not started | | Brass, Sea Green, Harbor Red, Moonlight, Twin, Storm |
| Banners (6) | `banners/` | Not started | | Plain Pennant, Anchor, Crossed Oars, Compass Rose, Gull and Wave, Lighthouse |
| Harbor house (benchmark) | `harbor/` | Not started | | Then merchant house, warehouse, Chandler, cottage, quay, pier, lighthouse |
| Harbor props | `props/` | Not started | | Captains' table and chairs keep their seat interactions |
| Board islands kit | `islands/` | Not started | | Visual only: the 21-island graph, coordinates and lanes never change |

## Bow reference for the figureheads
`prototypes/figureheads/bow-reference/` (PR #12): the bare v2 bow with a 1 m grid and the `ATT_Figurehead` mount
(25 deg). Measured room under the bowsprit: about 1 m tall and 2 m long.


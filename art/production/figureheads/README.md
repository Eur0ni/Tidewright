# Figureheads (six cosmetics)

Each figurehead is its own carved piece on the approved Ship V2 bow, modelled against the real ship and stored
relative to `ATT_Figurehead` (the approved 25 deg turn kept). References: `art/TIDEWRIGHT_Art_Pack/05_Figureheads/`
(the model sheets and the ship paintings).

## How they are made and checked
- `measure_bow.py` measured the bow from the approved ship with rays (`bow.json`):
  - the stem's front edge (it rakes forward going up, 0.36 m thick);
  - the bowsprit's underside (rising about 19 deg);
  - the bobstay (it leaves the stem at z 2.45 and rises forward at about 26 deg).
  So a figurehead lives in a wedge about 1.8-2.1 m tall that rises forward at about 25 deg: exactly the mount's
  forward axis.
- `figkit.py` is the shared toolkit:
  - profile solids and swept bands for clean carved shapes (the Plain Bow);
  - blended volumes fused by a voxel remesh for the organic ones;
  - a boolean cut that keeps every piece 8 cm clear of the bobstay and the bowsprit;
  - storing the mesh relative to the mount.
- `render_fig.py` opens the ship (read only), puts the piece on the mount and checks it:
  - exact triangle overlap against every LOD0 part (rigging, spars, sails, iron and fittings must be 0; the stem is
    meant to hold it, so that contact is reported as "seated");
  - renders the isolated front, side, three-quarter and wireframe views, the installed close-up and the full ship;
  - writes `renders/check.json`.

## Status
| Figurehead | Stage | Triangles | Size (m / studs) | Check |
|---|---|---:|---|---|
| Plain Bow (`plain-bow/`) | **Geometry review ready** | 3,016 | 1.56 x 1.64 / 0.67 x 0.70 | clear, seated |
| The Whale (`whale/`) | **Geometry review ready** | 3,800 | 2.33 x 2.21 / 0.99 x 0.94 | clear, seated |
| The Gull (`gull/`) | **Geometry review ready** (pass 3) | 4,312 | 1.90 x 1.74 / 0.81 x 0.74 | clear, seated |
| Sea Serpent | Not started | | | |
| Lady of the Lantern | Not started | | | |
| The Kraken | Not started | | | |

The gull (pass 3) sits on a coiled scroll like its sheet; its beak and eyes are added after the remesh so they stay
crisp. The wings do not yet show separate feather layers: say if the shape should read more strongly as a gull.

## Notes for the review
- **Size:** each piece fits the wedge under the bowsprit, about 1.6-2.3 m. That is 0.7-1.0 studs on the 17-stud
  ship.
- **The Whale:** the rigging cut leaves a flat face low at the back, near the bobstay; it is behind the head.
- **Budget:** about 3-4k triangles at LOD0 each (the old brief's proposal was about 2.5k). LOD1 about 800 comes in
  Stage B; no LOD2 (the whole ship is about 20 pixels long on the board).

## Rebuild one
```
blender -b --factory-startup --python build_plain_bow.py
blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python render_fig.py -- plain-bow/plain_bow.blend plain-bow/renders
```

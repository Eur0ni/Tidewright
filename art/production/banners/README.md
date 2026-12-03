# Banners (geometry approved; textures and wind animation provisional, v2)

Six cosmetic banners after `art/TIDEWRIGHT_Art_Pack/07_Banners` (Flat_Patterns = artwork, Ship_Previews = how they fly).

| Banner | Cloth (L x hoist, m) | Tail | Triangles |
|---|---|---|---:|
| Plain Pennant | 6.0 x 0.75 | tip 0.22, swallowtail 0.96 deep | 1,568 |
| Anchor | 3.7 x 1.30 | tip 0.55, swallowtail 0.74 | 1,568 |
| Crossed Oars | 3.9 x 1.30 | tip 0.49, swallowtail 0.70 | 1,568 |
| Compass Rose | 3.7 x 1.35 | tip 0.54, swallowtail 0.74 | 1,568 |
| Gull and Wave | 3.6 x 1.40 | tip 0.63, swallowtail 0.61 | 1,568 |
| Lighthouse | 3.8 x 1.30 | tip 0.52, swallowtail 0.80 | 1,568 |
Cloth: 28 x 8 grid, double-sided (896 tris); the rest is the staff, cap, hem sleeve and three rings.

- Origin `ATT_Banner` (main truck). Each banner flies from a 1.8 m flagstaff stepped on the truck (iron cap, ball
  finial), hoist sleeve with three rings. **Decision for review:** the staff (adds 1.8 m to the main mast's top) keeps
  the cloth clear of the stays that meet the mast just below the truck, and matches the previews' pole.
- Frozen wind pose: forward (-Y, like the old pennant), travelling wave + tail ripple + diagonal twist + droop.
  Each banner has its own phase so they are not identical poses.
- UVs planar from the 2:1 artwork: emblems keep their proportions (UV check renders use the pack artwork; no material).
- Captain pennant (fore truck, 7.6 m) untouched and stays larger: team colour reads first, the cosmetic second.
- Clearance: CLEAR for all six (only the staff cap sits on the truck).
- Animation (not built): skinned mesh with ~6 bones along the length and one looping 2-3 s wave Animation; the
  4-phase strip `wave-feasibility-anchor.jpg` shows the poses such a loop passes through.

Self-review: pass 1 cloth too flat (looked like a board) and the ship camera missed the banner. Pass 2: stronger
wave, ripple and twist; reframed. Remaining: folds are procedural (no sag creases at the hoist); fine for a greybox.

## Stage B: textures and wind animation (provisional, v2 on 3 Dec)
`banner_stageb.py <name>` (about 20 s each): calm rest pose, fill UVs, the art-pack picture kept pixel for pixel,
hems and stitches, subtle wear, baked colour 1024 x 512 and roughness and normal 512 x 256, a 7-bone skinned rig and a
60-frame (2 s) loop; `render_banner_anim.py` makes the Workbench MP4 and eight stills from the saved file.
- v2: each banner's own wave (`wind()`, from its phase and waves numbers), lift 0.012 rad and twist 0.05 rad (v1 0.03
  and 0.065: in-plane lift caused most of the stretch), edge stretch 2.1-2.5 % (v1 3.8-4.5 %), canvas round placed
  emblems from three blended layers (v1 mirrored one strip: seams).
- Fixed: the saved file now carries the baked game material (`Banner_Cloth`) on the cloth; v1 kept the bake's source
  material, so the v1 previews showed the art-pack picture instead of the bake. An assert in `game_materials` checks it.
- v1 previews kept in `<name>/anim_v1`; `inspect_stageb.py` prints a saved file's slots and image nodes.
- Not yet exported to Roblox (skinned mesh and clip).

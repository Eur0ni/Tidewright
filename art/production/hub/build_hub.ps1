# Builds the Tidewright Production Review Hub (one artifact, updated at every checkpoint) from files that already
# exist: renders, review sheets, PDFs, art-pack references (shrunk to 1600 px JPG). Nothing is re-rendered.
#   powershell -ExecutionPolicy Bypass -File art\production\hub\build_hub.ps1
# Output (git-ignored): art\production\review\hub\  (index.html + every file it shows, at its served path)
# Publish: the Artifact tool, url https://claude.ai/artifact/LKWzs2b3P6c1Bx7S6CWDQ6, root = that folder.
$ErrorActionPreference = 'Stop'
$P = Split-Path $PSScriptRoot -Parent                       # art\production
$T = Split-Path (Split-Path $P -Parent) -Parent              # Tidewright
$AP = Join-Path $T 'art\TIDEWRIGHT_Art_Pack'
$SHIP = Join-Path $T 'prototypes\blender-ship'
$OUT = Join-Path $P 'review\hub'
New-Item -ItemType Directory -Force $OUT | Out-Null
Add-Type -AssemblyName System.Drawing
$script:copies = @{}
function Add-Copy([string]$src, [string]$dest, [bool]$shrink) { $script:copies[$dest] = @($src, $shrink) }
function Img([string]$src, [string]$dest, [string]$label, [string]$kind, [switch]$Tall) {
  $shrink = $src.ToLower().EndsWith('.png') -and $kind -eq 'concept' -or $kind -eq 'roblox'
  if ($shrink) { $dest = [IO.Path]::ChangeExtension($dest, '.jpg') }
  Add-Copy $src $dest $shrink
  $o = [ordered]@{ src = $dest; label = $label; kind = $kind }
  if ($Tall) { $o.tall = $true }
  $o
}
function ImgIf([string]$src, [string]$dest, [string]$label, [string]$kind) { if (Test-Path $src) { Img $src $dest $label $kind } }   # renders still to come
function Ref([string]$rel, [string]$label) { Img (Join-Path $AP $rel) ('ref/' + ($rel -replace '[\\/]', '_').ToLower()) $label 'concept' }
function Fmt([string]$fmt) { [string]::Format([Globalization.CultureInfo]::InvariantCulture, $fmt, [object[]]$args) }   # English numbers on a Czech PC
function Pdf([string]$name) { $src = Join-Path $P "review\$name"; Add-Copy $src "pdf/$name" $false; $kb = [math]::Round((Get-Item $src).Length / 1KB); [ordered]@{ href = "pdf/$name"; size = $(if ($kb -gt 1024) { Fmt '{0:N1} MB' ($kb / 1024) } else { "$kb KB" }) } }
function PdfL([string]$name, [string]$label) { $d = Pdf $name; $d.label = $label; $d }
function Sheet([string]$name, [string]$label) { Img (Join-Path $P "review_sheets\$name") "sheets/$name" $label 'sheet' }
function A([string]$id, [string]$title, [string]$status, [hashtable]$h) {
  $o = [ordered]@{ id = $id; title = $title; status = $status }
  foreach ($k in @('sub', 'statusText', 'latestNote', 'pack', 'galleryTitle')) { if ($h.ContainsKey($k)) { $o[$k] = $h[$k] } }
  foreach ($k in @('facts', 'ref', 'prev', 'latest', 'docs')) { if ($h.ContainsKey($k)) { $o[$k] = [object[]]@(@($h[$k]) | Where-Object { $_ -ne $null }) } }   # always arrays in the JSON
  $o
}
$PL = Join-Path $P 'lanterns'; $PB = Join-Path $P 'banners'; $PH = Join-Path $P 'harbor'; $PI = Join-Path $P 'islands'; $PF = Join-Path $P 'figureheads'
$cats = @()

# ---------------------------------------------------------------- overview
$cats += [ordered]@{ id = 'overview'; title = 'Overview: every asset and where it stands'; short = 'Overview'
  intro = 'One row per asset. Status is the review state agreed with ChatGPT and Jakub; Claude''s own self-review never counts as approval.'
  notes = @([ordered]@{ title = 'Blender renders, not Roblox'; text = 'Every picture of new work here is a Blender render (clay previews made with Workbench, material previews made with Cycles). Nothing new has been imported into Roblox yet. The only Roblox screenshots are the three pictures of today''s game supplied in the art pack, labelled "Roblox screenshot".' },
            [ordered]@{ title = 'Sending pictures to ChatGPT'; text = 'Tap a picture to open it full size, then save or share it. Each review package has its own PDF and its individual sheets.' }) }

# ---------------------------------------------------------------- references and today's game
$refAssets = @()
$refAssets += A 'today' 'Today''s game in Roblox' 'reference' @{ galleryTitle = 'Roblox screenshots (today''s game, from the art pack)'; sub = 'Screenshots of the live prototype, supplied in the art pack (not taken by Claude).'
  latest = @((Img (Join-Path $AP '00_Original_References\spawn_island_now.png') 'ref/roblox_spawn_island_now.jpg' 'Spawn harbor today' 'roblox'),
             (Img (Join-Path $AP '00_Original_References\spawn_island_from_the_sea_now.png') 'ref/roblox_spawn_from_sea_now.jpg' 'Spawn harbor from the sea, today' 'roblox'),
             (Img (Join-Path $AP '00_Original_References\board_now.png') 'ref/roblox_board_now.jpg' 'Strategy board today' 'roblox'))
  facts = @('Today''s spawn harbor is about half player scale (houses 8-9 studs to the eaves beside a 5-stud player).') }
$refAssets += A 'refs-harbor' 'Art pack: spawn harbor and board concepts' 'reference' @{ galleryTitle = 'Art-pack concept paintings'; sub = 'The concept paintings the harbor and board work follows.'
  ref = @((Ref '02_Spawn_Harbor\spawn_harbor_eye_level.png' 'Harbor at eye level'), (Ref '02_Spawn_Harbor\spawn_harbor_overhead_layout.png' 'Harbor plan'),
          (Ref '02_Spawn_Harbor\spawn_harbor_prop_reference.png' 'Harbor props'), (Ref '08_Board\bay_overview_concept.png' 'Bay overview (board)'),
          (Ref '00_Original_References\shop_big_picture_template_crimson.png' 'Shop picture template')) }
$refAssets += A 'refs-ship' 'Art pack: hulls and sails' 'reference' @{ galleryTitle = 'Art-pack concept paintings'; sub = 'Ship cosmetics the approved ship already carries as material swaps.'
  ref = @((Ref '04_Hulls\Ship_Previews\tarred_oak_hull_ship.png' 'Tarred oak hull'), (Ref '04_Hulls\Ship_Previews\copper_bottom_hull_ship.png' 'Copper bottom hull'),
          (Ref '04_Hulls\Ship_Previews\whitewashed_hull_ship.png' 'Whitewashed hull'), (Ref '03_Sails\Ship_Previews\plain_canvas_ship.png' 'Plain canvas sails'),
          (Ref '03_Sails\Ship_Previews\night_sails_ship.png' 'Night sails')) }
$cats += [ordered]@{ id = 'references'; title = 'References and today''s game'; short = 'References'
  intro = 'Art-pack concept paintings (the targets) and today''s game in Roblox (the starting point).'; assets = $refAssets }

# ---------------------------------------------------------------- ship
$cats += [ordered]@{ id = 'ship'; title = 'The approved main ship (the quality benchmark)'; short = 'Ship'; assets = @(
  A 'ship' 'Main ship' 'approved' @{ sub = 'Geometry approved 29 Nov; textures, LODs and the technical review are done and waiting for approval.'
    statusText = 'Every harbor and island asset is judged against this ship. It is never rebuilt.'
    latestNote = 'Textured, three LODs'; pack = 'Ship checkpoint (earlier)'
    ref = @((Img (Join-Path $SHIP 'reference_crimson.png') 'ship/reference_crimson.jpg' 'The crimson ship painting (target)' 'concept'))
    prev = @((Img (Join-Path $SHIP 'checkpoint-sheet.jpg') 'ship/checkpoint-sheet.jpg' 'Approved geometry (clay)' 'clay' -Tall))
    latest = @((Img (Join-Path $SHIP 'checkpoint-textured.jpg') 'ship/checkpoint-textured.jpg' 'Textured checkpoint' 'cycles' -Tall),
               (Img (Join-Path $SHIP 'renders_textured\close_rigging.jpg') 'ship/close_rigging.jpg' 'Rigging close-up' 'cycles'),
               (Img (Join-Path $SHIP 'renders_textured\close_hull.jpg') 'ship/close_hull.jpg' 'Hull close-up' 'cycles'),
               (Img (Join-Path $SHIP 'cosmetics-sheet.jpg') 'ship/cosmetics-sheet.jpg' 'Hull and sail cosmetics' 'cycles'),
               (Img (Join-Path $SHIP 'board-preview.jpg') 'ship/board-preview.jpg' 'Board piece (LOD2)' 'cycles'))
    facts = @('LOD0 37,830 triangles, 19 parts (shop and spawn harbor); LOD1 9,448 (match); LOD2_Roblox 2,187, 3 parts (board).', 'Texture memory (uncompressed upper bound): LOD0 96.8 MB, LOD1 24.3 MB, board 1.7 MB per hull look.', 'Six hulls and six sails are material swaps; the captain pennant is one tinted material, never a cosmetic.') }) }

# ---------------------------------------------------------------- whale and figureheads
$fh = @(@('plain-bow', 'Plain Bow', 'plain_bow', 3016), @('gull', 'The Gull', 'gull', 5004), @('sea-serpent', 'Sea Serpent', 'sea_serpent', 11168),
        @('whale', 'The Whale', 'whale', 6296), @('kraken', 'The Kraken', 'kraken', 9800), @('lady-of-the-lantern', 'Lady of the Lantern', 'lady_of_the_lantern', 13380))
# the 4 Dec consolidated review: Plain Bow approved; Gull and Whale approved with minor corrections (made 5 Dec, Q15);
# Serpent and Kraken need a geometry revision; Lady: pose approved, full sculpture next. Stage B (Q15) for the first three.
$fst = @{
  'plain-bow' = @('material', 'Geometry approved (4 Dec): aged carved timber, restrained brass. Stage B (Q15, 5 Dec): carved oak with a worn brass border, one baked texture set, gameplay LODs. Materials in review. Not in Roblox yet.', 'Stage B materials (Q15)', '')
  'gull' = @('material', 'Approved with minor corrections (4 Dec). Pass 5 (Q15): a longer, deeper hooked beak; a smaller head held higher on a longer neck; small set-in eyes; wings and mount kept. Stage B: weathered white paint, grey wings, ochre beak. In review.', 'Pass 5 + Stage B (Q15)', 'renders_pass5')
  'whale' = @('material', 'Approved with minor corrections (4 Dec). Pass 3 (Q15): one head block (no forehead ledge) with a sloping nape, a carved almond eye with lids and brow, banded volutes and leaf ribs on the corbel. Stage B: slate blue-grey paint worn to pale oak along the grain. In review.', 'Pass 3 + Stage B (Q15)', 'renders_pass3')
  'sea-serpent' = @('material', 'Geometry revision required (4 Dec); pass 2 (Q16, 5 Dec) conditionally approved, with one more pass and then materials. Q22 (6 Dec): the neck tapers toward the head (seen from the front), a tighter lower coil, and the tail ends in a big spiral on the bracket''s right flank. The old tail curl sat under the bobstay line and was cut away by the rigging clearance, so the spiral took the right-hand wave scroll''s place (your call). Head, crest, fins and mount unchanged; rigging CLEAR. Stage B: sea-green paint worn back to oak on the raised carving, small scales in the baked normal map, a pale belly band, dark eyes. In review.', 'Pass 3 + Stage B (Q22)', 'renders_pass3', 'Q22')
  'kraken' = @('material', 'Geometry revision required (4 Dec): it read as a friendly toy. Pass 2 (Q16) conditionally approved, with one more pass and then materials. Q22 (6 Dec): carved brow masses in a scowl over eyes set forward in their sockets, arm roots about half again as thick, open fiddlehead curls with cup suckers on their faces, the sheet''s arrangement (two arms up, two curling out, the rest round the bracket). Mount and clearance unchanged. Stage B: dark weathered oak, warmer wood on the suckers, wear on the raised carving, dark eyes. In review.', 'Pass 3 + Stage B (Q22)', 'renders_pass3', 'Q22')
  'lady-of-the-lantern' = @('revised', 'Pose, mount and lantern approved (4 Dec); 12,504 triangles accepted for LOD0 (Q16). Q22 (6 Dec), the one sculpture pass: face proportions, open eyes with lids and brows, a nose with nostril wings, smaller lips and chin, waved hair strands, ear volumes and a coiled bun, a collar over the neck; four fingers and a thumb round the lantern ring; deeper gown folds from the waist; the cloak flares and flows on her left with a rolled edge. 13,380 triangles (about 7% over). Still weak: the face reads a little mask-like, and the back of the lantern hand is a rounded mass. For final geometry approval; gameplay LODs and materials come after it.', 'Sculpture pass 3 (Q22): final geometry approval', 'renders_pass3', 'Q22') }
$AWD = Join-Path $P 'ambient-whale'
$awLatest = @()
if (Test-Path "$AWD\renders_stageb\w1-neutral-three-quarter.jpg") {
  $awv = Img "$AWD\anim\whale-preview-0001-0780.mp4" 'whale/motion-preview.mp4' 'Motion prototype: surface and breathe, two swim loops, dive (Workbench preview, 26 s)' 'video'
  $awLatest = @($awv, (Img "$AWD\renders_stageb\w1-neutral-three-quarter.jpg" 'whale/b1.jpg' 'Stage B: neutral daylight' 'cycles'),
                (Img "$AWD\renders_stageb\w3-neutral-head.jpg" 'whale/b3-head.jpg' 'Stage B: the head (scars, lips, eye)' 'cycles'),
                (Img "$AWD\renders_stageb\w4-afternoon-surfacing.jpg" 'whale/b4-bay.jpg' 'Stage B: surfacing in the bay, late afternoon' 'cycles'),
                (Img "$AWD\renders_stageb\w5-lods-side.jpg" 'whale/b5-lods.jpg' 'LOD0, LOD1, LOD2' 'cycles'),
                (Img "$AWD\anim\sheet-dive.png" 'whale/sheet-dive.png' 'Dive, ten frames' 'anim'))
}
$fa = @(A 'whale' 'Living sperm whale (ambient)' $(if ($awLatest.Count) { 'material' } else { 'approved' }) @{ sub = 'The whale swimming in the bay (not the figurehead).'; latestNote = $(if ($awLatest.Count) { 'Stronger swim, water effects, one synced whale per match (Q22)' } else { 'Geometry approved, 1.5x' }); pack = $(if ($awLatest.Count) { 'Q22' } else { 'Geometry review PDF' })
  statusText = $(if ($awLatest.Count) { 'Geometry approved (4 Dec) at 1.5x. Q17 (5 Dec): natural grey skin baked into one texture set (mottled, paler belly, wrinkled skin behind the head, a few pale scars on the head, cream lips, wet roughness); gameplay LODs 4,820 / 1,500 / 599; a 10-bone rig with three actions (swim loop, surface and breathe with the spout at frame 120, dive) as FBX. Q21 (6 Dec), as directed (the uploaded clips plus a light client controller): WhaleBrain moves the whale along a route, changes clips, surfaces at random (30-75 s under water) and fires the spout 4 s into the Surface clip; 7 offline tests. The route runs about 380 studs out, clear of every ring, berth and lane, through the open sea at the bottom of each start view. Q22 (6 Dec): the swim stroke 1.3x stronger, the dive''s hump rounder and the flukes lifted higher (clips re-exported, the loop closes cleanly). Water effects (WhaleFx): the spout in two puffs of mist, a foam ring as it surfaces and dives, a soft wake while it is up, a splash as the flukes go down; at most 150 particles, half on phones. One whale per match: every client builds it from the match seed and the match time, so late joiners and reconnects see the same whale; the step no longer depends on the frame rate. 13 offline tests. Not run in Studio (the clips and textures need the owner''s upload). Decorative only.' } else { 'Geometry approved (4 Dec) at 1.5x (10.2 studs on the board). Next: natural grey skin (tonal variation, restrained scarring, wet roughness, not plastic), a swim, surface, breathe, spout and dive prototype, and gameplay LODs. Decorative only.' })
  ref = @((Img (Join-Path $P 'ambient-whale\renders\7-reference-outline-side.jpg') 'whale/reference-outline.jpg' 'Side profile measured from a 16 m male scale chart (CC BY-SA)' 'clay'))
  latest = @($(if (Test-Path "$AWD\controller\route-on-board.jpg") { Img "$AWD\controller\route-on-board.jpg" 'whale/route-on-board.jpg' 'Q21: the whale''s route on board v5 (dashed), clear of rings, berths and lanes' 'diagram' }), (ImgIf "$AWD\fx\fx-textures-preview.jpg" 'whale/fx-textures.jpg' 'Q22: the four water effect textures (mist, foam, droplet, wake), white on sea blue' 'texture')) + $awLatest + @((Img (Join-Path $P 'ambient-whale\checkpoint-geometry.jpg') 'whale/checkpoint.jpg' 'Geometry checkpoint' 'clay' -Tall),
             (Img (Join-Path $P 'ambient-whale\renders\4-three-quarter-front.jpg') 'whale/three-quarter.jpg' 'Three-quarter' 'clay'),
             (Img (Join-Path $P 'ambient-whale\renders\6-head-close.jpg') 'whale/head.jpg' 'Head' 'clay'),
             (Img (Join-Path $P 'ambient-whale\renders_scale\scale-140-studs.jpg') 'whale/scale-140.jpg' 'Scale on the board, 140 studs' 'clay'))
  facts = @('4,820 triangles; 16.4 m long; spout, fluke and jaw attachments for animation later.', 'Size on the board: 1.5x (approved).')
  docs = @(PdfL 'Tidewright-geometry-review.pdf' 'Whale and figureheads geometry review (PDF)') })
foreach ($f in $fh) {
  $s = $fst[$f[0]]; $sb = Join-Path $PF "$($f[0])\renders_stageb"; $lat = @(); $fx = @()
  if (Test-Path "$sb\b1-neutral-three-quarter.jpg") {
    $lat += @((Img "$sb\b1-neutral-three-quarter.jpg" "figureheads/$($f[0])-b1.jpg" 'Stage B: neutral daylight' 'cycles'), (Img "$sb\b4-afternoon-on-the-bow.jpg" "figureheads/$($f[0])-b4.jpg" 'Stage B: on the approved ship, late afternoon' 'cycles'),
              (Img "$sb\b2-neutral-side.jpg" "figureheads/$($f[0])-b2.jpg" 'Stage B: side' 'cycles'), (Img "$sb\b6-lods-side.jpg" "figureheads/$($f[0])-b6.jpg" 'LOD0, LOD1, LOD2' 'cycles'))
    $sf = Get-Content (Join-Path $PF "$($f[0])\tex\$($f[0])-stageb-facts.json") | ConvertFrom-Json
    $fx += Fmt 'Gameplay LODs: LOD1 {0:N0}, LOD2 {1:N0} triangles. One texture set (albedo, normal, roughness, metalness) at 1024, a 512 copy for LOD1/LOD2; about {2} texels per metre.' $sf.lod1_triangles $sf.lod2_triangles $sf.atlas.texels_per_metre
  }
  if ($s[3]) { $lat += @((Img (Join-Path $PF "$($f[0])\$($s[3])\2-side.jpg") "figureheads/$($f[0])-corr-side.jpg" 'Corrected geometry (clay), side' 'clay'), (Img (Join-Path $PF "$($f[0])\$($s[3])\5-installed-close.jpg") "figureheads/$($f[0])-corr-installed.jpg" 'Corrected geometry on the bow (clay)' 'clay')) }
  if (Test-Path (Join-Path $PF "$($f[0])\$($s[3])\7-detail-front.jpg")) { $lat += @((Img (Join-Path $PF "$($f[0])\$($s[3])\7-detail-front.jpg") "figureheads/$($f[0])-detail.jpg" 'Close-up (clay): face, hand and lantern' 'clay')) }
  if (Test-Path (Join-Path $PF "$($f[0])\checkpoint-geometry-pass2.jpg")) { $lat += @((Img (Join-Path $PF "$($f[0])\checkpoint-geometry-pass2.jpg") "figureheads/$($f[0])-checkpoint-p2.jpg" 'Geometry checkpoint, pass 2 (5 Dec)' 'clay' -Tall)) }
  $lat += @((Img (Join-Path $PF "$($f[0])\checkpoint-geometry.jpg") "figureheads/$($f[0])-checkpoint.jpg" 'Geometry checkpoint (4 Dec review)' 'clay' -Tall))
  if (-not $s[3] -and -not $fx.Count) { $lat += @((Img (Join-Path $PF "$($f[0])\renders\3-three-quarter.jpg") "figureheads/$($f[0])-34.jpg" 'Three-quarter' 'clay'), (Img (Join-Path $PF "$($f[0])\renders\5-installed-close.jpg") "figureheads/$($f[0])-installed.jpg" 'On the bow' 'clay')) }
  $fa += A "fh-$($f[0])" "Figurehead: $($f[1])" $s[0] @{ statusText = $s[1]; latestNote = $s[2]; pack = $(if ($s[4]) { $s[4] } elseif ($fx.Count) { 'Q15' } else { 'Geometry review PDF' })
    ref = @((Ref "05_Figureheads\Model_Sheets\$($f[2])_four_views.png" 'Four-view sheet'), (Ref "05_Figureheads\Ship_Previews\$($f[2])_ship.png" 'On the ship'))
    latest = $lat
    facts = @("$(Fmt '{0:N0}' $f[3]) triangles at close-up; checked clear of the bowsprit and rigging on the approved ship.") + $fx }
}
$cats += [ordered]@{ id = 'figureheads'; title = 'Living whale and the six figureheads'; short = 'Whale & figureheads'
  intro = 'After the 4 Dec consolidated review: the living whale and the Plain Bow approved; The Gull and The Whale corrected; those three figureheads have their materials (Stage B) in review (Q15). The Sea Serpent and The Kraken are revised and Lady of the Lantern is sculpted in full (Q16, 5 Dec): geometry review before materials. All must read as hand-carved maritime sculptures, not smooth toys.'; assets = $fa }

# ---------------------------------------------------------------- lanterns
$la = @()
foreach ($l in @(@('brass', 'Brass Lantern', 'brass_lantern', 3844, 'aged brass, warm clear glass'), @('sea-green', 'Sea Green', 'sea_green_lantern', 4880, 'bronze with heavy verdigris, green glass'),
                 @('harbor-red', 'Harbor Red', 'harbor_red_lantern', 5428, 'tarnished copper with brass trim, red glass'), @('moonlight', 'Moonlight', 'moonlight_lantern', 4484, 'aged pewter (corrected 3 Dec), frosted pale-blue glass'),
                 @('storm', 'Storm Lantern', 'storm_lantern', 4292, 'dark storm iron, thick clear glass'))) {
  $rt = Join-Path $PL "$($l[0])\renders_textured"; $rb = Join-Path $PL "$($l[0])\renders_baked"; $r2 = Join-Path $PL "$($l[0])\renders_baked_v2"
  $bf = Get-Content (Join-Path $PL "$($l[0])\tex\$($l[0])-bake-facts.json") | ConvertFrom-Json
  $fix = @{ brass = 'Interior floor corrected (3 Dec): the blotches were in the material recipe itself (they show before any bake; the bake copied them). Rain streaks and standing-water verdigris now land only where the sky reaches, so the floor inside the glass reads as sheltered brass. Re-baked.'
            moonlight = 'Aged pewter (3 Dec): the v1 pewter read as clean steel. Now darker and warmer, soft tarnish clouds on the thin bars, slightly dulled metal, dark oxide in the joints, a faint bloom on the open tops; no rust or pitting. Re-baked.' }[$l[0]]
  if ($fix) {        # corrected and re-baked: previous = the v1 bake, latest = the v2 bake, same cameras and light
    $prv = @((Img "$rb\t1-front.jpg" "lanterns/$($l[0])-baked-front.jpg" 'Baked v1, neutral light' 'baked' -Tall), (Img "$rb\t3-detail.jpg" "lanterns/$($l[0])-baked-detail.jpg" 'Baked v1, close-up' 'baked'),
             (Img "$rb\t4-installed-afternoon.jpg" "lanterns/$($l[0])-baked-afternoon.jpg" 'Baked v1, on the ship, late afternoon' 'baked'),
             (Img (Join-Path $PL "$($l[0])\tex\$($l[0])-maps-v1.jpg") "lanterns/$($l[0])-maps-v1.jpg" 'The v1 maps (1024)' 'texture'),
             (Img (Join-Path $PL "$($l[0])\renders\3-three-quarter.jpg") "lanterns/$($l[0])-clay.jpg" 'Approved geometry (clay)' 'clay'))
    $lat = @((Img "$r2\t1-front.jpg" "lanterns/$($l[0])-baked2-front.jpg" 'Baked v2 (corrected), same camera and light' 'baked' -Tall), (Img "$r2\t3-detail.jpg" "lanterns/$($l[0])-baked2-detail.jpg" 'Baked v2, close-up' 'baked'),
             (Img "$r2\t4-installed-afternoon.jpg" "lanterns/$($l[0])-baked2-afternoon.jpg" 'Baked v2, on the ship, late afternoon' 'baked'),
             (Img (Join-Path $PL "$($l[0])\tex\$($l[0])-maps.jpg") "lanterns/$($l[0])-maps.jpg" 'The four v2 maps (1024)' 'texture'))
    if ($l[0] -eq 'brass') { $lat += Img (Join-Path $P 'review_sheets\Q9-08-brass-floor-cause.jpg') 'lanterns/brass-floor-cause.jpg' 'Where the blotches came from: material v1, baked v1, baked v2' 'sheet' }
    $note = 'Corrected material, re-baked (provisional)'
  } else {
    $prv = @((Img "$rt\t1-front.jpg" "lanterns/$($l[0])-front.jpg" 'Reviewed materials, neutral light' 'cycles' -Tall), (Img "$rt\t3-detail.jpg" "lanterns/$($l[0])-detail.jpg" 'Close-up: tarnish and oxidation' 'cycles'),
             (Img "$rt\t4-installed-afternoon.jpg" "lanterns/$($l[0])-afternoon.jpg" 'On the ship, late afternoon' 'cycles'))
    if (Test-Path "$rt\t5-installed-dusk.jpg") { $prv += Img "$rt\t5-installed-dusk.jpg" "lanterns/$($l[0])-dusk.jpg" 'At dusk, lit' 'cycles' }
    $prv += Img (Join-Path $PL "$($l[0])\renders\3-three-quarter.jpg") "lanterns/$($l[0])-clay.jpg" 'Approved geometry (clay)' 'clay'
    $lat = @((Img "$rb\t1-front.jpg" "lanterns/$($l[0])-baked-front.jpg" 'Baked game textures, same camera and light' 'baked' -Tall),
             (Img "$rb\t4-installed-afternoon.jpg" "lanterns/$($l[0])-baked-afternoon.jpg" 'Baked, on the ship, late afternoon' 'baked'),
             (Img (Join-Path $PL "$($l[0])\tex\$($l[0])-maps.jpg") "lanterns/$($l[0])-maps.jpg" 'The four baked maps (1024)' 'texture'))
    $note = 'Baked game textures (provisional)'
  }
  $facts = @("Material: $($l[4]).", "LOD0 $(Fmt '{0:N0}' $l[3]) / LOD1 1,400 / LOD2 about 240 triangles (shop / harbor and match / board); the bake did not change the geometry.",
             (Fmt 'Game texture set (provisional): colour, normal, roughness and metalness at 1024 for LOD0 ({0} texels per metre) and a 512 copy for LOD1 ({1}); {2:N0}% of the square used. The bracket keeps the ship''s iron tiling set; the glass needs no texture.' $bf.atlas.texels_per_metre $bf.atlas.texels_per_metre_small $bf.atlas.fill_pct))
  if ($fix) { $facts = @($fix) + $facts }
  $la += A "lan-$($l[0])" $l[1] 'provisional' @{ statusText = 'PROVISIONAL MATERIAL REVIEW ASSET. Geometry and the 1.3x size are approved and unchanged. The baked game textures are made from the provisional materials and wait for the material review.'
    latestNote = $note; pack = 'Q9'
    ref = @((Ref "06_Lanterns\Model_Sheets\$($l[2])_views.png" 'Model sheet'), (Ref "06_Lanterns\Ship_Previews\$($l[2])_ship.png" 'On the ship'))
    prev = $prv; latest = $lat; facts = $facts
    docs = @((PdfL 'Tidewright-Q9-baked-lantern-textures.pdf' 'Q9 PDF: baked textures'), (PdfL 'Tidewright-Q1-textured-lanterns.pdf' 'Q1 PDF: materials')) }
}
$tw = Join-Path $PL 'twin'
$la += A 'lan-twin' 'Twin Lanterns' 'revised' @{ statusText = 'The bracket was revised (v1 read as a plain rod): back at geometry review (still open; the evidence is Q1-06 and Q1-07, repeated in the Q22 appendix). Q22 (6 Dec): the v2 bracket baked into its game textures (1024 + 512, 285 texels per metre) with LOD1 3,000 on the same maps (LOD2 402); the same cameras before and after the bake match.'; latestNote = 'v2 with baked game textures (Q22)'; pack = 'Q22'
  ref = @((Ref '06_Lanterns\Model_Sheets\twin_lanterns_views.png' 'Model sheet'), (Ref '06_Lanterns\Ship_Previews\twin_lanterns_ship.png' 'On the ship'))
  prev = @((Img (Join-Path $PL 'twin-v1\renders\1-front.jpg') 'lanterns/twin-v1-front.jpg' 'v1: a straight bar' 'clay'), (Img (Join-Path $PL 'twin-v1\renders\5-installed-close.jpg') 'lanterns/twin-v1-ship.jpg' 'v1 on the ship' 'clay'))
  latest = @((Img "$tw\renders_baked\t1-front.jpg" 'lanterns/twin-front-baked.jpg' 'v2 with its baked game textures (Q22)' 'baked'), (Img "$tw\renders_baked\t4-installed-afternoon.jpg" 'lanterns/twin-afternoon-baked.jpg' 'Baked, on the ship, late afternoon (Q22)' 'baked'),
             (Img "$tw\renders_textured\t5-installed-dusk.jpg" 'lanterns/twin-dusk.jpg' 'v2 at dusk' 'cycles'), (Img "$tw\renders\5-installed-close.jpg" 'lanterns/twin-v2-clay.jpg' 'v2 geometry (clay)' 'clay'))
  facts = @('Backplate on the taffrail, strap plate bolted to the transom, swan-neck arms with crooks, curved braces, scrolls; lanterns stay at the quarters.', 'LOD0 11,344 / LOD1 3,000 / LOD2 about 400 triangles; CLEAR on the ship (only the saddle sits on the rail).') }
$cats += [ordered]@{ id = 'lanterns'; title = 'Lanterns'; short = 'Lanterns'; assets = $la }

# ---------------------------------------------------------------- banners
$ba = @()
foreach ($b in @(@('anchor', 'Anchor', 'anchor', 'placed emblem'), @('compass-rose', 'Compass Rose', 'compass', 'placed emblem'), @('crossed-oars', 'Crossed Oars', 'crossed_oars', 'whole design over the cloth'),
                 @('gull-and-wave', 'Gull and Wave', 'gull_wave', 'whole design over the cloth'), @('lighthouse', 'Lighthouse', 'lighthouse', 'placed emblem'), @('plain-pennant', 'Plain Pennant', 'plain_pennant', 'canvas'))) {
  $fj = Get-Content (Join-Path $PB "$($b[0])\anim-facts.json") | ConvertFrom-Json
  $f1 = Get-Content (Join-Path $PB "$($b[0])\anim-facts-v1.json") | ConvertFrom-Json
  $pat = if ($b[0] -eq 'plain-pennant') { 'plain_pennant_pattern.png' } else { "$($b[2])_banner_pattern.png" }
  $shp = if ($b[0] -eq 'plain-pennant') { 'plain_pennant_ship.png' } else { "$($b[2])_banner_ship.png" }
  # v2 (3 Dec): own wind per banner, less stretch, canvas without mirror seams, and the cloth now really carries the
  # baked maps (v1 files kept the bake's source material, so v1 previews showed the art-pack picture, not the bake)
  $lat = @((Img (Join-Path $PB "$($b[0])\anim\wind_0000-0119.mp4") "banners/$($b[0])-wind-loop-v2.mp4" 'v2 wind loop on the baked game texture (two loops of 2 s)' 'video'),
           (Img (Join-Path $PB "$($b[0])\anim\f15.jpg") "banners/$($b[0])-f15-v2.jpg" 'v2 frame 15, baked game texture' 'anim'),
           (Img (Join-Path $PB "$($b[0])\tex\$($b[0])_cloth_albedo.png") "banners/$($b[0])-albedo-v2.png" 'v2 baked colour map 1024 x 512' 'texture'))
  $lat[0].poster = "banners/$($b[0])-f15-v2.jpg"   # still frame shown before the video plays
  # v3 (4 Dec, Q14): three wind states (Calm 3 s, Breeze = v2, Fresh 1.5 s), stretch <= 3%, FBX + wind numbers exported
  $v3 = @((Img (Join-Path $PB "$($b[0])\anim_v3\fresh-sheet.jpg") "banners/$($b[0])-v3-fresh.jpg" 'v3 Fresh (at sea, 1.5 s loop): one loop in 8 frames' 'anim'),
          (Img (Join-Path $PB "$($b[0])\anim_v3\calm-sheet.jpg") "banners/$($b[0])-v3-calm.jpg" 'v3 Calm (moored, 3 s loop)' 'anim'),
          (Img (Join-Path $PB "$($b[0])\anim_v3\fresh-top.jpg") "banners/$($b[0])-v3-fresh-top.jpg" 'v3 Fresh from straight above: the wave travelling to the fly end' 'anim'))
  $mp = Join-Path $PB "$($b[0])\anim_v3\fresh_0000-0089.mp4"
  if (Test-Path $mp) { $vv = Img $mp "banners/$($b[0])-v3-fresh.mp4" 'v3 Fresh, two loops' 'video'; $vv.poster = "banners/$($b[0])-v3-fresh.jpg"; $v3 = @($vv) + $v3 }
  $lat = $v3 + $lat
  if ($b[0] -eq 'anchor' -and (Test-Path (Join-Path $PB 'anchor\wind_script\calm-before-after.jpg'))) { $lat = @((Img (Join-Path $PB 'anchor\wind_script\calm-before-after.jpg') 'banners/anchor-calm-drape.jpg' 'Q21 script wind: Calm before (top) and with the sag (below), from the side' 'anim')) + $lat }
  if ($b[0] -eq 'anchor') { $lat += @((Img (Join-Path $PB 'anchor\stills_textured_v2\s1-cloth-neutral.jpg') 'banners/anchor-cloth-v2.jpg' 'v2 fabric close-up (baked game material)' 'cycles'),
                                      (Img (Join-Path $PB 'anchor\stills_textured_v2\s2-masthead-afternoon.jpg') 'banners/anchor-masthead-v2.jpg' 'v2 on the main truck, late afternoon' 'cycles')) }
  $prv = @((Img (Join-Path $PB "$($b[0])\anim_v1\wind_0000-0119.mp4") "banners/$($b[0])-wind-loop.mp4" 'v1 wind loop (one wave for all six; showed the art-pack picture, not the bake)' 'video'),
           (Img (Join-Path $PB "$($b[0])\anim_v1\f15.jpg") "banners/$($b[0])-f15.jpg" 'v1 frame 15' 'anim'),
           (Img (Join-Path $PB "$($b[0])\renders\3-three-quarter.jpg") "banners/$($b[0])-clay.jpg" 'Approved geometry (clay)' 'clay'))
  $prv[0].poster = "banners/$($b[0])-f15.jpg"
  $ba += A "ban-$($b[0])" "Banner: $($b[1])" 'material' @{ statusText = 'Geometry and main-truck mounting approved; the three wind states (Calm, Breeze, Fresh) and the script-driven approach approved (4 Dec). Q21 (6 Dec): the script-driven wind prototype (development-only, banners/wind-script): the formula reproduces the approved clips on every bone (within 0.00025 rad); continuous phase and 1.5 s smooth wind changes; distance detail and cleanup; 8 offline tests. A little more drape in Calm, as a sag of 3% of the cloth length (2% on the gull-and-wave), keeping stretch at 2.1-2.4%. The Roblox adapter is not run yet (needs Studio). Final materials: latest evidence in Q2. Not imported into Studio.'; latestNote = 'Script wind prototype, Calm drape (Q21)'; pack = 'Q21'
    ref = @((Ref "07_Banners\Flat_Patterns\$pat" 'Flat pattern (exact artwork)'), (Ref "07_Banners\Ship_Previews\$shp" 'On the ship'))
    prev = $prv
    latest = $lat
    facts = @("Artwork: $($b[3]); original pixels kept.",
              (Fmt 'Wind rig v2: 7 bones (hoist bone fixed), 60 frames at 30 fps, this banner''s own wave (wave lag {4} rad per bone); largest edge stretch {0}% (v1 {5}%), squash {1}% (v1 {6}%); hoist movement {2} m; fly-end swing {3} m.' $fj.max_stretch_pct $fj.max_squash_pct $fj.hoist_max_move_m $fj.tip_swing_m $fj.wind.lag $f1.max_stretch_pct $f1.max_squash_pct),
              '1,568 triangles; baked colour 1024 x 512, roughness and normal 512 x 256.') }
}
$cats += [ordered]@{ id = 'banners'; title = 'Banners: textures and wind animation'; short = 'Banners'
  intro = 'The videos are Blender animation previews (Workbench, textured): the real skinned rig playing its loop, not still poses. v2 (3 Dec) shows the baked game texture; the v1 previews showed the art-pack picture through the bake''s source material, which put the placed emblems too large and too far out.'; assets = $ba }

# ---------------------------------------------------------------- harbor buildings and canopy
$HT = Join-Path $PH 'harbor-house\renders_textured'
$HT2 = Join-Path $PH 'harbor-house\renders_textured_v2'
$hl = Get-Content (Join-Path $PH 'harbor-house\harbor-house-lods.json') | ConvertFrom-Json
# v2 (3 Dec): rubble walls, chalky paint with grain and bare wood, windows with rooms; window joinery fix (no coplanar bars)
$HB = Join-Path $PH 'harbor-house\renders_baked'
$ha = @(A 'house-benchmark' 'Benchmark harbor house' 'approved' @{ statusText = 'Geometry, materials (Q3), LODs and the export approach (Q10) approved. Shared baked texture architecture approved (Q12 review); the faint checker in the wall tiles fixed (Q13). Not in Roblox yet.'; latestNote = 'Wall-tile checker fixed (Q13)'; pack = 'Q13'
  ref = @((Ref '02_Spawn_Harbor\spawn_harbor_eye_level.png' 'Eye-level concept'))
  prev = @((Img "$HT\m3-afternoon-three-quarter.jpg" 'harbor/house-afternoon.jpg' 'v1 late afternoon (coursed blocks read as ashlar)' 'cycles'), (Img "$HT\m2-neutral-door-detail.jpg" 'harbor/house-door.jpg' 'v1 door and wall close-up' 'cycles'),
           (Img "$HT\m1-neutral-three-quarter.jpg" 'harbor/house-neutral.jpg' 'v1 neutral daylight' 'cycles'), (Img (Join-Path $PH 'harbor-house\renders\3-three-quarter.jpg') 'harbor/house-clay.jpg' 'Approved geometry (clay)' 'clay'),
           (Img (Join-Path $PH 'harbor-house\renders_textured_v2\before-stone-v2\m2-neutral-door-detail.jpg') 'harbor/house-v2-door-before-stone.jpg' 'v2 before the dressed-stone fix (same camera)' 'cycles'))
  latest = @((Img (Join-Path $PH 'harbor-house\renders_baked_q13\m4-afternoon-street.jpg') 'harbor/house-q13-street.jpg' 'Q13 maps (checker fixed): street distance' 'baked'), (Img (Join-Path $PH 'harbor-house\renders_baked_q13\m2-neutral-door-detail.jpg') 'harbor/house-q13-door.jpg' 'Q13 maps: close range' 'baked'),
             (Img (Join-Path $PH 'townhouse-wide\renders_baked_q13\m3-afternoon-three-quarter.jpg') 'harbor/wide-q13-34.jpg' 'Q13 maps on the limewash townhouse' 'baked'),
             (Img "$HB\m3-afternoon-three-quarter.jpg" 'harbor/house-baked-afternoon.jpg' 'Baked game textures (Q12): late afternoon' 'baked'), (Img "$HB\m2-neutral-door-detail.jpg" 'harbor/house-baked-door.jpg' 'Baked: door and wall (compare the v2 close-up below)' 'baked'),
             (Img "$HB\m6-neutral-window.jpg" 'harbor/house-baked-window.jpg' 'Baked: window, shutters, curtains' 'baked'),
             (Img "$HT2\m3-afternoon-three-quarter.jpg" 'harbor/house-v2-afternoon.jpg' 'v2 late afternoon (intended light)' 'cycles'), (Img "$HT2\m2-neutral-door-detail.jpg" 'harbor/house-v2-door.jpg' 'v2 door and rubble wall close-up' 'cycles'),
             (Img "$HT2\m6-neutral-window.jpg" 'harbor/house-v2-window.jpg' 'v2 window: room and curtains behind old glass, bars set back' 'cycles'), (Img "$HT2\m1-neutral-three-quarter.jpg" 'harbor/house-v2-neutral.jpg' 'v2 neutral daylight' 'cycles'),
             (Img "$HT2\m4-afternoon-street.jpg" 'harbor/house-v2-street.jpg' 'v2 street level' 'cycles'), (Img "$HT2\m0-material-library-3.jpg" 'harbor/matlib-3.jpg' 'Library v2 beside v1 (pairs: v1 left, v2 right)' 'cycles'),
             (Img "$HT\m0-material-library-1.jpg" 'harbor/matlib-1.jpg' 'Library: masonry, paving, timber (unchanged recipes)' 'cycles'), (Img "$HT\m0-material-library-2.jpg" 'harbor/matlib-2.jpg' 'Library: paint v1, cloth, rope, metals, glass' 'cycles'))
  facts = @('5,432 triangles. Shape unchanged; window joinery cleaned on 3 Dec: the bars sit 4-7 mm back from the frame and no two pieces share a face plane (black squares at every joint before; only window-frame triangles moved, proved by a geometry fingerprint).',
            'v2 walls: random coastal rubble (split field stones bedded wider than tall, a few pinning stones in wide gaps, recessed darker lime mortar) instead of coursed blocks. v2 paint: chalky, grain showing through, hairline cracks, bigger chips to silvered wood low down. v2 windows: a dim room, some with curtains.',
            '3 Dec evening: dressed stone v2 (mineral, pitted, worn edges, no more wood-grain stripes), larger footing stones on the plinth, mortar without shards; all at full quality (Q3-11). Still v1: structural timber, iron, brass, cobbles.',
            (Fmt 'LOD1 {0:N0} triangles (tagged close-up detail and hidden faces dropped, plants as one small shell each, same UVs). Hidden construction faces corrected (sill and jamb-stone tails into the wall); the export check finds no visible same-plane overlaps (Q10).' $hl.lod1))
  docs = @((PdfL 'Tidewright-Q3-harbor-material-benchmark.pdf' 'Q3 PDF'), (PdfL 'Tidewright-Q10-building-lods.pdf' 'Q10 PDF (LODs)')) })
$bpal = @{ 'townhouse-narrow' = 'green shutters, red door'; 'townhouse-wide' = 'red shutters, blue door, limewash'; 'fisherman-cottage' = 'cream shutters, brown door, limewash'; 'lighthouse' = 'blue shutters, green door' }
foreach ($b in @(@('townhouse-narrow', 'Narrow townhouse'), @('townhouse-wide', 'Wide townhouse'), @('fisherman-cottage', 'Fisherman''s cottage'), @('lighthouse', 'Lighthouse'))) {
  $fb = Get-Content (Join-Path $PH "$($b[0])\$($b[0])-facts.json") | ConvertFrom-Json; $fl = Get-Content (Join-Path $PH "$($b[0])\$($b[0])-lods.json") | ConvertFrom-Json
  $washed = @('townhouse-wide', 'fisherman-cottage') -contains $b[0]
  $st = if ($washed) { 'Geometry approved. Materials library v2 (provisional), re-rendered at full quality on 3 Dec with the corrected limewash (over stone and mortar, worn in patches), dressed stone v2 and the footing.' } else { 'Geometry approved. Materials library v2 (provisional), re-rendered at full quality on 3 Dec (dressed stone v2, footing, its own stone and roof shade): they follow the benchmark and wait for its material review.' }
  $ha += A "bld-$($b[0])" $b[1] 'material' @{ statusText = $st; latestNote = $(if ($washed) { 'Materials v2, limewash fixed (full quality)' } else { 'Materials v2 (provisional, full quality)' }); pack = 'Q3'
    prev = @((Img (Join-Path $PH "$($b[0])\renders\3-three-quarter.jpg") "harbor/$($b[0])-clay.jpg" 'Approved geometry (clay)' 'clay'))
    latest = @((Img (Join-Path $PH "$($b[0])\renders_textured\m3-afternoon-three-quarter.jpg") "harbor/$($b[0])-v2-afternoon.jpg" 'Late afternoon, library v2' 'cycles'), (Img (Join-Path $PH "$($b[0])\renders_textured\m1-neutral-three-quarter.jpg") "harbor/$($b[0])-v2-neutral.jpg" 'Neutral daylight' 'cycles')) + $(if ($washed) { @((Img (Join-Path $PH "$($b[0])\renders_textured\crop-wash-front.jpg") "harbor/$($b[0])-wash-crop.jpg" 'Limewash, 2x crop of the full-quality render' 'cycles')) } else { @() })
    facts = @((Fmt '{0:N0} triangles, LOD1 {1:N0}. Shape unchanged; hidden construction faces corrected as on the benchmark (Q10).' $fb.triangles $fl.lod1), "Palette: $($bpal[$b[0]]); rubble walls, slate, painted wood v2, windows with rooms.") }
}
foreach ($b in @(@('merchant-house', 'Merchant house', 'Pediment, balcony, terrace, banded ground floor, gable windows.'), @('tavern', 'Tavern', 'Veranda with benches and lanterns, bow window, big corner sign.'),
                 @('chandler-shop', 'Chandler''s shop', 'Shopfront with goods, awning under the fascia, ship''s wheel, anchor, oars. Its stall (the shop''s interaction point) is not moved.'),
                 @('warehouse', 'Warehouse', 'Three loading doors under a hoist, loading dock with crane, cargo, cart doors on the long side.'))) {
  $fv1 = Get-Content (Join-Path $PH "$($b[0])\$($b[0])-facts.json") | ConvertFrom-Json; $fv2 = Get-Content (Join-Path $PH "$($b[0])-v2\$($b[0])-v2-facts.json") | ConvertFrom-Json
  $lt = @{ 'merchant-house' = @(17956, 14950); 'tavern' = @(12984, 10133); 'chandler-shop' = @(15436, 12798); 'warehouse' = @(17508, 12831) }[$b[0]]
  $ha += A "lm-$($b[0])" "$($b[1]) (revised)" 'material' @{ statusText = 'Final geometry approved (4 Dec). Q15 (5 Dec): final materials on the approved shared Q13 baked sets (plus shared PAINTED, GLASS, CANVAS and COBBLES sets for pieces bigger than the house atlases) and LOD1. In review. Not in Roblox yet.'; latestNote = 'Final materials and LOD1 (Q15)'; pack = 'Q15'
    ref = @((Ref '02_Spawn_Harbor\spawn_harbor_eye_level.png' 'Eye-level concept'))
    prev = @((Img (Join-Path $PH "$($b[0])-v2\renders_q12\3-three-quarter.jpg") "harbor/$($b[0])-q12.jpg" 'Approved final geometry (clay)' 'clay'), (Img (Join-Path $PH "$($b[0])\renders\3-three-quarter.jpg") "harbor/$($b[0])-v1.jpg" 'Before (overnight)' 'clay'))
    latest = @((Img (Join-Path $PH "$($b[0])-v2\renders_baked\m3-afternoon-three-quarter.jpg") "harbor/$($b[0])-q15-afternoon.jpg" 'Final materials, late afternoon' 'baked'), (Img (Join-Path $PH "$($b[0])-v2\renders_baked\m1-neutral-three-quarter.jpg") "harbor/$($b[0])-q15-neutral.jpg" 'Neutral daylight' 'baked'),
               (Img (Join-Path $PH "$($b[0])-v2\renders_baked\m4-afternoon-street.jpg") "harbor/$($b[0])-q15-street.jpg" 'Street level' 'baked'), (Img (Join-Path $PH "$($b[0])-v2\renders_lods\l1-close.jpg") "harbor/$($b[0])-q15-lod1.jpg" 'LOD1 (flat colours, geometry check)' 'clay'))
    facts = @($b[2], (Fmt 'Triangles: LOD0 {0:N0}, LOD1 {1:N0} (tagged small detail removed).' $lt[0] $lt[1])) }
}
$C = Join-Path $PH 'canopy-v2\renders'
$ha += A 'canopy' 'Captains'' meeting canopy (revised)' 'revised' @{ statusText = 'Revised after review (a flat rectangular shelter): geometry review. Table, chairs and the six named seats unchanged.'; latestNote = 'v2 draped canvas'; pack = 'Q5'
  ref = @((Ref '02_Spawn_Harbor\spawn_harbor_prop_reference.png' 'Frame awning (prop sheet)'))
  prev = @((Img "$C\v1-1-entrance.jpg" 'harbor/canopy-v1.jpg' 'v1' 'clay'))
  latest = @((Img "$C\v2-1-entrance.jpg" 'harbor/canopy-v2-entrance.jpg' 'v2 from the plaza' 'clay'), (Img "$C\v2-4-three-quarter.jpg" 'harbor/canopy-v2-34.jpg' 'Three-quarter' 'clay'),
             (Img "$C\v2-6-seated.jpg" 'harbor/canopy-v2-seated.jpg' 'Seated player''s camera' 'clay'), (Img "$C\v2-2-player-height.jpg" 'harbor/canopy-v2-eye.jpg' 'Player eye height' 'clay'))
  facts = @('Hem at 2.82 m (8 studs) so a seated player''s follow camera sees the table; lowest point over the walkway 2.27 m.', 'Triangles 8,882 (v1 1,762). To check in Studio: Roblox''s camera against the canvas.') }
$cats += [ordered]@{ id = 'harbor'; title = 'Harbor buildings and the meeting canopy'; short = 'Harbor'; assets = $ha }

# ---------------------------------------------------------------- layouts
$RA = Join-Path $PH 'composed\A\renders'; $RB = Join-Path $PH 'composed\B\renders'; $RBM = Join-Path $PH 'composed\B\renders_materials'; $RBV = Join-Path $PH 'composed\B\renders_v2'; $RBVP = Join-Path $PH 'composed\B\renders_v2_preview'
$lo = @((A 'layout-old' 'Overnight assembly (superseded)' 'proposal' @{ statusText = 'The true-scale overnight plan: a straight row on a rectangle. Replaced by A and B.'; latestNote = 'Superseded'; pack = 'P4'
    ref = @((Ref '02_Spawn_Harbor\spawn_harbor_overhead_layout.png' 'Harbor plan concept'))
    latest = @((Img (Join-Path $PH 'assembled\renders\03-from-the-sea.jpg') 'layouts/overnight-sea.jpg' 'From the sea' 'clay'), (Img (Join-Path $PH 'assembled\renders\01-overhead.jpg') 'layouts/overnight-plan.jpg' 'Plan' 'clay')) }),
      (A 'layout-a' 'Harbor layout A: refined true scale' 'proposal' @{ statusText = 'Proposal only: live spawn, markers and interaction points are untouched.'; latestNote = '179 x 70 studs'; pack = 'Q6'
    ref = @((Ref '02_Spawn_Harbor\spawn_harbor_overhead_layout.png' 'Harbor plan concept'))
    latest = @((Img "$RA\c04-from-the-sea.jpg" 'layouts/a-sea.jpg' 'From the sea' 'clay'), (Img "$RA\c01-plan-walks.jpg" 'layouts/a-plan.jpg' 'Plan with walks' 'clay'), (Img "$RA\c05-elevated.jpg" 'layouts/a-elevated.jpg' 'Elevated' 'clay'),
               (Img "$RA\c02-spawn-camera-20studs.jpg" 'layouts/a-spawn20.jpg' 'Spawn camera, 20 studs' 'clay'), (Img "$RA\c06-captains-area.jpg" 'layouts/a-captains.jpg' 'Captains'' area' 'clay'))
    facts = @('Quay about 179 x 70 studs. Walks from the spawn: table 27.6, Chandler''s stall 26.0, fish stall 46.3 studs.') }),
      (A 'layout-b' 'Harbor layout B: the spawn harbor (approved)' 'approved' @{ statusText = 'Approved as the spawn harbor composition (Q11). Not Roblox integration: memory, performance, collision and navigation still to verify in Studio. The live spawn is untouched.'; latestNote = 'Q14: the three vegetation corrections'; pack = 'Q14'
    ref = @((Ref '02_Spawn_Harbor\spawn_harbor_eye_level.png' 'Eye-level concept'))
    prev = @((Img (Join-Path $AP '00_Original_References\spawn_island_now.png') 'ref/roblox_spawn_island_now.jpg' 'Today''s harbor in Roblox' 'roblox'))
    latest = @((Img (Join-Path $PH 'composed\B\renders_v4\l2-afternoon-from-the-sea.jpg') 'layouts/b-v4-sea.jpg' 'Q14: pine crowns and the rock bank corrected, from the sea' 'cycles'), (Img (Join-Path $PH 'composed\B\renders_v4\l1-afternoon-street.jpg') 'layouts/b-v4-street.jpg' 'Q14: the street (pine pads behind the roofs, the planter pine as needle tufts)' 'cycles'),
               (Img (Join-Path $PH 'composed\B\renders_v4\crops\rock.jpg') 'layouts/b-v4-rock.jpg' 'The rock behind the lighthouse: Q12, Q13, Q14' 'cycles'), (Img (Join-Path $PH 'composed\B\renders_v4\crops\corner.jpg') 'layouts/b-v4-corner.jpg' 'The planter pine in the corner: Q13, Q14' 'cycles'),
               (Img (Join-Path $PH 'composed\B\renders_v3\l1-afternoon-street.jpg') 'layouts/b-v3-street.jpg' 'Q13: the optimised ground group (vegetation prototype) and the tile fix: the street' 'cycles'), (Img (Join-Path $PH 'composed\B\renders_v3\l2-afternoon-from-the-sea.jpg') 'layouts/b-v3-sea.jpg' 'Q13: from the sea' 'cycles'),
               (Img "$RBV\l1-afternoon-street.jpg" 'layouts/b-v2-street.jpg' 'v2 (Q12): baked buildings, the street from the spawn' 'cycles'), (Img "$RBV\l2-afternoon-from-the-sea.jpg" 'layouts/b-v2-sea.jpg' 'v2: water, foam, the ship in its own materials, sky' 'cycles'),
               (Img "$RBVP\l3-afternoon-elevated.jpg" 'layouts/b-v2-elevated.jpg' 'v2 from above: PREVIEW (the full render was stopped by the memory guard)' 'cycles'), (Img "$RBVP\l4-afternoon-hillside.jpg" 'layouts/b-v2-hillside.jpg' 'v2 hill up close, PREVIEW: a known weakness (needle tufts read as flat leaves at arm''s length)' 'cycles'),
               (Img "$RBM\l1-afternoon-street.jpg" 'layouts/b-mat-street.jpg' 'With materials (look-dev, Q11): the street from the spawn' 'cycles'), (Img "$RBM\l2-afternoon-from-the-sea.jpg" 'layouts/b-mat-sea.jpg' 'With materials: from the sea' 'cycles'), (Img "$RBM\l3-afternoon-elevated.jpg" 'layouts/b-mat-elevated.jpg' 'With materials: from above' 'cycles'),
               (Img "$RB\c04-from-the-sea.jpg" 'layouts/b-sea.jpg' 'From the sea' 'clay'), (Img "$RB\c01-plan-walks.jpg" 'layouts/b-plan.jpg' 'Plan with walks' 'clay'), (Img "$RB\c05-elevated.jpg" 'layouts/b-elevated.jpg' 'Elevated' 'clay'),
               (Img "$RB\c02-spawn-camera-17studs.jpg" 'layouts/b-spawn17.jpg' 'Spawn camera, 17 studs' 'clay'), (Img "$RB\c02-spawn-camera-20studs.jpg" 'layouts/b-spawn20.jpg' 'Spawn camera, 20 studs' 'clay'),
               (Img "$RB\c06-captains-area.jpg" 'layouts/b-captains.jpg' 'Captains'' area' 'clay'), (Img "$RB\c07-chandler-corner.jpg" 'layouts/b-chandler.jpg' 'Chandler''s corner' 'clay'),
               (Img "$RB\c08-ship-berth.jpg" 'layouts/b-berth.jpg' 'Ship berth' 'clay'), (Img "$RB\c09-lighthouse-view.jpg" 'layouts/b-lighthouse.jpg' 'Lighthouse' 'clay'))
    facts = @('Quay about 141 x 56 studs. Walks from the spawn: table 22.9, Chandler''s stall 19.3, fish stall 44.0 studs.', 'Tighter places, the lighthouse close as a landmark, the hill and the merchant house closing the view.') }))
$cats += [ordered]@{ id = 'layouts'; title = 'Harbor layouts A and B (proposals)'; short = 'Layouts'; assets = $lo }

# ---------------------------------------------------------------- islands and board
$BR = Join-Path $PI 'benchmarks\renders'; $OB = Join-Path $PI 'board\renders'; $VB = Join-Path $PI 'board\renders_v2'
$ia = @()
$V3B = Join-Path $PI 'board\renders_v3'
$K4R = Join-Path $PI 'kit_v4\renders'
$k4 = Test-Path "$K4R\k01-lineup-300.jpg"
if ($k4) {
  $ia += A 'isl-kit4' 'Island environment kit v4 (four benchmarks)' 'revised' @{ statusText = 'Q18 (priority 5): four benchmark islands rebuilt as real landforms (a hill landscape cut by the coast, uneven cliffs, stepped ledges, inlets, beaches, stacks), towns on terraces with retaining walls, varied roofs, a bastioned fort, watchtower, lighthouse, windmill, beacon, piers and boats; the moodier sea. Geometry and look-dev review. Not on the board yet (that is priority 6).'; latestNote = 'Four distinct landforms, game camera checked'; pack = 'Q18'
    ref = @((Ref '08_Board\bay_overview_concept.png' 'Bay overview concept'))
    prev = @((Img "$V3B\03-mid-300.jpg" 'board/v3-300-before.jpg' 'Before: board v3 at 300 studs' 'cycles'))
    latest = @((Img "$K4R\k01-lineup-300.jpg" 'islands/k4-lineup-300.jpg' 'Kit v4 at the game camera, 300 studs' 'cycles'), (ImgIf "$K4R\k11-overhead.jpg" 'islands/k4-overhead.jpg' 'From above: inside the rings' 'cycles'),
               (ImgIf "$K4R\k12-board-lod-600.jpg" 'islands/k4-board-600.jpg' 'Board LODs, 600 studs' 'cycles'), (Img "$K4R\k02-home-140.jpg" 'islands/k4-home-140.jpg' 'Home harbor at 140 studs' 'cycles'), (Img "$K4R\k03-great-140.jpg" 'islands/k4-great-140.jpg' 'Great port at 140 studs' 'cycles')) }
}
$K6R = Join-Path $PI 'kit_v6\renders'; $B5R = Join-Path $PI 'board\renders_v5'; $K5P = Join-Path $PI 'kit_v5\preview'; $B4P = Join-Path $PI 'board\renders_v4_preview'
if (Test-Path "$K6R\n02-home-with-fort.jpg") {
  $ia += A 'isl-kit6' 'Forts only when built: fort sites on all four island kinds' 'revised' @{ statusText = 'Q20 (owner decision A, 6 Dec): no permanent fort or keep in any island''s base art; every island kind has a fort construction site (home: the north hill; great port: the NE hilltop; cove: the tip of the west arm; reef: the main rock, a sea fort). One fort architecture everywhere, sized to the island, on a foundation that follows the ground; the flag in the owner''s colour. The great port''s gun battery became a watchtower. Q22 (6 Dec), the one correction asked for: the reef fort''s foundation lower and lighter (the yard 0.85 m lower, 3.36 m to 2.51 m tall), leaning on the exposed rocks, which climb its foot as buttresses (the gate side clear). On the board the fort flag is twice its size at LOD2; at the 600-stud start view a fort is still only a coloured dot. Full renders.'; latestNote = 'Each island without and with a fort; the reef fort corrected (Q22)'; pack = 'Q22'
    ref = @((Ref '08_Board\bay_overview_concept.png' 'Bay overview concept'))
    prev = @((Img "$K5P\m07-great.jpg" 'islands/k5-great.jpg' 'Before: kit v5 great port with a permanent fort (Q19 preview)' 'cycles'))
    latest = @((Img "$K6R\n02-home-with-fort.jpg" 'islands/k6-home-fort.jpg' 'Home harbor with a fort built (140 studs, enlarged)' 'cycles'), (Img "$K6R\n04-great-with-fort.jpg" 'islands/k6-great-fort.jpg' 'Great port with a fort built' 'cycles'),
               (Img "$K6R\n06-cove-with-fort.jpg" 'islands/k6-cove-fort.jpg' 'Cove: a sea fort on the west arm' 'cycles'), (Img "$K6R\n08-reef-with-fort.jpg" 'islands/k6-reef-fort.jpg' 'Reef: a sea fort on the main rock' 'cycles'),
               (Img "$K6R\n10-fort-great.jpg" 'islands/k6-fort-great.jpg' 'The fort on the great port hilltop (LOD0)' 'cycles'), (Img "$K6R\n12-fort-reef.jpg" 'islands/k6-fort-reef.jpg' 'The reef fort after the Q22 correction: lower, on its rocks (LOD0)' 'cycles')) }
}
if (Test-Path "$B5R\02-start-600.jpg") {
  $ia += A 'board-v5' 'Board v5: islands turned for the gameplay camera' 'approved' @{ statusText = 'Approved with the kit (consolidated review, 6 Dec). Q20 (owner decision B, 6 Dec): each island turned toward the cameras of the players who see it closest, with its own offset so neighbours never repeat; ships rest at their harbor mouths, off the lanes; island centres, sizes, the 45 lanes, rings and the camera unchanged. LOD1 within 300 studs of the camera, LOD2 beyond (decision C; the hysteresis module is tested offline). Development-only: nothing in the game changed. Full renders. Q22 (6 Dec): the sun checked from all six seats in Roblox Studio with the game''s lighting (Edit mode, no HUD). The game''s sun is 19.9 degrees up, so the glare is at seat 2: a white sheen at the top of its view. Proposal D (the sea part''s material Plastic instead of SmoothPlastic) removes it from every seat and keeps the warm look; not applied, your decision. Ship berths at the harbor mouths and order arrows along the lanes (ArtBerths, development code with 8 offline tests; a reversible BoardView patch, not applied).'; latestNote = 'The sun from six seats in Studio, berths and arrows (Q22)'; pack = 'Q22'
    ref = @((Ref '08_Board\bay_overview_concept.png' 'Bay overview concept'))
    prev = @((Img "$B4P\02-start-600.jpg" 'board/v4-start-600.jpg' 'Before: board v4, harbors facing the middle (preview)' 'cycles'))
    latest = @((ImgIf (Join-Path $PI 'integration\lighting\L1-six-seats-now.jpg') 'board/q22-six-seats-now.jpg' 'Q22: the six start views in Roblox Studio, today''s lighting (seat 2 has the sheen)' 'studio'),
               (ImgIf (Join-Path $PI 'integration\lighting\L4-six-seats-proposal-D.jpg') 'board/q22-six-seats-proposal-d.jpg' 'Q22: the six start views with proposal D (not applied)' 'studio'),
               (ImgIf (Join-Path $PI 'integration\artberths-diagram.jpg') 'board/q22-berths-arrows.jpg' 'Q22: art berths and order arrows, from the game data' 'plan'),
               (Img "$B5R\02-start-600.jpg" 'board/v5-start-600.jpg' 'Seat 4 start view, 600 studs' 'cycles'), (Img "$B5R\04-closest-140.jpg" 'board/v5-140.jpg' 'Seat 4, closest zoom, 140 studs' 'cycles'),
               (Img "$B5R\07-seat1-start-600.jpg" 'board/v5-seat1.jpg' 'Seat 1 start view' 'cycles'), (Img "$B5R\01-overhead.jpg" 'board/v5-overhead.jpg' 'From above' 'cycles'), (Img "$B5R\12-ship-at-harbor.jpg" 'board/v5-ship.jpg' 'A ship at its harbor mouth' 'cycles')) }
}
foreach ($k in @(@('home', 'Home harbor', '05-home-harbor', 'k06-home'), @('great', 'Great port', '07-great-port', 'k07-great'), @('cove', 'Cove', '06-neutral-cove', 'k08-cove'), @('reef', 'Reef', '12-reef', 'k09-reef'))) {
  $lat = @((Img "$BR\b-$($k[0])-close.jpg" "islands/new-$($k[0]).jpg" 'Q7 corrected terrain (clay)' 'clay'))
  if ($k4) { $lat = @((ImgIf "$K4R\$($k[3]).jpg" "islands/k4-$($k[0]).jpg" 'Kit v4 (Q18)' 'cycles')) + $(if ($k[0] -eq 'great') { @((ImgIf "$K4R\k10-fort.jpg" 'islands/k4-fort.jpg' 'Kit v4: the fort' 'cycles')) } else { @() }) + $lat }
  $ia += A "isl-$($k[0])" "Island benchmark: $($k[1])" 'revised' @{ statusText = $(if ($k4) { 'Kit v4 (Q18): rebuilt as its own landform; geometry and look-dev review.' } else { 'Terrain reworked (tabletop pieces): geometry review.' }); latestNote = $(if ($k4) { 'Kit v4 landform' } else { 'New terrain' }); pack = $(if ($k4) { 'Q18' } else { 'Q7' })
    ref = @((Ref '08_Board\bay_overview_concept.png' 'Bay overview concept'))
    prev = @((Img "$OB\$($k[2]).jpg" "islands/old-$($k[0]).jpg" 'Overnight island' 'clay'), (Img "$V3B\$($k[2]).jpg" "islands/v3-$($k[0]).jpg" 'Board v3' 'cycles'))
    latest = $lat }
}
$ia += A 'pines' 'Coastal pines' 'revised' @{ statusText = 'Replaced the cone trees: geometry review.'; latestNote = 'Umbrella, maritime, windswept, young'; pack = 'Q7'
  prev = @((Img "$BR\t1c-old-pines.jpg" 'islands/pines-old.jpg' 'The old cone pines' 'clay'))
  latest = @((Img "$BR\t1a-umbrella-maritime.jpg" 'islands/pines-a.jpg' 'Umbrella and maritime pines' 'clay'), (Img "$BR\t1b-windswept-young.jpg" 'islands/pines-b.jpg' 'Windswept and young' 'clay'), (Img "$BR\t2-trees-three-quarter.jpg" 'islands/pines-34.jpg' 'Three-quarter' 'clay'))
  facts = @('About 130 triangles per tree (board scale, studs).') }
$VG = Join-Path $P 'vegetation\renders'
$ia += A 'veg-proto' 'Pine optimisation prototype (Q13)' 'approved' @{ statusText = 'Approach approved in the Q13 review: geometry dressing as the default, the hybrid for the nearest trees, LOD1 and LOD2 as shown; about 30.5k nature triangles accepted. Q14 corrections are in harbor layout B. Not in Roblox; phone cost and custom normals still to verify in Studio.'; latestNote = 'Cards, geometry, hybrid; LOD1, LOD2'; pack = 'Q13'
  latest = @((Img "$VG\tree-hybrid-umbrella.jpg" 'veg/umbrella-hybrid.jpg' 'Hybrid (cores + sprays), stone pine, 18 m' 'cycles'), (Img "$VG\tree-cards-umbrella.jpg" 'veg/umbrella-cards.jpg' 'Cards only' 'cycles'), (Img "$VG\tree-geometry-umbrella.jpg" 'veg/umbrella-geometry.jpg' 'Geometry only (no transparency)' 'cycles'),
             (Img "$VG\tree-bench-umbrella.jpg" 'veg/umbrella-bench.jpg' 'Benchmark (Q12 detailed)' 'cycles'), (Img "$VG\close-hybrid-umbrella.jpg" 'veg/umbrella-hybrid-close.jpg' 'Hybrid at arm''s length' 'cycles'), (Img "$VG\tree-hybrid-maritime.jpg" 'veg/maritime-hybrid.jpg' 'Hybrid maritime pine' 'cycles'),
             (Img "$VG\group-opt.jpg" 'veg/hill-opt.jpg' 'Hillside, optimised' 'cycles'), (Img "$VG\group-bench.jpg" 'veg/hill-bench.jpg' 'Hillside, benchmark' 'cycles'), (Img "$VG\board-lod2-140-zoom.jpg" 'veg/board-lod2.jpg' 'Board scale: LOD2, the closest game camera zoomed in' 'cycles'))
  facts = @('Numbers per style (triangles, overdraw) are on the Q13 sheets and in vegetation/renders/facts.') }
$V3B = Join-Path $PI 'board\renders_v3'
$ia += A 'board' 'The 21-island strategy board' 'wip' @{ statusText = 'Board v3 colour direction approved as the foundation (4 Dec), not final. Next pass: natural island shapes and four distinct island types, settlements and forts, moodier blue-green water with restrained foam, rocks off the rings, berths checked against selection and lanes, phone framing with the HUD (camera changes only as a proposal). The same 21 islands and 45 lanes. Blender renders, not Roblox.'; latestNote = 'v3 colour approved as the foundation'; pack = 'Q14'
  ref = @((Ref '08_Board\bay_overview_concept.png' 'Bay overview concept'))
  prev = @((Img (Join-Path $AP '00_Original_References\board_now.png') 'ref/roblox_board_now.jpg' 'Today''s board in Roblox' 'roblox'), (Img "$OB\03-mid-300.jpg" 'board/old-300.jpg' 'Overnight board, 300 studs' 'clay'))
  latest = @((Img "$V3B\03-mid-300.jpg" 'board/v3-300.jpg' 'Board v3, 300 studs (game camera)' 'cycles'), (Img "$V3B\02-start-600.jpg" 'board/v3-600.jpg' 'v3 start view, 600 studs' 'cycles'), (Img "$V3B\04-closest-140.jpg" 'board/v3-140.jpg' 'v3 closest, 140 studs' 'cycles'),
             (Img "$V3B\05-home-harbor.jpg" 'board/v3-home.jpg' 'v3 home harbor' 'cycles'), (Img "$V3B\06-neutral-cove.jpg" 'board/v3-cove.jpg' 'v3 neutral cove with the fort demo' 'cycles'), (Img "$V3B\07-great-port.jpg" 'board/v3-great.jpg' 'v3 great port' 'cycles'),
             (Img "$V3B\08-fortified.jpg" 'board/v3-fort.jpg' 'v3 fortified island' 'cycles'), (Img "$V3B\11-phone-140.jpg" 'board/v3-phone.jpg' 'v3 phone, 140 studs' 'cycles'), (Img "$V3B\01-overhead.jpg" 'board/v3-overhead.jpg' 'v3 overhead' 'cycles'))
  facts = @('Board v3: islands 168.8k triangles at full detail, 20.8k as board LODs; pines 28.7k (about 100 each); ships 2,187 each. Blender counts.', 'Performance plan (Blender measurements only): art/production/PERFORMANCE.md.') }
$cats += [ordered]@{ id = 'islands'; title = 'Islands, vegetation and the board'; short = 'Islands & board'; assets = $ia }

# ---------------------------------------------------------------- review packages
$packs = @()
$psets = @(@('P1', 'Ship cosmetics: six lanterns, six banners', 'Tidewright-P1-ship-cosmetics.pdf'), @('P2', 'Harbor architecture', 'Tidewright-P2-harbor-architecture.pdf'),
           @('P3', 'Quay, pier and props', 'Tidewright-P3-harbor-infrastructure-props.pdf'), @('P4', 'Assembled spawn harbor', 'Tidewright-P4-assembled-harbor.pdf'),
           @('P5', 'Island kit', 'Tidewright-P5-island-kit.pdf'), @('P6', '21-island board', 'Tidewright-P6-strategy-board.pdf'),
           @('Q1', 'Textured lanterns and the Twin bracket', 'Tidewright-Q1-textured-lanterns.pdf'), @('Q2', 'Banners: textures and wind animation', 'Tidewright-Q2-banners-textured-animated.pdf'),
           @('Q3', 'Harbor material benchmark', 'Tidewright-Q3-harbor-material-benchmark.pdf'), @('Q4', 'Corrected landmark buildings', 'Tidewright-Q4-landmark-buildings.pdf'),
           @('Q5', 'Meeting canopy', 'Tidewright-Q5-meeting-canopy.pdf'), @('Q6', 'Harbor layouts A and B', 'Tidewright-Q6-harbor-compositions.pdf'),
           @('Q7', 'Island terrain and pines', 'Tidewright-Q7-island-terrain.pdf'), @('Q8', 'Strategy board and performance plan', 'Tidewright-Q8-strategy-board.pdf'),
           @('Q9', 'Baked lantern game textures (provisional material review)', 'Tidewright-Q9-baked-lantern-textures.pdf'),
           @('Q10', 'Building LODs, harbor cost and the Roblox export check', 'Tidewright-Q10-building-lods.pdf'),
           @('Q11', 'Harbor layout B with materials (look-dev)', 'Tidewright-Q11-harbor-layout-materials.pdf'),
           @('Q12', 'Baked building texture sets, the assembled harbor v2, landmark corrections', 'Tidewright-Q12-baked-sets-and-harbor-v2.pdf'),
           @('Q13', 'Tile checker fix, landmark geometry sheets, pine optimisation prototype, harbor v3', 'Tidewright-Q13-tiles-landmarks-vegetation.pdf'),
           @('Q14', 'Vegetation corrections, banner wind animation v3, the strategy board in colour', 'Tidewright-Q14-vegetation-banners-board.pdf'),
           @('Q15', 'Final landmark materials and LODs, Gull and Whale corrections, figurehead materials (Stage B)', 'Tidewright-Q15-landmarks-figureheads-stageb.pdf'),
           @('Q16', 'Sea Serpent and Kraken geometry revisions, Lady of the Lantern full sculpture', 'Tidewright-Q16-figurehead-geometry.pdf'),
           @('Q17', 'The living whale: skin materials, gameplay LODs, rig and motion prototype', 'Tidewright-Q17-living-whale.pdf'),
           @('Q18', 'Island environment kit v4: four benchmark islands', 'Tidewright-Q18-island-kit.pdf'),
           @('Q19', 'The stronger great port, three island LODs, the 21-island board assembly (previews)', 'Tidewright-Q19-great-port-lods-board.pdf'),
           @('Q20', 'Consolidated review: Q18 completed, Q19, forts only when built, islands turned for the gameplay camera, the assembled board v5', 'Tidewright-Q20-consolidated-forts-orientation-board.pdf'),
           @('Q21', 'Script-driven banner wind and the living whale controller (development-only prototypes)', 'Tidewright-Q21-banner-wind-whale-controller.pdf'),
           @('Q22', 'The consolidated Q16-Q21 brief: reef fort, Serpent and Kraken with materials, Lady sculpture, whale motion and effects, the sun from six seats, berths and arrows, Twin Lanterns baked (with an appendix of existing evidence)', 'Tidewright-Q22-final-production-stage.pdf'))
foreach ($ps in $psets) {
  if (-not (Test-Path (Join-Path $P "review\$($ps[2])"))) { continue }      # a package whose PDF is still to come
  $pd = Pdf $ps[2]
  $sh = @(Get-ChildItem (Join-Path $P 'review_sheets') -Filter "$($ps[0])-*.jpg" | Sort-Object Name | Where-Object { $ps[0] -notlike 'P*' -and $ps[0] -notin @('Q1', 'Q3', 'Q5', 'Q6', 'Q9', 'Q13') } | ForEach-Object { Sheet $_.Name ($_.BaseName -replace '^[PQ]\d+-', '' -replace '-', ' ') })
  $packs += [ordered]@{ code = $ps[0]; title = $ps[1]; pdf = $pd.href; size = $pd.size; sheets = $sh; sub = $(if ($ps[0] -like 'P*') { 'Overnight greybox package, 2-3 Dec' } else { 'Phase 2 package, 2 Dec' }) }
}
$gr = Pdf 'Tidewright-geometry-review.pdf'
$packs += [ordered]@{ code = 'Earlier'; title = 'Whale and figurehead geometry review'; pdf = $gr.href; size = $gr.size; sheets = @(); sub = 'Before the overnight batch' }
$cats += [ordered]@{ id = 'packages'; title = 'Review packages: PDFs and individual sheets'; short = 'Packages'; intro = 'Overnight packages P1-P6 and phase 2 packages Q1-Q22 (P1-P6, Q1, Q3, Q5, Q6, Q9 and Q13 as PDFs only, to stay within the hub''s file limit). Each sheet opens full size.'; packs = $packs }

# ---------------------------------------------------------------- Roblox integration (Q23, Q24): Studio, not Blender
$Q23 = Join-Path $T 'Media\q23-audit\after'; $RQ = Join-Path $T 'Reviews\q24'
$ri = @()
$ri += A 'int-q23' 'Q23 forensic review: what Studio really draws' 'review' @{ statusText = 'Q23 (6 Dec): the textured islands, the blue-green sea, dashed lanes and torus rings imported (Creator Eur0ni) and checked at all six seats, 600 / 300 / 140 studs, in Studio Play on one PC client and in Studio device emulation for the phone. The owner then rejected the gold selection disc, approved thinner lanes, kept the fort indicator and the swell off (Q24). Full results: art/production/INTEGRATION-AUDIT.md sections 1-7.'; latestNote = 'One picture per finding'; pack = 'Q23'
  latest = @((ImgIf (Join-Path $Q23 't01-seat4-start600.jpg') 'integration/q23-seat4-600.jpg' 'Q23: seat 4 start view (600 studs) with the Q23 art' 'play'),
             (ImgIf (Join-Path $Q23 't02-seat2-start600.jpg') 'integration/q23-seat2-600.jpg' 'Q23: seat 2, the grazing-angle seat' 'play'),
             (ImgIf (Join-Path $Q23 't08-seat4-closest140-H4.jpg') 'integration/q23-140-gold-disc.jpg' 'Q23: 140 studs with the gold selection disc (rejected in Q24)' 'play'),
             (ImgIf (Join-Path $Q23 'a13-lanes-centre-300-art.jpg') 'integration/q23-lanes-300.jpg' 'Q23: the dashed lanes at 300 (thinner ones approved in Q24)' 'play'),
             (ImgIf (Join-Path $Q23 'f01-fort-G1-140-panel.jpg') 'integration/q23-fort-badge.jpg' 'Q23: the fort defence badge (kept)' 'play'),
             (ImgIf (Join-Path $Q23 'p01-phone-start600-hud.jpg') 'integration/q23-phone-600.jpg' 'Q23: phone landscape, start view (device emulation)' 'play'),
             (ImgIf (Join-Path $Q23 'p03-phone-140-hud.jpg') 'integration/q23-phone-140.jpg' 'Q23: phone at 140 (device emulation): the old phone HUD covers the bay' 'play'),
             (ImgIf (Join-Path $Q23 'h04-chandler.jpg') 'integration/q23-chandler.jpg' 'Q23: the spawn harbor, the Chandler' 'play')) }
$ri += A 'int-q24' 'Q24: harbor fix, sea, lanes, selection v3, names by zoom, the Phase B camera' 'prototype' @{ statusText = 'Q24 (6 Dec), all behind development switches (DevBuild): the harbor hidden from the board during a match (CONFIRMED in Studio Play: 0 harbor parts in all six seats, at 760 and at 140); the vertex-colour sea with coastal shelves (about 1 ms cheaper render GPU); thinner lanes by zoom; selection v3 (ivory arcs, dotted rings, ticks; no glow, no disc; checked under simulated colour blindness); names by zoom that never sit under the HUD or on each other; the Phase B camera from 600 to 30 studs (toward the cursor, leaning in, turning, focus, back to the bay; never to wildlife); the close-up ship near the camera; a smoother whale wake. PROTOTYPES for the owner. Untested: a real phone, pinch, a controller, two players. Islands have no close-up LOD0 (the camera shows LOD1 at 30 studs). Full results: art/production/INTEGRATION-AUDIT.md section 8.'; latestNote = 'Five sheets and the camera demo'; pack = 'Q24'
  latest = @((ImgIf (Join-Path $RQ 'q24-camera-demo.mp4') 'integration/q24-camera-demo.mp4' 'Q24: the Phase B camera, zoom from the strategic view to 30 studs, turn and back (Studio Play, 4 frames a second)' 'playvideo'),
             (ImgIf (Join-Path $RQ 'q24-1-six-seats-harbor-hidden.jpg') 'integration/q24-1-six-seats.jpg' 'Sheet 1: the six start views, harbor hidden' 'play'),
             (ImgIf (Join-Path $RQ 'q24-2-before-after-concept.jpg') 'integration/q24-2-water.jpg' 'Sheet 2: the water against the concept and Q23' 'play'),
             (ImgIf (Join-Path $RQ 'q24-3-camera-close.jpg') 'integration/q24-3-camera.jpg' 'Sheet 3: the camera from 300 to 30, close-ups, the close ship, the whale' 'play'),
             (ImgIf (Join-Path $RQ 'q24-4-selection-phone.jpg') 'integration/q24-4-selection-phone.jpg' 'Sheet 4: selection v3 and phones at 667x315 and 844x390 (device emulation)' 'play'),
             (ImgIf (Join-Path $RQ 'q24-5-colour-vision.jpg') 'integration/q24-5-colour-vision.jpg' 'Sheet 5: selection v3 under simulated colour blindness (offline filter)' 'play')) }
$cats += [ordered]@{ id = 'integration'; title = 'Roblox integration: what the game really draws (Q23, Q24)'; short = 'In Roblox'; intro = 'Captures from Roblox Studio Play on the second laptop (one PC client); phone pictures come from Studio''s device emulation, not a real phone. Nothing in this section is a Blender render. Branch dev/integration, not merged, not published.'; assets = $ri }

# ---------------------------------------------------------------- write
$data = [ordered]@{
  intro = 'Updated 6 December 2026, late: Roblox integration Q23 and Q24 (the new section "In Roblox"): what Roblox Studio really draws, the harbor fix, the new sea and lanes, selection v3, names by zoom and the Phase B camera, as prototypes behind development switches. Earlier on 6 December, night: Package 22, the consolidated Q16-Q21 brief: the reef fort lower on its rocks; the Sea Serpent and The Kraken after one correction pass each, with materials and LODs; Lady of the Lantern''s sculpture pass for final geometry approval; the living whale''s stronger swim, water effects and one synced whale per match (offline code); the sun checked from all six seats in Roblox Studio (the glare is at seat 2; proposal D, not applied); ship berths and order arrows (development code, not applied); Twin Lanterns baked; the integration plan (art/production/INTEGRATION-PLAN.md). Package 21: the script-driven banner wind and the whale controller (development-only prototypes). Earlier on 6 December: Package 20, after the owner''s Q19 decisions: one consolidated package with the completed Q18 renders and sheets, Q19, forts only when built (a fort site on all four island kinds, each island without and with a fort), the islands turned for the gameplay camera and the assembled board v5 (full renders). Package 19, after the Q17/Q18 direction: the great port as the commercial and strategic centre, three LODs per island and the kit on the 21-island board (preview renders). Package 18, priority 5: the island environment kit v4, four benchmark islands as real landforms with terraced towns, a bastioned fort and the moodier sea. Package 17, priority 4: the living whale in its natural grey skin with gameplay LODs, a rig and a motion prototype (swim, surface and breathe, dive). Package 16, priority 3 of the consolidated review: the Sea Serpent and The Kraken geometry revisions and Lady of the Lantern as a full sculpture (clay, geometry only, for review before materials). Earlier on 5 December, after the consolidated final review of 4 December (most of the backlog approved; statuses below follow it): the four landmarks in their final baked materials with LOD1; The Gull and The Whale corrected; figurehead materials (Stage B) for the Plain Bow, The Gull and The Whale (Q15). Before that, 4 December, evening, after the Q13 review: the three vegetation weaknesses corrected in harbor layout B (pine crowns, the rock bank above the lighthouse, the planter pine in the street camera''s corner); banner wind animation v3 (Calm, Breeze and Fresh loops, exported); the strategy board in colour with the island kit v3 (Q14). Before that, 4 December, after the Q12 preliminary review: the faint checker in the wall tiles fixed (four wall sets, colour only); the four landmarks on one sheet each for final geometry approval; the pine optimisation prototype (alpha cards, geometry, hybrid, LOD1/LOD2, overdraw measured; the detailed pine kept as the benchmark); the harbor with the optimised ground group (Q13). Before that, 3 December 2026, late evening, after the owner approved Q3, Q10 and layout B (Q11): the approved building materials baked into shared game texture sets; the assembled harbor v2 (baked buildings, the ship in its own materials, coastal water and foam, sky, close-up pines, gorse, rock and terrain); landmark corrections (Q12). Before that, 3 December, evening (harbor materials ready for review at full quality: dressed stone v2, footing and the corrected limewash; LOD1 with simpler plants and a whole-harbor cost estimate (Q10); layout B with materials (Q11)). Earlier that day: harbor material library v2 on the five approved buildings; building LODs and the Roblox export check, with hidden construction faces corrected (Q10); Brass floor and Moonlight pewter corrected and re-baked; banners v2; all provisional). Earlier: phase 2 and baked game textures for the five approved lanterns, provisional. Every new picture is a Blender render; only pictures labelled "Roblox screenshot" or "Roblox Studio" come from the game. Status shows the agreed review state; Claude''s self-review is never approval.'
  kinds = [ordered]@{ concept = 'Art-pack concept (painting)'; roblox = 'Roblox screenshot (today''s game)'; clay = 'Blender render · clay (Workbench)'; cycles = 'Blender render · materials (Cycles)'; baked = 'Blender render · baked game textures (Cycles)'
                      anim = 'Blender render · animation frame'; video = 'Blender animation video'; play = 'Roblox Studio Play capture (phones: Studio device emulation)'; playvideo = 'Roblox Studio Play recording'; texture = 'Baked texture map'; sheet = 'Review sheet (Blender renders)'; diagram = 'Diagram drawn over a Blender render'; studio = 'Roblox Studio capture (Edit mode, the game''s lighting)'; plan = 'Diagram drawn from the game data' }
  statuses = [ordered]@{ reference = 'Reference'; approved = 'Approved'; material = 'Geometry approved · materials in review'; provisional = 'Provisional material review asset'; review = 'Awaiting external review'; revised = 'Revised · geometry review'; proposal = 'Proposal only'; wip = 'Next'; prototype = 'Prototype in the dev build · owner review' }
  categories = $cats }
$json = $data | ConvertTo-Json -Depth 12 -Compress
$tpl = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'template.html'))
[IO.File]::WriteAllText((Join-Path $OUT 'index.html'), $tpl.Replace('/*__DATA__*/', $json), (New-Object System.Text.UTF8Encoding $false))
# copy files (unchanged ones are skipped), shrinking art-pack references and Roblox screenshots to 1600 px JPG
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 84L
$n, $miss = 0, @(); $script:fresh = @()
foreach ($dest in $script:copies.Keys) {
  $src, $shrink = $script:copies[$dest]
  $dp = Join-Path $OUT ($dest -replace '/', '\')
  if (-not (Test-Path $src)) { $miss += $src; continue }
  if ((Test-Path $dp) -and (Get-Item $dp).LastWriteTime -ge (Get-Item $src).LastWriteTime) { continue }
  New-Item -ItemType Directory -Force (Split-Path $dp) | Out-Null
  if ($shrink) {
    $im = [System.Drawing.Image]::FromFile($src); $s = [math]::Min(1.0, 1600 / $im.Width)
    $bmp = New-Object System.Drawing.Bitmap ([int]($im.Width * $s)), ([int]($im.Height * $s)); $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.InterpolationMode = 'HighQualityBicubic'; $g.DrawImage($im, 0, 0, $bmp.Width, $bmp.Height); $bmp.Save($dp, $enc, $ep); $g.Dispose(); $bmp.Dispose(); $im.Dispose()
  } else { Copy-Item $src $dp -Force }
  $n++; $script:fresh += $dest
}
# the files to send with the next publish (index.html is rewritten every run)
@('index.html') + $script:fresh | Set-Content -Encoding ascii (Join-Path $P 'review\hub-changed.txt')
$all = Get-ChildItem $OUT -Recurse -File
"hub: {0} files referenced, {1} copied now, {2:N1} MB staged, missing: {3}" -f $script:copies.Count, $n, (($all | Measure-Object Length -Sum).Sum / 1MB), ($(if ($miss) { $miss -join '; ' } else { 'none' }))

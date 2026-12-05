# Phase 2 review sheets (review_sheets\Q<n>-*.jpg), 2-4 large pictures each, before/after side by side.
#   powershell -ExecutionPolicy Bypass -File tools\make_sheets_phase2.ps1 [-Only Q4,Q5]
param([string[]]$Only = @())
Set-Location (Split-Path $PSScriptRoot -Parent)
$g = Join-Path $PSScriptRoot 'grid.ps1'
function New-Sheet([string]$id, [string]$title, [string[]]$imgs, [string[]]$labels, [int]$cols = 2, [int]$cell = 760) {
  if ($Only.Count -and -not ($Only | Where-Object { $id.StartsWith($_) })) { return }
  $ok = @(); $lb = @()
  for ($i = 0; $i -lt $imgs.Count; $i++) { if (Test-Path $imgs[$i]) { $ok += $imgs[$i]; $lb += $labels[$i] } else { "  (missing $($imgs[$i]))" } }
  if ($ok.Count -eq 0) { "skip $id"; return }
  & $g -Out "review_sheets\$id.jpg" -Cols $cols -Cell $cell -Images $ok -Labels $lb -Title $title | Out-Null
  "sheet $id ($($ok.Count))"
}
# Q1 lanterns
$L = 'lanterns'
foreach ($n in @(@('brass', 'Brass Lantern'), @('sea-green', 'Sea Green'), @('harbor-red', 'Harbor Red'), @('moonlight', 'Moonlight'), @('storm', 'Storm Lantern'))) {
  $d = "$L\$($n[0])\renders_textured"
  $imgs = @("$d\t1-front.jpg", "$d\t3-detail.jpg", "$d\t4-installed-afternoon.jpg", "$d\t5-installed-dusk.jpg")
  New-Sheet "Q1-0$([array]::IndexOf(@('brass','sea-green','harbor-red','moonlight','storm'), $n[0]) + 1)-$($n[0])" "$($n[1]): materials (Cycles preview)" $imgs @('Studio, neutral light', 'Close-up: tarnish, oxidation in joints, worn edges', 'On the approved ship, late afternoon', 'At dusk, lit') 2 760
}
New-Sheet 'Q1-06-twin-v1-vs-v2' 'Twin Lanterns: v1 bar against the v2 stern ironwork (clay, geometry review)' @("$L\twin-v1\renders\1-front.jpg", "$L\twin\renders\1-front.jpg", "$L\twin-v1\renders\5-installed-close.jpg", "$L\twin\renders\5-installed-close.jpg") @('v1: a straight bar (rejected)', 'v2: backplate, strap plate, swan-neck arms, braces, scrolls', 'v1 on the ship', 'v2 on the ship: bolted to the transom') 2 760
New-Sheet 'Q1-07-twin-materials' 'Twin Lanterns v2 with materials (Cycles preview)' @("$L\twin\renders_textured\t1-front.jpg", "$L\twin\renders_textured\t2-three-quarter.jpg", "$L\twin\renders_textured\t4-installed-afternoon.jpg", "$L\twin\renders_textured\t5-installed-dusk.jpg") @('Front', 'Three-quarter', 'On the ship, late afternoon', 'At dusk') 2 760
New-Sheet 'Q1-08-lineup' 'The five single lanterns: one shared material library, five identities' @("$L\brass\renders_textured\t1-front.jpg", "$L\sea-green\renders_textured\t1-front.jpg", "$L\harbor-red\renders_textured\t1-front.jpg", "$L\moonlight\renders_textured\t1-front.jpg", "$L\storm\renders_textured\t1-front.jpg") @('Brass: aged brass', 'Sea Green: bronze, green glass', 'Harbor Red: copper + brass, red glass', 'Moonlight: pewter, frosted blue', 'Storm: dark iron') 5 420
# Q4 landmarks
$H = 'harbor'
foreach ($b in @(@('merchant-house', 'Merchant house'), @('tavern', 'Tavern'), @('chandler-shop', 'Chandler''s shop'), @('warehouse', 'Warehouse'))) {
  $k = [array]::IndexOf(@('merchant-house', 'tavern', 'chandler-shop', 'warehouse'), $b[0]) + 1
  New-Sheet "Q4-0$k-$($b[0])" "$($b[1]): before and after (clay, geometry review)" @("$H\$($b[0])\renders\3-three-quarter.jpg", "$H\$($b[0])-v2\renders\3-three-quarter.jpg", "$H\$($b[0])\renders\2-street-level.jpg", "$H\$($b[0])-v2\renders\2-street-level.jpg") @('Before (overnight)', 'Revised', 'Before, street level', 'Revised, street level') 2 760
}
New-Sheet 'Q4-05-elevations' 'The four revised landmarks: front elevations' @("$H\merchant-house-v2\renders\1-front-elevation.jpg", "$H\tavern-v2\renders\1-front-elevation.jpg", "$H\chandler-shop-v2\renders\1-front-elevation.jpg", "$H\warehouse-v2\renders\1-front-elevation.jpg") @('Merchant house', 'Tavern', 'Chandler''s shop', 'Warehouse (gable to the quay)') 2 760
# Q5 canopy
$C = "$H\canopy-v2\renders"
New-Sheet 'Q5-01-canopy-before-after' 'Captains'' meeting canopy: v1 against v2 (clay)' @("$C\v1-1-entrance.jpg", "$C\v2-1-entrance.jpg", "$C\v1-4-three-quarter.jpg", "$C\v2-4-three-quarter.jpg") @('v1 entrance', 'v2 entrance', 'v1 three-quarter', 'v2 three-quarter') 2 760
New-Sheet 'Q5-02-canopy-views' 'Canopy v2: player height, seated camera, overhead, side' @("$C\v2-2-player-height.jpg", "$C\v2-6-seated.jpg", "$C\v2-3-overhead.jpg", "$C\v2-5-side.jpg") @('Player eye height', 'Seated player: follow camera clears the hem (2.82 m)', 'Overhead: six seats unchanged', 'Side') 2 760
# Q6 compositions
foreach ($v in @('A', 'B')) {
  $R = "$H\composed\$v\renders"
  New-Sheet "Q6-$v-1-overview" "Layout $v ($(if ($v -eq 'A') {'refined true scale'} else {'compact'})): plan, sea, elevated, berth" @("$R\c01-plan-walks.jpg", "$R\c04-from-the-sea.jpg", "$R\c05-elevated.jpg", "$R\c08-ship-berth.jpg") @('Plan with walks from the 20-stud spawn', 'From the sea', 'Elevated overview', 'Ship berth and warehouse dock') 2 760
  New-Sheet "Q6-$v-2-player" "Layout ${v}: spawn camera (17 and 20 studs), player eye, captains' area" @("$R\c02-spawn-camera-20studs.jpg", "$R\c02-spawn-camera-17studs.jpg", "$R\c03-player-eye.jpg", "$R\c06-captains-area.jpg") @('Spawn camera, spawn 20 studs from the houses', 'Spawn camera, 17 studs', 'Player eye', 'Captains'' area') 2 760
  New-Sheet "Q6-$v-3-places" "Layout ${v}: Chandler's corner, lighthouse, the lane" @("$R\c07-chandler-corner.jpg", "$R\c09-lighthouse-view.jpg", "$R\c10-from-the-lane.jpg") @('Chandler''s corner', 'Lighthouse viewpoint', 'From the back lane') 3 600
}
New-Sheet 'Q6-C-compare' 'Overnight assembly against layouts A and B (from the sea)' @("$H\assembled\renders\03-from-the-sea.jpg", "$H\composed\A\renders\c04-from-the-sea.jpg", "$H\composed\B\renders\c04-from-the-sea.jpg") @('Overnight: a straight row on a rectangle', 'A: refined true scale', 'B: compact (recommended)') 3 600
# Q7 islands
$I = 'islands'
$B = "$I\benchmarks\renders"
New-Sheet 'Q7-01-home-great' 'Home harbor and great port: overnight against corrected terrain' @("$I\board\renders\05-home-harbor.jpg", "$B\b-home-close.jpg", "$I\board\renders\07-great-port.jpg", "$B\b-great-close.jpg") @('Home, overnight', 'Home, corrected', 'Great port, overnight', 'Great port, corrected (fort on levelled high ground)') 2 760
New-Sheet 'Q7-02-cove-reef' 'Cove and reef: overnight against corrected terrain' @("$I\board\renders\06-neutral-cove.jpg", "$B\b-cove-close.jpg", "$I\board\renders\12-reef.jpg", "$B\b-reef-close.jpg") @('Cove, overnight', 'Cove, corrected', 'Reef, overnight', 'Reef, corrected') 2 760
New-Sheet 'Q7-03-game-cameras' 'Benchmarks at the game camera (52 deg down, FOV 50)' @("$B\b-game-300.jpg", "$B\b-game-140-home.jpg", "$B\b-game-140-great.jpg", "$B\b-phone-140-cove-reef.jpg") @('300 studs: home, great, cove, reef', '140 studs: home', '140 studs: great port', 'Phone, 140 studs: cove and reef') 2 760
New-Sheet 'Q7-04-fort-lod' 'Fort visibility (other camera directions) and the board LOD' @("$B\b-fort-yaw90.jpg", "$B\b-fort-yaw180.jpg", "$B\b-600-full.jpg", "$B\b-600-board-lod.jpg") @('Fort, camera turned 90 deg', 'Fort, camera turned 180 deg', '600 studs: full islands', '600 studs: board LODs (about 1,000 tris each)') 2 760
New-Sheet 'Q7-05-pines' 'Coastal pines (board scale, studs): new kinds against the old cone pines' @("$B\t1a-umbrella-maritime.jpg", "$B\t1b-windswept-young.jpg", "$B\t1c-old-pines.jpg", "$B\t2-trees-three-quarter.jpg") @('Umbrella (stone pine) and maritime pine', 'Windswept and young', 'Before: the old cone pines', 'New pines, three-quarter') 2 760
# Q8 board
$V = "$I\board\renders_v2"
New-Sheet 'Q8-01-board' 'The 21-island board with the new terrain (positions, lanes, rings unchanged)' @("$V\02-start-600.jpg", "$V\03-mid-300.jpg", "$V\04-closest-140.jpg", "$V\01-overhead.jpg") @('Start view, 600 studs', '300 studs', '140 studs (closest)', 'Overhead') 2 760
New-Sheet 'Q8-02-phone-before-after' 'Phone framing, and overnight against now' @("$V\10-phone-600.jpg", "$V\11-phone-140.jpg", "$I\board\renders\03-mid-300.jpg", "$V\03-mid-300.jpg") @('Phone, 600 studs', 'Phone, 140 studs', 'Overnight board, 300 studs', 'Revised board, 300 studs') 2 760
New-Sheet 'Q8-03-closeups' 'Board close-ups: G2 fort, a home harbor, a reef' @("$V\08-fortified.jpg", "$V\05-home-harbor.jpg", "$V\12-reef.jpg", "$V\09-ship-scale.jpg") @('G2: the fort reads on its hilltop', 'A home harbor', 'A reef', 'Ship scale') 2 760
# Q2 banners
$BN = 'banners'
New-Sheet 'Q2-01-anchor-loop' 'Anchor banner v2: one 2-second wind loop, eight frames (skinned, 7 bones; the hoist never moves)' @("$BN\anchor\anim\f00.jpg", "$BN\anchor\anim\f07.jpg", "$BN\anchor\anim\f15.jpg", "$BN\anchor\anim\f22.jpg", "$BN\anchor\anim\f30.jpg", "$BN\anchor\anim\f37.jpg", "$BN\anchor\anim\f45.jpg", "$BN\anchor\anim\f52.jpg") @('frame 0', 'frame 7', 'frame 15', 'frame 22', 'frame 30', 'frame 37', 'frame 45', 'frame 52') 4 480
New-Sheet 'Q2-02-all-banners' 'The six banners in the wind (frame 15), v2: each banner has its own wave now' @("$BN\anchor\anim\f15.jpg", "$BN\compass-rose\anim\f15.jpg", "$BN\crossed-oars\anim\f15.jpg", "$BN\gull-and-wave\anim\f15.jpg", "$BN\lighthouse\anim\f15.jpg", "$BN\plain-pennant\anim\f15.jpg") @('Anchor', 'Compass Rose', 'Crossed Oars', 'Gull and Wave', 'Lighthouse', 'Plain Pennant') 3 620
New-Sheet 'Q2-03-baked-colour-maps' 'Baked cloth colour maps v2 (1024 x 512): artwork kept, hems, subtle wear, canvas without mirror seams' @("$BN\anchor\tex\anchor_cloth_albedo.png", "$BN\compass-rose\tex\compass-rose_cloth_albedo.png", "$BN\crossed-oars\tex\crossed-oars_cloth_albedo.png", "$BN\gull-and-wave\tex\gull-and-wave_cloth_albedo.png", "$BN\lighthouse\tex\lighthouse_cloth_albedo.png", "$BN\plain-pennant\tex\plain-pennant_cloth_albedo.png") @('Anchor (emblem placed, undistorted)', 'Compass Rose (placed)', 'Crossed Oars (whole design over the cloth)', 'Gull and Wave (whole design)', 'Lighthouse (placed)', 'Plain Pennant (canvas)') 3 620
New-Sheet 'Q2-04-on-the-ship' 'Anchor banner with its fabric material (Cycles): close, and on the main truck in late-afternoon light' @("$BN\anchor\stills_textured_v2\s1-cloth-neutral.jpg", "$BN\anchor\stills_textured_v2\s2-masthead-afternoon.jpg") @('Fabric close-up, neutral light', 'On the main truck; the captain pennant (orange) stays separate on the foremast') 2 760
# Q3 harbor materials
$HT = 'harbor\harbor-house\renders_textured'
New-Sheet 'Q3-01-benchmark-house' 'Benchmark harbor house with the harbor material library (Cycles preview)' @("$HT\m1-neutral-three-quarter.jpg", "$HT\m3-afternoon-three-quarter.jpg", "$HT\m4-afternoon-street.jpg", "$HT\m2-neutral-door-detail.jpg") @('Neutral daylight', 'Late afternoon (the intended harbor light)', 'Late afternoon, street level', 'Door and wall close-up') 2 760
New-Sheet 'Q3-02-before-after' 'Benchmark house: approved clay geometry and the same geometry with materials' @("harbor\harbor-house\renders\3-three-quarter.jpg", "$HT\m1-neutral-three-quarter.jpg") @('Approved geometry (clay)', 'With materials') 2 760
New-Sheet 'Q3-03-material-library' 'The shared material library (one recipe per material, used by every asset)' @("$HT\m0-material-library-1.jpg", "$HT\m0-material-library-2.jpg") @('Masonry, paving, render, timber', 'Painted wood, canvas, rope, metals, glass') 1 1400
# Q3 v2 (3 Dec): harbor material library v2 (rubble walls, chalky paint with grain, windows with rooms), window joinery fix
$HT2 = 'harbor\harbor-house\renders_textured_v2'
New-Sheet 'Q3-04-house-v2' 'Benchmark house, material library v2 (Cycles, same cameras as v1): rubble walls, paint with grain, windows with rooms' @("$HT2\m1-neutral-three-quarter.jpg", "$HT2\m3-afternoon-three-quarter.jpg", "$HT2\m4-afternoon-street.jpg", "$HT2\m2-neutral-door-detail.jpg") @('Neutral daylight', 'Late afternoon (the intended harbor light)', 'Late afternoon, street level', 'Door and wall close-up') 2 760
New-Sheet 'Q3-05-v1-v2' 'Same camera and light, v1 (left) and v2 (right): coursed blocks that read as ashlar, now coastal random rubble' @("$HT\m2-neutral-door-detail.jpg", "$HT2\m2-neutral-door-detail.jpg", "$HT\m3-afternoon-three-quarter.jpg", "$HT2\m3-afternoon-three-quarter.jpg") @('v1 close-up', 'v2 close-up', 'v1 late afternoon', 'v2 late afternoon') 2 760
New-Sheet 'Q3-06-window-v2' 'Ground-floor window, v2: a room and curtains behind old glass; glazing bars set back from the frame (no more black squares at the joints)' @("$HT2\m6-neutral-window.jpg") @('Neutral daylight, slightly from the side') 1 1280
New-Sheet 'Q3-07-library-v2' 'Material library v2 beside v1 (each pair: v1 left, v2 right), neutral light' @("$HT2\m0-material-library-3.jpg") @('Stone, shutter paint, door paint; window glass and aged pewter (new)') 1 1400
$b4 = @('townhouse-narrow', 'townhouse-wide', 'fisherman-cottage', 'lighthouse')
$b4L = @('Narrow townhouse (green palette)', 'Wide townhouse (red palette, limewash)', 'Fisherman cottage (cream palette, limewash)', 'Lighthouse (blue palette)')
New-Sheet 'Q3-08-approved-buildings-neutral' 'The other approved buildings with material library v2, neutral daylight (geometry unchanged)' @($b4 | ForEach-Object { "harbor\$_\renders_textured\m1-neutral-three-quarter.jpg" }) $b4L 2 760
New-Sheet 'Q3-09-approved-buildings-afternoon' 'The other approved buildings with material library v2, late afternoon' @($b4 | ForEach-Object { "harbor\$_\renders_textured\m3-afternoon-three-quarter.jpg" }) $b4L 2 760
# Q3-10 / Q3-11 (3 Dec, evening): the limewash at full quality, and the dressed stone v2 with the footing (before = the
# renders committed before this pass, kept in renders_textured_v2\before-stone-v2)
New-Sheet 'Q3-10-limewash-full-quality' 'Limewash at full quality: brushed over stone and mortar alike, worn back in patches' @('harbor\townhouse-wide\renders_textured\crop-wash-front.jpg', 'harbor\fisherman-cottage\renders_textured\crop-wash-front.jpg') @('Wide townhouse, neutral daylight (2x crop)', 'Fisherman cottage, late afternoon (2x crop)') 1 1100
New-Sheet 'Q3-11-dressed-stone-v2' 'Dressed stone v2 and the plinth footing: the same spots before (left) and after (right), 2x crops of full-quality renders' @("$HT2\before-stone-v2\crop-door.jpg", "$HT2\crop-door.jpg", "$HT2\before-stone-v2\crop-plinth.jpg", "$HT2\crop-plinth.jpg") @('Door jambs before: fine vertical tooling lines that read as wood grain', 'After: mottled, pitted stone with slightly worn edges', 'Sill and plinth before: one plain band', 'After: the plinth in larger footing blocks with fine joints') 2 760
# Q10 building LODs (3 Dec): made from the approved LOD0 by dropping tagged close-up detail (harbor\build_lods.py)
$b5 = @('harbor-house', 'townhouse-narrow', 'townhouse-wide', 'fisherman-cottage', 'lighthouse')
$b5L = @('Benchmark house', 'Narrow townhouse', 'Wide townhouse', 'Fisherman cottage', 'Lighthouse')
$lodT = @{}; foreach ($b in $b5) { $j = "harbor\$b\$b-lods.json"; $lodT[$b] = if (Test-Path $j) { Get-Content $j | ConvertFrom-Json } else { [pscustomobject]@{ lod0 = '?'; lod1 = '?' } } }
$im = @(); $lb = @()
foreach ($i in 0..4) { $b = $b5[$i]; $t = $lodT[$b]
  $im += "harbor\$b\renders_lods\l0-close.jpg", "harbor\$b\renders_lods\l1-close.jpg"
  $lb += "$($b5L[$i]) LOD0 ($($t.lod0) tris)", "LOD1 ($($t.lod1) tris)" }
New-Sheet 'Q10-01-lods-close' 'Building LODs, clay, the same close camera' $im $lb 2 640
$im = @(); $lb = @()
foreach ($i in 0..4) { $b = $b5[$i]
  $im += "harbor\$b\renders_lods\d1-lod0-18m.jpg", "harbor\$b\renders_lods\d1-lod1-18m.jpg", "harbor\$b\renders_lods\d2-lod0-45m.jpg", "harbor\$b\renders_lods\d2-lod1-45m.jpg"
  $lb += "$($b5L[$i]): LOD0 at 18 m", 'LOD1 at 18 m (across the street)', 'LOD0 at 45 m', 'LOD1 at 45 m (across the harbor)' }
New-Sheet 'Q10-02-lods-at-distance' 'LOD0 vs LOD1, game camera, 18 m and 45 m: each pair should match' $im $lb 4 420
New-Sheet 'Q10-03-plant-shells' 'Flower boxes at 18 m: LOD0 plants (36 triangles each) and the LOD1 shells (12 each)' @('harbor\townhouse-wide\renders_lods\plants-18m-crop.jpg') @('Wide townhouse, game camera at 18 m, 2x crop') 1 1100
# Q11 (3 Dec): layout B with the material library (harbor/dress_layout.py), full quality
$LB = 'harbor\composed\B\renders_materials'
New-Sheet 'Q11-01-street' 'Layout B with materials: a player turned round from the spawn to the houses (game camera)' @("$LB\l1-afternoon-street.jpg") @('Late afternoon; tavern, harbor house and Chandler, the back lane above') 1 1280
New-Sheet 'Q11-02-from-the-sea-and-above' 'Layout B with materials: from the sea and from above' @("$LB\l2-afternoon-from-the-sea.jpg", "$LB\l3-afternoon-elevated.jpg") @('From the sea', 'From above the lighthouse side') 1 1280
# Q2 v2 (3 Dec): per-banner wind, less stretch, canvas without mirror seams; v1 kept in <name>\anim_v1
$six = @('anchor', 'compass-rose', 'crossed-oars', 'gull-and-wave', 'lighthouse', 'plain-pennant')
$sixL = @('Anchor', 'Compass Rose', 'Crossed Oars', 'Gull and Wave', 'Lighthouse', 'Plain Pennant')
New-Sheet 'Q2-05-wind-v1-v2' 'Frame 15 of the loop. Top: v1 (one wave for all six). Bottom: v2 (each its own wave; edge stretch 3.8-4.5% down to 2.1-2.5%)' `
  (@($six | ForEach-Object { "$BN\$_\anim_v1\f15.jpg" }) + @($six | ForEach-Object { "$BN\$_\anim\f15.jpg" })) (@($sixL | ForEach-Object { "$_ v1" }) + @($sixL | ForEach-Object { "$_ v2" })) 6 330
New-Sheet 'Q2-06-canvas-v1-v2' 'Anchor fabric close-up (Cycles, same camera and light): v1 mirrored canvas (left), v2 blended canvas (right)' @("$BN\anchor\stills_textured\s1-cloth-neutral.jpg", "$BN\anchor\stills_textured_v2\s1-cloth-neutral.jpg") @('v1: mirror seams and repeated blotches round the emblem', 'v2: three blended canvas layers, bent by noise') 2 760
# Q9 baked lantern game textures (provisional material review), the five approved singles
$Q9 = [ordered]@{ 'brass' = 'Brass'; 'sea-green' = 'Sea Green'; 'harbor-red' = 'Harbor Red'; 'moonlight' = 'Moonlight'; 'storm' = 'Storm' }
# Brass and Moonlight were corrected on 3 Dec (matlib weathering v2) and re-baked: their current set is renders_baked_v2
$V2 = @('brass', 'moonlight')
function Baked([string]$n) { if ($V2 -contains $n) { "$L\$n\renders_baked_v2" } else { "$L\$n\renders_baked" } }
function Tag([string]$n) { if ($V2 -contains $n) { ' (corrected, v2)' } else { '' } }
New-Sheet 'Q9-01-closeups' 'PROVISIONAL - top: the reviewed materials (procedural, v1), bottom: the current baked game textures, same camera and light' `
  (@($Q9.Keys | ForEach-Object { "$L\$_\renders_textured\t1-front.jpg" }) + @($Q9.Keys | ForEach-Object { "$(Baked $_)\t1-front.jpg" })) `
  (@($Q9.Values | ForEach-Object { "$_ - reviewed materials" }) + @($Q9.Keys | ForEach-Object { "$($Q9[$_]) - baked$(Tag $_)" })) 5 380
$pairs = @(@('Q9-02-on-the-ship-1', 'brass', 'sea-green'), @('Q9-03-on-the-ship-2', 'harbor-red', 'moonlight'), @('Q9-04-on-the-ship-3', 'storm'))
foreach ($p in $pairs) {
  $im = @(); $lb = @()
  foreach ($n in $p[1..($p.Count - 1)]) { $im += "$L\$n\renders_textured\t4-installed-afternoon.jpg", "$(Baked $n)\t4-installed-afternoon.jpg"; $lb += "$($Q9[$n]) - reviewed materials (v1)", "$($Q9[$n]) - baked game textures$(Tag $n)" }
  New-Sheet $p[0] 'PROVISIONAL - on the approved ship, late afternoon: reviewed materials (left) and current baked game textures (right)' $im $lb 2 760
}
# the two corrections: v1 baked against v2 baked, same three cameras and light
foreach ($c in @(@('Q9-06-brass-correction', 'brass', 'Brass: interior floor corrected'), @('Q9-07-moonlight-correction', 'moonlight', 'Moonlight: aged pewter'))) {
  $n = $c[1]; $im = @(); $lb = @()
  foreach ($s in @(@('t1-front.jpg', 'front'), @('t3-detail.jpg', 'close-up'), @('t4-installed-afternoon.jpg', 'on the ship'))) {
    $im += "$L\$n\renders_baked\$($s[0])", "$L\$n\renders_baked_v2\$($s[0])"; $lb += "BEFORE (baked v1) - $($s[1])", "AFTER (baked v2) - $($s[1])" }
  New-Sheet $c[0] "PROVISIONAL - $($c[2]): before and after, same cameras and light" $im $lb 2 640
}
if (-not $Only.Count -or ($Only | Where-Object { 'Q9-08'.StartsWith($_) })) {     # where the blotches came from: the same floor crop
  $cr = Join-Path $PSScriptRoot 'crop.ps1'
  & $cr -Out "review_sheets\Q9-08-brass-floor-cause.jpg" -X 300 -Y 900 -W 400 -H 130 -Scale 1.6 `
    -Images @("$L\brass\renders_textured\t1-front.jpg", "$L\brass\renders_baked\t1-front.jpg", "$L\brass\renders_baked_v2\t1-front.jpg") `
    -Labels @('1. reviewed material v1 (no bake): blotches already there', '2. baked v1: the bake copies them faithfully', '3. baked v2: material corrected') | Out-Null
  "sheet Q9-08-brass-floor-cause (3)"
}
$maps = @(); $ml = @()
foreach ($n in $Q9.Keys) {
  $four = @('albedo', 'normal', 'roughness', 'metalness') | ForEach-Object { "$L\$n\tex\${n}_$_.png" }
  $maps += $four; $ml += @('colour', 'normal', 'roughness', 'metalness') | ForEach-Object { "$($Q9[$n]) $_$(if ($V2 -contains $n) { ' (v2)' })" }
  if (-not $Only.Count -or ($Only | Where-Object { 'Q9'.StartsWith($_) })) {          # one 2 x 2 picture per lantern (for the hub)
    & $g -Out "$L\$n\tex\$n-maps.jpg" -Cols 2 -Cell 512 -Images $four -Labels @('Colour', 'Normal (OpenGL)', 'Roughness', 'Metalness') -Title "$($Q9[$n]): baked maps, 1024$(Tag $n) (provisional)" | Out-Null
  }
}
New-Sheet 'Q9-05-maps' 'PROVISIONAL - the baked maps (1024; a 512 copy of each is made for LOD1)' $maps $ml 4 360
# Q12 (3 Dec evening, after Q3/Q10/Q11 approval): baked texture sets, the assembled harbor v2, landmark corrections
$HH = 'harbor\harbor-house'
New-Sheet 'Q12-01-baked-vs-procedural' 'Harbor house: the approved procedural materials (left) and the baked game texture sets (right), same cameras and light' @("$HH\renders_textured_v2\m2-neutral-door-detail.jpg", "$HH\renders_baked\m2-neutral-door-detail.jpg", "$HH\renders_textured_v2\m6-neutral-window.jpg", "$HH\renders_baked\m6-neutral-window.jpg", "$HH\renders_textured_v2\m3-afternoon-three-quarter.jpg", "$HH\renders_baked\m3-afternoon-three-quarter.jpg") @('Procedural (approved)', 'Baked sets', 'Procedural (approved)', 'Baked sets', 'Procedural (approved)', 'Baked sets') 2 640
$BS = 'harbor\bake\sets'
New-Sheet 'Q12-02-texture-sets' 'The shared texture sets (1024 px colour maps; tiles shown 3 x 3 to judge repeats) and the four detail atlases' @("$BS\RUBBLE\tile3x3.jpg", "$BS\LIMEWASH\tile3x3.jpg", "$BS\PLASTER\tile3x3.jpg", "$BS\DRESSED\tile3x3.jpg", "$BS\SLATE\tile3x3.jpg", "$BS\TIMBER\tile3x3.jpg", "$BS\METAL\tile3x3.jpg", "$BS\TRIM\color.png", "$BS\DETAIL_blue\color.png", "$BS\DETAIL_green\color.png", "$BS\DETAIL_red\color.png", "$BS\DETAIL_cream\color.png") @('Rubble wall, 2.4 m tile', 'Limewash wall, 2.4 m', 'Plaster, 2.4 m', 'Dressed stone, 1.6 m', 'Slate, 2.56 x 2.32 m', 'Structural timber v2, 1.6 m', 'Worn iron, 1 m (512 px)', 'TRIM strips: footing, rubble and limewash damp bands', 'Detail atlas: blue (harbor house)', 'Detail atlas: green (narrow townhouse)', 'Detail atlas: red (wide townhouse)', 'Detail atlas: cream (cottage)') 4 400
$LV = 'harbor\composed\B\renders_v2'
New-Sheet 'Q12-03-street' 'Layout B v2: a player turned round from the spawn to the houses (game camera)' @("$LV\l1-afternoon-street.jpg") @('Baked buildings, cobbles and timber v2, the revised tavern and Chandler, pines on the hill') 1 1280
$LVP = 'harbor\composed\B\renders_v2_preview'
New-Sheet 'Q12-04-sea-and-above' 'Layout B v2: coastal water, foam, the ship in its own materials, sky' @("$LV\l2-afternoon-from-the-sea.jpg", "$LVP\l3-afternoon-elevated.jpg") @('From the sea (full quality)', 'From above: PREVIEW (12 samples, half size; the full render was stopped by the memory guard)') 1 1280
New-Sheet 'Q12-05-hillside' 'Layout B v2: the hill up close - a known weakness (see notes)' @("$LVP\l4-afternoon-hillside.jpg") @('PREVIEW (12 samples, half size): a walker on the bank looking up the slope. Pines read well from the street, not yet at arm''s length') 1 1280
New-Sheet 'Q12-06-landmarks-before-after' 'Landmark corrections (clay, geometry review): Q4 (left of each pair) and now (right)' @("$H\tavern-v2\renders\1-front-elevation.jpg", "$H\tavern-v2\renders_q12\1-front-elevation.jpg", "$H\chandler-shop-v2\renders\1-front-elevation.jpg", "$H\chandler-shop-v2\renders_q12\1-front-elevation.jpg", "$H\warehouse-v2\renders\7-side.jpg", "$H\warehouse-v2\renders_q12\7-side.jpg", "$H\merchant-house-v2\renders\7-side.jpg", "$H\merchant-house-v2\renders_q12\7-side.jpg") @('Tavern, Q4', 'Tavern: inn gable', 'Chandler, Q4', 'Chandler: sail-loft lucam', 'Warehouse long side, Q4', 'Warehouse: loft dormer, roof lights', 'Merchant gable, Q4', 'Merchant gable: window surrounds') 4 460
New-Sheet 'Q12-07-landmarks-three-quarter' 'Revised landmarks, three-quarter (clay)' @("$H\tavern-v2\renders_q12\3-three-quarter.jpg", "$H\chandler-shop-v2\renders_q12\3-three-quarter.jpg", "$H\warehouse-v2\renders_q12\3-three-quarter.jpg", "$H\warehouse-v2\renders_q12\5-roof-level.jpg") @('Tavern', 'Chandler''s shop', 'Warehouse', 'Warehouse roof') 2 640

# Q13 (4 Dec, after the Q12 preliminary review): the wall-tile checker fix, the four landmarks for final geometry
# approval, the vegetation optimisation prototype (detailed vs optimised), the harbor with the optimised ground group
$BS = 'harbor\bake\sets'
New-Sheet 'Q13-01-tile-repeats' 'The checker fix: each wall tile repeated 5 x 5 (about a house wall). Q12 maps (left), Q13 maps (right)' @("$BS\DRESSED\repeat5x5_q12.jpg", "$BS\DRESSED\repeat5x5_q13.jpg", "$BS\LIMEWASH\repeat5x5_q12.jpg", "$BS\LIMEWASH\repeat5x5_q13.jpg", "$BS\RUBBLE\repeat5x5_q12.jpg", "$BS\RUBBLE\repeat5x5_q13.jpg", "$BS\PLASTER\repeat5x5_q12.jpg", "$BS\PLASTER\repeat5x5_q13.jpg") @('Dressed stone, Q12: a grid of darker bands', 'Dressed stone, Q13', 'Limewash, Q12: bright blotches repeating', 'Limewash, Q13', 'Rubble, Q12: faint dark rows', 'Rubble, Q13', 'Plaster, Q12: faint dark rows', 'Plaster, Q13') 2 520
foreach ($b in @(@('harbor-house', 'Harbor house (rubble and dressed stone)', '02'), @('townhouse-wide', 'Wide townhouse (limewash and dressed stone)', '03'))) {
  $d = "harbor\$($b[0])"
  New-Sheet "Q13-$($b[2])-checker-$($b[0])" "$($b[1]): Q12 maps (left) and Q13 maps (right), same cameras, light and samples" @("$d\renders_baked_q12maps\m4-afternoon-street.jpg", "$d\renders_baked_q13\m4-afternoon-street.jpg", "$d\renders_baked_q12maps\m3-afternoon-three-quarter.jpg", "$d\renders_baked_q13\m3-afternoon-three-quarter.jpg", "$d\renders_baked_q12maps\m2-neutral-door-detail.jpg", "$d\renders_baked_q13\m2-neutral-door-detail.jpg") @('Street distance, Q12', 'Street distance, Q13', 'Three-quarter, Q12', 'Three-quarter, Q13', 'Close range, Q12', 'Close range, Q13') 2 640
}
$k = 4
foreach ($b in @(@('tavern-v2', 'Tavern', 'inn gable'), @('chandler-shop-v2', 'Chandler''s shop', 'sail-loft lucam'), @('warehouse-v2', 'Warehouse', 'loft dormer, roof lights'), @('merchant-house-v2', 'Merchant house', 'stone window surrounds'))) {
  $d = "$H\$($b[0])\renders_q12"
  $t = (Get-Content "$H\$($b[0])\$($b[0])-facts.json" -Raw | ConvertFrom-Json).triangles
  New-Sheet "Q13-0$k-geometry-$($b[0])" "$($b[1]) for final geometry approval (clay; correction: $($b[2])); LOD0 $('{0:N0}' -f $t) triangles" @("$d\1-front-elevation.jpg", "$d\2-street-level.jpg", "$d\3-three-quarter.jpg", "$d\7-side.jpg", "$d\4-rear.jpg", "$d\5-roof-level.jpg", "$d\6-wire.jpg") @('Front elevation', 'Street level', 'Three-quarter', 'Side', 'Rear', 'Roof level', 'Wireframe') 4 460
  $k++
}
$VR = 'vegetation\renders'
function VegFacts([string]$shot) { $p = "$VR\facts\$shot.json"; if (Test-Path $p) { Get-Content $p -Raw | ConvertFrom-Json } }
function VegLabel([string]$shot, [string]$name) {
  $f = VegFacts $shot
  if (-not $f) { return $name }
  $t = $f.trees[0]
  $parts = @(); foreach ($p in $t.tris.PSObject.Properties) { if ($p.Value) { $parts += "$($p.Name) $('{0:N0}' -f $p.Value)" } }
  "$name - $('{0:N0}' -f $t.total) tris ($($parts -join ', '))"
}
function OdLabel([string]$shot, [string]$name) {
  $f = VegFacts $shot
  if (-not $f) { return $name }
  $o = $f.overdraw
  "$name - every face: $($o.all_mean) layers/px (p95 $($o.all_p95)); after depth test: $($o.depth_tested_mean)"
}
New-Sheet 'Q13-08-needle-textures' 'The needle textures (numpy, no bake): the alpha card atlas over grey, and the opaque core tile' @('vegetation\tex\needle_cards_preview.jpg', 'vegetation\tex\needle_mass_color.png') @('Card atlas 1024: clump of tufts, branchlet (bottom); one big tuft, sparse with old needles (top)', 'Core tile 512 (tiles left-right): shaded underside (bottom), sunlit top') 2 640
$ST = @(@('bench', 'Benchmark (Q12 detailed, unchanged)'), @('cards', 'Cards: alpha sprays only'), @('geometry', 'Geometry: cores + spikes, no alpha'), @('hybrid', 'Hybrid: cores + rim sprays'), @('lod1', 'LOD1: cores only (far)'), @('lod2', 'LOD2: a few masses (very far)'))
foreach ($kk in @(@('umbrella', 'Stone (umbrella) pine, 11 m', '09', '10', '11'), @('maritime', 'Maritime pine, 13 m', '12', '13', '14'))) {
  $kind = $kk[0]
  New-Sheet "Q13-$($kk[2])-$kind-street" "$($kk[1]) from across the street (18 m): the benchmark and the optimised styles" ($ST | ForEach-Object { "$VR\tree-$($_[0])-$kind.jpg" }) ($ST | ForEach-Object { VegLabel "tree-$($_[0])-$kind" $_[1] }) 3 480
  New-Sheet "Q13-$($kk[3])-$kind-close" "$($kk[1]) at arm's length: under the crown's edge, looking up" ($ST[0..3] | ForEach-Object { "$VR\close-$($_[0])-$kind.jpg" }) ($ST[0..3] | ForEach-Object { $_[1] }) 4 420
  New-Sheet "Q13-$($kk[4])-$kind-overdraw" "$($kk[1]): overdraw (surfaces shaded per pixel; blue 1, green 4, yellow 6, red 12+). Top: every front face. Bottom: after the depth test (opaque first)" (@($ST[0..3] | ForEach-Object { "$VR\od-$($_[0])-$kind-all.jpg" }) + @($ST[0..3] | ForEach-Object { "$VR\od-$($_[0])-$kind-depth.jpg" })) (@($ST[0..3] | ForEach-Object { OdLabel "od-$($_[0])-$kind" $_[1] }) + @($ST[0..3] | ForEach-Object { "$($_[1]): depth-tested" })) 4 360
}
function HillLabel([string]$shot, [string]$name) {
  $f = VegFacts $shot
  if (-not $f) { return $name }
  "$name - trees $('{0:N0}' -f $f.tris.trees), gorse $('{0:N0}' -f $f.tris.gorse), rock $('{0:N0}' -f $f.tris.rock) tris"
}
New-Sheet 'Q13-15-hillside' 'A hillside of 8 pines with gorse, rock, needle litter and a path (14 m below): benchmark (top) and optimised (bottom)' @("$VR\group-bench.jpg", "$VR\group-opt.jpg") @((HillLabel 'group-bench' 'Benchmark: every tree the detailed Q12 pine'), (HillLabel 'group-opt' 'Optimised: hybrid within 35 m, LOD1 beyond; spiky gorse, lighter rock')) 1 1280
New-Sheet 'Q13-16-hillside-far' 'The same hillside from 95 m (across the harbor water): benchmark, optimised LOD1, and the rejected first try with LOD2 beyond 125 m' @("$VR\far-bench.jpg", "$VR\far-opt.jpg", "$VR\far-opt-lod2-q13first.jpg") @((HillLabel 'far-bench' 'Benchmark'), (HillLabel 'far-opt' 'Optimised: LOD1 for every tree'), 'Rejected: LOD2 beyond 125 m reads as flat grey slabs (LOD2 kept for the board only)') 1 1280
$V3 = 'harbor\composed\B\renders_v3'
New-Sheet 'Q13-17-harbor-street' 'Layout B, the street (game camera): Q12 with the detailed ground group (top), Q13 with the optimised one and the tile fix (bottom)' @("$LV\l1-afternoon-street.jpg", "$V3\l1-afternoon-street.jpg") @('Q12: ground group 64.4k triangles', 'Q13: optimised ground group 32.5k triangles (nature 30.5k instead of 61.4k), tile fix') 1 1280
New-Sheet 'Q13-18-harbor-sea' 'Layout B from the sea: Q12 (top) and Q13 (bottom); the ship in its approved materials' @("$LV\l2-afternoon-from-the-sea.jpg", "$V3\l2-afternoon-from-the-sea.jpg") @('Q12: ground group 64.4k triangles', 'Q13: optimised ground group 32.5k, tile fix') 1 1280
function BoardLabel([string]$shot, [string]$name) {
  $f = VegFacts $shot
  if (-not $f) { return $name }
  $tot = ($f.trees | Measure-Object -Property total -Sum).Sum
  "$name - 8 trees, $('{0:N0}' -f $tot) tris ($('{0:N0}' -f [int]($tot / 8)) each)"
}
New-Sheet 'Q13-19-board-pines' 'Board scale (studs), the game camera at its closest (140 studs): the whole view (top, what the player sees) and the same camera zoomed onto the 8 trees' @("$VR\board-old-140.jpg", "$VR\board-lod2-140.jpg", "$VR\board-old-140-zoom.jpg", "$VR\board-lod2-140-zoom.jpg", "$VR\board-lod1-140-zoom.jpg") @((BoardLabel 'board-old-140' 'Board v2 pine (Q8), game view'), (BoardLabel 'board-lod2-140' 'New LOD2, game view'), 'Board v2 pine, zoomed', 'New LOD2, zoomed', (BoardLabel 'board-lod1-140' 'New LOD1, zoomed (if the camera comes closer)')) 2 640
# Q13-20: the figureheads and the ambient whale are still at "geometry review ready"; their texture stage (Stage B) waits
# for a geometry approval, so they are shown again here, latest passes, for that decision
New-Sheet 'Q13-20-figureheads-waiting' 'Waiting for geometry approval before Stage B (textures, LODs): five figureheads, the Lady pose, the ambient whale' @('figureheads\plain-bow\checkpoint-geometry.jpg', 'figureheads\whale\checkpoint-geometry.jpg', 'figureheads\gull\checkpoint-geometry.jpg', 'figureheads\sea-serpent\checkpoint-geometry.jpg', 'figureheads\kraken\checkpoint-geometry.jpg', 'figureheads\lady-of-the-lantern\checkpoint-geometry.jpg', 'ambient-whale\checkpoint-geometry.jpg', 'ambient-whale\renders_scale\scale-140-studs.jpg') @('Plain Bow, 3,016 tris', 'The Whale (pass 2), 4,436 tris', 'The Gull (pass 4), 4,796 tris', 'Sea Serpent, 3,776 tris', 'The Kraken, 4,620 tris', 'Lady of the Lantern: pose checkpoint only, 4,460 tris', 'Ambient sperm whale v2, 4,820 tris', 'Whale beside the board ship at 140 studs (1x / 1.5x / 2x; 1.5x preferred)') 2 760

# Q14 (4 Dec, after the Q13 review: foliage approach approved, 30.5k accepted): the three vegetation corrections,
# banner wind animation v3, the board in colour (island kit v3, approved board pine, look-dev materials)
$V4 = 'harbor\composed\B\renders_v4'
New-Sheet 'Q14-01-harbor-sea' 'Layout B from the sea: Q13 (top) and Q14 (bottom). Pine crowns, rock faces' @("$V3\l2-afternoon-from-the-sea.jpg", "$V4\l2-afternoon-from-the-sea.jpg") @('Q13: some crowns round like a broadleaf tree; the bank all grass', 'Q14: geometry pines on the bank (the approved default), flat needle plates on LOD1, rock sheets on the steep bank again') 1 1280
New-Sheet 'Q14-02-harbor-street' 'Layout B, the street (game camera): Q13 (top) and Q14 (bottom)' @("$V3\l1-afternoon-street.jpg", "$V4\l1-afternoon-street.jpg") @('Q13: leafy crowns behind the roofs; a planter pine reaching into the top-right corner like a frond', 'Q14: pine pads behind the roofs; the planter pine (hybrid, nearest the spawn) as dense needle tufts') 1 1280
New-Sheet 'Q14-03-corrections-close' 'The three corrections enlarged: the rock behind the lighthouse (Q12, Q13, Q14) and the planter pine in the corner (Q13, Q14)' @("$V4\crops\rock.jpg", "$V4\crops\corner.jpg") @('Rock behind the lighthouse: Q12 (rock), Q13 (all grass), Q14 (rock sheets broken by grass)', 'Top-right corner of the street view, enlarged 2.2x: Q13 frond, Q14 a smaller needle tuft') 1 1280
$BN = 'banners'
New-Sheet 'Q14-04-banner-anchor-states' 'Banner wind v3, the Anchor: Calm (in harbor, 3 s), Breeze (the v2 loop, 2 s), Fresh (at sea, 1.5 s); one loop each, 8 frames' @("$BN\anchor\anim_v3\calm-sheet.jpg", "$BN\anchor\anim_v3\breeze-sheet.jpg", "$BN\anchor\anim_v3\fresh-sheet.jpg") @('Calm: fly swing 11% of the length, stretch 1.2%, hoist still', 'Breeze: 22%, stretch 2.4%', 'Fresh: 28%, stretch 2.0% (the first try, 30% with short waves, stretched 4.8%)') 1 1280
New-Sheet 'Q14-05-banner-anchor-from-above' 'The same loops seen from straight above: the cloth edge-on, staff on the left; the wave travels to the fly end' @("$BN\anchor\anim_v3\calm-top.jpg", "$BN\anchor\anim_v3\breeze-top.jpg", "$BN\anchor\anim_v3\fresh-top.jpg") @('Calm', 'Breeze', 'Fresh') 1 1280
New-Sheet 'Q14-06-banners-fresh' 'All six banners in the Fresh state (at sea): each has its own wave timing' @("$BN\anchor\anim_v3\fresh-sheet.jpg", "$BN\compass-rose\anim_v3\fresh-sheet.jpg", "$BN\crossed-oars\anim_v3\fresh-sheet.jpg", "$BN\gull-and-wave\anim_v3\fresh-sheet.jpg", "$BN\lighthouse\anim_v3\fresh-sheet.jpg", "$BN\plain-pennant\anim_v3\fresh-sheet.jpg") @('Anchor', 'Compass Rose', 'Crossed Oars', 'Gull and Wave', 'Lighthouse', 'Plain Pennant') 2 760
New-Sheet 'Q14-07-banners-calm' 'All six banners in the Calm state (moored in the harbor)' @("$BN\anchor\anim_v3\calm-sheet.jpg", "$BN\compass-rose\anim_v3\calm-sheet.jpg", "$BN\crossed-oars\anim_v3\calm-sheet.jpg", "$BN\gull-and-wave\anim_v3\calm-sheet.jpg", "$BN\lighthouse\anim_v3\calm-sheet.jpg", "$BN\plain-pennant\anim_v3\calm-sheet.jpg") @('Anchor', 'Compass Rose', 'Crossed Oars', 'Gull and Wave', 'Lighthouse', 'Plain Pennant') 2 760
$B3 = 'islands\board\renders_v3'; $B2 = 'islands\board\renders_v2'
New-Sheet 'Q14-08-board-game-camera' 'Board v3 from the game''s strategy camera (52 degrees down): the start at 600 studs, 300, the closest at 140, and overhead' @("$B3\02-start-600.jpg", "$B3\03-mid-300.jpg", "$B3\04-closest-140.jpg", "$B3\01-overhead.jpg") @('Start, 600 studs', '300 studs', 'Closest, 140 studs', 'Overhead (the 21 islands, unchanged layout)') 2 760
New-Sheet 'Q14-09-board-islands' 'Board v3 close views: island kit v3 houses, the approved board pine, look-dev materials' @("$B3\05-home-harbor.jpg", "$B3\06-neutral-cove.jpg", "$B3\07-great-port.jpg", "$B3\08-fortified.jpg") @('Home harbor (seat ring, ship)', 'Neutral cove with the fort demo', 'Great port', 'Fortified island') 2 760
New-Sheet 'Q14-10-board-ship-reef-phone' 'Board v3: the ship''s scale, a reef, and the phone screen shape at 600 and 140 studs' @("$B3\09-ship-scale.jpg", "$B3\12-reef.jpg", "$B3\10-phone-600.jpg", "$B3\11-phone-140.jpg") @('Ship beside its home island', 'Reef', 'Phone, 600 studs', 'Phone, 140 studs') 2 760
New-Sheet 'Q14-11-board-v2-v3' 'Board v2 (Q8, clay colours, left) against board v3 (right), same cameras' @("$B2\05-home-harbor.jpg", "$B3\05-home-harbor.jpg", "$B2\04-closest-140.jpg", "$B3\04-closest-140.jpg") @('v2 home harbor', 'v3 home harbor', 'v2 at 140 studs', 'v3 at 140 studs') 2 760
# Q15 (5 Dec, after the consolidated review): the four approved landmarks in their final baked materials with LODs,
# The Gull and The Whale minor geometry corrections, figurehead Stage B (materials, LODs) for the Plain Bow, Gull, Whale
$LM = @(@('tavern-v2', 'Tavern', '12,984', '10,133'), @('chandler-shop-v2', 'Chandler''s shop', '15,436', '12,798'), @('warehouse-v2', 'Warehouse', '17,508', '12,831'), @('merchant-house-v2', 'Merchant house', '17,956', '14,950'))
for ($i = 0; $i -lt $LM.Count; $i++) { $m = $LM[$i]; $d = "$H\$($m[0])"
  New-Sheet "Q15-0$($i + 1)-$($m[0])" "$($m[1]): final baked materials (shared Q13 sets) and LODs. LOD0 $($m[2]) / LOD1 $($m[3]) triangles" @("$d\renders_baked\m1-neutral-three-quarter.jpg", "$d\renders_baked\m3-afternoon-three-quarter.jpg", "$d\renders_baked\m4-afternoon-street.jpg", "$d\renders_lods\l0-close.jpg", "$d\renders_lods\l1-close.jpg", "$d\renders_lods\d2-lod1-45m.jpg") @('Neutral daylight (judging colour)', 'Late afternoon', 'Street level, game camera height', "LOD0 (flat colours, geometry check)", "LOD1: tagged small detail removed", 'LOD1 at 45 m') 3 540 }
$FH = 'figureheads'
New-Sheet 'Q15-05-gull-pass5' 'The Gull, minor corrections (clay): pass 4 (top) and pass 5 (bottom). Longer, deeper hooked beak; smaller narrow head held higher; small set-in eyes. Wings and mount unchanged' @("$FH\gull\renders\2-side.jpg", "$FH\gull\renders\5-installed-close.jpg", "$FH\gull\renders\1-front.jpg", "$FH\gull\renders_pass5\2-side.jpg", "$FH\gull\renders_pass5\5-installed-close.jpg", "$FH\gull\renders_pass5\1-front.jpg") @('Pass 4, side', 'Pass 4 on the bow', 'Pass 4, front', 'Pass 5, side', 'Pass 5 on the bow (rigging check: clear)', 'Pass 5, front') 3 540
New-Sheet 'Q15-06-whale-pass3' 'The Whale, minor corrections (clay): pass 2 (top) and pass 3 (bottom). One head block (no forehead ledge) with a sloping nape; carved almond eye with lids and brow; banded volutes and leaf ribs on the corbel' @("$FH\whale\renders\2-side.jpg", "$FH\whale\renders\5-installed-close.jpg", "$FH\whale\renders\1-front.jpg", "$FH\whale\renders_pass3\2-side.jpg", "$FH\whale\renders_pass3\5-installed-close.jpg", "$FH\whale\renders_pass3\1-front.jpg") @('Pass 2, side', 'Pass 2 on the bow', 'Pass 2, front', 'Pass 3, side', 'Pass 3 on the bow (rigging check: clear)', 'Pass 3, front (the volutes read as flat bands from dead ahead)') 3 540
# Q16 (5 Dec, priority 3 of the consolidated review): Sea Serpent and Kraken geometry revisions, the Lady full sculpture.
New-Sheet 'Q16-01-serpent-pass2' 'Sea Serpent, geometry revision (clay): pass 1 (top), pass 2 (middle), the model sheet (bottom). Dragon head, leaf crest, dorsal fins, frills, belly plates, tail curl; S pose, coil and mount kept' @("$FH\sea-serpent\renders\2-side.jpg", "$FH\sea-serpent\renders\1-front.jpg", "$FH\sea-serpent\renders\5-installed-close.jpg", "$FH\sea-serpent\renders_pass2\2-side.jpg", "$FH\sea-serpent\renders_pass2\1-front.jpg", "$FH\sea-serpent\renders_pass2\5-installed-close.jpg", "..\TIDEWRIGHT_Art_Pack\05_Figureheads\Model_Sheets\sea_serpent_four_views.png", "$FH\sea-serpent\renders_pass2\3-three-quarter.jpg", "$FH\sea-serpent\renders_pass2\4-wire.jpg") @('Pass 1, side', 'Pass 1, front', 'Pass 1 on the bow', 'Pass 2, side', 'Pass 2, front', 'Pass 2 on the bow (rigging check: clear)', 'Model sheet (reference)', 'Pass 2, three-quarter', 'Pass 2, wireframe') 3 540
New-Sheet 'Q16-02-kraken-pass2' 'The Kraken, geometry revision (clay): pass 1 (top), pass 2 (middle), the model sheet (bottom). Fluted pointed mantle, scowling brows, deep lidded eyes, eight tapered arms in a symmetric pattern, sucker rows, corbel scrolls' @("$FH\kraken\renders\2-side.jpg", "$FH\kraken\renders\1-front.jpg", "$FH\kraken\renders\5-installed-close.jpg", "$FH\kraken\renders_pass2\2-side.jpg", "$FH\kraken\renders_pass2\1-front.jpg", "$FH\kraken\renders_pass2\5-installed-close.jpg", "..\TIDEWRIGHT_Art_Pack\05_Figureheads\Model_Sheets\kraken_four_views.png", "$FH\kraken\renders_pass2\3-three-quarter.jpg", "$FH\kraken\renders_pass2\4-wire.jpg") @('Pass 1, side', 'Pass 1, front', 'Pass 1 on the bow', 'Pass 2, side', 'Pass 2, front', 'Pass 2 on the bow (rigging check: clear)', 'Model sheet (reference)', 'Pass 2, three-quarter', 'Pass 2, wireframe') 3 540
New-Sheet 'Q16-03-lady-pass2' 'Lady of the Lantern, geometry revision (clay): pass 1 (top), pass 2 (middle), the model sheet (bottom). Full sculpture on the approved pose: face, hair, hands, gown and overdress, sash, cloak, detailed lantern' @("$FH\lady-of-the-lantern\renders\2-side.jpg", "$FH\lady-of-the-lantern\renders\1-front.jpg", "$FH\lady-of-the-lantern\renders\5-installed-close.jpg", "$FH\lady-of-the-lantern\renders_pass2\2-side.jpg", "$FH\lady-of-the-lantern\renders_pass2\1-front.jpg", "$FH\lady-of-the-lantern\renders_pass2\5-installed-close.jpg", "..\TIDEWRIGHT_Art_Pack\05_Figureheads\Model_Sheets\lady_of_the_lantern_four_views.png", "$FH\lady-of-the-lantern\renders_pass2\3-three-quarter.jpg", "$FH\lady-of-the-lantern\renders_pass2\4-wire.jpg") @('Pass 1, side', 'Pass 1, front', 'Pass 1 on the bow', 'Pass 2, side', 'Pass 2, front', 'Pass 2 on the bow (rigging check: clear)', 'Model sheet (reference)', 'Pass 2, three-quarter', 'Pass 2, wireframe') 3 540
New-Sheet 'Q16-04-lady-details' 'Lady of the Lantern, pass 2 close-ups (clay): face, hair, the raised hand and the lantern (it hangs plumb), the brooch and the overdress' @("$FH\lady-of-the-lantern\renders_pass2\7-detail-front.jpg", "$FH\lady-of-the-lantern\renders_pass2\8-detail-three-quarter.jpg") @('Close-up, front', 'Close-up, three-quarter') 2 760
# Q19 (6 Dec, Q18 direction): the stronger great port, three LODs, board v4 assembly. Preview renders (8 samples, half size)
$K5P = 'islands\kit_v5\preview'; $B4P = 'islands\board\renders_v4_preview'; $K4R = 'islands\kit_v4\renders'
New-Sheet 'Q19-01-great-port' 'The great port, kit v4 to v5: a wider quay lined with gable-fronted warehouses and the custom house, a harbor crane, cargo, a covered building slip, terrace rows, a coastal battery, a stronger fort. Preview renders (8 samples, half size); look-dev, not Roblox' @("$K4R\k07-great.jpg", "$K5P\m07-great.jpg", "$K5P\m15-great-harbor.jpg", "$K5P\m10-fort.jpg") @('Before: kit v4 (Q18, full render)', 'After: kit v5 great port (preview)', 'The harbor: crane, lighter, cargo, slip, battery (preview)', 'The fort: higher walls, guns, taller keep (preview)') 2 760
New-Sheet 'Q19-02-island-lods' 'Three detail levels per island: the great port at LOD0 (10,951 triangles), LOD1 (4,978) and LOD2 (1,475) from the same close camera (the worst case for the lighter levels), and LOD1 at the closest game camera. Preview renders' @("$K5P\m07-great.jpg", "$K5P\m13-great-lod1.jpg", "$K5P\m14-great-lod2.jpg", "$K5P\m03-great-140-lod1.jpg") @('LOD0 showcase: 10,951', 'LOD1 closest zoom: 4,978', 'LOD2 full board: 1,475', 'LOD1 at the game camera, 140 studs') 2 760
New-Sheet 'Q19-03-board-v4' 'Board v4: the kit v5 islands on the 21-island board (Map.luau positions, 45 lanes, rings, ships and board v3 cameras unchanged); every island its own seed and town, every second mirrored. Preview renders' @("$B4P\02-start-600.jpg", "$B4P\03-mid-300.jpg", "$B4P\04-closest-140.jpg", "$B4P\11-phone-140.jpg") @('Start view, 600 studs (LOD2)', 'Mid view, 300 studs (LOD1)', 'Closest view, 140 studs (LOD1)', 'Phone, landscape, 140 studs') 2 760
New-Sheet 'Q19-04-board-forts' 'Forts are a gameplay piece (6 coin, +1 defence): on the board the great port keeps its keep and flag, and the fort walls are a separate object shown when a fort is built (here on G2 only). From above and on a phone at 600 studs. Preview renders' @("$B4P\07-great-port.jpg", "$B4P\08-fortified.jpg", "$B4P\01-overhead.jpg", "$B4P\10-phone-600.jpg") @('G1 without a fort: the keep', 'G2 with a fort built', 'From above: all 21 inside their rings (LOD2)', 'Phone, landscape, 600 studs') 2 760
# Q20 (6 Dec, the owner's Q19 decisions A, B, A, A): forts only when built, islands turned for the gameplay camera, board v5. Full renders
$K6R = 'islands\kit_v6\renders'; $B5R = 'islands\board\renders_v5'
New-Sheet 'Q20-01-forts-home-great' 'Forts appear only when a player builds one (decision A). Without and with a constructed fort, from the game''s closest zoom (140 studs; an enlarged crop of the same camera, LOD1). The site stays natural ground until a fort is built. Full renders; look-dev, not Roblox' @("$K6R\n01-home-without-fort.jpg", "$K6R\n02-home-with-fort.jpg", "$K6R\n03-great-without-fort.jpg", "$K6R\n04-great-with-fort.jpg") @('Home harbor, no fort: the north hill is open meadow', 'Home harbor, fort built (the owner''s flag)', 'Great port, no fort: the NE hilltop is clear', 'Great port, fort built') 2 760
New-Sheet 'Q20-02-forts-cove-reef' 'Forts only when built: the cove and the reef, without and with a constructed fort (140 studs, enlarged crop, LOD1). On both the fort is a sea fort: its foundation rises from the shallows. Full renders' @("$K6R\n05-cove-without-fort.jpg", "$K6R\n06-cove-with-fort.jpg", "$K6R\n07-reef-without-fort.jpg", "$K6R\n08-reef-with-fort.jpg") @('Cove, no fort', 'Cove, fort on the tip of the west arm, at the cove mouth', 'Reef, no fort (beacon on the east rise)', 'Reef, fort on the main rock') 2 760
New-Sheet 'Q20-03-fort-architecture' 'One fort architecture on every island: five bastions in coursed masonry, cordon and parapet with guns, sentry boxes, gatehouse, square keep with a pyramid roof and the owner''s flag; sized to the island and standing on its own foundation that follows the ground. LOD0 close views; a fort is about 1.2k triangles (LOD1 1.1k, LOD2 0.25k)' @("$K6R\n09-fort-home.jpg", "$K6R\n10-fort-great.jpg", "$K6R\n11-fort-cove.jpg", "$K6R\n12-fort-reef.jpg") @('Home: the north hill, a low plinth', 'Great port: the NE hilltop', 'Cove: a water gate and a landing stage', 'Reef: rising from the shallows, a ramp down to a landing') 2 760
New-Sheet 'Q20-04-board-game-camera' 'Board v5: every island turned for the gameplay camera (decision B), the game''s strategy camera from seat 4 (home H4 at the bottom): the start framing as in the game (0.6 x the home, 600 studs), then 300 and 140; and seat 1''s start view. LOD per island (LOD1 within 300 studs). Demo state: forts on H4, C3, R5, G2; C3 and G2 owned' @("$B5R\02-start-600.jpg", "$B5R\03-mid-300.jpg", "$B5R\04-closest-140.jpg", "$B5R\07-seat1-start-600.jpg") @('Seat 4 start, 600 studs (all LOD2)', 'Seat 4, 300 studs (one island at LOD1)', 'Seat 4, closest 140 studs (four at LOD1)', 'Seat 1 start: the harbors near seat 1 face it (the render sun glares)') 2 760
New-Sheet 'Q20-05-board-phone-overhead' 'Board v5 on a phone (landscape 19.5:9, the same framing), from above, and a ship at its harbor: the berth turns with the island, at the harbor mouth, outside the ring and at least 25 degrees off every lane' @("$B5R\05-phone-600.jpg", "$B5R\06-phone-140.jpg", "$B5R\01-overhead.jpg", "$B5R\12-ship-at-harbor.jpg") @('Phone, start, 600 studs', 'Phone, closest, 140 studs', 'From above: 21 islands, 45 lanes, rings unchanged; harbors turned', 'H4''s ship at its harbor mouth') 2 760
New-Sheet 'Q20-06-board-islands' 'Board v5: one island of each kind with a fort built (demo state), seen from the side its harbor faces; forts fly the owner''s colour and stay distinct from towns, lighthouses and watchtowers' @("$B5R\08-home-H4.jpg", "$B5R\09-cove-C3-fort.jpg", "$B5R\10-great-G2-fort.jpg", "$B5R\11-reef-R5-fort.jpg") @('H4 home harbor (seat 4)', 'C3 cove, fort on the west arm (demo owner seat 4)', 'G2 great port, fort on the hilltop (demo owner seat 5)', 'R5 reef, a sea fort (seat 5)') 2 760
New-Sheet 'Q20-07-kit-v6' 'Kit v6 without forts: the four islands at 300 studs (LOD1), and the great port up close: warehouses, custom house, crane, slip, the watchtower that replaced the gun battery, the clear hilltop' @("$K6R\n13-lineup-300-lod1.jpg", "$K6R\n14-great-no-fort.jpg") @('The four islands at 300 studs, LOD1', 'The great port without a fort (LOD0)') 2 760
# Q18 (5-6 Dec, priority 5): the island environment kit v4, four benchmark islands
$K4 = 'islands\kit_v4\renders'; $V3 = 'islands\board\renders_v3'
New-Sheet 'Q18-01-kit-overview' 'Island kit v4: the four benchmark islands (home harbor, great port, cove, reef) at the game camera and from above, and the board LOD. Cycles look-dev in the board v3 colours with the moodier v4 sea; not Roblox' @("$K4\k01-lineup-300.jpg", "$K4\k11-overhead.jpg", "$K4\k12-board-lod-600.jpg", "$V3\03-mid-300.jpg") @('v4 at the game camera, 300 studs', 'v4 from above: every island inside its ring', 'v4 board LODs at the start view, 600 studs', 'Before: board v3 at 300 studs') 2 760
New-Sheet 'Q18-02-home-harbor' 'Home harbor, before and after: from a raised round platform to a high island with a harbor inlet between two headlands, a town on terraces up the valley, broken cliffs and sea stacks on the weather side, the lighthouse and a watchtower' @("$V3\05-home-harbor.jpg", "$K4\k06-home.jpg", "$K4\k02-home-140.jpg", 'islands\benchmarks\renders\b-home-close.jpg') @('Before: board v3 home', 'After: kit v4 home harbor', 'v4 at the closest game camera (140 studs)', 'Before: Q7 benchmark (clay)') 2 760
New-Sheet 'Q18-03-great-port-fort' 'Great port and fort: a harbor basin with quay, breakwater and harbor light, warehouses and the custom house on the quay, the town on the slope, and a bastioned fort (coursed masonry, sentry boxes, gatehouse, keep and flag) on the hill, clear of trees' @("$V3\07-great-port.jpg", "$K4\k07-great.jpg", "$K4\k10-fort.jpg", "$K4\k03-great-140.jpg") @('Before: board v3 great port', 'After: kit v4 great port', 'The fort', 'v4 at the closest game camera (140 studs)') 2 760
New-Sheet 'Q18-04-cove-reef' 'Cove and reef: a crescent round a sandy bay with a fishing hamlet, boats, jetty, net racks and a windmill; and low tilted rock slabs with channels, a beacon and an old wreck' @("$V3\06-neutral-cove.jpg", "$K4\k08-cove.jpg", "$V3\12-reef.jpg", "$K4\k09-reef.jpg") @('Before: board v3 cove', 'After: kit v4 cove', 'Before: board v3 reef', 'After: kit v4 reef') 2 760
# Q17 (5 Dec, priority 4 of the consolidated review): the living whale's skin, LODs and motion prototype.
$AW = 'ambient-whale'
New-Sheet 'Q17-01-whale-skin' 'Living sperm whale, Stage B (Cycles): natural grey skin baked into one texture set. Mottled tonal variation, paler belly, the wrinkled skin behind the head, a few pale scars on the head, cream lips, wet roughness' @("$AW\renders_stageb\w1-neutral-three-quarter.jpg", "$AW\renders_stageb\w3-neutral-head.jpg", "$AW\renders_stageb\w4-afternoon-surfacing.jpg", "$AW\renders_stageb\w2-neutral-side.jpg") @('Neutral daylight, three-quarter', 'The head: scars, lips, eye', 'Surfacing in the bay, late afternoon', 'Side') 2 760
New-Sheet 'Q17-02-whale-lods-maps' 'Living whale: gameplay LODs (LOD0 4,820 / LOD1 1,500 / LOD2 599 triangles, top to bottom) and the baked maps (1024; a 512 copy for LOD1/LOD2)' @("$AW\renders_stageb\w5-lods-side.jpg", "$AW\tex\ambient-whale_albedo.png", "$AW\tex\ambient-whale_normal.png", "$AW\tex\ambient-whale_roughness.png") @('LOD0, LOD1, LOD2 (side)', 'Albedo', 'Normal (tangent space, OpenGL +Y)', 'Roughness (wet: mostly 0.25-0.45)') 2 760
New-Sheet 'Q17-03-whale-motion' 'Living whale motion prototype (Blender preview, Workbench): surface and breathe (top), swim loop (middle), dive (bottom). The white puff is a placeholder for the game spout; the water is see-through so the whole motion shows' @("$AW\anim\sheet-surface.png", "$AW\anim\sheet-swim.png", "$AW\anim\sheet-dive.png") @('Surface: rises nose-up, levels, breathes at frame 120 (the spout), rests', 'Swim: 4 s loop, the wave grows from head to flukes (loop check: clean)', 'Dive: rounds the back, head down, flukes up, slides under') 1 1500
$FB = @(@('plain-bow', 'Plain Bow'), @('gull', 'The Gull'), @('whale', 'The Whale'))
for ($i = 0; $i -lt $FB.Count; $i++) { $d = "$FH\$($FB[$i][0])\renders_stageb"
  New-Sheet "Q15-0$($i + 7)-$($FB[$i][0])-stageb" "$($FB[$i][1]), Stage B: carved and painted materials baked into one texture set, gameplay LODs (Cycles)" @("$d\b1-neutral-three-quarter.jpg", "$d\b2-neutral-side.jpg", "$d\b3-neutral-front.jpg", "$d\b4-afternoon-on-the-bow.jpg", "$d\b5-afternoon-18m.jpg", "$d\b6-lods-side.jpg") @('Neutral daylight, three-quarter', 'Neutral, side', 'Neutral, front', 'On the approved ship, late afternoon', 'About 18 m (51 studs), LOD1', 'LOD0, LOD1, LOD2') 3 540 }

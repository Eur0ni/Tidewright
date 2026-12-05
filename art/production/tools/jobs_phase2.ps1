# Phase 2 jobs for blendrun.ps1, in the order to run them: light geometry previews (Workbench) first, material
# renders after. Dir is relative to art/production; Out is relative to Dir.
$lm = @('merchant-house-v2', 'tavern-v2', 'chandler-shop-v2', 'warehouse-v2')
$arch = @('1-front-elevation.jpg', '2-street-level.jpg', '3-three-quarter.jpg', '4-rear.jpg', '5-roof-level.jpg', '6-wire.jpg', '7-side.jpg')
$jobs = @()
$jobs += @{ Name = 'canopy-review'; Group = 'canopy'; Dir = 'harbor'; Args = @('-b', '--factory-startup', '--python', 'canopy_review.py', '--', 'canopy-v2\renders')
            Out = @('canopy-v2\renders\canopy-check.json') + (@('v1', 'v2') | ForEach-Object { $v = $_; @('1-entrance', '2-player-height', '3-overhead', '4-three-quarter', '5-side', '6-seated') | ForEach-Object { "canopy-v2\renders\$v-$_.jpg" } }) }
$jobs += @{ Name = 'landmarks-build'; Group = 'landmarks'; Dir = 'harbor'; Args = @('-b', '--factory-startup', '--python', 'build_landmarks.py')
            Out = ($lm | ForEach-Object { "$_\$_.blend" }) }
foreach ($n in $lm) {
  $jobs += @{ Name = "render-$n"; Group = 'landmarks'; Dir = 'harbor'; Args = @('-b', "$n\$n.blend", '--factory-startup', '--python', 'render_arch.py', '--', "$n\renders")
              Out = ($arch | ForEach-Object { "$n\renders\$_" }) }
}
foreach ($v in @('A', 'B')) {
  $jobs += @{ Name = "compose-$v"; Group = 'compose'; Dir = 'harbor'; Args = @('-b', '--factory-startup', '--python', 'compose_harbor.py', '--', $v)
              Out = @("composed\$v\harbor_$v.blend", "composed\$v\layout-facts.json") }
  $jobs += @{ Name = "render-compose-$v"; Group = 'compose'; Dir = 'harbor'; Args = @('-b', "composed\$v\harbor_$v.blend", '--factory-startup', '--python', 'render_compose.py', '--', "composed\$v\renders")
              Out = (@('c01-plan-walks', 'c02-spawn-camera-20studs', 'c02-spawn-camera-17studs', 'c03-player-eye', 'c04-from-the-sea', 'c05-elevated',
                       'c06-captains-area', 'c07-chandler-corner', 'c08-ship-berth', 'c09-lighthouse-view', 'c10-from-the-lane') | ForEach-Object { "composed\$v\renders\$_.jpg" }) }
}
$jobs += @{ Name = 'islands-build'; Group = 'islands'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_benchmarks.py', '--', 'lineup')
            Out = @('benchmarks\benchmarks.blend', 'benchmarks\trees.blend', 'benchmarks\benchmark-facts.json') }
$jobs += @{ Name = 'islands-render'; Group = 'islands'; Dir = 'islands'; Args = @('-b', 'benchmarks\benchmarks.blend', '--factory-startup', '--python', 'render_benchmarks.py', '--', 'benchmarks\renders')
            Out = (@('b-home-close', 'b-great-close', 'b-cove-close', 'b-reef-close', 'b-overhead', 'b-game-300', 'b-game-140-home', 'b-game-140-great',
                     'b-phone-140-cove-reef', 'b-fort-yaw90', 'b-fort-yaw180', 'b-fort-yaw270', 'b-600-full', 'b-600-board-lod', 'b-home-board-lod-close') | ForEach-Object { "benchmarks\renders\$_.jpg" }) }
$jobs += @{ Name = 'trees-render'; Group = 'islands'; Dir = 'islands'; Args = @('-b', 'benchmarks\trees.blend', '--factory-startup', '--python', 'render_benchmarks.py', '--', 'benchmarks\renders', 'trees')
            Out = @('benchmarks\renders\t1a-umbrella-maritime.jpg', 'benchmarks\renders\t1b-windswept-young.jpg', 'benchmarks\renders\t1c-old-pines.jpg', 'benchmarks\renders\t2-trees-three-quarter.jpg') }
$jobs += @{ Name = 'board-v2-build'; Group = 'board'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_board_v2.py')
            Out = @('board\board_v2.blend', 'board\board-v2-facts.json') }
$jobs += @{ Name = 'board-v2-render'; Group = 'board'; Dir = 'islands'; Args = @('-b', 'board\board_v2.blend', '--factory-startup', '--python', 'render_board.py', '--', 'board\renders_v2')
            Out = (@('01-overhead', '02-start-600', '03-mid-300', '04-closest-140', '05-home-harbor', '06-neutral-cove', '07-great-port', '08-fortified',
                     '09-ship-scale', '10-phone-600', '11-phone-140', '12-reef') | ForEach-Object { "board\renders_v2\$_.jpg" }) }
$ship = '..\..\..\prototypes\blender-ship\tidewright_ship.blend'
$jobs += @{ Name = 'stern-scene'; Group = 'stern'; Dir = 'lanterns'; Args = @('-b', $ship, '--factory-startup', '--python', 'make_stern_scene.py')
            Out = @('stern_scene.blend', 'stern-scene-facts.json') }
$jobs += @{ Name = 'texture-test-frame'; Group = 'stern'; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', 'brass', 'brass\renders_textured', 'shots=afternoon', 'samples=8', 'pct=40', 'tag=test-')
            Out = @('brass\renders_textured\test-t4-installed-afternoon.jpg') }
$shotfile = @{ front = 't1-front.jpg'; '34' = 't2-three-quarter.jpg'; detail = 't3-detail.jpg'; afternoon = 't4-installed-afternoon.jpg'; dusk = 't5-installed-dusk.jpg' }
$lanshots = [ordered]@{ 'brass' = @('afternoon', 'dusk'); 'sea-green' = @('afternoon'); 'harbor-red' = @('front', 'detail', 'afternoon', 'dusk');
               'moonlight' = @('front', 'detail', 'afternoon'); 'storm' = @('front', 'detail', 'afternoon'); 'twin' = @('front', '34', 'afternoon', 'dusk') }
foreach ($ln in $lanshots.Keys) { foreach ($sh in $lanshots[$ln]) {
  $jobs += @{ Name = "lan-$ln-$sh"; Group = 'lanterns'; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', $ln, "$ln\renders_textured", "shots=$sh", 'samples=28')
              Out = @("$ln\renders_textured\$($shotfile[$sh])") } } }
foreach ($sh in @('n34', 'ndetail', 'a34', 'astreet')) {
  $jobs += @{ Name = "house-$sh"; Group = 'house'; Dir = 'harbor'; Args = @('-b', 'harbor-house\harbor-house.blend', '--factory-startup', '--python', 'texture_harbor.py', '--', 'harbor-house\renders_textured', "shots=$sh", 'samples=28')
              Out = @("harbor-house\renders_textured\$(@{ n34 = 'm1-neutral-three-quarter.jpg'; ndetail = 'm2-neutral-door-detail.jpg'; a34 = 'm3-afternoon-three-quarter.jpg'; astreet = 'm4-afternoon-street.jpg' }[$sh])") }
}
foreach ($bn in @('anchor', 'compass-rose', 'crossed-oars', 'gull-and-wave', 'lighthouse', 'plain-pennant')) {
  $jobs += @{ Name = "banner-$bn-stageb"; Group = "banner-$bn"; Dir = 'banners'; Args = @('-b', '--factory-startup', '--python', 'banner_stageb.py', '--', $bn)
              Out = @("$bn\${bn}_banner_stageb.blend", "$bn\anim-facts.json", "$bn\tex\${bn}_cloth_albedo.png") }
  $jobs += @{ Name = "banner-$bn-anim"; Group = "banner-$bn"; Dir = 'banners'; Args = @('-b', "$bn\${bn}_banner_stageb.blend", '--factory-startup', '--python', 'render_banner_anim.py', '--', "$bn\anim")
              Out = @("$bn\anim\f00.jpg", "$bn\anim\f52.jpg", "$bn\anim\wind_0000-0119.mp4") }
}
$jobs += @{ Name = 'mast-scene'; Group = 'mast'; Dir = 'lanterns'; Args = @('-b', $ship, '--factory-startup', '--python', 'make_stern_scene.py', '--', 'mast')
            Out = @('mast_scene.blend', 'mast-scene-facts.json') }
$jobs += @{ Name = 'banner-anchor-stills'; Group = 'mast'; Dir = 'banners'; Args = @('-b', '..\lanterns\mast_scene.blend', '--factory-startup', '--python', 'banner_ship_stills.py', '--', 'anchor', 'anchor\stills_textured', 'samples=28')
            Out = @('anchor\stills_textured\s1-cloth-neutral.jpg', 'anchor\stills_textured\s2-masthead-afternoon.jpg') }
$jobs += @{ Name = 'banner-anchor-stills-v2'; Group = 'mast'; Dir = 'banners'; Args = @('-b', '..\lanterns\mast_scene.blend', '--factory-startup', '--python', 'banner_ship_stills.py', '--', 'anchor', 'anchor\stills_textured_v2', 'samples=28')
            Out = @('anchor\stills_textured_v2\s1-cloth-neutral.jpg', 'anchor\stills_textured_v2\s2-masthead-afternoon.jpg') }
foreach ($s in 1, 2) { $jobs += @{ Name = "material-library-$s"; Group = 'matlib'; Dir = 'tools'; Args = @('-b', '--factory-startup', '--python', 'render_matlib.py', '--', "..\harbor\harbor-house\renders_textured\m0-material-library-$s.jpg", "set=$s")
            Out = @("..\harbor\harbor-house\renders_textured\m0-material-library-$s.jpg") } }
# Harbor material library v2 (3 Dec): rubble walls, chalky paint with grain, windows with rooms. Quick tests first,
# then the benchmark house at the v1 cameras, then the other approved buildings (geometry approved) with palettes.
$hshot = @{ n34 = 'm1-neutral-three-quarter.jpg'; ndetail = 'm2-neutral-door-detail.jpg'; a34 = 'm3-afternoon-three-quarter.jpg'; astreet = 'm4-afternoon-street.jpg'; aroof = 'm5-afternoon-roof.jpg'; nwin = 'm6-neutral-window.jpg' }
foreach ($sh in @('ndetail', 'a34', 'nwin')) {
  $jobs += @{ Name = "hv2test-$sh"; Group = 'hv2test'; Dir = 'harbor'; Args = @('-b', 'harbor-house\harbor-house.blend', '--factory-startup', '--python', 'texture_harbor.py', '--', 'harbor-house\renders_v2_test', "shots=$sh", 'samples=12', 'pct=60', 'recipe=v2')
              Out = @("harbor-house\renders_v2_test\$($hshot[$sh])") } }
foreach ($sh in @('n34', 'ndetail', 'a34', 'astreet', 'nwin')) {
  $jobs += @{ Name = "hv2-$sh"; Group = 'hv2'; Dir = 'harbor'; Args = @('-b', 'harbor-house\harbor-house.blend', '--factory-startup', '--python', 'texture_harbor.py', '--', 'harbor-house\renders_textured_v2', "shots=$sh", 'samples=28', 'recipe=v2')
              Out = @("harbor-house\renders_textured_v2\$($hshot[$sh])") } }
$jobs += @{ Name = 'material-library-3'; Group = 'matlib3'; Dir = 'tools'; Args = @('-b', '--factory-startup', '--python', 'render_matlib.py', '--', '..\harbor\harbor-house\renders_textured_v2\m0-material-library-3.jpg', 'set=3')
            Out = @('..\harbor\harbor-house\renders_textured_v2\m0-material-library-3.jpg') }
# Timber v2 and cobbles v2 (3 Dec evening, before the bakes): preview, then full quality
$jobs += @{ Name = 'material-library-4-preview'; Group = 'matlib4p'; Dir = 'tools'; Args = @('-b', '--factory-startup', '--python', 'render_matlib.py', '--', '..\harbor\harbor-house\renders_textured_v2\preview\m0-material-library-4.jpg', 'set=4', 'samples=8')
            Out = @('..\harbor\harbor-house\renders_textured_v2\preview\m0-material-library-4.jpg') }
$jobs += @{ Name = 'material-library-4'; Group = 'matlib4'; Dir = 'tools'; Args = @('-b', '--factory-startup', '--python', 'render_matlib.py', '--', '..\harbor\harbor-house\renders_textured_v2\m0-material-library-4.jpg', 'set=4', 'samples=28')
            Out = @('..\harbor\harbor-house\renders_textured_v2\m0-material-library-4.jpg') }
$bpal = [ordered]@{ 'townhouse-narrow' = 'green'; 'townhouse-wide' = 'red'; 'fisherman-cottage' = 'cream'; 'lighthouse' = 'blue' }
foreach ($bd in $bpal.Keys) { foreach ($sh in @('n34', 'a34')) {
  $jobs += @{ Name = "bv2-$bd-$sh"; Group = "bv2-$bd"; Dir = 'harbor'; Args = @('-b', "$bd\$bd.blend", '--factory-startup', '--python', 'texture_harbor.py', '--', "$bd\renders_textured", "shots=$sh", 'samples=28', 'recipe=v2', "palette=$($bpal[$bd])")
              Out = @("$bd\renders_textured\$($hshot[$sh])") } } }
# Lantern game texture sets: the five approved singles (the Twin stays at geometry review), then the same cameras and
# light as the material pictures, on the baked lanterns (a fair before/after). Brass first, with a cheap test frame.
foreach ($ln in @('brass', 'sea-green', 'harbor-red', 'moonlight', 'storm')) {
  $jobs += @{ Name = "bake-$ln"; Group = "lbake-$ln"; Dir = 'lanterns'; Args = @('-b', "$ln\${ln}_lantern.blend", '--factory-startup', '--python', 'bake_lanterns.py', '--', $ln)
              Out = @("$ln\${ln}_lantern_baked.blend", "$ln\tex\$ln-bake-facts.json", "$ln\tex\${ln}_albedo_512.png") + (@('albedo', 'normal', 'roughness', 'metalness') | ForEach-Object { "$ln\tex\${ln}_$_.png" }) }
  if ($ln -eq 'brass') {
    $jobs += @{ Name = 'baked-test-brass'; Group = 'lbake-brass'; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', 'brass', 'brass\renders_baked', 'shots=front', 'samples=8', 'pct=40', 'tag=test-', 'blend=brass\brass_lantern_baked.blend')
                Out = @('brass\renders_baked\test-t1-front.jpg') }
  }
  foreach ($sh in @('front', 'afternoon')) {
    $jobs += @{ Name = "baked-$ln-$sh"; Group = "lbake-$ln"; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', $ln, "$ln\renders_baked", "shots=$sh", 'samples=28', "blend=$ln\${ln}_lantern_baked.blend")
                Out = @("$ln\renders_baked\$($shotfile[$sh])") }
  }
}
# Q22 (6 Dec): the Twin Lanterns' game texture set (the bracket correction v2, its approval still open), LOD1 3,000,
# then the two baked pictures on the same cameras as its provisional material pictures.
$jobs += @{ Name = 'bake-twin'; Group = 'lbake-twin'; Dir = 'lanterns'; Args = @('-b', 'twin\twin_lantern.blend', '--factory-startup', '--python', 'bake_lanterns.py', '--', 'twin', 'lod1=3000')
            Out = @('twin\twin_lantern_baked.blend', 'twin\tex\twin-bake-facts.json', 'twin\tex\twin_albedo_512.png') + (@('albedo', 'normal', 'roughness', 'metalness') | ForEach-Object { "twin\tex\twin_$_.png" }) }
foreach ($sh in @('front', 'afternoon')) {
  $jobs += @{ Name = "baked-twin-$sh"; Group = 'lbake-twin'; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', 'twin', 'twin\renders_baked', "shots=$sh", 'samples=28', 'blend=twin\twin_lantern_baked.blend')
              Out = @("twin\renders_baked\$($shotfile[$sh])") }
}
# Material corrections (3 Dec): Brass floor and Moonlight pewter on matlib weathering v2, the other three untouched.
# In order: the v1 baked close-up (the "before" for the detail camera; run before the re-bake overwrites the v1 set),
# a cheap v2 test frame, the re-bake (run with -Force: it replaces the v1 set, which stays in Git), then the same
# three cameras on the v2 set into renders_baked_v2.
foreach ($ln in @('brass', 'moonlight')) {
  $jobs += @{ Name = "v1-detail-$ln"; Group = "lfix-$ln"; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', $ln, "$ln\renders_baked", 'shots=detail', 'samples=28', "blend=$ln\${ln}_lantern_baked.blend")
              Out = @("$ln\renders_baked\t3-detail.jpg") }
  $jobs += @{ Name = "fixtest-$ln"; Group = "lfix-$ln"; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', $ln, "$ln\renders_v2_test", 'shots=detail,front', 'samples=12', 'pct=50', 'tag=test-')
              Out = @("$ln\renders_v2_test\test-t3-detail.jpg", "$ln\renders_v2_test\test-t1-front.jpg") }
  $jobs += @{ Name = "rebake-$ln"; Group = "lfix-$ln"; Dir = 'lanterns'; Args = @('-b', "$ln\${ln}_lantern.blend", '--factory-startup', '--python', 'bake_lanterns.py', '--', $ln)
              Out = @("$ln\${ln}_lantern_baked.blend", "$ln\tex\$ln-bake-facts.json", "$ln\tex\${ln}_albedo_512.png") + (@('albedo', 'normal', 'roughness', 'metalness') | ForEach-Object { "$ln\tex\${ln}_$_.png" }) }
  foreach ($sh in @('front', 'detail', 'afternoon')) {
    $jobs += @{ Name = "baked2-$ln-$sh"; Group = "lfix-$ln"; Dir = 'lanterns'; Args = @('-b', 'stern_scene.blend', '--factory-startup', '--python', 'texture_lanterns.py', '--', $ln, "$ln\renders_baked_v2", "shots=$sh", 'samples=28', "blend=$ln\${ln}_lantern_baked.blend")
                Out = @("$ln\renders_baked_v2\$($shotfile[$sh])") }
  }
}
# 3 Dec (later): LOD1 of the approved buildings (plants as one shell per flower box), the GPU check, and the material
# look-dev of layout B (dress_layout.py; compose B again first so its pieces carry the tw_* tags). The look-dev at
# full quality is the first big-scene job worth sending to the main laptop (MAIN-LAPTOP.md).
foreach ($bd in @('harbor-house', 'townhouse-narrow', 'townhouse-wide', 'fisherman-cottage', 'lighthouse')) {
  $jobs += @{ Name = "lods-$bd"; Group = 'lods'; Dir = 'harbor'; Args = @('-b', "$bd\$bd.blend", '--factory-startup', '--python', 'build_lods.py', '--', 'render=1')
              Out = @("$bd\$bd-lods.json", "$bd\$($bd)_lods.blend", "$bd\renders_lods\d2-lod1-45m.jpg") }
}
$jobs += @{ Name = 'gpu-check'; Group = 'gpu'; Dir = '.'; Args = @('-b', '--factory-startup', '--python', 'tools\gpu_check.py', '--', 'render=1')
            Out = @('review\gpu-check.json') }
$jobs += @{ Name = 'layoutlook-B-preview'; Group = 'layoutlook-preview'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_materials_preview', 'samples=12', 'pct=50')
            Out = @('l1-afternoon-street', 'l2-afternoon-from-the-sea', 'l3-afternoon-elevated' | ForEach-Object { "composed\B\renders_materials_preview\$_.jpg" }) }
foreach ($sh in @(@('street', 'l1-afternoon-street'), @('sea', 'l2-afternoon-from-the-sea'), @('elevated', 'l3-afternoon-elevated'))) {
  $jobs += @{ Name = "layoutlook-B-$($sh[0])"; Group = 'layoutlook'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_materials', "shots=$($sh[0])", 'samples=32')
              Out = @("composed\B\renders_materials\$($sh[1]).jpg") }
}

# Shared texture sets for the approved buildings (Q3 approved 3 Dec): harbor\bake\bake_sets.py, one Blender per set.
# TRIM only assembles strips that RUBBLE, LIMEWASH and FOOTING wrote, so it runs last.
foreach ($set in 'RUBBLE', 'LIMEWASH', 'PLASTER', 'DRESSED', 'SLATE', 'TIMBER', 'METAL', 'FOOTING', 'TRIM') {
    $jobs += @{ Name = "bake-$set"; Group = 'bakesets'; Dir = 'harbor\bake'; Args = @('-b', '--factory-startup', '--python', 'bake_sets.py', '--', $set, 'samples=8')
                Out = @("sets\$set\color.png") }
}


# Per-palette DETAIL atlases (shutters, doors, frames, glass, plants, pots, ring) baked from real pieces in place,
# then every approved building mapped onto the sets (LOD0 + LOD1), then the export check on the baked LOD0.
$dpal = [ordered]@{ blue = 'harbor-house'; green = 'townhouse-narrow'; red = 'townhouse-wide'; cream = 'fisherman-cottage' }
foreach ($p in $dpal.Keys) { $bd = $dpal[$p]
    $jobs += @{ Name = "detail-$p"; Group = 'bakedetail'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_lods.blend", '--factory-startup', '--python', 'bake\bake_detail.py', '--', $p, 'samples=16')
                Out = @("bake\sets\DETAIL_$p\color.png") } }
$bpretty = [ordered]@{ 'harbor-house' = 'HarborHouse'; 'townhouse-narrow' = 'TownhouseNarrow'; 'townhouse-wide' = 'TownhouseWide'; 'fisherman-cottage' = 'FishermanCottage'; 'lighthouse' = 'Lighthouse' }
foreach ($bd in $bpretty.Keys) {
    $jobs += @{ Name = "apply-$bd"; Group = 'bakeapply'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_lods.blend", '--factory-startup', '--python', 'bake\apply_bakes.py')
                Out = @("$bd\${bd}_baked.blend", "$bd\$bd-baked.json") }
    $jobs += @{ Name = "export-baked-$bd"; Group = 'bakeexport'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_baked.blend", '--factory-startup', '--python', '..\tools\export_glb.py', '--', "..\review\export-baked\$bd", "name=$($bpretty[$bd])", "objects=$($bpretty[$bd])_LOD0")
                Out = @("..\review\export-baked\$bd\$($bpretty[$bd]).glb") }
}
# The bake against the approved procedural pictures: same cameras, light and samples (harbor house close-ups and
# three-quarter; the other houses are judged in the assembled harbor)
foreach ($sh in @('ndetail', 'nwin', 'a34')) {
    $jobs += @{ Name = "baked-house-$sh"; Group = 'bakedlook'; Dir = 'harbor'; Args = @('-b', 'harbor-house\harbor-house_baked.blend', '--factory-startup', '--python', 'texture_harbor.py', '--', 'harbor-house\renders_baked', "shots=$sh", 'samples=28', 'recipe=baked', 'palette=blue')
                Out = @("harbor-house\renders_baked\$(@{ ndetail = 'm2-neutral-door-detail.jpg'; nwin = 'm6-neutral-window.jpg'; a34 = 'm3-afternoon-three-quarter.jpg' }[$sh])") } }


# 3 Dec evening (Q12): the landmark corrections in clay (new folder; the Q4 pictures stay), then layout B with the
# baked buildings, the ship's own materials, coastal water and sky, the close-up pines, gorse, rock and terrain
foreach ($n in $lm) {
  $jobs += @{ Name = "q12-render-$n"; Group = 'landmarks-q12'; Dir = 'harbor'; Args = @('-b', "$n\$n.blend", '--factory-startup', '--python', 'render_arch.py', '--', "$n\renders_q12")
              Out = ($arch | ForEach-Object { "$n\renders_q12\$_" }) }
}
$l2 = @(@('street', 'l1-afternoon-street'), @('sea', 'l2-afternoon-from-the-sea'), @('elevated', 'l3-afternoon-elevated'), @('hill', 'l4-afternoon-hillside'))
$jobs += @{ Name = 'layoutv2-B-preview'; Group = 'layoutv2-preview'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v2_preview', 'samples=12', 'pct=50', 'shots=street,sea,elevated,hill')
            Out = ($l2 | ForEach-Object { "composed\B\renders_v2_preview\$($_[1]).jpg" }) }
foreach ($sh in $l2) {
  $jobs += @{ Name = "layoutv2-B-$($sh[0])"; Group = 'layoutv2'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v2', "shots=$($sh[0])", 'samples=32')
              Out = @("composed\B\renders_v2\$($sh[1]).jpg") }
}


# the hill shot alone at preview quality (the full layoutv2 batch was stopped by the memory guard on 3 Dec, 21:46)
$jobs += @{ Name = 'layoutv2-B-hill-preview'; Group = 'layoutv2-hillprev'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v2_preview', 'samples=12', 'pct=50', 'shots=hill')
            Out = @('composed\B\renders_v2_preview\l4-afternoon-hillside.jpg') }


# 4 Dec (Q13): the tile-scale tone drift ("a faint checker in the dressed stone", Q12 review) removed from the four wall
# sets (bake_sets.py flatten; colour only, from the saved _src maps). Before (maps finished with noflatten) and after,
# same cameras: the harbor house (rubble + dressed) and the wide townhouse (limewash + dressed), street and close.
$q13shot = @{ ndetail = 'm2-neutral-door-detail.jpg'; a34 = 'm3-afternoon-three-quarter.jpg'; astreet = 'm4-afternoon-street.jpg' }
$q13pal = @{ 'harbor-house' = 'blue'; 'townhouse-wide' = 'red' }
foreach ($when in @('before', 'after')) {
  $sub = @{ before = 'renders_baked_q12maps'; after = 'renders_baked_q13' }[$when]
  foreach ($bd in @('harbor-house', 'townhouse-wide')) {
    foreach ($sh in @('ndetail', 'a34', 'astreet')) {
      $jobs += @{ Name = "q13-$when-$bd-$sh"; Group = "q13-$when"; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_baked.blend", '--factory-startup', '--python', 'texture_harbor.py', '--', "$bd\$sub", "shots=$sh", 'samples=28', 'recipe=baked', "palette=$($q13pal[$bd])")
                  Out = @("$bd\$sub\$($q13shot[$sh])") } } } }


# 4 Dec (Q13): the pine optimisation prototype (vegetation/): needle textures, one tree per style from across the
# street and at arm's length, overdraw counts, then a hillside of 8 pines (benchmark vs optimised) near and far
$jobs += @{ Name = 'veg-needles'; Group = 'veg'; Dir = 'vegetation'; Args = @('-b', '--factory-startup', '--python', 'needles.py')
            Out = @('tex\needle_cards_color.png', 'tex\needle_mass_color.png') }
foreach ($k in @('umbrella', 'maritime')) {
  foreach ($st in @('bench', 'cards', 'geometry', 'hybrid', 'lod1', 'lod2')) {
    foreach ($v in @('tree', 'close', 'od')) {
      $sh = "$v-$st-$k"
      $out = if ($v -eq 'od') { "renders\$sh-all.jpg" } else { "renders\$sh.jpg" }
      $jobs += @{ Name = "veg-$sh"; Group = "veg-$v"; Dir = 'vegetation'; Args = @('-b', '--factory-startup', '--python', 'proto_pines.py', '--', 'renders', "shot=$sh", 'samples=24')
                  Out = @($out) } } } }
foreach ($sh in @('group-bench', 'group-opt', 'far-bench', 'far-opt')) {
  $jobs += @{ Name = "veg-$sh"; Group = 'veg-hill'; Dir = 'vegetation'; Args = @('-b', '--factory-startup', '--python', 'proto_pines.py', '--', 'renders', "shot=$sh", 'samples=24')
              Out = @("renders\$sh.jpg") } }


# Q13: the harbor with the optimised ground group (compose veg=opt -> harbor_B_vegopt.blend; the Q12 file stays the
# benchmark), street and sea at full quality (the same cameras and samples as Q12's renders_v2)
$jobs += @{ Name = 'compose-B-vegopt'; Group = 'vegopt'; Dir = 'harbor'; Args = @('-b', '--factory-startup', '--python', 'compose_harbor.py', '--', 'B', 'veg=opt')
            Out = @('composed\B\harbor_B_vegopt.blend', 'composed\B\layout-facts_vegopt.json') }
foreach ($sh in @(@('street', 'l1-afternoon-street'), @('sea', 'l2-afternoon-from-the-sea'))) {
  $jobs += @{ Name = "layoutv3-B-$($sh[0])"; Group = 'layoutv3'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B_vegopt.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v3', "shots=$($sh[0])", 'samples=32')
              Out = @("composed\B\renders_v3\$($sh[1]).jpg") } }


# Q13: board-scale vegetation (studs): the board v2 pine against the new family's LOD2 / LOD1 through the game camera
foreach ($sh in @('board-old-140', 'board-lod2-140', 'board-lod1-140')) {
  $jobs += @{ Name = "veg-$sh"; Group = 'veg-board'; Dir = 'vegetation'; Args = @('-b', '--factory-startup', '--python', 'proto_pines.py', '--', 'renders', "shot=$sh", 'samples=24')
              Out = @("renders\$sh.jpg", "renders\$sh-zoom.jpg") } }


# Q14: the three vegetation corrections (compose veg=opt2 -> harbor_B_vegopt2.blend: geometry pines on the bank,
# flat needle plates, the hill decimated from the full grid), a small preview first, then the Q13 cameras at full quality
$jobs += @{ Name = 'compose-B-vegopt2'; Group = 'vegopt2'; Dir = 'harbor'; Args = @('-b', '--factory-startup', '--python', 'compose_harbor.py', '--', 'B', 'veg=opt2')
            Out = @('composed\B\harbor_B_vegopt2.blend', 'composed\B\layout-facts_vegopt2.json') }
foreach ($sh in @(@('street', 'l1-afternoon-street'), @('sea', 'l2-afternoon-from-the-sea'))) {
  $jobs += @{ Name = "layoutv4p-B-$($sh[0])"; Group = 'layoutv4p'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B_vegopt2.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v4_preview', "shots=$($sh[0])", 'samples=8', 'pct=40', 'hill=q14')
              Out = @("composed\B\renders_v4_preview\$($sh[1]).jpg") }
  $jobs += @{ Name = "layoutv4-B-$($sh[0])"; Group = 'layoutv4'; Dir = 'harbor'; Args = @('-b', 'composed\B\harbor_B_vegopt2.blend', '--factory-startup', '--python', 'dress_layout.py', '--', 'composed\B\renders_v4', "shots=$($sh[0])", 'samples=32', 'hill=q14')
              Out = @("composed\B\renders_v4\$($sh[1]).jpg") } }


# Q14: banner wind animation v3 (three wind states on the approved rig, checks, FBX + wind numbers), then previews
foreach ($bn in @('anchor', 'compass-rose', 'crossed-oars', 'gull-and-wave', 'lighthouse', 'plain-pennant')) {
  $jobs += @{ Name = "banner-$bn-v3"; Group = 'banner-v3'; Dir = 'banners'; Args = @('-b', "$bn\${bn}_banner_stageb.blend", '--factory-startup', '--python', 'banner_anim_v3.py', '--', $bn)
              Out = @("$bn\${bn}_banner_anim_v3.blend", "$bn\anim-v3-facts.json", "$bn\export\${bn}_wind.json", "$bn\export\${bn}_model.fbx") }
  $vid = if ($bn -in @('anchor', 'plain-pennant')) { 'video=1' } else { 'video=0' }
  $jobs += @{ Name = "banner-$bn-v3-preview"; Group = 'banner-v3'; Dir = 'banners'; Args = @('-b', "$bn\${bn}_banner_anim_v3.blend", '--factory-startup', '--python', 'render_banner_v3.py', '--', $bn, $vid)
              Out = @("$bn\anim_v3\calm-sheet.png", "$bn\anim_v3\breeze-sheet.png", "$bn\anim_v3\fresh-sheet.png") }
}

# Q14: the board in colour (board v3: the v3 island kit, the approved board pine, look-dev materials), one shot per job
$jobs += @{ Name = 'board-v3'; Group = 'board-v3'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_board_v3.py')
            Out = @('board\board_v3.blend', 'board\board-v3-facts.json') }
foreach ($sh in @(@('overhead', '01-overhead'), @('start-600', '02-start-600'), @('mid-300', '03-mid-300'), @('closest-140', '04-closest-140'),
                  @('home', '05-home-harbor'), @('cove', '06-neutral-cove'), @('great', '07-great-port'), @('fort', '08-fortified'),
                  @('ship', '09-ship-scale'), @('phone-600', '10-phone-600'), @('phone-140', '11-phone-140'), @('reef', '12-reef'))) {
  $jobs += @{ Name = "board-v3-$($sh[0])"; Group = 'board-v3-shots'; Dir = 'islands'; Args = @('-b', 'board\board_v3.blend', '--factory-startup', '--python', 'render_board_v3.py', '--', 'board\renders_v3', "shot=$($sh[0])", 'samples=24', 'pct=80')
              Out = @("board\renders_v3\$($sh[1]).jpg") }
  $jobs += @{ Name = "board-v3p-$($sh[0])"; Group = 'board-v3-preview'; Dir = 'islands'; Args = @('-b', 'board\board_v3.blend', '--factory-startup', '--python', 'render_board_v3.py', '--', 'board\renders_v3_preview', "shot=$($sh[0])", 'samples=8', 'pct=40')
              Out = @("board\renders_v3_preview\$($sh[1]).jpg") }
}
# 4 Dec (consolidated review): the four landmarks' final geometry approved -> LOD1, the shared sets (plus PAINTED,
# GLASS, CANVAS and COBBLES for the pieces bigger than the house atlases), mapping, export check, look renders
# (pct=80: the first full-size render left only 446 MB free with the other apps open; tavern n34 / a34 are at 100%)
$lmpretty = [ordered]@{ 'tavern-v2' = 'Tavern'; 'chandler-shop-v2' = 'ChandlerShop'; 'warehouse-v2' = 'Warehouse'; 'merchant-house-v2' = 'MerchantHouse' }
$lmpal = @{ 'tavern-v2' = 'red'; 'chandler-shop-v2' = 'green'; 'warehouse-v2' = 'blue'; 'merchant-house-v2' = 'cream' }
foreach ($set in 'PAINTED', 'GLASS', 'CANVAS', 'COBBLES') {
    $jobs += @{ Name = "bake-$set"; Group = 'lm-sets'; Dir = 'harbor\bake'; Args = @('-b', '--factory-startup', '--python', 'bake_sets.py', '--', $set, 'samples=8')
                Out = @("sets\$set\color.png") } }
foreach ($bd in $lmpretty.Keys) {
  $jobs += @{ Name = "lods-$bd"; Group = 'lm-lods'; Dir = 'harbor'; Args = @('-b', "$bd\$bd.blend", '--factory-startup', '--python', 'build_lods.py', '--', 'render=1')
              Out = @("$bd\$bd-lods.json", "$bd\$($bd)_lods.blend", "$bd\renders_lods\d2-lod1-45m.jpg") }
  $jobs += @{ Name = "apply-$bd"; Group = 'lm-apply'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_lods.blend", '--factory-startup', '--python', 'bake\apply_bakes.py')
              Out = @("$bd\${bd}_baked.blend", "$bd\$bd-baked.json") }
  $jobs += @{ Name = "export-baked-$bd"; Group = 'lm-export'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_baked.blend", '--factory-startup', '--python', '..\tools\export_glb.py', '--', "..\review\export-baked\$bd", "name=$($lmpretty[$bd])", "objects=$($lmpretty[$bd])_LOD0")
              Out = @("..\review\export-baked\$bd\$($lmpretty[$bd]).glb") }
  $jobs += @{ Name = "lmp-$bd-a34"; Group = 'lm-preview'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_baked.blend", '--factory-startup', '--python', 'texture_harbor.py', '--', "$bd\renders_baked_preview", 'shots=a34', 'samples=8', 'pct=40', 'recipe=baked', "palette=$($lmpal[$bd])")
              Out = @("$bd\renders_baked_preview\m3-afternoon-three-quarter.jpg") }
  foreach ($sh in @(@('n34', 'm1-neutral-three-quarter'), @('a34', 'm3-afternoon-three-quarter'), @('astreet', 'm4-afternoon-street'))) {
    $jobs += @{ Name = "lm-$bd-$($sh[0])"; Group = 'lm-look'; Dir = 'harbor'; Args = @('-b', "$bd\${bd}_baked.blend", '--factory-startup', '--python', 'texture_harbor.py', '--', "$bd\renders_baked", "shots=$($sh[0])", 'samples=28', 'pct=80', 'recipe=baked', "palette=$($lmpal[$bd])")
                Out = @("$bd\renders_baked\$($sh[1]).jpg") } }
}
# 5 Dec: figureheads Stage B (geometry approved: Plain Bow; The Whale and The Gull after their minor corrections).
# A light bow scene (the approved ship forward of y = -11 m), then per figurehead: the bake (stage_b.py) and the
# pictures (render_fig_b.py), one shot per job
$jobs += @{ Name = 'bow-scene'; Group = 'fig-b'; Dir = 'lanterns'; Args = @('-b', '..\..\..\prototypes\blender-ship\tidewright_ship.blend', '--factory-startup', '--python', 'make_stern_scene.py', '--', 'bow')
            Out = @('bow_scene.blend', 'bow-scene-facts.json') }
$figb = [ordered]@{ 'plain-bow' = 'plain-bow\plain_bow.blend'; 'gull' = 'gull\gull_figurehead.blend'; 'whale' = 'whale\whale_figurehead.blend'; 'sea-serpent' = 'sea-serpent\sea_serpent_figurehead.blend'; 'kraken' = 'kraken\kraken_figurehead.blend'; 'lady-of-the-lantern' = 'lady-of-the-lantern\lady_figurehead.blend' }
foreach ($fk in $figb.Keys) { $fd = Split-Path $figb[$fk]; $fu = $fk -replace '-', '_'
  $jobs += @{ Name = "figb-$fk"; Group = 'fig-b'; Dir = 'figureheads'; Args = @('-b', $figb[$fk], '--factory-startup', '--python', 'stage_b.py', '--', $fk, 'size=1024', 'samples=16')
              Out = @("$fd\${fu}_stageb.blend", "$fd\tex\$fk-stageb-facts.json", "$fd\tex\${fk}_albedo.png") }
  foreach ($sh in @(@('iso34', 'b1-neutral-three-quarter'), @('isoside', 'b2-neutral-side'), @('isofront', 'b3-neutral-front'), @('bow', 'b4-afternoon-on-the-bow'), @('bowfar', 'b5-afternoon-18m'), @('lods', 'b6-lods-side'))) {
    $jobs += @{ Name = "figbr-$fk-$($sh[0])"; Group = 'fig-b-shots'; Dir = 'figureheads'; Args = @('-b', '..\lanterns\bow_scene.blend', '--factory-startup', '--python', 'render_fig_b.py', '--', "$fd\${fu}_stageb.blend", "$fd\renders_stageb", "shots=$($sh[0])", 'samples=48', 'pct=80')
                Out = @("$fd\renders_stageb\$($sh[1]).jpg") }
    $jobs += @{ Name = "figbp-$fk-$($sh[0])"; Group = 'fig-b-preview'; Dir = 'figureheads'; Args = @('-b', '..\lanterns\bow_scene.blend', '--factory-startup', '--python', 'render_fig_b.py', '--', "$fd\${fu}_stageb.blend", "$fd\renders_stageb_preview", "shots=$($sh[0])", 'samples=8', 'pct=40')
                Out = @("$fd\renders_stageb_preview\$($sh[1]).jpg") } }
}
# 5 Dec: the minor geometry corrections the review asked for before Stage B (The Gull pass 5, The Whale pass 3):
# build, then the clearance check and clay pictures on the approved ship (render_fig.py) into renders_pass<N>
# the living whale, Stage B (5 Dec): materials + LODs through the figurehead pipeline, then its own pictures
$jobs += @{ Name = 'awb-stageb'; Group = 'whale-b'; Dir = 'figureheads'; Args = @('-b', '..\ambient-whale\ambient_whale.blend', '--factory-startup', '--python', 'stage_b.py', '--', 'ambient-whale', 'size=1024', 'samples=16')
            Out = @('..\ambient-whale\ambient_whale_stageb.blend') }
foreach ($sh in @(@('iso34', 'w1-neutral-three-quarter.jpg'), @('side', 'w2-neutral-side.jpg'), @('head', 'w3-neutral-head.jpg'), @('bay', 'w4-afternoon-surfacing.jpg'), @('lods', 'w5-lods-side.jpg'))) {
  $jobs += @{ Name = "awb-$($sh[0])"; Group = 'whale-b-shots'; Dir = 'ambient-whale'; Args = @('-b', 'ambient_whale_stageb.blend', '--factory-startup', '--python', 'render_whale_b.py', '--', 'renders_stageb', "shots=$($sh[0])", 'samples=48', 'pct=80')
              Out = @("renders_stageb\$($sh[1])") }
  $jobs += @{ Name = "awp-$($sh[0])"; Group = 'whale-b-preview'; Dir = 'ambient-whale'; Args = @('-b', 'ambient_whale_stageb.blend', '--factory-startup', '--python', 'render_whale_b.py', '--', 'renders_stageb_preview', "shots=$($sh[0])", 'samples=12', 'pct=50')
              Out = @("renders_stageb_preview\$($sh[1])") }
}
# the living whale: rig + three actions (FBX), then the motion preview video and contact sheets
$jobs += @{ Name = 'awa-rig'; Group = 'whale-anim'; Dir = 'ambient-whale'; Args = @('-b', 'ambient_whale_stageb.blend', '--factory-startup', '--python', 'rig_whale.py', '--', 'anim')
            Out = @('anim\whale-motion.json') }
$jobs += @{ Name = 'awa-preview'; Group = 'whale-anim'; Dir = 'ambient-whale'; Args = @('-b', 'ambient_whale_rigged.blend', '--factory-startup', '--python', 'render_whale_anim.py', '--', 'anim', 'step=2', 'res=640')
            Out = @('anim\sheet-dive.png') }
# island environment kit v4 (priority 5): the four benchmark islands, then one render per job
$jobs += @{ Name = 'kit4-build'; Group = 'kit4'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_kit_v4.py')
            Out = @('kit_v4\kit-v4-facts.json') }
foreach ($sh in @(@('lineup-300','k01-lineup-300.jpg'), @('home-140','k02-home-140.jpg'), @('great-140','k03-great-140.jpg'), @('cove-140','k04-cove-140.jpg'), @('reef-140','k05-reef-140.jpg'), @('home','k06-home.jpg'), @('great','k07-great.jpg'), @('cove','k08-cove.jpg'), @('reef','k09-reef.jpg'), @('fort','k10-fort.jpg'), @('overhead','k11-overhead.jpg'), @('board-600','k12-board-lod-600.jpg'))) {
  $jobs += @{ Name = "kit4-$($sh[0])"; Group = 'kit4'; Dir = 'islands'; Args = @('-b', 'kit_v4\kit_v4.blend', '--factory-startup', '--python', 'render_kit_v4.py', '--', 'kit_v4\renders', "shot=$($sh[0])", 'samples=24', 'pct=100')
              Out = @("kit_v4\renders\$($sh[1])") }
  $jobs += @{ Name = "kit4p-$($sh[0])"; Group = 'kit4p'; Dir = 'islands'; Args = @('-b', 'kit_v4\kit_v4.blend', '--factory-startup', '--python', 'render_kit_v4.py', '--', 'kit_v4\preview', "shot=$($sh[0])", 'samples=8', 'pct=50')
              Out = @("kit_v4\preview\$($sh[1])") }
}
$jobs += @{ Name = 'kit4-diag'; Group = 'kit4d'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'diag_kit_v4.py')
            Out = @('kit_v4\never-written.txt') }
# island kit v5 (Q18 direction): the stronger great port and three LODs per island
$jobs += @{ Name = 'kit5-build'; Group = 'kit5'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_kit_v5.py')
            Out = @('kit_v5\kit-v5-facts.json') }
$jobs += @{ Name = 'kit5-ascii'; Group = 'kit5d'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_kit_v5.py', '--', 'ascii=great')
            Out = @('kit_v5\never-written.txt') }
foreach ($sh in @(@('lineup-300','m01-lineup-300-lod1.jpg'), @('home-140','m02-home-140-lod1.jpg'), @('great-140','m03-great-140-lod1.jpg'), @('cove-140','m04-cove-140-lod1.jpg'), @('reef-140','m05-reef-140-lod1.jpg'), @('home','m06-home.jpg'), @('great','m07-great.jpg'), @('cove','m08-cove.jpg'), @('reef','m09-reef.jpg'), @('fort','m10-fort.jpg'), @('overhead','m11-overhead.jpg'), @('board-600','m12-board-600-lod2.jpg'), @('great-lod1','m13-great-lod1.jpg'), @('great-lod2','m14-great-lod2.jpg'), @('harbor','m15-great-harbor.jpg'))) {
  $jobs += @{ Name = "kit5-$($sh[0])"; Group = 'kit5'; Dir = 'islands'; Args = @('-b', 'kit_v5\kit_v5.blend', '--factory-startup', '--python', 'render_kit_v5.py', '--', 'kit_v5\renders', "shot=$($sh[0])", 'samples=24', 'pct=100')
              Out = @("kit_v5\renders\$($sh[1])") }
  $jobs += @{ Name = "kit5p-$($sh[0])"; Group = 'kit5p'; Dir = 'islands'; Args = @('-b', 'kit_v5\kit_v5.blend', '--factory-startup', '--python', 'render_kit_v5.py', '--', 'kit_v5\preview', "shot=$($sh[0])", 'samples=8', 'pct=50')
              Out = @("kit_v5\preview\$($sh[1])") }
}
# kit v6 (Q19 decisions): forts only when built, a fort site on every kind, forts on foundations that follow the ground
$jobs += @{ Name = 'kit6-build'; Group = 'kit6'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_kit_v6.py')
            Out = @('kit_v6\kit-v6-facts.json') }
foreach ($k in @('home', 'great', 'cove', 'reef')) {
  $jobs += @{ Name = "kit6-ascii-$k"; Group = 'kit6d'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_kit_v6.py', '--', "ascii=$k")
              Out = @('kit_v6\never-written.txt') }
}
foreach ($sh in @(@('home-without', 'n01-home-without-fort.jpg'), @('home-with', 'n02-home-with-fort.jpg'), @('great-without', 'n03-great-without-fort.jpg'),
                  @('great-with', 'n04-great-with-fort.jpg'), @('cove-without', 'n05-cove-without-fort.jpg'), @('cove-with', 'n06-cove-with-fort.jpg'),
                  @('reef-without', 'n07-reef-without-fort.jpg'), @('reef-with', 'n08-reef-with-fort.jpg'), @('fort-home', 'n09-fort-home.jpg'),
                  @('fort-great', 'n10-fort-great.jpg'), @('fort-cove', 'n11-fort-cove.jpg'), @('fort-reef', 'n12-fort-reef.jpg'),
                  @('lineup-300', 'n13-lineup-300-lod1.jpg'), @('great', 'n14-great-no-fort.jpg'))) {
  $jobs += @{ Name = "kit6-$($sh[0])"; Group = 'kit6-shots'; Dir = 'islands'; Args = @('-b', 'kit_v6\kit_v6.blend', '--factory-startup', '--python', 'render_kit_v6.py', '--', 'kit_v6\renders', "shot=$($sh[0])", 'samples=24', 'pct=100')
              Out = @("kit_v6\renders\$($sh[1])") }
  $jobs += @{ Name = "kit6p-$($sh[0])"; Group = 'kit6p'; Dir = 'islands'; Args = @('-b', 'kit_v6\kit_v6.blend', '--factory-startup', '--python', 'render_kit_v6.py', '--', 'kit_v6\preview', "shot=$($sh[0])", 'samples=8', 'pct=50')
              Out = @("kit_v6\preview\$($sh[1])") }
}
# board v5 (Q19 decisions): kit v6 islands composed for the gameplay camera, forts only when built, per-island LODs
$jobs += @{ Name = 'board-v5'; Group = 'board-v5'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_board_v5.py')
            Out = @('board\board_v5.blend', 'board\board-v5-manifest.json') }
foreach ($sh in @(@('overhead', '01-overhead'), @('start-600', '02-start-600'), @('mid-300', '03-mid-300'), @('closest-140', '04-closest-140'),
                  @('phone-600', '05-phone-600'), @('phone-140', '06-phone-140'), @('seat1-600', '07-seat1-start-600'), @('home', '08-home-H4'),
                  @('cove', '09-cove-C3-fort'), @('great', '10-great-G2-fort'), @('reef', '11-reef-R5-fort'), @('ship', '12-ship-at-harbor'))) {
  $jobs += @{ Name = "board-v5-$($sh[0])"; Group = 'board-v5-shots'; Dir = 'islands'; Args = @('-b', 'board\board_v5.blend', '--factory-startup', '--python', 'render_board_v5.py', '--', 'board\renders_v5', "shot=$($sh[0])", 'samples=24', 'pct=80')
              Out = @("board\renders_v5\$($sh[1]).jpg") }
  $jobs += @{ Name = "board-v5p-$($sh[0])"; Group = 'board-v5-preview'; Dir = 'islands'; Args = @('-b', 'board\board_v5.blend', '--factory-startup', '--python', 'render_board_v5.py', '--', 'board\renders_v5_preview', "shot=$($sh[0])", 'samples=8', 'pct=40')
              Out = @("board\renders_v5_preview\$($sh[1]).jpg") }
}
# Q20 priority 6: the script-driven banner wind (formula against the approved clips, Calm drape, before/after pictures)
foreach ($bn in @('anchor', 'compass-rose', 'crossed-oars', 'gull-and-wave', 'lighthouse', 'plain-pennant')) {
  $jobs += @{ Name = "banner-wind-check-$bn"; Group = 'banner-wind'; Dir = 'banners'; Args = @('-b', "$bn\${bn}_banner_anim_v3.blend", '--factory-startup', '--python', 'wind_script_check.py', '--', $bn)
              Out = @("$bn\wind_script\check.json", "$bn\wind_script\calm-side.png", "$bn\wind_script\calm-drape-side.png", "$bn\wind_script\calm-drape-sheet.png") }
}
# board v4 (priority 6 preparation): kit v5 islands on the 21-island board, board v3's cameras
$jobs += @{ Name = 'board-v4'; Group = 'board-v4'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_board_v4.py')
            Out = @('board\board_v4.blend', 'board\board-v4-manifest.json') }
foreach ($sh in @(@('overhead', '01-overhead'), @('start-600', '02-start-600'), @('mid-300', '03-mid-300'), @('closest-140', '04-closest-140'),
                  @('home', '05-home-harbor'), @('cove', '06-neutral-cove'), @('great', '07-great-port'), @('fort', '08-fortified'),
                  @('ship', '09-ship-scale'), @('phone-600', '10-phone-600'), @('phone-140', '11-phone-140'), @('reef', '12-reef'))) {
  $jobs += @{ Name = "board-v4-$($sh[0])"; Group = 'board-v4-shots'; Dir = 'islands'; Args = @('-b', 'board\board_v4.blend', '--factory-startup', '--python', 'render_board_v4.py', '--', 'board\renders_v4', "shot=$($sh[0])", 'samples=24', 'pct=80')
              Out = @("board\renders_v4\$($sh[1]).jpg") }
  $jobs += @{ Name = "board-v4p-$($sh[0])"; Group = 'board-v4-preview'; Dir = 'islands'; Args = @('-b', 'board\board_v4.blend', '--factory-startup', '--python', 'render_board_v4.py', '--', 'board\renders_v4_preview', "shot=$($sh[0])", 'samples=8', 'pct=40')
              Out = @("board\renders_v4_preview\$($sh[1]).jpg") }
}
$figa = @(@('gull', 'build_gull_fig.py', 'gull\gull_figurehead.blend', 'renders_pass5'), @('whale', 'build_whale_fig.py', 'whale\whale_figurehead.blend', 'renders_pass3'), @('sea-serpent', 'build_serpent_fig.py', 'sea-serpent\sea_serpent_figurehead.blend', 'renders_pass3'), @('kraken', 'build_kraken_fig.py', 'kraken\kraken_figurehead.blend', 'renders_pass3'), @('lady-of-the-lantern', 'build_lady_fig.py', 'lady-of-the-lantern\lady_figurehead.blend', 'renders_pass4', 'detail=-0.08,-15.93,4.33,0.64'))
foreach ($fa in $figa) {
  $jobs += @{ Name = "figa-$($fa[0])-build"; Group = 'fig-a'; Dir = 'figureheads'; Args = @('-b', '--factory-startup', '--python', $fa[1])
              Out = @($fa[2]) }
  $jobs += @{ Name = "figa-$($fa[0])-check"; Group = 'fig-a'; Dir = 'figureheads'; Args = @('-b', '..\..\..\prototypes\blender-ship\tidewright_ship.blend', '--factory-startup', '--python', 'render_fig.py', '--', $fa[2], "$($fa[0])\$($fa[3])") + @($fa | Select-Object -Skip 4)
              Out = @("$($fa[0])\$($fa[3])\check.json") }
}
$jobs

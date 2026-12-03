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
$jobs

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
            Out = @('benchmarks\renders\t1-trees-side.jpg', 'benchmarks\renders\t2-trees-three-quarter.jpg') }
$jobs += @{ Name = 'board-v2-build'; Group = 'board'; Dir = 'islands'; Args = @('-b', '--factory-startup', '--python', 'build_board_v2.py')
            Out = @('board\board_v2.blend', 'board\board-v2-facts.json') }
$jobs += @{ Name = 'board-v2-render'; Group = 'board'; Dir = 'islands'; Args = @('-b', 'board\board_v2.blend', '--factory-startup', '--python', 'render_board.py', '--', 'board\renders_v2')
            Out = (@('01-overhead', '02-start-600', '03-mid-300', '04-closest-140', '05-home-harbor', '06-neutral-cove', '07-great-port', '08-fortified',
                     '09-ship-scale', '10-phone-600', '11-phone-140', '12-reef') | ForEach-Object { "board\renders_v2\$_.jpg" }) }
$jobs

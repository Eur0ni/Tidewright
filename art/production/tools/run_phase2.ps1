# Phase 2 batch: every Blender job one after another (never two at once: this laptop has 8 GB).
#   powershell -ExecutionPolicy Bypass -File tools\run_phase2.ps1 [-Steps banners,canopy,landmarks,compose,islands,house,bannerstills]
param([string[]]$Steps = @('banners', 'canopy', 'landmarks', 'compose', 'islands', 'house', 'bannerstills'))
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$root = Split-Path $PSScriptRoot -Parent
$ship = Join-Path $root '..\..\prototypes\blender-ship\tidewright_ship.blend'
$log = Join-Path $root 'review\phase2-run.log'
New-Item -ItemType Directory -Force (Join-Path $root 'review') | Out-Null
function Invoke-Blend([string]$label, [string[]]$bargs) {
  $t = Get-Date
  "== $label" | Out-File -Append -Encoding utf8 $log
  & $b @bargs 2>&1 | Select-String -Pattern '^(WROTE|FACT|CHECK|TREES|RELINK)|Error|Traceback|line \d+' |
    Where-Object { $_.Line -notmatch 'vulkan|CUEW' } | ForEach-Object { $_.Line.Substring(0, [Math]::Min(400, $_.Line.Length)) } |
    Out-File -Append -Encoding utf8 $log
  ("   {0:N0} s" -f ((Get-Date) - $t).TotalSeconds) | Out-File -Append -Encoding utf8 $log
}
$names = @('anchor', 'compass-rose', 'crossed-oars', 'gull-and-wave', 'lighthouse', 'plain-pennant')
if ($Steps -contains 'banners') {
  Set-Location (Join-Path $root 'banners')
  foreach ($n in $names) {
    Invoke-Blend "banner $n stage B" @('-b', '--factory-startup', '--python', 'banner_stageb.py', '--', $n)
    Invoke-Blend "banner $n animation" @('-b', "$n\${n}_banner_stageb.blend", '--factory-startup', '--python', 'render_banner_anim.py', '--', "$n\anim")
  }
}
if ($Steps -contains 'canopy') {
  Set-Location (Join-Path $root 'harbor')
  Invoke-Blend 'canopy review' @('-b', '--factory-startup', '--python', 'canopy_review.py', '--', 'canopy-v2\renders')
}
if ($Steps -contains 'landmarks') {
  Set-Location (Join-Path $root 'harbor')
  Invoke-Blend 'landmarks build' @('-b', '--factory-startup', '--python', 'build_landmarks.py')
  foreach ($n in @('merchant-house-v2', 'tavern-v2', 'chandler-shop-v2', 'warehouse-v2')) {
    Invoke-Blend "render $n" @('-b', "$n\$n.blend", '--factory-startup', '--python', 'render_arch.py', '--', "$n\renders")
  }
}
if ($Steps -contains 'compose') {
  Set-Location (Join-Path $root 'harbor')
  foreach ($v in @('A', 'B')) {
    Invoke-Blend "compose $v" @('-b', '--factory-startup', '--python', 'compose_harbor.py', '--', $v)
    Invoke-Blend "render compose $v" @('-b', "composed\$v\harbor_$v.blend", '--factory-startup', '--python', 'render_compose.py', '--', "composed\$v\renders")
  }
}
if ($Steps -contains 'islands') {
  Set-Location (Join-Path $root 'islands')
  Invoke-Blend 'island benchmarks' @('-b', '--factory-startup', '--python', 'build_benchmarks.py', '--', 'lineup')
  Invoke-Blend 'render benchmarks' @('-b', 'benchmarks\benchmarks.blend', '--factory-startup', '--python', 'render_benchmarks.py', '--', 'benchmarks\renders')
  Invoke-Blend 'render trees' @('-b', 'benchmarks\trees.blend', '--factory-startup', '--python', 'render_benchmarks.py', '--', 'benchmarks\renders', 'trees')
}
if ($Steps -contains 'house') {
  Set-Location (Join-Path $root 'harbor')
  Invoke-Blend 'harbor house textured' @('-b', 'harbor-house\harbor-house.blend', '--factory-startup', '--python', 'texture_harbor.py', '--', 'harbor-house\renders_textured', 'samples=32')
}
if ($Steps -contains 'bannerstills') {
  Set-Location (Join-Path $root 'banners')
  Invoke-Blend 'banner anchor stills' @('-b', $ship, '--factory-startup', '--python', 'banner_ship_stills.py', '--', 'anchor', 'anchor\stills_textured', 'samples=32')
}
'== done' | Out-File -Append -Encoding utf8 $log

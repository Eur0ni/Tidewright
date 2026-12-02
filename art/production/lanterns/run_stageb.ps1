# Stage B pictures of the lanterns on the textured ship (Cycles), one Blender at a time.
#   powershell -ExecutionPolicy Bypass -File run_stageb.ps1 [-Names brass,storm] [-Shots front,34] [-Samples 64]
param([string[]]$Names = @('brass', 'sea-green', 'harbor-red', 'moonlight', 'storm', 'twin'),
      [string[]]$Shots = @('front', '34', 'detail', 'afternoon', 'dusk'), [int]$Samples = 64)
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
Set-Location $PSScriptRoot
foreach ($n in $Names) {
  $t = Get-Date
  & $b -b ..\..\..\prototypes\blender-ship\tidewright_ship.blend --factory-startup --python texture_lanterns.py -- $n "$n\renders_textured" "shots=$($Shots -join ',')" "samples=$Samples" 2>&1 |
    Select-String -Pattern '^WROTE|RELINK|Error|Traceback|line \d+' | Where-Object { $_.Line -notmatch 'vulkan' } | ForEach-Object { $_.Line }
  "{0}: {1:N0} s" -f $n, ((Get-Date) - $t).TotalSeconds
}

# Builds the six lanterns and checks/renders each on the approved ship (headless Blender, one at a time).
#   powershell -ExecutionPolicy Bypass -File run_all.ps1 [names...]
param([string[]]$Names = @('brass', 'sea-green', 'harbor-red', 'moonlight', 'storm', 'twin'))
$b = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
Set-Location $PSScriptRoot
$glass = @{ 'brass' = '0.80,0.86,0.88,0.32'; 'sea-green' = '0.30,0.62,0.40,0.55'; 'harbor-red' = '0.62,0.16,0.14,0.6';
            'moonlight' = '0.80,0.88,0.95,0.72'; 'storm' = '0.80,0.86,0.88,0.32'; 'twin' = '0.90,0.90,0.88,0.68' }
& $b -b --factory-startup --python build_lanterns.py -- @Names 2>&1 | Select-String -Pattern '^FACT|Error|Traceback|line \d+' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(300, $_.Line.Length)) }
foreach ($n in $Names) {
  & $b -b ..\..\..\prototypes\blender-ship\tidewright_ship.blend --factory-startup --python render_lantern.py -- "$n\${n}_lantern.blend" "$n\renders" $glass[$n] 2>&1 |
    Select-String -Pattern '^CHECK|Error|Traceback|line \d+' | Where-Object { $_.Line -notmatch 'vulkan' } | ForEach-Object { $_.Line -replace '"clear": \{[^}]*\}, ', '' }
}

# Memory-safe, resumable Blender job runner for this 8 GB laptop.
#   powershell -ExecutionPolicy Bypass -File tools\blendrun.ps1 -Jobs tools\jobs_phase2.ps1 [-Only canopy,islands] [-MinFreeMB 1500] [-StopFreeMB 650]
# The jobs file returns an array of @{ Name; Group; Dir; Args = @(...); Out = @(files...) } (paths relative to Dir).
# For every job, in order:
#   - skip it when every output exists and is valid (images must open, other files must be non-empty);
#   - wait (up to 5 minutes) until at least MinFreeMB of physical memory is free, else skip it for now;
#   - run ONE Blender (its own process; nothing else is touched), watch it every 2 s: peak working set and the
#     lowest free memory; if free memory falls below StopFreeMB, stop that Blender (only that process) and mark the
#     job "stopped: memory";
#   - check the outputs, write one line to review\render-ledger.csv, release everything before the next job.
# Portable (4 Dec): -Blender <exe> or $env:TIDEWRIGHT_BLENDER, else the newest Blender under Program Files (the
# scripts are written for 5.3: other versions get a warning). -NewerThan "2026-12-04 10:00" re-renders every job whose
# outputs are older than that time and skips the ones already redone, so a stopped batch resumes where it stopped.
param([string]$Jobs, [string[]]$Only = @(), [int]$MinFreeMB = 1500, [int]$StopFreeMB = 650, [switch]$Force,
      [string]$Blender = '', [string]$NewerThan = '')
$ErrorActionPreference = 'Continue'
$blender = if ($Blender) { $Blender } elseif ($env:TIDEWRIGHT_BLENDER) { $env:TIDEWRIGHT_BLENDER } else {
  $found = Get-ChildItem 'C:\Program Files\Blender Foundation' -Directory -ErrorAction SilentlyContinue |
    Where-Object { Test-Path (Join-Path $_.FullName 'blender.exe') } |
    Sort-Object { [version](($_.Name -replace '[^\d.]', '') + '.0') } -Descending | Select-Object -First 1
  if ($found) { Join-Path $found.FullName 'blender.exe' } else { 'blender' } }
if ($blender -notmatch '5\.3') { "WARNING: $blender is not Blender 5.3; the scripts were written and checked on 5.3" }
$since = if ($NewerThan) { [datetime]::Parse($NewerThan) } else { $null }
$root = Split-Path $PSScriptRoot -Parent
$ledger = Join-Path $root 'review\render-ledger.csv'
$logs = Join-Path $root 'review\joblogs'
New-Item -ItemType Directory -Force $logs | Out-Null
if (-not (Test-Path $ledger)) { 'time,job,status,seconds,peak_blender_mb,min_free_mb,outputs_ok' | Out-File -Encoding utf8 $ledger }
Add-Type -AssemblyName System.Drawing
function Get-FreeMB { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1KB) }
function Test-Output([string]$p) {
  if (-not (Test-Path $p)) { return $false }
  $f = Get-Item $p
  if ($f.Length -le 0) { return $false }
  if ($since -and $f.LastWriteTime -lt $since) { return $false }
  if ($p -match '\.(jpg|jpeg|png)$') {
    try { $im = [System.Drawing.Image]::FromFile($f.FullName); $ok = $im.Width -gt 0; $im.Dispose(); return $ok } catch { return $false }
  }
  return $true
}
function Format-Arg([string]$a) { if ($a -match '[\s"]') { '"' + $a.Replace('"', '\"') + '"' } else { $a } }
$list = & (Resolve-Path $Jobs).Path
$failedGroups = @()
foreach ($j in $list) {
  if ($Only.Count -and -not ($Only -contains $j.Group) -and -not ($Only -contains $j.Name)) { continue }
  if ($failedGroups -contains $j.Group -and $j.Group -ne 'lanterns') { "skip $($j.Name): an earlier job in group $($j.Group) failed"; continue }
  $dir = Join-Path $root $j.Dir
  $outs = @($j.Out | ForEach-Object { Join-Path $dir $_ })
  if (-not $Force -and $outs.Count -and -not ($outs | Where-Object { -not (Test-Output $_) })) { "skip (done) $($j.Name)"; continue }
  $waited = 0
  while ((Get-FreeMB) -lt $MinFreeMB -and $waited -lt 300) { Start-Sleep -Seconds 15; $waited += 15 }
  $free0 = Get-FreeMB
  if ($free0 -lt $MinFreeMB) {
    "$(Get-Date -Format s),$($j.Name),skipped: only $free0 MB free,0,0,$free0,false" | Out-File -Append -Encoding utf8 $ledger
    "SKIP $($j.Name): only $free0 MB free"; continue
  }
  $safe = $j.Name -replace '[^\w\-]', '_'
  $argline = ($j.Args | ForEach-Object { Format-Arg $_ }) -join ' '
  $t0 = Get-Date
  $p = Start-Process -FilePath $blender -ArgumentList $argline -WorkingDirectory $dir -PassThru -WindowStyle Hidden `
       -RedirectStandardOutput (Join-Path $logs "$safe.out.txt") -RedirectStandardError (Join-Path $logs "$safe.err.txt")
  $null = $p.Handle                        # keeps the handle so ExitCode is readable afterwards
  $peak, $minfree, $status = 0, $free0, 'ok'
  while (-not $p.HasExited) {
    Start-Sleep -Seconds 2
    try { $p.Refresh(); $ws = [math]::Round($p.WorkingSet64 / 1MB); if ($ws -gt $peak) { $peak = $ws } } catch { }
    $fr = Get-FreeMB
    if ($fr -lt $minfree) { $minfree = $fr }
    if ($fr -lt $StopFreeMB -and -not $p.HasExited) {
      $status = 'stopped: memory'
      try { Stop-Process -Id $p.Id -Force } catch { }
      break
    }
  }
  $p.WaitForExit()
  if ($status -eq 'ok' -and $null -ne $p.ExitCode -and $p.ExitCode -ne 0) { $status = "exit $($p.ExitCode)" }
  if ($status -eq 'ok' -and (Select-String -Path (Join-Path $logs "$safe.err.txt"), (Join-Path $logs "$safe.out.txt") -Pattern '^Traceback|Error:' -Quiet)) { $status = 'python error' }
  $okOut = -not ($outs | Where-Object { -not (Test-Output $_) })
  if ($status -eq 'ok' -and -not $okOut) { $status = 'missing outputs' }
  $sec = [math]::Round(((Get-Date) - $t0).TotalSeconds)
  "$(Get-Date -Format s),$($j.Name),$status,$sec,$peak,$minfree,$okOut" | Out-File -Append -Encoding utf8 $ledger
  if ($status -ne 'ok') { $failedGroups += $j.Group }
  "{0,-34} {1,-16} {2,5}s  peak {3} MB  min free {4} MB" -f $j.Name, $status, $sec, $peak, $minfree
  Get-Content (Join-Path $logs "$safe.out.txt") -ErrorAction SilentlyContinue | Select-String -Pattern '^(FACT|CHECK|TREES|RELINK)|Error|Traceback' |
    Where-Object { $_.Line -notmatch 'vulkan|CUEW' } | Select-Object -First 6 | ForEach-Object { '    ' + $_.Line.Substring(0, [Math]::Min(300, $_.Line.Length)) }
  [System.GC]::Collect()
}

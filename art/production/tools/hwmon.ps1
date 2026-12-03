# Samples what limits a Blender job on this laptop: CPU load and clock (% of base), free RAM, committed memory, paging,
# disk activity, and Blender's own CPU share (of all logical CPUs) and memory. Writes a CSV.
# Uses the CIM performance classes: their names are the same on every Windows language (Get-Counter paths are not).
#   powershell -ExecutionPolicy Bypass -File tools\hwmon.ps1 -Out review\hw-<job>.csv -Seconds 120 -Every 2
param([string]$Out = 'review\hw-sample.csv', [int]$Seconds = 120, [int]$Every = 2)
$ErrorActionPreference = 'SilentlyContinue'
$cores = (Get-CimInstance Win32_ComputerSystem).NumberOfLogicalProcessors
$rows = @()
$end = (Get-Date).AddSeconds($Seconds)
$lastT = Get-Date; $lastCpu = $null
while ((Get-Date) -lt $end) {
  Start-Sleep -Seconds $Every
  $pi = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter "Name='_Total'"
  $mem = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
  $dk = Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter "Name='_Total'"
  $b = Get-Process blender
  $now = Get-Date
  $bcpu = 0; $bmem = 0; $bth = 0
  if ($b) {
    $bmem = ($b | Measure-Object WorkingSet64 -Sum).Sum / 1MB
    $bth = ($b | ForEach-Object { $_.Threads.Count } | Measure-Object -Sum).Sum
    $t = ($b | ForEach-Object { $_.TotalProcessorTime.TotalSeconds } | Measure-Object -Sum).Sum
    if ($null -ne $lastCpu) { $bcpu = 100 * ($t - $lastCpu) / (($now - $lastT).TotalSeconds * $cores) }
    $lastCpu = $t
  } else { $lastCpu = $null }
  $lastT = $now
  $rows += [pscustomobject]@{
    time = $now.ToString('HH:mm:ss'); cpu_util = $pi.PercentProcessorUtility; clock_pct = $pi.PercentProcessorPerformance
    blender_cpu = [math]::Round($bcpu, 0); blender_mb = [int]$bmem; blender_threads = $bth
    free_mb = [int]$mem.AvailableMBytes; commit_gb = [math]::Round($mem.CommittedBytes / 1GB, 2); limit_gb = [math]::Round($mem.CommitLimit / 1GB, 2)
    pages_s = [int]$mem.PagesPersec; disk_pct = [int]$dk.PercentDiskTime; disk_q = $dk.AvgDiskQueueLength
  }
}
$rows | Export-Csv -NoTypeInformation -Path $Out
"wrote $Out ($($rows.Count) samples, $cores logical CPUs)"

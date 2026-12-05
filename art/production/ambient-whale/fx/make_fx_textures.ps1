# The whale's water effect textures (Q22, 6 Dec): soft white shapes on transparent, 256 px, for ParticleEmitters.
# The particle's Color and Transparency do the rest. Deterministic (fixed seeds). Run: powershell -File make_fx_textures.ps1
Add-Type -AssemblyName System.Drawing
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$N = 256

function New-Canvas { $b = New-Object System.Drawing.Bitmap $N, $N, ([System.Drawing.Imaging.PixelFormat]::Format32bppArgb); $g = [System.Drawing.Graphics]::FromImage($b); $g.SmoothingMode = 'AntiAlias'; $g.Clear([System.Drawing.Color]::FromArgb(0, 255, 255, 255)); return @($b, $g) }

function Add-Puff($g, [double]$cx, [double]$cy, [double]$r, [int]$alpha) {
  # a soft round puff: a radial gradient from white (alpha) to transparent
  $p = New-Object System.Drawing.Drawing2D.GraphicsPath
  $p.AddEllipse([float]($cx - $r), [float]($cy - $r), [float](2 * $r), [float](2 * $r))
  $br = New-Object System.Drawing.Drawing2D.PathGradientBrush $p
  $br.CenterColor = [System.Drawing.Color]::FromArgb($alpha, 255, 255, 255)
  $br.SurroundColors = @([System.Drawing.Color]::FromArgb(0, 255, 255, 255))
  $g.FillPath($br, $p); $br.Dispose(); $p.Dispose()
}

# mist: the spout's spray, a cloud of overlapping puffs (denser in the middle)
$c = New-Canvas; $rng = New-Object System.Random 11
Add-Puff $c[1] 128 128 118 150
for ($i = 0; $i -lt 26; $i++) { $a = $rng.NextDouble() * 2 * [Math]::PI; $d = 70 * [Math]::Sqrt($rng.NextDouble()); Add-Puff $c[1] (128 + $d * [Math]::Cos($a)) (128 + $d * [Math]::Sin($a)) (22 + 30 * $rng.NextDouble()) (70 + $rng.Next(60)) }
$c[0].Save("$here\whale_mist.png", [System.Drawing.Imaging.ImageFormat]::Png); $c[1].Dispose(); $c[0].Dispose()

# foam: a broken ring of foam lying on the water (seen from above), small clumps round a circle, a faint wash inside
$c = New-Canvas; $rng = New-Object System.Random 23
Add-Puff $c[1] 128 128 100 40
for ($i = 0; $i -lt 90; $i++) { $a = $rng.NextDouble() * 2 * [Math]::PI; $d = 82 + 22 * ($rng.NextDouble() - 0.5); if ($rng.NextDouble() -lt 0.18) { continue }; Add-Puff $c[1] (128 + $d * [Math]::Cos($a)) (128 + $d * [Math]::Sin($a)) (6 + 12 * $rng.NextDouble()) (120 + $rng.Next(110)) }
$c[0].Save("$here\whale_foam.png", [System.Drawing.Imaging.ImageFormat]::Png); $c[1].Dispose(); $c[0].Dispose()

# droplet: one bright drop with a soft edge (the tail splash)
$c = New-Canvas
Add-Puff $c[1] 128 128 120 90; Add-Puff $c[1] 128 128 60 255; Add-Puff $c[1] 120 116 22 255
$c[0].Save("$here\whale_droplet.png", [System.Drawing.Imaging.ImageFormat]::Png); $c[1].Dispose(); $c[0].Dispose()

# wake: a soft streak of churned water, longer than wide, broken into clumps (flat on the water behind the whale)
$c = New-Canvas; $rng = New-Object System.Random 37
for ($i = 0; $i -lt 60; $i++) { $y = 20 + 216 * $rng.NextDouble(); $w = 34 * (0.4 + 0.6 * [Math]::Sin([Math]::PI * ($y - 20) / 216)); $x = 128 + $w * (2 * $rng.NextDouble() - 1); Add-Puff $c[1] $x $y (8 + 16 * $rng.NextDouble()) (60 + $rng.Next(90)) }
$c[0].Save("$here\whale_wake.png", [System.Drawing.Imaging.ImageFormat]::Png); $c[1].Dispose(); $c[0].Dispose()
"whale fx textures written to $here"

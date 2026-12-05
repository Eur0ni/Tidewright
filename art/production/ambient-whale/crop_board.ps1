# Blow up the middle of each board render with nearest-neighbour pixels, so the review sees exactly how many screen
# pixels the whale gets (no smoothing that would flatter it).
#   powershell -File crop_board.ps1 renders_board
param([string]$Dir = 'renders_board')
Add-Type -AssemblyName System.Drawing
foreach ($pair in @(@('600', 4), @('265', 3), @('140', 3))) {
  $src = Join-Path (Resolve-Path $Dir).Path ("board-{0}-studs.jpg" -f $pair[0])
  $im = [System.Drawing.Image]::FromFile($src)
  $k = [int]$pair[1]; $w = [int](1920 / $k); $h = [int](1080 / $k)
  $out = New-Object System.Drawing.Bitmap 1920, 1080
  $g = [System.Drawing.Graphics]::FromImage($out)
  $g.InterpolationMode = 'NearestNeighbor'; $g.PixelOffsetMode = 'Half'
  $g.DrawImage($im, (New-Object System.Drawing.Rectangle 0, 0, 1920, 1080), (New-Object System.Drawing.Rectangle ([int]((1920 - $w) / 2)), ([int]((1080 - $h) / 2)), $w, $h), 'Pixel')
  $g.DrawString(("{0} studs, middle x{1} (real pixels)" -f $pair[0], $k), (New-Object System.Drawing.Font 'Segoe UI', 22), [System.Drawing.Brushes]::White, 20, 20)
  $dst = Join-Path (Resolve-Path $Dir).Path ("board-{0}-studs-x{1}.jpg" -f $pair[0], $k)
  $out.Save($dst, [System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $out.Dispose(); $im.Dispose()
  "wrote $dst"
}

# Windows capture verification at 1280 x 720, GUI scale 3.
param([Parameter(Mandatory=$true)][string]$Run, [string]$Baseline)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if ($Baseline) {
    if ((Resolve-Path -LiteralPath $Baseline).Path -eq (Resolve-Path -LiteralPath $Run).Path) {
        throw 'Choose a separate baseline run'
    }
    $prior = & {
        . $args[0] -Run $args[1] | Out-Null
        $digests
    } $PSCommandPath $Baseline
}
$receipt = Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json
if ($receipt.guide.status -ne 'passed') { throw 'Incomplete guide interaction run' }
$frames = $receipt.guide.detail.frames
$digests = @{}
$expected = @{
    'loop' = 'page-23-rainbow_coal'
    'previous' = 'page-22-item_copy'
    'next-button' = 'page-23-rainbow_coal'
    'wheel' = 'page-24-rainbow_core'
    'previous-button' = 'page-23-rainbow_coal'
    'hotbar' = 'page-02-iron_furnace'
    'scale-3' = 'page-02-iron_furnace'
}
$outside = @('typing', 'hover', 'closed', 'escape')
$hash = [System.Security.Cryptography.SHA256]::Create()
try {
    foreach ($name in $frames.PSObject.Properties.Name) {
        $file = Join-Path $Run "$name.png"
        if ((Get-FileHash -LiteralPath $file).Hash -ne $frames.$name) { throw "Changed frame $name" }
        $frame = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $file).Path)
        try {
            if ($frame.Width -ne 1280 -or $frame.Height -ne 720) { throw 'Unexpected window size' }
            if ($name -in @('scale-1', 'scale-2')) {
                $scale = [int]$name.Substring(6)
                if ($frame.GetPixel(640, (360 - 104 * $scale)).Name -ne 'ffffbb64') {
                    throw "Expected the guide at scale $scale"
                }
                continue
            }
            $active = $frame.GetPixel(225, 50).Name -eq 'ffffbb64'
            if ($active -eq ($name -in $outside)) { throw "Unexpected guide visibility in $name" }
            if (!$active) { continue }
            # Compare only the item name and body. The counter, hover effects,
            # animated item, background and tutorial cannot distinguish pages.
            $area = [System.Drawing.Rectangle]::new(219, 117, 837, 469)
            $data = $frame.LockBits($area, [System.Drawing.Imaging.ImageLockMode]::ReadOnly,
                                    [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            try {
                $rows = [byte[]]::new(4 * $area.Width * $area.Height)
                for ($i = 0; $i -lt $area.Height; $i++) {
                    $skip = if ($i -lt 90) { 115 } else { 0 }
                    [System.Runtime.InteropServices.Marshal]::Copy(
                        [IntPtr]::Add($data.Scan0, $i * $data.Stride + 4 * $skip), $rows,
                        4 * ($i * $area.Width + $skip), 4 * ($area.Width - $skip))
                }
                $digests[$name] = [Convert]::ToBase64String($hash.ComputeHash($rows))
            } finally { $frame.UnlockBits($data) }
        } finally { $frame.Dispose() }
    }
} finally { $hash.Dispose() }
$pages = @($digests.Keys | Where-Object { $_ -like 'page-*' })
if ($pages.Count -ne 43 -or @($pages | ForEach-Object { $digests[$_] } | Sort-Object -Unique).Count -ne 43) {
    throw 'Expected 43 distinct rendered pages'
}
foreach ($key in $expected.Keys) {
    if (!$digests[$key] -or $digests[$key] -ne $digests[$expected[$key]]) { throw "Wrong page on $key" }
}
foreach ($key in ($outside + @('scale-1','scale-2'))) {
    if (!$frames.$key) { throw "Missing visibility check $key" }
}
Write-Output 'Verified 43 distinct page bodies, seven repeat views, four closed states and three GUI scales.'
if ($Baseline) {
    if ($prior.Count -ne 50 -or $digests.Count -ne 50) { throw 'Incomplete comparison' }
    foreach ($key in $digests.Keys) {
        if ($digests[$key] -cne $prior[$key]) { throw "Page body changed on $key" }
    }
    Write-Output 'Matched 50 page bodies to the baseline.'
}

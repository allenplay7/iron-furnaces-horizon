# Rendered regression checks at 1280x720, scale 3 and default English resources.
param([Parameter(Mandatory=$true)][string]$Run, [switch]$Hosted)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$receipt = Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json
if ($Hosted) {
    if ($receipt.status -ne 'passed') { throw 'Server measurement failed' }
    $frames = $receipt.world_fuels.frames
} else {
    if ($receipt.custom_fuels.status -ne 'passed') { throw 'World measurement failed' }
    $frames = $receipt.custom_fuels.detail.frames
}
# Reference text regions checked against independently measured machine output.
$expected = @{
    'echo_shard' = '5Um12tN9Gnmbr7nHS9MyKjMOCKR3gIIb2emW3+xZvxU='  # 12340, 6160, 24680
    'iron_ingot' = 'PWb3ZkIJhnqAfRbJHWq3Qv6acjxNK8ltuoK8EavXM7w='  # 9980, 4980, 19960
    'quartz' = 'disabled'
}
if (!$Hosted -or $receipt.world_fuels.budgets.echo_shard_reloaded) {
    $expected['echo_shard-reloaded'] = 'P5vxBHkHhJe+WorQNaFz5yH5BmoFV6ZLkjJE6FnpUo0=' # 4720, 2360, 9440
}
if (!$frames -or @(Compare-Object @($expected.Keys) @($frames.PSObject.Properties.Name)).Count) {
    throw 'Unexpected custom fuel screenshot set'
}
$hash = [System.Security.Cryptography.SHA256]::Create()
try {
    foreach ($name in $frames.PSObject.Properties.Name) {
        $file = Join-Path $Run "$name.png"
        if ((Get-FileHash -LiteralPath $file).Hash -ne $frames.$name) { throw "Changed frame $name" }
        $frame = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $file).Path)
        try {
            if ($frame.Width -ne 1280 -or $frame.Height -ne 720) { throw 'Unexpected window size' }
            if ($name -eq 'quartz') {
                # The five-mod pack adds an anvil tab between crafting and smithing.
                # Check its icon too and reject an extra generator tab in either layout.
                $packed = $Hosted -and $receipt.partners.Count -eq 2 -and
                    $receipt.native_sources.ae2_horizon[0] -in @(
                        '0.8.6-preview.8+foundry.10.1', '0.8.6-preview.8+foundry.11',
                        '0.8.6-preview.8+foundry.12', '0.8.6-preview.8+foundry.13', '0.8.6-preview.8+foundry.14',
                        '0.8.6-preview.8+foundry.15')
                $smithingX = if ($packed) { 513 } else { 441 }
                if ($frame.GetPixel(369, 30).Name -ne 'ffae693c' -or
                    ($packed -and $frame.GetPixel(441, 30).Name -ne 'ff525252') -or
                    $frame.GetPixel($smithingX, 30).Name -ne 'ff2f3037' -or
                    $frame.GetPixel(($smithingX + 72), 24).Name -eq 'ffffffff') {
                    throw 'Unexpected tabs for disabled quartz'
                }
                continue
            }
            $area = [System.Drawing.Rectangle]::new(510, 202, 250, 99)
            $data = $frame.LockBits($area, [System.Drawing.Imaging.ImageLockMode]::ReadOnly,
                                    [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
            try {
                $stride = 4 * $area.Width
                $rows = [byte[]]::new($stride * $area.Height)
                for ($i = 0; $i -lt $area.Height; $i++) {
                    [System.Runtime.InteropServices.Marshal]::Copy(
                        [IntPtr]::Add($data.Scan0, $i * $data.Stride), $rows, $i * $stride, $stride)
                }
                if ([Convert]::ToBase64String($hash.ComputeHash($rows)) -cne $expected[$name]) {
                    throw "Unexpected displayed FE values for $name"
                }
            } finally { $frame.UnlockBits($data) }
        } finally { $frame.Dispose() }
    }
} finally { $hash.Dispose() }
Write-Output "Verified $($expected.Count) custom fuel views."

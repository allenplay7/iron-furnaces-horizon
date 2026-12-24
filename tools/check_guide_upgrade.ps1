# Compare the two installed seven-mod Windows guide runs, including all five corrected labels.
param(
    [Parameter(Mandatory=$true)][string]$Before,
    [Parameter(Mandatory=$true)][string]$After,
    [Parameter(Mandatory=$true)][string]$Resources
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$names = @('page-41-upgrade_allthemodium','page-42-upgrade_vibranium','page-43-upgrade_unobtainium')
$old = @('Netherite','Allthemodium','Vibranium','Unobtainium')
$new = @('Netherite','Stellarite','Infernium','Voidium')
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath (Join-Path $Resources 'assets/minecraft/textures/font/ascii.png')).Path)
try {
    $baseline = $null
    foreach ($path in @($Before, $After)) {
        $isOld = $null -eq $baseline
        $pack = if ($isOld) { 'ab2439471dbe62310a59fbb578f6cd5288f4961fdc45f82b8c678658d078e210' }
                else { '8dddc42c7b3a2c683d5517a22e5bf61dde86dcf93d6548a48167dfa7582c65d2' }
        $report = Get-Content -Raw -LiteralPath (Join-Path $path 'results.json') | ConvertFrom-Json
        if ($report.installed.status -ne 'passed' -or $report.installed.detail.pack_sha256 -ne $pack) {
            throw 'Expected original pack 15 followed by corrected pack 15.1'
        }
        $hashes = & {
            . "$PSScriptRoot/check_guide_frames.ps1" -Run $args[0] | Out-Null
            $digests
        } $path
        if ($hashes.Count -ne 50) { throw 'Incomplete guide captures' }
        $labels = if ($isOld) { $old } else { $new }
        foreach ($i in 0..2) {
            $file = Join-Path $path ($names[$i] + '.png')
            $frame = [FoundryFrame]::new((Resolve-Path -LiteralPath $file).Path, 3)
            $heading = $new[$i] + ' to ' + $new[$i+1] + ' Furnace Upgrade'
            if (!$frame.ContainsAt($font, $heading, 0xf8f4de, 120, 159, 333, 340) -or
                !$frame.ContainsAt($font, ($labels[$i] + ' Furnace'), 0xf8f4de, 262, 296, 243, 250) -or
                !$frame.ContainsAt($font, ($labels[$i+1] + ' Furnace'), 0xf8f4de, 507, 544, 243, 250)) {
                throw "Unexpected text in $file"
            }
        }
        if ($isOld) {
            $baseline = $hashes
        } else {
            foreach ($key in $baseline.Keys) {
                if (($baseline[$key] -cne $hashes[$key]) -ne ($key -in $names)) {
                    throw "Unexpected page difference on $key"
                }
            }
        }
    }
} finally { $font.Dispose() }
Write-Output 'Verified all six upgrade headings and twelve instruction fields. The other 47 page views match.'

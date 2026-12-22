# Compare the actual Jade text with six independent server counters.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [switch]$Hosted
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$result = (Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json).'jade-factory'
$case = $result.detail
if ($result.status -ne 'passed' -or $case.outputs_after_320_extra_ticks -ne 6) {
    throw 'Incomplete six-lane factory run'
}
if ($Hosted -and (!$case.restarted_at_full -or ($case.players -join ',') -ne 'en_us,fr_fr')) {
    throw 'Expected both players on the restarted server'
}
$labels = @{ en_us = 'Active lanes'; fr_fr = 'Voies actives' }
$scales = if ($Hosted) { 3 } else { 1, 2, 3 }
$file = Join-Path $Resources 'assets/minecraft/textures/font/ascii.png'
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $file).Path)
$count = 0
try {
    foreach ($stage in 'full', 'partial', 'done') {
        $values = $case.stages.$stage[1]
        if ($values.Count -ne 6) { throw "Missing lane counters for $stage" }
        $percents = foreach ($v in $values) {
            if ($v -gt 0) { "$([Math]::Floor($v * 100 / 80))%" }
        }
        foreach ($lang in $labels.Keys) {
            foreach ($scale in $scales) {
                $name = "jade-$stage-$lang-$scale.png"
                $path = (Resolve-Path -LiteralPath (Join-Path $Run $name)).Path
                if ((Get-FileHash -LiteralPath $path).Hash -ne $case.screenshots.$name) {
                    throw "Unverified capture $name"
                }
                $frame = [FoundryFrame]::new($path, $scale)
                if (!$frame.ContainsInBand($font, 'Diamond Furnace', 0xffffff, 0, 140)) {
                    throw "Missing furnace title in $name"
                }
                if ($stage -eq 'done') {
                    foreach ($label in $labels.Values) {
                        if ($frame.ContainsInBand($font, $label, 0xaaaaaa, 0, 190)) {
                            throw "Stale progress in $name"
                        }
                    }
                } else {
                    $line = $labels[$lang] + ': ' + ($percents -join ' / ')
                    if (!$frame.ContainsInBand($font, $line, 0xaaaaaa, 0, 190)) {
                        throw "Expected '$line' in $name"
                    }
                }
                $count++
            }
        }
    }
} finally { $font.Dispose() }
Write-Output "Verified $count localized Jade frames"

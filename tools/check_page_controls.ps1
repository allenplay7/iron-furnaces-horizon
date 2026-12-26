# Check the English 1280x720 Iron Furnace sidebar at GUI scale 3.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [string]$Baseline
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
function Get-PageRun([string]$Directory, [string]$Version) {
    $r = (Get-Content -Raw -LiteralPath (Join-Path $Directory 'results.json') | ConvertFrom-Json).pages
    if ($r.status -ne 'passed' -or !$r.detail.inventory_unchanged -or
        $r.detail.sources.jei_hzn[0] -ne $Version) { throw "Wrong page run for $Version" }
    return $r.detail.frames
}
function Get-PageFrame([string]$Directory, [string]$Key, [string]$Digest) {
    $path = (Resolve-Path -LiteralPath (Join-Path $Directory "$Key.png")).Path
    if (!$Digest -or (Get-FileHash -LiteralPath $path).Hash -ne $Digest) { throw "Changed capture $Key" }
    return [FoundryFrame]::new($path, 3)
}
$frames = Get-PageRun $Run '0.10.12+foundry.11.2'
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath (Join-Path $Resources 'assets/minecraft/textures/font/ascii.png')).Path)
try {
    # The 54-pixel row starts at x=367 and ends at x=421 before scaling.
    # Accept only a complete page number between the two ten-pixel arrows.
    $first = Get-PageFrame $Run 'first' $frames.first
    $matchesFound = @(10..99 | Where-Object { $first.ContainsAt($font, "1/$_", 0xffffff, 25, 70, 1131, 1163) })
    if ($matchesFound.Count -ne 1) { throw "Expected a unique first-page counter, found $matchesFound" }
    $total = $matchesFound[0]
    if ($frames.first -ne $frames.wrap -or $frames.first -ne $frames.back -or
        $frames.second -ne $frames.'left-label' -or $frames.second -ne $frames.'right-label' -or
        $frames.first -eq $frames.second -or $frames.first -eq $frames.last -or
        $frames.second -eq $frames.last) { throw 'Unexpected page content after a click' }
    $sequence = [ordered]@{first=1;last=$total;wrap=1;second=2;'left-label'=2;'right-label'=2;back=1}
    foreach ($key in $sequence.Keys) {
        $view = Get-PageFrame $Run $key $frames.$key
        $label = "$($sequence[$key])/$total"
        if (!$view.ContainsAt($font, $label, 0xffffff, 25, 70, 1131, 1163)) {
            throw "Expected the entire counter $label on $key"
        }
    }
    if ($Baseline) {
        $before = Get-PageRun $Baseline '0.10.12+foundry.11.1'
        foreach ($key in 'first','last') {
            $old = Get-PageFrame $Baseline $key $before.$key
            $label = "$($sequence[$key])/$total"
            if ($old.ContainsAt($font, $label, 0xffffff, 25, 70, 1101, 1262)) {
                throw "Earlier $key frame does not reproduce clipping"
            }
        }
        Write-Output 'Confirmed clipping on the previous first and last pages.'
    }
    Write-Output "Verified 7 counter views across a $total-page list, wraparound and inert label clicks."
} finally { $font.Dispose() }

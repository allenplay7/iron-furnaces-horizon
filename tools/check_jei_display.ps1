# Verify the standard English 1280x720, scale 3 combined run.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [string]$Fuels
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$result = (Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json).combined
if ($result.status -ne 'passed') { throw 'Incomplete combined run' }
$case = $result.detail
function Get-VerifiedCapture([string]$Name, [string]$Digest) {
    $path = Join-Path $Run "$Name.png"
    if (!$Digest -or (Get-FileHash -LiteralPath $path).Hash -ne $Digest) { throw "Unverified capture $Name" }
    (Resolve-Path -LiteralPath $path).Path
}

# Each of these four test inputs has a 200 tick recipe before tier scaling.
$durations = [ordered]@{
    'silver-recipe' = $case.frames.'silver-recipe'
    smelting = $case.iron.frame
    blasting = $case.extra_transfers.blasting.frame
    smoking = $case.extra_transfers.smoking.frame
}
$file = Join-Path $Resources 'assets/minecraft/textures/font/ascii.png'
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $file).Path)
try {
    foreach ($key in $durations.Keys) {
        $path = Get-VerifiedCapture $key $durations[$key]
        $frame = [FoundryFrame]::new($path, 3)
        if (!$frame.Contains($font, 'Base 10s', 0xaaaaaa)) { throw "Missing base duration on $key" }
    }
    if ($Fuels) {
        $fuelResult = (Get-Content -LiteralPath (Join-Path $Fuels 'results.json') -Raw | ConvertFrom-Json).custom_fuels
        if ($fuelResult.status -ne 'passed' -or
            $fuelResult.detail.sources.jei_hzn[1] -ne $case.sources.jei_hzn[1]) {
            throw 'Expected matching successful fuel tests'
        }
        foreach ($key in 'echo_shard','iron_ingot','echo_shard-reloaded') {
            $budget = $fuelResult.detail.budgets.($key.Replace('-','_'))
            $image = Join-Path $Fuels "$key.png"
            if ((Get-FileHash -LiteralPath $image).Hash -ne $fuelResult.detail.frames.$key) {
                throw "Changed fuel capture $key"
            }
            $frame = [FoundryFrame]::new((Resolve-Path -LiteralPath $image).Path, 3)
            if ($budget.Count -ne 3 -or
                !$frame.ContainsInBand($font, "$($budget[0]) FE", 0x1e4f43, 204, 234) -or
                !$frame.ContainsInBand($font, "$($budget[1]) FE", 0x354561, 237, 267) -or
                !$frame.ContainsInBand($font, "$($budget[2]) FE", 0x354561, 270, 300)) {
                throw "Displayed FE does not match the machine on $key"
            }
        }
        Write-Output 'Verified nine generator values, including three after reload.'
    }
} finally { $font.Dispose() }

# Check the terminal's right bevel through the vertical span of the JEI
# page button, then locate the button border and white arrow to its right.
# The stock-sized AE2 terminal in packs 11 through 14 is 195 logical pixels wide.
$edge = if ($case.sources.ae2_horizon[0] -in @('0.8.6-preview.8+foundry.11', '0.8.6-preview.8+foundry.12', '0.8.6-preview.8+foundry.13', '0.8.6-preview.8+foundry.14')) { 930 } else { 958 }
foreach ($key in 'silver-terminal','silver-withdrawn') {
    $bitmap = [System.Drawing.Bitmap]::new((Get-VerifiedCapture $key $case.frames.$key))
    try {
        if ($bitmap.Width -ne 1280 -or $bitmap.Height -ne 720) { throw 'Unexpected window size' }
        foreach ($y in 33..74) {
            if ($bitmap.GetPixel(($edge - 3),$y).Name -ne 'fff2f2f2' -or
                $bitmap.GetPixel($edge,$y).Name -ne 'ff413f54') { throw "Obscured terminal on $key" }
        }
        if ($bitmap.GetPixel(994,45).Name -ne 'ff000000' -or
            $bitmap.GetPixel(1018,45).Name -ne 'ffffffff') { throw "Missing page arrow on $key" }
    } finally { $bitmap.Dispose() }
}
Write-Output 'Verified four base duration labels and two unobstructed ME terminal captures.'

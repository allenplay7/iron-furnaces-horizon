# Check the text, color and approximate screen position against the prepared game font.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [switch]$SilverOnly
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$result=Get-Content -Raw -LiteralPath (Join-Path $Run 'results.json') | ConvertFrom-Json
$font=[System.Drawing.Bitmap]::new((Resolve-Path (Join-Path $Resources 'assets/minecraft/textures/font/ascii.png')).Path)
try {
    $modes=if ($SilverOnly) { @('silver') } else { @('smelting','blasting','smoking') }
    foreach ($mode in $modes) {
        $case=$result.$mode
        if ($case.status -ne 'passed') {throw "Incomplete factory run for $mode"}
        $file=Join-Path $Run "$mode-filled.png"
        if ((Get-FileHash -LiteralPath $file).Hash -ne $case.detail.frames.filled) {
            throw "Capture changed for $mode"
        }
        $frame=[FoundryFrame]::new((Resolve-Path -LiteralPath $file).Path,3)
        if (!$frame.ContainsAt($font,'Transfer requested',0xeeeeee,656,715,455,530)) {
            throw "Missing centered neutral request notice for $mode"
        }
        if ($frame.ContainsInBand($font,'requested',0xff5555,656,715)) {
            throw "Legacy error-colored notice for $mode"
        }
    }
} finally { $font.Dispose() }
Write-Output "Verified the prepared font and neutral color for $($modes -join ', ')."

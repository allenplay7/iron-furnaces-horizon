# Check the English 1280x720, GUI scale 3 JEI captures against the server run.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Server,
    [Parameter(Mandatory=$true)][string]$Resources
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. "$PSScriptRoot/FoundryFrame.ps1"
$pages = (Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json).blasting_pages
$test = Get-Content -LiteralPath (Join-Path $Server 'results.json') -Raw | ConvertFrom-Json
if ($test.status -ne 'passed' -or $pages.status -ne 'passed' -or
    $pages.detail.sources.ironfurnaces_foundry[1] -ne $test.build.source_sha256 -or
    $test.rows.Count -ne 36) { throw 'Expected matching complete Foundry runs' }
$names = Get-Content -LiteralPath (Join-Path $Resources 'assets/minecraft/lang/en_us.json') -Raw |
    ConvertFrom-Json -AsHashtable
$items = @($test.rows.key | Sort-Object -Unique)
if ($items.Count -ne 12) { throw 'Expected twelve distinct fuels' }
function Get-BlastingCapture([string]$Name, [int]$Number) {
    $path = (Resolve-Path -LiteralPath (Join-Path $Run "$Name.png")).Path
    if ((Get-FileHash -LiteralPath $path).Hash -ne $pages.detail.frames.$Name) { throw "Changed $Name" }
    $image = [FoundryFrame]::new($path, 3)
    if (!$image.ContainsInBand($font, 'Generator Blasting', 0xffffff, 102, 132) -or
        !$image.ContainsInBand($font, "$Number/4", 0xffffff, 147, 177)) { throw "Wrong page in $Name" }
    $image
}
$fontPath = Join-Path $Resources 'assets/minecraft/textures/font/ascii.png'
$font = [Drawing.Bitmap]::new((Resolve-Path -LiteralPath $fontPath).Path)
$seen = @{}
try {
    foreach ($page in 1..4) {
        $frame = Get-BlastingCapture "page-$page" $page
        foreach ($row in 0..2) {
            $hover = Get-BlastingCapture "fuel-$page-$row" $page
            $y = 213 + 132 * $row
            $keys = @($items | Where-Object {
                $hover.ContainsAt($font, $names["item.minecraft.$_"], 0xffffff, $y, $y+30, 507, 509)
            })
            if ($keys.Count -ne 1 -or $seen.ContainsKey($keys[0])) { throw "Ambiguous or repeated fuel on $page row $row" }
            $key = $keys[0]
            $seen[$key] = $true
            $y = 204 + 132 * $row
            foreach ($mode in 'Base','Speed','Fuel') {
                $entry = @($test.rows | Where-Object { $_.key -eq $key -and $_.mode -eq $mode })
                $rgb = if ($mode -eq 'Base') { 0x1e4f43 } else { 0x354561 }
                if ($entry.Count -ne 1 -or !$frame.ContainsAt($font, $mode, $rgb, $y, $y+30, 513, 515) -or
                    !$frame.ContainsAt($font, "$($entry[0].total) FE", $rgb, $y, $y+30, 609, 611)) {
                    throw "Displayed $mode FE disagrees with server for $key on page $page"
                }
                $y += 33
            }
        }
    }
} finally { $font.Dispose() }
Write-Output 'Verified 12 distinct ingredient tooltips and all 36 labeled FE values across four JEI pages.'

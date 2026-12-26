# Verify the displayed English text against the same local game's bitmap font.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$receipt = Get-Content -LiteralPath (Join-Path $Run 'results.json') -Raw | ConvertFrom-Json
if ($receipt.menus.status -ne 'passed') { throw 'Incomplete menu interaction run' }
$frames = $receipt.menus.detail.frames
$fontFile = Join-Path $Resources 'assets/minecraft/textures/font/ascii.png'
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath $fontFile).Path)
$split = 'Distribute matching input evenly across factory lanes'
$tips = @{
    factory = @{
        energy = @('28000 / 1000000 FE')
        split = @($split)
        shortcut = @($split)
        tab = @('Augments')
        augments = @('Furnace')
        comparator = @('Comparator with Subtraction')
        side = @('Down: Output', 'Left click: next; right click: previous')
    }
    heater = @{
        energy = @('640000 / 1000000 FE')
        receiver = @('Insert a Wireless Heat Receiver to link it.',
                     'Then put the receiver in a furnace fuel slot.')
    }
    generator = @{energy = @('3200 / 80000 FE')}
}
$labels = @{
    factory = @('28000 / 1000000 FE', 'Inventory', 'Settings')
    heater = @('640000 / 1000000 FE', 'Wireless Heat Transmitter')
    generator = @('3200 / 80000 FE', '40 FE/t', 'Iron Furnace')
}
function Read-FoundryFrame([string]$Name, [int]$Scale) {
    $file = Join-Path $Run "$Name.png"
    if ((Get-FileHash -LiteralPath $file).Hash -ne $frames.$Name) { throw "Changed frame $Name" }
    return [FoundryFrame]::new((Resolve-Path -LiteralPath $file).Path, $Scale)
}
$lines = 0
$positive = 0
$captures = 0
try {
    if ($font.Width -ne 128 -or $font.Height -ne 128) { throw 'Expected 8x8 game font' }
    foreach ($scale in 1..3) {
        foreach ($machine in 'factory','generator','heater') {
            $base = Read-FoundryFrame "$machine-$scale-base" $scale
            $captures++
            if ($machine -ne 'heater' -and
                (-not $base.Contains($font, 'Auto In', 0x202020) -or
                 -not $base.Contains($font, 'Auto Out', 0x202020))) {
                throw "Missing I/O button text on $machine at scale $scale"
            }
            foreach ($label in $labels[$machine]) {
                if (-not $base.Contains($font, $label, 0x404040)) { throw "Missing $machine $scale label $label" }
                $positive++
            }
            foreach ($part in $tips[$machine].Keys) {
                $frame = Read-FoundryFrame "$machine-$scale-$part" $scale
                $captures++
                if ($scale -eq 3 -and $machine -eq 'factory' -and $part -in @('tab','augments') -and
                    -not $frame.Contains($font, 'Jump with Space', 0x000000)) {
                    throw "Missing movement tutorial during the $part regression test"
                }
                foreach ($line in $tips[$machine][$part]) {
                    if ($base.Contains($font, $line, 0xffffff)) { throw "Unexpected tooltip $line on $machine $scale base" }
                    if (-not $frame.Contains($font, $line, 0xffffff)) { throw "Missing $machine $scale $part tooltip $line" }
                    $lines++
                }
            }
        }
    }
} finally { $font.Dispose() }
if ($captures -ne 39 -or $positive -ne 24 -or $lines -ne 36) { throw 'Incomplete frame set' }
Write-Output "Verified $captures frames, $positive labels, 12 I/O labels and $lines tooltip lines. Both scale 3 tab hints appeared with the tutorial visible."

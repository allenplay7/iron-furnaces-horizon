# Compare rendered English glyphs with the game's local 8x8 font.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [ValidateSet('hints','sample','dynamic','server')][string]$Case='hints'
)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$result=Get-Content -Raw -LiteralPath (Join-Path $Run 'results.json') | ConvertFrom-Json
if ($Case -eq 'server') {
    if ($result.status -ne 'passed' -or $result.simultaneous_clients -ne 2) {throw 'Incomplete server run'}
    $frames=$result.light.frames
} else {
    $receipt=$result.$Case
    if ($receipt.status -ne 'passed' -or !$receipt.detail.inventory_unchanged) {throw 'Incomplete hover run'}
    $frames=$receipt.detail.frames
}
$checks=@{}
function Add-ExpectedLine([string]$Item,[int]$Color,[string]$Text) {
    if (!$checks.ContainsKey($Item)) { $checks[$Item]=@{} }
    $checks[$Item].Add($Text,$Color)
}
$yellow=0xffff55
$blue=0x55aaff
$green=0x55ff55
$gray=0xaaaaaa
$ticks=@{copper=180;iron=160;silver=140;gold=120;diamond=80;emerald=40;crystal=40;obsidian=20
         netherite=5;million=20;allthemodium=5;vibranium=3;unobtainium=1}
foreach ($tier in $ticks.Keys) {
    $n=$ticks[$tier]
    $units=if ($n -eq 1) {'tick'} else {'ticks'}
    Add-ExpectedLine ($tier+'_furnace') $yellow "Base cook time  $n $units"
}
$batches=@{million=64;unobtainium=64;vibranium=32;allthemodium=16}
foreach ($tier in $batches.Keys) {
    Add-ExpectedLine ($tier+'_furnace') $green "Up to $($batches[$tier]) items per batch"
}
Add-ExpectedLine million_furnace $blue 'Generator bonus  50000 FE/t'
foreach ($line in 'Run all nine base generators.','Leave room in their buffers.','One Rainbow generator per owner.') {
    Add-ExpectedLine million_furnace $gray $line
}
$sources=@{copper='';iron='';iron2='Copper';silver='Copper';silver2='Iron';gold='Iron';gold2='Silver'
    diamond='Golden';emerald='Diamond';crystal='Diamond';obsidian='Emerald';obsidian2='Crystal'
    netherite='Obsidian';allthemodium='Netherite';vibranium='Allthemodium';unobtainium='Vibranium'}
foreach ($name in $sources.Keys) {
    $from=($sources[$name]+' Furnace').Trim()
    $target=[System.Globalization.CultureInfo]::GetCultureInfo("en-US").TextInfo.ToTitleCase($name.TrimEnd('2'))
    if ($target -eq 'Gold') {$target='Golden'}
    Add-ExpectedLine "upgrade_$name" $gray 'Right-click to upgrade'
    Add-ExpectedLine "upgrade_$name" $yellow "From  $from"
    Add-ExpectedLine "upgrade_$name" $green "To  $target Furnace"
}
foreach ($kind in 'speed','fuel','smoking','blasting','generator','factory') {
    Add-ExpectedLine "augment_$kind" $gray 'Right-click a furnace to install'
}
Add-ExpectedLine augment_speed $green 'Halves cooking time'
Add-ExpectedLine augment_speed $blue 'Doubles fuel use per batch'
Add-ExpectedLine augment_fuel $green 'Doubles batches per fuel item'
Add-ExpectedLine augment_fuel $blue 'Adds 25% to cooking time'
Add-ExpectedLine augment_blasting $yellow 'Uses blasting recipes only'
Add-ExpectedLine augment_smoking $yellow 'Uses smoking recipes only'
Add-ExpectedLine augment_generator $green 'Turns fuel into FE'
Add-ExpectedLine augment_generator $blue 'Disables cooking'
Add-ExpectedLine augment_factory $green 'Cooks in parallel lanes'
Add-ExpectedLine augment_factory $blue 'Requires FE instead of fuel'
Add-ExpectedLine item_spooky $blue 'Right-click for a pumpkin skin'
Add-ExpectedLine item_xmas $green 'Right-click for a gift wrap skin'
foreach ($skin in 'item_spooky','item_xmas') {
    Add-ExpectedLine $skin $gray 'To remove, sneak and right-click'
    Add-ExpectedLine $skin $gray 'with an empty hand.'
}
foreach ($part in 'rainbow_core','rainbow_plating') {
    Add-ExpectedLine $part $yellow 'Craft a Rainbow Furnace'
    Add-ExpectedLine $part $gray 'Surround one Rainbow Core'
    Add-ExpectedLine $part $gray 'with eight pieces of plating.'
}
Add-ExpectedLine rainbow_coal $yellow 'Fuel uses left  5120'
Add-ExpectedLine heater $gray '0 / 1000000 FE'
Add-ExpectedLine item_heater $gray 'Has yet to be bound to an energy source!'
Add-ExpectedLine item_heater $gray 'Insert a Wireless Heat Receiver to link it.'
Add-ExpectedLine item_heater $gray 'Then put the receiver in a furnace fuel slot.'
Add-ExpectedLine item_copy $gray 'Right click a furnace to copy its settings.'
Add-ExpectedLine item_copy $gray 'Sneak and right click to apply copied settings.'
Add-ExpectedLine coal 0xffffff 'Coal'
if ($checks.Count -ne 44) {throw 'Expected all 43 Foundry items and ordinary coal'}
$items=$checks.Keys
$scales=1..3
if ($Case -eq 'sample') {
    $scales=@(3)
    $items='iron_furnace','augment_speed','item_xmas','upgrade_silver2','rainbow_coal','million_furnace','item_heater','coal'
} elseif ($Case -eq 'server') {
    $scales=@(3)
    $checks=@{}
    foreach ($phase in 'server-initial','server-custom','server-restored') {
        $time=if ($phase -eq 'server-custom') {23} else {41}
        if ($result.light.gold_ticks.$phase -ne $time) {throw "Missing measured time for $phase"}
        Add-ExpectedLine $phase $yellow "Base cook time  $time ticks"
        Add-ExpectedLine $phase 0xffffff 'Golden Furnace'
    }
    $items=$checks.Keys
} elseif ($Case -eq 'dynamic') {
    if ($receipt.detail.measured_iron_ticks -ne 23) {throw 'Missing custom cook time check'}
    $scales=@(3)
    $checks=@{}
    Add-ExpectedLine iron_furnace $yellow 'Base cook time  23 ticks'
    Add-ExpectedLine million_furnace $blue 'Generator bonus  75000 FE/t'
    Add-ExpectedLine allthemodium_furnace $green 'Up to 11 items per batch'
    Add-ExpectedLine item_copy $gray 'Auto split: true'
    Add-ExpectedLine rainbow_coal $yellow 'Fuel uses left  1'
    $items=$checks.Keys
}
if (@($frames.PSObject.Properties.Name).Count -ne $items.Count*$scales.Count) {throw 'Wrong frame count'}
$font=[System.Drawing.Bitmap]::new((Resolve-Path (Join-Path $Resources 'assets/minecraft/textures/font/ascii.png')).Path)
$lines=0
$problems=@()
try {
    foreach ($scale in $scales) {
        foreach ($item in $items) {
            $key=if ($Case -eq 'dynamic') {"changed-$item"} elseif ($Case -eq 'server') {$item} else {"$scale-$item"}
            $file=Join-Path $Run "$key.png"
            if ((Get-FileHash -LiteralPath $file).Hash -ne $frames.$key) {throw "Changed capture $key"}
            $frame=[FoundryFrame]::new((Resolve-Path -LiteralPath $file).Path,$scale)
            foreach ($text in $checks[$item].Keys) {
                if (!$frame.Contains($font,$text,$checks[$item][$text])) { $problems+="$key missing $text" }
                $lines++
            }
            if ($item -eq 'coal' -and $frame.Contains($font,'Fuel uses left',$yellow)) {
                $problems+="$key showed the Rainbow Coal tooltip"
            }
        }
    }
} finally { $font.Dispose() }
if ($problems.Count) { throw ($problems -join [Environment]::NewLine) }
Write-Output "Verified $lines lines across $($items.Count*$scales.Count) captures."

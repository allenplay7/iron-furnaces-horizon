# Compare the actual title glyphs and the stock '+' tab in the 1280x720 English layout.
param(
    [Parameter(Mandatory=$true)][string]$Run,
    [Parameter(Mandatory=$true)][string]$Resources,
    [ValidateSet('Names','Upgrade','Hosted','Anvil')][string]$CaseType = 'Names'
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/FoundryFrame.ps1"
$result = Get-Content -Raw -LiteralPath (Join-Path $Run 'results.json') | ConvertFrom-Json
if ($CaseType -eq 'Anvil') {
    if ($result.anvil.status -ne 'passed' -or $result.anvil.detail.levels_spent -ne 1) { throw 'Incomplete anvil test' }
    $frames = $result.anvil.detail.frames
    if ((Get-FileHash -LiteralPath (Join-Path $Run 'anvil.png')).Hash -ne $frames.anvil) { throw 'Changed anvil capture' }
    $frames = [pscustomobject]@{placed=$frames.placed}
    $expected = [ordered]@{placed='Silver Works'}
} elseif ($CaseType -eq 'Hosted') {
    if ($result.status -ne 'passed' -or $result.simultaneous_clients -ne 2) { throw 'Incomplete server run' }
    $frames = $result.named_frames
    $expected = [ordered]@{'named-actor'='Team Kiln'; 'named-peer'='Team Kiln'}
} elseif ($CaseType -eq 'Upgrade') {
    if ($result.status -ne 'passed' -or !$result.backup_verified -or !$result.original_unchanged -or
        $result.tiers.Count -ne 13 -or $result.verified_after_restart_ticks -ne 320) { throw 'Incomplete migration' }
    $old = @('Copper','Iron','Silver','Golden','Diamond','Emerald','Crystal','Obsidian',
             'Netherite','Rainbow','Allthemodium','Vibranium','Unobtainium')
    $hashes = @{}
    $expected = [ordered]@{}
    foreach ($stage in 'before','after','restart') {
        foreach ($i in 1..13) {
            $k = '{0}-{1:00}' -f $stage, $i
            $hashes[$k] = $result.frames."$k.png"
            $expected[$k] = 'Kiln {0:00}' -f $i
        }
    }
    $frames = [pscustomobject]$hashes
} else {
    $case = $result.names
    if ($case.status -ne 'passed' -or !$case.detail.restart -or $case.detail.drops.Count -ne 5) {
        throw 'An incomplete game run cannot establish the menu titles'
    }
    $frames = $case.detail.frames
    $expected = [ordered]@{
        copper = 'Forge A'
        upgraded = 'Forge A'
        reopened = 'Forge A'
        plain = 'Forge B'
        long = ('W' * 22) + '...'
        unnamed = 'Iron Furnace'
        locked = 'Priority'
    }
}
if (@(Compare-Object @($expected.Keys) @($frames.PSObject.Properties.Name)).Count) {
    throw 'Unexpected capture set'
}
$font = [System.Drawing.Bitmap]::new((Resolve-Path -LiteralPath (Join-Path $Resources 'assets/minecraft/textures/font/ascii.png')).Path)
try {
    if ($CaseType -eq 'Anvil') {
        $anvil = [FoundryFrame]::new((Resolve-Path -LiteralPath (Join-Path $Run 'anvil.png')).Path, 3)
        if (!$anvil.ContainsAt($font, 'Silver Works', 0xffffff, 174, 213, 550, 568) -or
            !$anvil.ContainsAt($font, 'Enchantment Cost: 1', 0x80ff20, 310, 347, 558, 585)) {
            throw 'Wrong anvil label or cost'
        }
    }
    foreach ($key in $expected.Keys) {
        $path = (Resolve-Path -LiteralPath (Join-Path $Run "$key.png")).Path
        if ((Get-FileHash -LiteralPath $path).Hash -ne $frames.$key) { throw "Changed capture $key" }
        $frame = [FoundryFrame]::new($path, 3)
        $visible = $frame.ContainsAt($font, $expected[$key], 0x404040, 96, 130, 240, 540)
        if ($key -like 'before-*' -and $result.old_sources.ironfurnaces_foundry[0] -in '0.3.5-dev.11','0.3.5-dev.12') {
            $previous = $old[([int]$key.Substring(7) - 1)] + ' Furnace'
            if ($visible -or !$frame.ContainsAt($font, $previous, 0x404040, 96, 130, 240, 540)) {
                throw "Wrong baseline title on $key"
            }
            continue
        }
        if (!$visible) {
            throw "Missing or clipped title on $key"
        }
        if ($key -eq 'long') {
            $bitmap = [System.Drawing.Bitmap]::new($path)
            try {
                foreach ($y in 102..122) {
                    foreach ($x in 696..707) {
                        if ($bitmap.GetPixel($x,$y).Name -ne 'ffc6c6c6') { throw 'Title overlaps tab margin' }
                    }
                }
                if ($bitmap.GetPixel(708,115).Name -ne 'ff373737' -or
                    $bitmap.GetPixel(715,115).Name -ne 'ff202020' -or
                    $bitmap.GetPixel(720,108).Name -ne 'ff202020' -or
                    $bitmap.GetPixel(738,115).Name -ne 'ff373737') { throw 'Missing augment button' }
            } finally { $bitmap.Dispose() }
        }
        Write-Output "Verified $key"
    }
} finally { $font.Dispose() }

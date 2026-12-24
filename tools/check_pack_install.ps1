<#
.SYNOPSIS
Compares an offline Iron Furnaces instance with the local preview.
.DESCRIPTION
Read-only. Checks the top-level .hmod files in the two mod folders by SHA-256.
Does not launch the game, read saves, run package code or contact any service.
Other files are ignored. An extra .hmod means a different test environment.
.PARAMETER Instance
The directory containing horizon-native-mods, or the extracted pack directory.
.PARAMETER Build
Select 15.1Depths, 15Depths, 15, Native15, Standalone15, 14 (legacy default), 14Depths, Standalone14, 13, Standalone13, 12, 11.2, 11.1, 11, Standalone12 or Standalone (dev.11).
.EXAMPLE
./check_pack_install.ps1 -Instance 'C:\Games\Horizon\Furnace Test'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true, Position=0)][string]$Instance,
    [ValidateSet('15.1Depths', '15Depths', '15', 'Native15', 'Standalone15', '14', '14Depths', 'Standalone14', '13', 'Standalone13', '12', 'Standalone12', '11.2', '11.1', '11', 'Standalone')][string]$Build = '14'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $Instance -Force
if (-not $root.PSIsContainer -or $root.PSProvider.Name -ne 'FileSystem') {
    throw 'Choose a local instance directory.'
}
$expected = [ordered]@{
    'horizon-native-mods/ironfurnaces_foundry-0.3.5-dev.11.hmod' = 'd016331583e21164d651d05cc8cc3c64d0ddb24187caee4061445bfe429b8fa3'
}
if ($Build -in '12','Standalone12') {
    $expected = [ordered]@{
        'horizon-native-mods/ironfurnaces_foundry-0.3.5-dev.12.hmod' = '6d475136c4650d751bddf1ca7ea27a886133a7372a939ad7dd6710927cf31d98'
    }
}
if ($Build -in '13','Standalone13') {
    $expected = [ordered]@{
        'horizon-native-mods/ironfurnaces_foundry-0.3.5-dev.13.hmod' = '03136c069438c063e07a2d6edcfcf27c292e139f9d3083931e20ecc42bf3c482'
    }
}
if ($Build -in '14','14Depths','Standalone14') {
    $expected = [ordered]@{
        'horizon-native-mods/ironfurnaces_foundry-0.3.5-dev.14.hmod' = 'b1f8f6956705684e17d00e135cf6ed930e2dbbf599b04070e159825db39a9850'
    }
}
if ($Build -in '15.1Depths','15Depths','15','Native15','Standalone15') {
    $expected = [ordered]@{
        'horizon-native-mods/ironfurnaces_foundry-0.3.5-dev.15.hmod' = '1cd33ac0a8872fd64c697471338d7bfb4dc73ba941e2218c0147332a5670ef4c'
    }
    if ($Build -ne 'Standalone15') {
        $expected['horizon-native-mods/ae2_horizon-0.8.6-preview.8+foundry.15.hmod'] = '78ccada9648c730c84394f4b744863ede3da55b94ae7da91b84b19f27e947924'
        if ($Build -eq '15.1Depths') {
            $expected['horizon-native-mods/jei_hzn-0.10.12+foundry.15.1.hmod'] = '2b70a66cd8fa68cb8b7a37cf032bf00fa4147b71f246a2fc6cbf1bca0e2eb903'
        } else {
            $expected['horizon-native-mods/jei_hzn-0.10.12+foundry.15.hmod'] = '2149c361e5a87a49be2cb607881b746cdb1ded10b5ce26b65da2f72393f2c2f6'
        }
    }
} elseif ($Build -notin 'Standalone','Standalone12','Standalone13','Standalone14') {
    if ($Build -in '14','14Depths') {
        $expected['horizon-native-mods/ae2_horizon-0.8.6-preview.8+foundry.14.hmod'] = '7a94bc1a8034c087d543f23fbb69c36857950e8efa223d47a665639c329194d5'
    } elseif ($Build -eq '13') {
        $expected['horizon-native-mods/ae2_horizon-0.8.6-preview.8+foundry.13.hmod'] = 'b5dc61a946bbcf927df57aa83522bbd4ad831bc3a089bcd0562993e498cd812b'
    } elseif ($Build -eq '12') {
        $expected['horizon-native-mods/ae2_horizon-0.8.6-preview.8+foundry.12.hmod'] = 'e21404967f2c16823472409f930fad61581aee00279c51d7a0da20f5ddc4d0a8'
    } else {
        $expected['horizon-native-mods/ae2_horizon-0.8.6-preview.8+foundry.11.hmod'] = '24c97db2ab03c9e1e90c9401d9dec1193511e1464bad36ed2ccebe6c1f273ed0'
    }
    if ($Build -in '11.2','12','13','14','14Depths') {
        $expected['horizon-native-mods/jei_hzn-0.10.12+foundry.11.2.hmod'] = 'd0bfa782fc3c7353b6b909edb1db12056b87582e8f8435eeba40c48f8b29529f'
    } elseif ($Build -eq '11.1') {
        $expected['horizon-native-mods/jei_hzn-0.10.12+foundry.11.1.hmod'] = 'd135fe16d9c89a5478fa232a12d14809088bdcea50bc880907046c3f1b306fbf'
    } else {
        $expected['horizon-native-mods/jei_hzn-0.10.12+foundry.11.hmod'] = '1b6839221481934f6ebde2eeb55f6e65d0f274cdc6e079aa8e20713d38bf5d58'
    }
}
if ($Build -notin 'Standalone','Standalone12','Standalone13','Standalone14','Standalone15','Native15') {
    $expected['horizon-mods/jade_horizon.hmod'] = '38b9db2fd6b120b09cd1dc7b0c583e4bcbb203369a05c689ec1f6c49f1fd6593'
    $expected['horizon-mods/vastores.hmod'] = 'd50a6839ce8f52d0961ba5887431e194a6f7e9756c7958562e2e6d615af36af4'
}
if ($Build -in '14Depths','15Depths','15.1Depths') {
    $expected['horizon-mods/vastdepths-0.4.2.hmod'] = '295bdcfe744f61acbabcdae483f4faa9dab7115b3f8f19f04bba00f740ce0d02'
    $expected['horizon-mods/foundry_depths-0.1.0.hmod'] = '9e9ef16c68f8664ff987037fbf9f1142a1eeb6afe21e0413e65bb342b58e9d97'
}
$issues = [System.Collections.Generic.List[string]]::new()
foreach ($relative in $expected.Keys) {
    $path = Join-Path $root.FullName $relative
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        $issues.Add("Missing  $relative")
    } elseif ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected[$relative]) {
        $issues.Add("Different SHA-256  $relative")
    } else {
        Write-Output "Matched  $relative"
    }
}
foreach ($folder in 'horizon-native-mods','horizon-mods') {
    $path = Join-Path $root.FullName $folder
    if (Test-Path -LiteralPath $path -PathType Container) {
        foreach ($file in Get-ChildItem -LiteralPath $path -Force -File) {
            $relative = "$folder/$($file.Name)"
            if ($file.Extension -eq '.hmod' -and -not $expected.Contains($relative)) {
                $issues.Add("Extra  $relative")
            }
        }
    }
}
if ($issues.Count) {
    $issues.Insert(0, "The files differ from the tested $Build installation.")
    throw ($issues -join [Environment]::NewLine)
}
Write-Output "All $($expected.Count) archives match $Build. Check the selected Nightly and enabled mods in Horizon."

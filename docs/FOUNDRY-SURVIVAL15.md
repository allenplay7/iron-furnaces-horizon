# Windows Survival and machine tests for pack 15.1

These tests use Foundry 0.3.5-dev.15, Minecraft Java 26.4.1 and Horizon Nightly `fe2aeab55844548807f4d4569ef6d4eae54906b1`. Follow the [Windows setup](FOUNDRY-WINDOWS15.md) with the seven-mod **15.1** archive. Keep each generated world separate. No account or existing world is an input. The installed build supplies the native mods. The scripts supply tools and materials, select game modes, place fixtures and control the tick clock.

## Run the ten single-player groups

Use PowerShell 7.3 or newer and Python 3.11 or newer from the source root. Set `$client`, `$ctl`, `$pack`, `$resources` and `$mods` to the installed client, control executable, pack ZIP, prepared game resources and the extracted horizon-mods directory. Use short paths and an empty test directory. Each invocation creates its own output folder. The default English client renders offscreen at 1280 × 720.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$groups = python -B -c "import sys,json; sys.path.insert(0,'tools'); from check_survival15_results import GROUPS; print(json.dumps(GROUPS))" | ConvertFrom-Json -AsHashtable
foreach ($name in $groups.Keys) {
    $cases = $groups[$name] -join ','
    python -B tools/test_windows_gameplay.py --game $client --ctl $ctl --resources $resources --windowed --offscreen --installed-pack $pack --partner $mods --only $cases --run-dir "RUN/$name"
}
```

| Group | Observations |
| --- | --- |
| craft | The Survival table produced the exact inventory for each of 35 base and five silver recipes. Six optional recipes are covered in the separate Vast Depths run. |
| routes | All 16 Survival upgrades kept seven inputs and rejected a repeat without spending it. The rendered settings menu handled 31 clicks including forward and reverse face changes and clamped redstone values. |
| survival_drops | Each of the 13 tiers was placed and mined in Survival. The player recovered one furnace and seven raw iron. The test also checked for loose drops. |
| seasonal | Thirteen active furnaces received pumpkin and gift skins. All 26 uses retained the item. The world reopened with all 13 gifts. A crouched empty-hand interaction reset each face. All five views had the same inventory, burn and cook state per tier. The one-tick tier already held its output. At 180 and 500 ticks the row held 13 ingots. |
| rainbow_coal | A coal at damage 5118 paid for exactly two ignitions. The first restart preserved 57 ticks of progress and 104 burn ticks. The second preserved 1 and 160 after the fuel vanished. The third raw iron stayed unprocessed. |
| tools | Redstone, comparator, copied settings after restart, wireless heat from a loaded and an initially unloaded source, Rainbow bonus and recipe modes. |
| generation | Normal, speed and fuel generator rates, special fuels, paired energy accounting and mode changes. |
| factory | Lane limits, blocked output, mixed components, all 13 tier batch sizes and recipe selection. |
| storage | Legacy fields, a working vanilla upgrade, generator and factory reloads, reservation conflicts and input changes. |
| transfer | Automated routes, blocked retries and hopper delivery. The transports here use vanilla containers. AE2 has a separate integration suite. |

The manual interactions follow `BlockIronFurnaceBase` in Fabric 26.3 revision `e1fabfe21abf5b11de1efb2b2f773d5561539d4c`. The checked interaction path selects a skin from the held item. The tests do not change the computer clock or time animation frames. The rendered comparison uses the middle row of five captures. It compares 65 distinct faces with 189 reference frames from 90 textures, including the transparency check for Crystal.

## Offline multiplayer

Run the following on the same isolated installation, with the launcher path in `$launcher`. The server commands assume you have accepted the Minecraft EULA. Use two new directories. The launcher starts an offline loopback server with two allowlisted players and RCON and query disabled.

```powershell
$common = @('--launcher', $launcher, '--accept-eula', '--client', $client, '--ctl', $ctl, '--resources', $resources, '--offscreen', '--stack-partners', $mods, '--depths', $mods, '--join-timeout', '450')
python -B tools/test_hosted_player_menu.py @common --spectator-menu --require-gui-atlas --run-dir RUN/spectator
python -B tools/test_hosted_player_menu.py @common --rainbow-owners --run-dir RUN/owners
```

The spectator test starts both players in Survival with one cooked gold ingot. One becomes a spectator and tries to shift-click the output. Check the saved recipe bank before the Survival player takes it, then check both inventories and recipe awards again after 320 ticks.

The ownership fixture takes identities from the connected players and assigns them to the test generators through server commands. It checks mixed ownership, two Rainbows belonging to one owner, logout, reconnect and the fuel boundary. The returning client loads the same verified archives in a fresh directory. The archived ownership run used `--client-games` with a new directory on a memory-backed volume. This optional argument relocates only the disposable client files. Keep the server and control sockets on a local filesystem. The reconnect uses the same join timeout as the first connection.

## Recheck the downloaded evidence

Verify the downloads against SHA256SUMS.txt first. Run from the extracted source. Replace OUTPUTS with the downloads directory. The base verification uses Python's standard library. Add `--pixels` with Pillow and NumPy installed for an independent comparison of the five images. The checker also accepts `--upstream` with the original Fabric 26.3 src/main/resources directory.

```powershell
$files = @('OUTPUTS/Foundry-Survival15-results.json', 'OUTPUTS/Foundry-Survival15-screens.zip', 'OUTPUTS/ironfurnaces_foundry-0.3.5-dev.15.hmod')
python -B tools/check_survival15_results.py @files --pixels
python -B tools/test_survival15_results.py @files --pixels
```

CI can produce the corrected viewer from only the exact three native packages using `python tools/package_guide15.py TRIO OUTPUT --viewer-only`. This verifies the archive and source hashes and preserves the input folder. The complete seven-mod ZIP still requires pack 15 and the original packaging command.

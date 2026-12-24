# Windows pack 15 offline tests

The [pack 15 recipes and downloads](FOUNDRY-PACK15.md) target Horizon Nightly 2026-12-23 (`fe2aeab55844548807f4d4569ef6d4eae54906b1`) and Minecraft Java 26.4.1. Use a separate test instance. The unsigned native mods run with local permissions.

See [Survival and machine checks](FOUNDRY-SURVIVAL15.md) for the additional pack 15.1 cases.

For standalone dev.15 use the [Windows dedicated server guide](FOUNDRY-SERVER15.md). Both clients and the server need the same mod set. Keep pack 15.1 in its own instance.

For a seven-mod game, [build the pack 15.1 dedicated server](FOUNDRY-DEPTHS-SERVER15.md) and use the same pack on each client. The guide includes two-player tests for AE2 withdrawals, spectator access and Rainbow ownership.

## Guide correction 15.1

The original seven-mod guide used the active localized upgrade names at the top of each page, then referred to the default Java furnace names in the instructions. The two sets of names can describe the same ID. The corrected JEI preview resolves the three optional furnace names through the same catalog as the title. The other six archives are unchanged, including the furnace itself. It still uses the default names if a catalog entry is missing.

Build the new seven-mod ZIP with `python tools/package_guide15.py INPUT OUTPUT`. INPUT contains the exact seven-mod 15 ZIP. OUTPUT must exist. Run it again to compare an existing ZIP. See `trio15_pins.py` for the new ZIP, JEI and native source hashes. Only the JEI manifest, guide renderer and notice inside that archive change.

Use `Iron-Furnaces-Vast-Depths-15.1.zip` and its own rebuilt version for the corrected run. Use `Iron-Furnaces-Vast-Depths-15.zip` and the original version for the earlier run. The two builds have separate native identities. Each set of Windows results is paired with its own screenshots ZIP. The original and corrected guide captures are needed together only for the comparison below.

## Check the installation

The read-only PowerShell checker accepts `-Build 15.1Depths` for the correction, `15Depths` for the original seven mods, `15` for five, `Native15` for three and `Standalone15` for Foundry only. The omitted argument retains the old five-mod pack 14 default. Give it a directory with the intact mod archives. A matching file list does not confirm which mods are active.

The Windows test used Launcher 0.2.117, an isolated local launcher home and a native client build from the three archives together. The optimized Windows GNU build used Rust 1.99.1 and the official prebuilt runtime. The installed client, eight runtime DLLs and signed SDK were checked separately from the four locally built libraries. All 2,200 installed native source files matched the pack. Resource preparation used the matching Linux Nightly in WSL, with 23,650 prepared files checked after transfer to Windows. Optional audio and auxiliary resource downloads were omitted.

Use Python 3.11 or newer. Replace uppercase example paths with local paths. VERSION15 is the installed native version, not the instance directory. MODS is the extracted seven-mod pack's horizon-mods directory. The signed SDK check needs the original SDK release checksums, signature, metadata and Windows client runtime archive. It can run under WSL with OpenSSL.

```powershell
./tools/check_pack_install.ps1 -Instance INSTANCE -Build 15.1Depths
python tools/check_windows_pack.py VERSION15 Iron-Furnaces-Vast-Depths-15.1.zip
python tools/check_server_runtime.py SDK fe2aeab55844548807f4d4569ef6d4eae54906b1 VERSION15 --target client --windows
python tools/test_windows_runtime.py
```

## Render fresh worlds

All game runs used the installed client directly, without a development content overlay. Keep the scratch and launcher server run directories on a writable local drive that supports file locks. Use a fresh path for each run. Each wall contains 13 columns and three rows. The generated seasonal rows test manually applied appearances. Calendar transitions and animation timing are separate questions.

```powershell
$client = 'VERSION15/horizon-client.exe'
$ctl = 'VERSION15/horizon-ctl.exe'
$pack = 'Iron-Furnaces-Vast-Depths-15.1.zip'
$cases = [ordered]@{
    full='timings,economics,augments,upgrades,menu,hoppers,blocked,batch_capacity,remainders,augment_swap,persistence'
    inventory='stock,foundry'
    xp='recipe_award,factory_awards,automation_awards'
    smelting='wall_smelting'
    blasting='wall_blasting'
    smoking='wall_smoking'
    depths='depths'
    mining='mining'
    terrain='terrain'
    combined='combined'
    guide='guide'
}
foreach ($name in $cases.Keys) {
    python tools/test_windows_gameplay.py --game $client --ctl $ctl --resources RES15 --windowed --offscreen --installed-pack $pack --partner MODS --only $cases[$name] --run-dir "RUN/$name"
    if ($LASTEXITCODE) { throw "Failed $name" }
}
```

For the two-player test, use the same launcher home and installed version. The launcher's server command handles the local server. Two offscreen Survival clients connect on loopback. The fixture creates an allowlist of two synthetic names and disables online mode, query and RCON. Only use the acceptance option after accepting the Minecraft EULA. This does not use the graphical Play button, a public host or a standalone Windows server export.

```powershell
python tools/test_hosted_player_menu.py --launcher LAUNCHER --accept-eula --client $client --ctl $ctl --resources RES15 --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners MODS --depths MODS --join-timeout 450 --run-dir RUN/duo
```

## Upgrade a generated world

Use the original 26.3 resources and installed Windows pack 14 version alongside the 26.4.1 test installation. The helper generates its own save, hashes it after the old client stops and copies it into a new game directory. It opens only the copy. The expected prompt lists version changes for Foundry, AE2 and JEI with no missing blocks or content. It selects **Back Up and Open**, verifies all 13 titles and slots, withdraws a stored ingot and restarts for another 320 ticks. The original is checked again and the backup contents must match it byte for byte except for the runtime lock.

```powershell
python tools/test_stock_upgrade.py --old-client VERSION14/horizon-client.exe --new-client $client --old-resources RES14 --resources RES15 --ctl $ctl --pack14 Iron-Furnaces-Vast-Depths-14.zip --pack15 $pack --foundry ironfurnaces_foundry-0.3.5-dev.14.hmod --partner MODS --run-dir RUN/migration
```

For a direct seven-mod pack 15 to 15.1 test, change the old client to the original installed pack 15 version. Use RES15 on both sides and the dev.15 furnace archive. Replace the old `--pack14` option and its value with `--from-pack15 Iron-Furnaces-Vast-Depths-15.zip`, keep the corrected ZIP as the `--pack15` target, and select `RUN/direct` for output. Only the JEI code version should change. Repeat the migration title command below with `RUN/direct`.

## Review the evidence

For an archived run, first verify the downloads against the distributed checksums. Extract the captures ZIP to RUN. The report checker compares recorded observations with the originals and checks the file hashes. It cannot independently establish the provenance of a report. Run the visual checks on the PNGs themselves. The wall scripts need Pillow and NumPy. The title checks use the English font from prepared resources.

```powershell
python tools/check_windows15_results.py Foundry-Windows15.1-results.json Foundry-Windows15.1-screens.zip
python tools/test_windows15_results.py Foundry-Windows15.1-results.json Foundry-Windows15.1-screens.zip
python tools/check_wall_frames.py RUN ironfurnaces_foundry-0.3.5-dev.15.hmod --pack15 --output faces.json
python tools/test_wall_frames.py RUN ironfurnaces_foundry-0.3.5-dev.15.hmod --pack15
./tools/check_furnace_names.ps1 -Run RUN/migration -Resources RES15 -CaseType Upgrade
./tools/check_furnace_names.ps1 -Run RUN/duo -Resources RES15 -CaseType Hosted
./tools/check_world_fuel_frames.ps1 -Run RUN/duo -Hosted
./tools/check_guide_frames.ps1 -Run RUN/guide
```

For the comparison, extract the first Windows screens ZIP to ORIGINAL and the corrected one to RUN. The check reads the actual glyphs of all six upgrade titles and twelve instruction fields across the two runs. It expects the five specific instruction changes and the other 47 rendered page views to match.

```powershell
./tools/check_guide_upgrade.ps1 -Before ORIGINAL/guide -After RUN/guide -Resources RES15
```

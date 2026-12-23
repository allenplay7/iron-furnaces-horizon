# Testing pack 14 on Windows

Use the optimized Windows x64 installation built by Horizon Launcher for Nightly 2026-12-20 (c666da0ce8ba97d5542e9d321d40f9df10455e29). The base game is Minecraft Java 26.3. Read [the build guide](FOUNDRY-DEV14.md) for the exact inputs. Use only local test instances, with the launcher and native dependencies already prepared. The examples below use Python 3.11 or later, the matching control executable and fresh output directories. Every gameplay test creates its own world.

## Check the actual installation

The PowerShell package check reads the mod folders in the game instance. The additional Python check reads the version folder that the launcher built. It checks all three native mods, the patch library and every native source file in the installed version against the selected ZIP. Neither test reads account data, starts the game or edits the installation.

```powershell
./tools/check_pack_install.ps1 -Instance INSTANCE -Build 14Depths
python tools/check_windows_pack.py VERSION14 Iron-Furnaces-Vast-Depths-14.zip
python tools/test_windows_pack.py
```

For the five-mod version, use `-Build 14` and `Iron-Furnaces-five-mods-14.zip`. VERSION14 contains native-mods.json, horizon-client.exe and horizon-native-mods. CLIENT14 refers to that horizon-client.exe. CTL is the matching horizon-ctl.exe. RESOURCES is a local directory of prepared 26.3 resources. PARTNERS contains jade_horizon.hmod and vastores.hmod from the five-mod ZIP. DEPTHS contains the two additional archives from the seven-mod ZIP.

## Installed game and XP

This suite launches the installed client directly in offline mode with no development overlay. The selected ZIP supplies the additional content packages for the seven-mod version. These commands use separate worlds to isolate awards from earlier smelts.

```powershell
$game = @('--game','CLIENT14','--ctl','CTL','--resources','RESOURCES','--partner','PARTNERS','--installed-pack','Iron-Furnaces-Vast-Depths-14.zip','--windowed','--offscreen')
python tools/test_windows_gameplay.py @game --only timings,economics,augments,upgrades,menu,hoppers,blocked,batch_capacity,remainders,augment_swap,persistence --run-dir ORDINARY
python tools/test_windows_gameplay.py @game --only recipe_award,factory_awards,automation_awards --run-dir AWARDS
```

The other rendered recipe and menu fixtures described in the build guide also supply the matching extracted Foundry archive through the development content switch. The native build is the same. For ore availability use `tools/test_depths_terrain.py` as described there.

## Render all 13 tiers in three cooking modes

Use the seven-mod `$game` arguments above. The three cases require fresh output folders, a 1280×720 client and the default 70° vertical field of view. Keep the client language and camera settings unchanged. Use the pinned Fabric checkout at e1fabfe21abf5b11de1efb2b2f773d5561539d4c for the optional art check. The last two commands use Python with NumPy and Pillow.

```powershell
foreach ($mode in 'smelting','smoking','blasting') {
    python tools/test_windows_gameplay.py @game --only "wall_$mode" --run-dir "WALL14/$mode"
    if ($LASTEXITCODE -ne 0) { throw "Game test failed for $mode" }
}
$package = 'ironfurnaces_foundry-0.3.5-dev.14.hmod'
python tools/check_wall_frames.py WALL14 $package --upstream 'UPSTREAM/Fabric 26.3/src/main/resources' --output faces.json
python tools/test_wall_frames.py WALL14 $package
```

Each world has one furnace per tier and skin. The test uses the smoking or blasting augment on every furnace in its respective world. It checks the client block states and emitted light, saves after 57 cooking ticks and reopens the same world. At tick 180 each of the 39 furnaces must have used its one input, retained its augment where applicable and produced one correct output. Recheck the result at tick 500.

The image check samples each face at the centers of the 16×16 texels. It compares the observed colors with all 189 frames of the 90 front textures. The expected texture must rank first with a correlation of at least 0.90 and a margin of at least 0.01 over every other texture. Crystal uses its opaque pixels for scoring. The transparent region must have varied shading. This is a front view in one lighting setup. It does not prove the animation rate, other viewing angles or seasonal calendar behavior. Fabric 26.3 applies these two skins through item interaction.

## Direct upgrade from pack 11.2

Use the older Windows client built with AE2 +foundry.11, Foundry dev.11 and JEI +foundry.11.2. The generator places named furnaces, inserts different stack sizes and clicks each + tab. The upgrade opens a copy, checks the warning and selects Back Up and Open. The image check requires an English client and the Minecraft ASCII font. This case exercises stored names from before dev.13 and saved tabs from before dev.14.

```powershell
python tools/check_windows_pack.py VERSION112 Iron-Furnaces-five-mods-11.2.zip
python tools/test_stock_upgrade.py --old-client CLIENT112 --new-client CLIENT14 --ctl CTL --resources RESOURCES --partner PARTNERS --foundry ironfurnaces_foundry-0.3.5-dev.11.hmod --reopen ironfurnaces_foundry-0.3.5-dev.14.hmod --from-pages --run-dir WALL
./tools/check_furnace_names.ps1 -Run WALL -Resources RESOURCES -CaseType Upgrade
```

## Offline multiplayer

Run only after accepting the Minecraft EULA. Use a private test installation with an empty server directory. The server binds to loopback. Only the two generated players are on the test allowlist. The clients render offscreen and use separate game directories. No Microsoft sign-in is used. The launcher's Play command requires a signed-in account. Use the native test client for this offline fixture.

```powershell
$pair = @('--client','CLIENT14','--ctl','CTL','--resources','RESOURCES','--stack-partners','PARTNERS','--jei','--jei-world-fuels','--require-gui-atlas','--offscreen','--join-timeout','600','--accept-eula')
python tools/test_hosted_player_menu.py @pair --launcher LAUNCHER --depths DEPTHS --run-dir PAIR
./tools/check_furnace_names.ps1 -Run PAIR -Resources RESOURCES -CaseType Hosted
./tools/check_world_fuel_frames.ps1 -Run PAIR -Hosted
```

The launcher server command stages its own runtime. A separate test mode substitutes `--installed-server` for `--launcher LAUNCHER` and runs the installed game directly with `--dedicated --nogui`. Use a fresh run directory for each. Omitting `--depths DEPTHS` selects five mods. The seven-mod test makes the two players alternate crafting and applying upgrades while the other player checks the furnace input. It also exercises the shared menu, fuel reload and silver withdrawal tests used by the five-mod pack. Keep the client and server tables on local storage. Include space for the generated tables, server runtime and all three game directories.

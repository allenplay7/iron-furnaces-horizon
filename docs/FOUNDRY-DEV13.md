# Foundry 0.3.5-dev.13

Target Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29` for Minecraft Java 26.3. Use launcher native compilation. [Pack 13](FOUNDRY-PACK13.md) requires the matching AE2 +foundry.13 package. Keep old versions outside the instance. Back up a stopped instance and test on a copy.

## Furnace titles

A renamed item's `minecraft:custom_name` is stored under the mod block's components. Before dev.13 the furnace still dropped a named item, but Horizon looked up the menu title in its separate block name table. The existing server menu hook now fills a missing name from the original component before it sends the menu. This also handles earlier saved placements when they are opened. The hook leaves heaters, other mods and existing block names alone. Copying the whole component preserves the color of a named drop. The menu renders the plain label. The client fits long titles into 138 logical pixels, leaving at least four pixels before the augment tab. The item retains its full name.

## Rebuild locally

Use Git and Python 3.11 or newer. Supply the local [AE2 checkout](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79) and [JEI checkout](https://github.com/HippedPainter68/hippeds-jei/tree/4b0f4bb48744a7b2d01286e5781efd938858490d) at their pinned revisions. PARTNERS is the extracted `horizon-mods` folder with Jade +foundry.6 and Vast Ores 0.4.1 from pack 12 or 13. Choose an unused folder for the rebuilt packages.

```text
python tools/package_v3.py
python tools/rebuild_pack_13.py --ae2 AE2 --jei JEI --partners PARTNERS --output ../rebuilt-13
python tools/test_rebuild_pack_13.py
python tools/test_names_package.py ../Iron-Furnaces-five-mods-12.zip ../rebuilt-13/Iron-Furnaces-five-mods-13.zip
```

For the native trio alone, replace `--partners PARTNERS` with `--native-only`. The read-only installer check in `tools/check_pack_install.ps1` accepts `-Build 13` (default) and `-Build Standalone13`. For older rebuilds use that release's source ZIP.

## Reproduce offline

Supply launcher-built executables and local resources for the exact Nightly. CLIENT13 is the standalone client. PACK12 and PACK13 are clients compiled with the corresponding native trio. CONTENT is the extracted dev.13 furnace archive, CTL is horizon-ctl and RESOURCES is the prepared resource directory. Use a fresh destination per run. The tests create disposable worlds.

```text
python tools/test_furnace_names.py --game CLIENT13 --ctl CTL --resources RESOURCES --content CONTENT --windowed --offscreen --run-dir TITLES
python tools/test_pack_names.py --game PACK13 --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir PACKTITLES
python tools/test_anvil_names.py --game PACK13 --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir ANVIL
python tools/test_stock_upgrade.py --old-client PACK12 --new-client PACK13 --foundry DEV12.hmod --names DEV13.hmod --ctl CTL --resources RESOURCES --partner PARTNERS --run-dir WALL
```

In PowerShell, use the local ASCII font to check the English 1280×720 captures at GUI scale 3.

```powershell
./tools/check_furnace_names.ps1 -Resources RESOURCES -Run TITLES
./tools/check_furnace_names.ps1 -Resources RESOURCES -Run PACKTITLES
./tools/check_furnace_names.ps1 -Resources RESOURCES -Run ANVIL -CaseType Anvil
./tools/check_furnace_names.ps1 -Resources RESOURCES -Run WALL -CaseType Upgrade
```

The upgrade starts with 13 named items placed by a player on the previous build. Each tier contains its own raw iron count. The test captures the same wall before conversion, on first open and after restarting. It compares the original world and backup byte for byte, excluding the session lock from the backup check. Do not use personal saves as fixtures.

## Offline multiplayer

Build an isolated dedicated server export with the same three native archives. Use only loopback, with a fresh folder and two disposable rendered clients. Run the following command after accepting the Minecraft EULA, then verify the captures in PowerShell.

```text
python tools/test_hosted_player_menu.py --engine ENGINE --client PACK13 --ctl CTL --resources RESOURCES --run-dir LOCAL --accept-eula --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS
```

```powershell
./tools/check_furnace_names.ps1 -Resources RESOURCES -Run LOCAL -CaseType Hosted
./tools/check_world_fuel_frames.ps1 -Run LOCAL -Hosted
```

The server fixture starts with a stored name component and no block name. Both players must see the same title on the open furnace. The separate anvil scenario uses the actual rename box and takes the resulting item in Survival.

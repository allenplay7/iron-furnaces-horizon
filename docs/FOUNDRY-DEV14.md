# Foundry 0.3.5-dev.14

Use Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29` with Minecraft Java 26.3. Compile native packages together in the launcher. The matching [five-mod setup](FOUNDRY-PACK14.md) requires AE2 +foundry.14. Older AE2 previews pin an earlier Foundry version. Keep only one copy of each mod. Test upgrades on a separate copy of a stopped instance.

See [Windows verification](FOUNDRY-WINDOWS14.md) for checking installed native files, offline multiplayer, XP and the direct pack 11.2 upgrade.

## Optional seven-mod build

See [Vast Depths](FOUNDRY-DEPTHS.md) for crafting and installation. Use the unchanged 0.4.2 archive from that release and the five-mod ZIP from the rebuild below.

```text
python tools/test_depths_package.py ../rebuilt-14/Iron-Furnaces-five-mods-14.zip vastdepths-0.4.2.hmod
python tools/package_depths_pack.py ../rebuilt-14/Iron-Furnaces-five-mods-14.zip vastdepths-0.4.2.hmod ../Iron-Furnaces-Vast-Depths-14.zip
```

For the game tests use tools/test_depths.py with the same launcher build and partner arguments as test_combined_partners.py. Pass --content pointing to a directory with the dev.14 furnace, Vast Depths and foundry_depths .hmod files. Run --only depths, --only control and --only mining separately in new test directories. Use tools/test_depths_terrain.py with --only terrain and the same inputs in another new directory to sample generated ores. This test uses spectator travel, clears a working space, puts stone under each drop and switches to Survival to mine the untouched ore.

## Returning to the furnace

Close an ordinary furnace while its + tab is selected. Open it again to see the input, fuel and result slots. A factory reopens on its lanes and a generator on its fuel slot. The augments stay installed.

The [Fabric 26.3 menu](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/blocks/furnaces/BlockIronFurnaceBase.java#L194-L207) restores the machine page on interaction. Horizon stores the selected tab on the furnace. To avoid closing a page another player is using, Foundry resets it only on the first admitted non-spectator open. Simultaneous viewers share the tab and deliberate tab clicks still affect both players.

The launcher callback runs when the server attaches an opener. It changes the saved AugmentTab field and the corresponding live menu value, then updates the opening player's hidden slots. The machine keeps its existing item array, recipe progress, mode, energy and settings. A full block data reload would discard the live menu values until the next tick. The callback leaves refused opens and heaters alone.

## Reproduce locally

Use Git and Python 3.11 or newer. Supply the pinned [AE2 revision](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79) and [JEI revision](https://github.com/HippedPainter68/hippeds-jei/tree/4b0f4bb48744a7b2d01286e5781efd938858490d). PARTNERS is the extracted horizon-mods directory with Jade +foundry.6 and Vast Ores 0.4.1 from pack 13 or 14. Use a new output directory.

```text
python tools/package_v3.py
python tools/rebuild_pack_14.py --ae2 AE2 --jei JEI --partners PARTNERS --output ../rebuilt-14
python tools/test_rebuild_pack_14.py
python tools/test_reopen_package.py ../Iron-Furnaces-five-mods-13.zip ../rebuilt-14/Iron-Furnaces-five-mods-14.zip
```

Use the source ZIP for the corresponding release to rebuild an earlier pack. Run the read-only PowerShell checker with `-Build 14` or `-Build Standalone14`.

## Rendered checks

Use launcher-built clients, the matching control tool, prepared 26.3 resources and a fresh location for every test. CLIENT is the standalone build. CONTENT is the extracted dev.14 archive. PACK13 and PACK14 are clients compiled with their own three native packages. DEV13 and DEV14 are the intact furnace archives. No personal saves are required.

```text
python tools/test_menu_reopen.py --game CLIENT --content CONTENT --resources RESOURCES --ctl CTL --windowed --offscreen --run-dir MENUS
python tools/test_stock_upgrade.py --old-client PACK13 --new-client PACK14 --foundry DEV13 --reopen DEV14 --ctl CTL --resources RESOURCES --partner PARTNERS --run-dir WALL
```

The test checks the visible slot IDs and the server field after reopening. It exercises an actual augment pickup and reinsertion in all three modes. The factory case restarts first. A separate case reopens a partially paid factory operation with the simulation frozen and checks its completion tick. The upgrade leaves each of the 13 named furnaces on its augment tab before saving, verifies that state on the copy, then opens every menu before and after restarting. Check the English captures using `./tools/check_furnace_names.ps1 -Run WALL -CaseType Upgrade -Resources RESOURCES`.

For two offline players use the [loopback instructions](FOUNDRY-DEV13.md#offline-multiplayer) with the PACK14 client and a dedicated server built with the exact same three native archives. The test switches which player enters first. Each player joins the other's augment view and then opens the main page after both leave. This tests a local server, without account sign-in or a second machine.

## Standalone save upgrades

See the [generated wall and recovery procedure](FOUNDRY-MIGRATION14.md). These tests use separate stopped copies. Keep personal 0.3.2 worlds closed.

For the standalone inventory regression, AE2 and JEI checks, see [candidate validation](FOUNDRY-GATES14.md).

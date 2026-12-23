# Foundry 0.3.5-dev.12

This local preview targets Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29` and Minecraft Java 26.3. Use the launcher to compile native source packages. For the standalone installation place only the dev.12 furnace package in the instance's `horizon-native-mods` folder. For [pack 12](FOUNDRY-PACK12.md), install the paired AE2 +foundry.12 package and the other three mods together. Do not combine AE2 +foundry.11 with dev.12.

## Augment replacement

The [Fabric reference](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/blocks/furnaces/BlockIronFurnaceBase.java#L145-L178) returns an old augment only in Survival. The previous preview kept the Creative player's held item but also spawned a collectible copy of the replaced augment. The transaction now uses one Creative check for both the hand and the drop. No saved data or recipe changed. Remove a valuable augment through its menu before replacing it in Creative.

Each swap test starts with an empty Iron Furnace in a generated world. The test equips one item at a time, uses actual right-click interactions and checks the three slots separately. The Survival test moves the dropped item to the player to avoid random ejection distance. Both tests compare player inventory with server counts after pickup and again 320 ticks later. A separate test holds the controller crouch button while interacting with a skin, a speed augment and an empty hand.

## Rebuild

Use Git and Python 3.11 or newer. The builder reads the pinned commits from local Git checkouts of [gtlux34/ae2-horizon](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79) and [HippedPainter68/hippeds-jei](https://github.com/HippedPainter68/hippeds-jei/tree/4b0f4bb48744a7b2d01286e5781efd938858490d). Place those two checkouts alongside the source directory. The two prebuilt partners are the intact Jade +foundry.6 and Vast Ores 0.4.1 archives in an extracted 11.2 or 12 pack. Run from the source root with a new destination.

```text
python tools/package_v3.py
python tools/rebuild_pack_12.py --ae2 ../ae2-horizon --jei ../hippeds-jei --partners ../pack/horizon-mods --output ../rebuilt-12
python tools/test_swaps_package.py ../Iron-Furnaces-five-mods-11.2.zip ../rebuilt-12/Iron-Furnaces-five-mods-12.zip
python tools/test_rebuild_pack_12.py
```

The first command builds Foundry alone. For just the native trio, replace `--partners ../pack/horizon-mods` with `--native-only`. The ZIP already includes all three native archives. The PowerShell checker accepts `-Build 12` or `-Build Standalone12`. Older pack profiles 11, 11.1 and 11.2 are retained, and Standalone still checks dev.11.

## Reproduce the in-game checks

Use dedicated test installations with prepared game resources. Supply launcher-built clients for each version, horizon-ctl for CTL and a new run folder for each command. CONTENT is the extracted dev.12 archive. PARTNERS contains Jade and Vast Ores. Close the game before making any backup. Do not use personal worlds.

```text
python tools/test_augment_replacement.py --game STANDALONE12 --ctl CTL --resources RESOURCES --content CONTENT --windowed --offscreen --run-dir SWAPS
python tools/test_pack_swaps.py --game PACK12 --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir PACK_SWAPS
python tools/test_stock_upgrade.py --old-client PACK112 --new-client PACK12 --foundry DEV11.hmod --swaps DEV12.hmod --ctl CTL --resources RESOURCES --partner PARTNERS --run-dir WALL
```

The migration builds the old wall, stops the game and opens a disposable copy. It checks both version warnings, the original files, the in-game backup, 13 tier-specific stacks and the silver ingot in AE2. For offline multiplayer and optional metals, see [additional tests](FOUNDRY-112-OFFLINE.md). Use pack 12 on both ends and keep offline servers on loopback.

# Iron Furnaces Foundry 0.3.5-dev.8

Local preview for Minecraft 26.3 on Horizon Nightly 2026-12-20. Tested offline on December 23, 2026.

## Install in a separate instance

1. Choose Nightly `c666da0` in a new Horizon instance with prepared Minecraft 26.3 resources. These tests used launcher 0.2.111.
2. Put `ironfurnaces_foundry-0.3.5-dev.8.hmod` in that instance’s `horizon-native-mods` folder. Enable one Foundry version only. The other Iron Furnaces port conflicts with this mod's block IDs.
3. Use **Build Native Mods** with the matching SDK. Native code runs with your account's permissions. Build only trusted packages.
4. Start a generated world. For an upgrade from dev.7, use a copy of a stopped world. At **Changed mods**, check that only `ironfurnaces_foundry` changed from dev.7 to dev.8. Choose **Back Up and Open** on the copy. If the screen reports missing content or other changes, close the copy and check the instance.

Do not use this route for the original 0.3.2 mod. Its project ID changed. Keep the original world and its configuration intact.

## Crystal Furnace waterlogging

The [Fabric Crystal Furnace](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/blocks/furnaces/BlockCrystalFurnace.java) can hold source water. Dev.7 displaced the water on placement. Dev.8 declares Horizon’s boolean `waterlogged` state on this tier and defaults to dry. Both states share the original 72 model selectors. The change uses Horizon's fluid behavior and keeps the furnace code, recipes and textures unchanged.

Place a Crystal Furnace into source water to fill it. Crouch and use an empty bucket to drain it. A dispenser aimed into the furnace can refill it. In the tested 26.3 client a crouching player with a full bucket pours into the adjacent block. Two attempts, including one aimed at the center of the north face, confirmed that behavior.

| Offline check | Result |
| --- | --- |
| Dry placement and source-water placement | Dry on land and waterlogged in source water |
| Bucket and dispenser | One water bucket collected, one empty bucket left in the dispenser |
| Cooking while waterlogged | Lit at tick 17, still wet with the same progress after reopening |
| Output | Zero at tick 39, one ingot at tick 40, still one after another 320 ticks |
| Survival mining after cooldown | One Crystal Furnace and one ingot. Source water remained at level 0 after 40 ticks |

The Windows and Linux integrated clients produced the same results. The ordinary survival test also placed and mined all 13 tiers with seven raw iron stored in each. An initial Linux run attempted placement before the client saw an item in hand. The check now waits for the requested item in the inventory.

## Upgrade from a generated dev.7 save

A Windows client created a wall with one of each tier. The Christmas Crystal Furnace saved a running recipe at tick 17. The test stopped the game, hashed and copied the world, then used the game's **Back Up and Open** action in a rendered dev.8 client. The backup ZIP passed validation and contained the world metadata. All 26 original files retained their hashes.

All 13 blocks and their full logical inventories matched on the first load. The Christmas skin stayed on, the furnace opened dry and all 304 remaining burn ticks were preserved. The job finished at tick 40. After a second launch and 320 more ticks the furnace still held exactly one ingot.

Two test setup issues were corrected. A skin change reloads only occupied slots until the next machine tick. The test waits one unfueled tick before loading coal. On reopening, it compares all 19 slots before the first tick by counting missing trailing slots as empty.

## More offline checks

- Two generated walls each contained 39 furnaces across the 13 tiers. The Linux wall used dry blocks. The Windows wall had one waterlogged Crystal Furnace in each row, covering standard, Halloween and Christmas fronts. The cold and hot captures passed 156 texture comparisons. Both walls saved on tick 57, reached 39 ingots on tick 180 and retained exactly 39 on tick 500.
- All 11 Linux integrated gameplay cases passed, including batch timing, eight outputs per coal on the nine single-item tiers, menu interactions, blocked outputs and bucket remainders. The generator and factory swaps passed again. The Rainbow rate fell from 50,000 FE/t to zero on removal of the generator augment.
- The Linux dedicated server passed 60 cases. A separate distant factory was unloaded for 200 ticks. It retained 57 ticks of progress and 2,575 FE reserved, then finished a single output for a total debit of 4,000 FE.
- The 12 blasting fuels yielded a combined 9,152,500 FE across 36 base, speed and fuel trials. The test included a restart with two capacity-limited machines and 12 hopper deliveries. The separate comparison against the JEI display was performed on dev.7.
- On Windows, Vast Ores 0.4.1 provided real silver for five crafting recipes. A saved job finished at tick 160 and still held one ingot at tick 480. A two-lane factory spent 8,000 FE for two outputs.
- All 16 Windows survival upgrade routes kept the seven raw iron in the machine. Applying the same upgrade again left the invalid upgrade in the player's inventory.
- A rendered client and another offline player on one computer passed 15 dedicated-server checks. The player taking the result received it, the peer received none and no duplicate appeared after 320 ticks. Both Auto Split and the uneven lane distribution survived restart.
- Nine additional checks covered Rainbow ownership, the second Rainbow restriction, logout, reconnect and fuel exhaustion. Eight owned tiers and a ninth owned by a peer yielded no bonus. Nine owned tiers enabled 50,000 FE/t. The bonus stopped while the owner was offline and returned once after that owner rejoined.

## Reproduce the checks

Use Python 3.11 or newer, the exact launcher builds and private game resources. Use fresh test directories. The migration test expects an English client. Pass the dedicated-server EULA flag only if you have accepted the Minecraft EULA. Set `HORIZON_PIN` to the full commit below.

```text
python tools/package_v3.py
python tools/check_ui_delta.py --water DEV7_ARCHIVE DEV8_ARCHIVE
python tools/test_crystal_water.py --game CLIENT8 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV8 --run-dir NEW_WATER
python tools/test_crystal_migration.py --old-client CLIENT7 --new-client CLIENT8 --old-package DEV7_ARCHIVE --new-package DEV8_ARCHIVE --resources RESOURCES --ctl CONTROL --run-dir NEW_MIGRATION
python tools/test_wet_wall.py --game CLIENT8 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV8 --windowed --offscreen --run-dir NEW_WALL
pwsh -NoProfile -File tools/check_wall_textures.ps1 -Run NEW_WALL -Archive DEV8_ARCHIVE
python tools/test_blasting_fuels.py --engine SERVER8 --resources RESOURCES --package DEV8_ARCHIVE --run-dir NEW_FUELS --accept-eula
```

## Build and scope

| Item | Value |
| --- | --- |
| Horizon commit | `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Package SHA-256 | `52ef849ffe596683be35d5eacc0262ef111badf6d237c7c4c5962ef6c0e7badf` |
| Launcher source digest | `e28d4a894601ebba9bb1d4b6bcf208b3a00ea32fb1ac08f38bce907eb6ae37b8` |
| Windows client | `native-c666da0-a2bce53ed038` |
| Linux client | `native-c666da0-3a99b5c697e6` |

The launcher built the Windows client, Linux client and Linux server from the same package. Of 584 entries, five changed from dev.7. They were the Crystal Furnace definition, three version files and the change notice. All 31 source checks passed and 11 mixin targets matched the SDK. The pinned SDK’s direct `cargo horizon-mod build` still rejects native mixins. Its diagnostic package passed `cargo horizon-mod check`. Use the launcher for the playable build.

This is a local preview. The [release tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) covers independent review, signed Windows server support, published partner compatibility and missing external material providers. No remote CI run, upload or registry change was made. Offline clients and generated saves do not establish authenticated play on separate computers, original player-save compatibility or a direct 0.3.2 upgrade. Optional integration results apply to the versions identified in their own reports.

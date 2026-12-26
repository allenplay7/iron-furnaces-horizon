# Iron Furnaces Foundry 0.3.5-dev.7

**Local preview for Minecraft 26.3 on Horizon Nightly 2026-12-20 (`c666da0`).** Use a new instance and a generated world or a disposable backup. Tests ran offline on December 23, 2026.

## Installation

1. Select the December 20 Nightly in an isolated instance. The tests used Horizon launcher 0.2.111.
2. Put `ironfurnaces_foundry-0.3.5-dev.7.hmod` in that instance's `horizon-native-mods` directory. Keep only one version. The other Iron Furnaces port shares block names and cannot run alongside Foundry.
3. Enable Foundry and build native mods. The launcher needs the exact SDK and prepared game resources. Native code runs with your account's permissions. Only build sources you trust.
4. For an upgrade test, copy a stopped dev.6 save to the test instance. Verify the **Changed mods** screen lists just `ironfurnaces_foundry`, saved with dev.6 and now dev.7. Use **Back Up and Open** on that copy. If the screen lists missing content or other changes, leave the world closed and check the installed mods.

Do not open an original 0.3.2 save directly with this build. Its old project ID requires a separate migration. This preview contains no missing-mod exception.

## What changed

On dev.6 a player could replace a running Rainbow generator with a factory augment. The heater stopped receiving energy, yet the furnace still reported 50,000 FE/t and kept its Rainbow activity flag. The stale state survived a save. Dev.7 clears the rate, bonus flag and last generation tick when a machine is no longer a generator. It clears factory activity outside factory mode. The check runs on every machine tick so it repairs existing stale state as well as new transitions.

| Event in the offline test | Reported FE/t | Rainbow active | Energy in adjacent heater |
| --- | ---: | --- | ---: |
| Five ticks with all nine required tiers running | 50,000 | Yes | 250,000 FE |
| First tick after fitting a factory augment | 0 | No | 250,000 FE |
| Four more ticks in factory mode | 0 | No | 250,000 FE |
| Two ticks after restoring the generator | 50,000 | Yes | 350,000 FE |
| First tick after removing it | 0 | No | 350,000 FE |

## Offline evidence

The generated Windows save reproduced the dev.6 defect with the normal augment interaction. The first headless attempt timed out at the version prompt. The rendered test checked the exact saved version and used **Back Up and Open**. The game's backup ZIP passed its integrity check and contained the world metadata. The copied world still reported the stale rate before its first tick. After one tick the rate was zero, both active flags on the block were off and the heater still contained 250,000 FE. The correction survived a second launch and 320 ticks. All 26 original save files retained their hashes.

A separate test seeded stale values after removing the augment, saved and restarted. The repair preserved 12,345 FE in the machine. This controlled fixture supplements the unmodified dev.6 save test.

The Linux dedicated server passed 60 checks. A rendered client and a second offline player passed 15 checks covering menu interaction, result ownership, Auto Split and restart. Nine further checks covered Rainbow ownership, logout, reconnect and fuel exhaustion. Both clients were local processes on one computer.

Seven Windows power scenarios passed, including the Rainbow swap, generator fuel budgets, restart, the nine-tier network, smoking and seasonal skins, factory lane costs and the generator link. In a separate Linux mode change, an iron factory used 250 FE over ten ticks and retained 7,750 FE. Two generator ticks added 80 FE. Returning to furnace mode kept 7,830 FE for 320 more ticks, with zero reported generation and no phantom ingot.

The separate Linux server migration from the exact dev.6 package passed 14 checkpoints. The original 25 files kept their hashes. All 13 tiers finished their saved jobs at the expected tick boundaries. The test included four dev.7 restarts, a remote recipe, a blocked output, a wet sponge, Rainbow Coal, a wireless receiver and saved automatic input.

The generated wall has three rows of 13 furnaces, with standard, Halloween and Christmas skins. A first run read an unlit client block immediately after a server sprint. The test now checks that the copper furnace has exactly one paid tick, waits ten rendered frames and verifies that no extra game tick elapsed. Two fresh runs each matched all 78 cold and hot front textures. Both kept exactly 39 ingots after a reload and 320 extra ticks.

## Survival and cooking

On Windows, the player placed and mined all 13 tiers. Each dropped one furnace and exactly seven stored raw iron. All 16 upgrade paths preserved their inputs, consumed the valid upgrade and rejected a second application without consuming it.

All 11 integrated checks passed, including the first batch on each tier, eight outputs per coal on all nine single-item tiers, partial capacity, blocked output, bucket remainders, menu clicks and continued cooking after reopening the world. Collecting eight iron ingots awarded five XP in this run. Eight gold ingots awarded eight XP. Neither collection paid twice in 320 extra ticks.

Run `tools/smoke.py`, `tools/test_survival_drops.py`, `tools/test_survival_upgrades.py` and `tools/test_recipe_awards.py` separately with `--game CLIENT7 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV7 --windowed --offscreen --run-dir NEW_RUN`. Use a fresh directory for each script.

Dev.7 lacks the Java Crystal Furnace's waterlogged property. Placing the block in source water displaced it. The placement and mining checks above used dry blocks.

## Optional integrations

The Windows launcher built `native-c666da0-d2c40d48205c` from Foundry dev.7 and the separate JEI `0.10.12+foundry.6` preview. Jade `0.1.3+foundry.6`, AE2 `0.8.6-preview.8+foundry.6` and Vast Ores `0.4.1` loaded from the regular mod directory. The JEI, Jade and AE2 files are local previews. The only native packages in this test were Foundry and JEI.

The combined run passed 11 JEI transfer checks each for smelting, blasting and smoking. Jade showed 50% for a silver recipe at 81 of 160 ticks. The iron filter rejected silver, then the corrected filter transferred one ingot into AE2 storage. Withdrawing the ingot and retrying left one in the player's inventory, none in the cell or machine and no duplicate after 320 ticks. Four recipe durations and two terminal views passed pixel checks.

A separate Linux server restarted with six paid factory jobs and served two rendered offline clients. They displayed the same lane progress with English and French labels. All six captured frames matched the actual game font. The first launch command included an unsupported display option. Removing that redundant option allowed the test's built-in offscreen mode to run.

## Blasting generator fuels

All 12 [Fabric 26.3 recipes](https://github.com/astryxion/Iron-Furnaces/tree/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/resources/data/ironfurnaces/recipe/generator_blasting) matched the archive, dedicated server and Windows JEI preview. The server consumed one item in each of 36 Unobtainium generators. The combined yield was 9,152,500 FE. The values below are total energy per item. The three rates on this tier were 5,000, 10,000 and 3,750 FE per tick respectively, capped by the remaining energy and free space.

| Ingredient | Base FE | Speed FE | Fuel FE |
| --- | ---: | ---: | ---: |
| Copper Ingot, Redstone Dust | 10,000 | 5,000 | 20,000 |
| Iron Ingot | 20,000 | 10,000 | 40,000 |
| Amethyst Shard, Gold Ingot, Lapis Lazuli, Nether Quartz, Prismarine Shard | 40,000 | 20,000 | 80,000 |
| Emerald | 125,000 | 62,500 | 250,000 |
| Diamond | 500,000 | 250,000 | 1,000,000 |
| Netherite Ingot | 750,000 | 375,000 | 1,500,000 |
| Nether Star | 1,000,000 | 500,000 | 2,000,000 |

With the Fuel augment, Netherite Ingot and Nether Star both filled the 1,000,000 FE buffer on tick 267. After a restart, each transferred that amount to its own heater. The generators finished their remaining 500,000 and 1,000,000 FE over 134 and 267 further production ticks. No extra energy appeared over the next 320 ticks. Coal, raw iron and quartz blocks produced nothing in blasting mode.

A second row of 12 machines received the fuels through vanilla hoppers. Every disabled face held its input for 32 ticks. Switching the top to fuel input allowed each hopper to deliver its item. Each machine reached its base total and remained there through 320 additional ticks.

The Windows check used the actual item tooltip to identify each row on four JEI pages. It compared all 36 labeled numbers with the server test, using the game's English font. Two fresh captures passed. The evidence ZIP contains the final set of four pages and 12 tooltips. The checker rejected altered copies of the results with a shortened amount, exchanged ingredient names and a mismatched capture hash.

To repeat the runs, use the standalone server and the combined Foundry and JEI client described above. Set `HORIZON_PIN` to the full commit below. Pass the EULA flag only if you have accepted the Minecraft EULA. For an existing evidence ZIP, extract it and run only the third command from the source directory, replacing the two run names with the extracted folder paths.

```text
python tools/test_blasting_fuels.py --engine SERVER --resources RESOURCES --package DEV7_ARCHIVE --run-dir blasting-fuels --accept-eula
python tools/test_blasting_pages.py --game CLIENT_WITH_JEI --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV7 --run-dir blasting-pages --windowed --offscreen
pwsh -NoProfile -File tools/check_blasting_pages.ps1 -Run blasting-pages -Server blasting-fuels -Resources RESOURCES
```

## Build verification

| Item | Value |
| --- | --- |
| Horizon commit | `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Package SHA-256 | `0370d0e343f6fe909ea7b9f8a65fb52d4a76ecc756bdf3f54c30c87b23334ee4` |
| Launcher source digest | `b8ffdd49e5f02e56ad8fa7b88532148a0f9478e348e0340059d4a3a9d793edf1` |
| Standalone Windows client | `native-c666da0-e360069c5a40` |

The launcher built a Windows client, a Linux client and a Linux dedicated server. Their native records and library hashes matched the selected archive. Among 584 entries only `src/runtime.rs`, the three version files and the modification notice changed from dev.6. All 31 source checks passed and the 11 mixin targets matched the pinned SDK.

Run `python tools/package_v3.py` and `python tools/check_ui_delta.py --generation DEV6_ARCHIVE DEV7_ARCHIVE` to verify the package change. Use the exact previous package with SHA-256 `9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c`.

For offline reproduction, use fresh run directories. The following commands expect private, prepared 26.3 resources and matching native clients. The second test opens the version prompt in an offscreen English client and operates only on the generated copy.

```text
python tools/test_power.py --game CLIENT7 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV7 --run-dir NEW_RUN --only generator_swap,factory_swap
python tools/test_generator_migration.py --old-client CLIENT6 --new-client CLIENT7 --old-package DEV6_ARCHIVE --new-package DEV7_ARCHIVE --resources RESOURCES --ctl CONTROL --run-dir NEW_MIGRATION
```

## Release limits

Use the launcher to build this preview. The pinned SDK's direct `cargo horizon-mod build` still rejects native mixins. Its diagnostic archive passed `cargo horizon-mod check`. The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) also covers the signed Windows server export, published partner compatibility, external material providers and release review. The hosted workflow changes were checked locally. No remote run, publication or registry update was performed.

Tests used generated worlds and offline players. They do not establish compatibility with an original 0.3.2 world, a player-owned save, authenticated accounts or independent computers. Prior dev.6 results apply to their recorded build.

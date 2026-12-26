# Iron Furnaces Foundry 0.3.5-dev.5

Local validation on December 22–23, 2026 | Experimental | Minecraft 26.3 | Mod API 0.2

The launcher built this source package on Windows and exported its dedicated server on Linux. Keep the published 0.3.4 release in its own instance. Use a fresh, isolated instance for dev.5. Native mods run with your account's permissions. Only use trusted builds. Keep any original save closed and backed up, and test on a copy.

## Exact build

| Component | Tested identity |
| --- | --- |
| Source baseline | [2a0efe9](https://github.com/allenplay7/iron-furnaces-horizon/commit/2a0efe983b12c6701ce9534b0c072f42842b41a5) plus the changes in this checkout |
| Launcher | 0.2.111 |
| Horizon | nightly-2026-12-20-c666da0, commit `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Mixins | `4b21053b491513f3991272cca1898e39889de06c` |
| File | `ironfurnaces_foundry-0.3.5-dev.5.hmod`, 584 entries |
| File SHA-256 | `32ce06a0108184e4ea88db43c037f71ca66fe23e33a19aa3da93847caf4581ce` |
| Launcher source digest | `bd94ee2d665c566886f72b6de68d3340390ad39845ca8319f47af62c924e5fdd` |

To try the build, select the exact Nightly above in a separate Horizon instance. Put the single .hmod in that instance's `horizon-native-mods` folder, enable Foundry and build native mods. Keep the other Iron Furnaces port disabled because it uses the same namespace. The test package contains the mod's source and resources only. The launcher, matching game files and matching SDK are separate requirements. No partner mods are required for ordinary furnaces.

## What changed

- Mixed Auto Split now takes items from one donor per pass and balances the group selected by the last occupied lane. Starting with eight iron and six gold across four lanes gave 3, 3, 2, 6 in the old build. The corrected first pass gives 6, 1, 1, 6. Components remain distinct and inactive slots stay untouched.
- A sparse save could restore a furnace with three backing slots before its first tick. The client reserved 19. An output shift-click then appeared in both hotbar slot 8 and inventory slot 28 while the server held only one ingot. The server now restores missing trailing slots before taking the menu snapshot. Two clean runs verified a three-slot load, a 19-slot open, exactly one ingot, one XP, and no stale or repeated award after 320 ticks.
- Configuration tests use the Foundry filename, `ironfurnaces_foundry.json`. The live speed change took effect at 80 ticks, malformed JSON retained the last valid settings, and a per-world override took effect at 60 ticks.

## Local results

| Area | Result |
| --- | --- |
| Source checks | 40 Rust tests standalone, 41 with the optional JEI feature (also repeated with the synchronized .5.2 guide), 15 content checks, six resource-fetch tests and 11 SDK hook targets passed. These suites overlap. |
| Windows integrated client | 45 named scenarios passed across the final runs, including crafting, all 13 tiers, 16 survival upgrade paths, power, automation, skin changes, config reload, heater item energy retention, and Rainbow Coal from an explosion. |
| Generated wall | A separate rendered test lit 39 furnaces across all 13 tiers and three skins. After a restart at tick 57, every furnace held one ingot at tick 180 and still held one at tick 500. |
| Machine screens | Seven additional scenarios passed. I inspected 12 frames including half progress on two, four and six lanes, the 40 FE/t generator, a receiver bound to a transmitter holding 640,000 FE, settings, installed augments, Rainbow Coal durability and four stages of an Emerald Furnace cook. Real placement recorded the acting player's ownership. |
| GUI scales | At 1280 × 720 the factory, generator and heater passed at scales 1, 2 and 3. A check of 39 screenshots identified 24 labels and 36 tooltip lines in English. A separate run of the 31 settings clicks from draft #14 matched every earlier result. |
| Simultaneous use of the output | Two additional integrated cases kept the menu open with a hopper ready before the player clicked. In each case the player gained one gold ingot and the hopper took one. The player received the two banked XP and one recipe unlock. |
| Packaged recipe transfers | 21 clicks on the uninstrumented .5.2 preview across smelting, blasting and smoking. Same-item stacks with different custom data stayed separate. |
| World fuel recipes | 12 energy measurements in a disposable world including a live reload, plus three measurements with a server-only pack. All seven captured views passed the Windows frame checker. |
| Inventory guide | The optional JEI 0.10.12+foundry.5.2 displayed 43 distinct pages. Keyboard navigation, clicks, scrolling, hotbar lookup, search focus, wraparound, closing and GUI scales 1–3 passed. The inventory stayed unchanged. |
| Survival crafting table | 35 ordinary recipes and 11 recipes using a disposable tag provider. Five of those 11 were also tested with real silver from Vast Ores 0.4.1. |
| Linux dedicated server | 60 recorded entries including diagnostic snapshots. The separate chunk test retained 57 paid ticks and 2,575 FE reserved, spent 4,000 FE overall, and produced one result. |
| Offline multiplayer | 15 checks on the Windows launcher server, including two players, settings, Auto Split and restart. Another 22 on Windows clients connecting to a Linux server in WSL, including contested output, partial inventory, stale recipes and reconnect. Both used loopback and synthetic names. |
| Spectator access | Seven checks in a separate Windows launcher run with two rendered offline clients. Both opened a furnace in survival. One switched to spectator with the menu open and attempted to take the cooked gold. The server retained the ingot and recipe record. The survival player received the only ingot and learned the recipe once. Neither was duplicated after another 320 ticks. |
| Migration | 14 checkpoints each from 0.3.3 and 0.3.4. Generated worlds were stopped, copied, compared by file hashes and then migrated. No personal saves were used. Fuel, partial progress, tier inventory, component barriers, remote chunks and exactly-once completion survived the tested restarts. |
| JEI | 27 smelting, 26 blasting and 26 smoking checks on retargeted, instrumented Hippeds JEI 0.10.12 source at `4b0f4bb48744a7b2d01286e5781efd938858490d`. Includes actual rendered searches and transfers, full-lane retries, component matching and peer isolation. |
| AE2 | 86 checks across two separate native adaptations of 0.8.6-preview.8 at `94a3b27debcfff2460dd68ed9f307c0c34e22d79`. The main suite recorded 26 checks. Four cover factory buses and component isolation, two cover shared-output contention and seven cover a rendered terminal with two players. Seven more cover graphical encoding and processing. Each adaptation passed nine dispatch checks and 11 checks with three competing jobs. |
| Public catalog | The Windows CLI and a separate Linux graphical installation both returned published 0.3.4 with SHA-256 `93f2a1abbf2695c84f9ddd043efd0ba15fd0bb7967b7398112502c8895d4a85c`. No dev.5 release was uploaded. |

The AE2 jobs included a seeded pending job and actual bus requests with command-configured patterns. Two CPUs waiting for the same product each received one ingot from a shared output stack. The two-lane powered factory used 8,000 FE. In a separate terminal test, the generator produced 6,400 FE, the network used 520 and the acceptor held 5,880. One player deposited an ingot, the server restarted, and two rendered clients attempted withdrawal. Exactly one player received it, including after retries. In another disposable world, a rendered player put a blank into the pattern encoding terminal, selected processing and used raw iron and an ingot as samples. The player installed the resulting pattern in a provider. Server checks verified the pattern components and that both samples stayed with the player. A configured export bus requested one ingot from one stored raw iron. The CPU waited through a restart with the item in the furnace. Opening the return face delivered one ingot. A second restart and 320 ticks produced no duplicate.

A second QA adapter consumes Foundry’s live `processing_time` for single-ingredient patterns. Without this change, AE2 sent the first job to the first eligible target, a gold furnace. With the adapter, it chose the faster diamond furnace. Gold with a speed augment then won. A tie kept the original order, and a closed fast input fell back to the slower machine. Each server delivered exactly four items and retained that count after restart. The estimate omits power, queued work and destination capacity. Actual insertion still uses AE2’s transaction.

On both native builds, a network over its channel limit left three raw iron in storage. Adding a controller let three export buses request an ingot each through one pattern provider. Three crafting CPUs queued the inputs across two factory lanes in a 2+1 split. The test then filled all three destination chests. After 57 ticks and a server restart the factory retained 5,150 of 8,000 FE, with 2,575 FE reserved per lane. Two ingots finished. Opening the output moved them to separate CPUs, which kept their destinations through another restart. Releasing one chest settled only its own job. The last input stalled for 180 ticks at 3,999 FE and completed at 4,000 FE. Releasing the chests in order X=7, 9, 5 delivered exactly one ingot to each for 12,000 FE total. After the third restart and 400 more ticks there were no spare ingots or waiting jobs.

The published AE2 WASM was built for another SDK. A local preview.8 WASM rebuild failed during registration on the Linux server and on Windows both with Foundry and in the standard client without Foundry. All three logs reported one WASM mod loaded, then a stopped group with `Decode(Eof)`. The rebuilt module’s exported functions identify the top frames as `BlocksRegistrar::discoverable_block_capability` and AE2’s `Mod::register`. This failure reproduces independently of Foundry. A separate offline SDK check reproduced the same missing data without loading either mod.

[Horizon issue #25828](https://github.com/horizon-rust/horizon/issues/25828) describes this failure and is closed. The launcher still listed the December 20 build as the latest Nightly during testing. Compatibility with a later signed build remains unverified.

The generated SDK guest writes five arguments for `discoverable_block_capability`. With the SDK's native `wasm-guest` test transport, the item and energy provider controls each encoded 12 bytes. The final `BlockCapabilityDiscovery` callback encoded zero bytes and the writer reported `Invalid("unknown handler type")`. In both actual generated registrar calls the reader consumed the capability name, block key, priority flag, provider variant and provider ID, then reached `Eof` at the discovery ID. The generated guest handler table lacks an entry for this callback. This isolates a defect in the pinned SDK that explains the registration failure. A full AE2 WASM run on a corrected SDK is still required.

To reproduce on the pinned SDK with cached Cargo dependencies, run `python tools/check_discovery.py PATH_TO/.horizon/sdk NEW_DIRECTORY` using Rust 1.99.1. It creates a disposable test crate, builds offline and writes `results.json` there. Exit 1 with `missing_discovery_handler` reproduces the defect. A build error or any different failure is inconclusive. Exit 0 only proves the callback ID crossed the test transport. The diagnostic uses a test block token, changes no SDK files and has no role in the distributed game packages.

The AE2 server harness now checks WASM initialization and shutdown on every run, including restarts. The local WASM rebuild failed as expected and the native adapter repeated the shared-output case successfully. Four offline regression tests in `tools/test_partner_loading.py` passed on Windows and Linux. Only the native adaptations passed the AE2 gameplay matrix.

The Windows launcher server test included the two augment tab states, toggling automatic input and output both ways, all five redstone modes, the value limits, six faces in both directions, reset with inventory intact and both Auto Split controls.

### Machine menus at three scales

The separate integrated test paused a six-lane Diamond Furnace halfway through a batch. At each scale the renderer exposed exactly 12 machine slots on the factory page and three on the augment page. Clicks changed pages, cycled a side in both directions, used both Auto Split buttons and changed the comparator subtraction value. The frozen machine held 28,000 FE throughout. Resuming for 40 ticks produced six ingots and left 18 raw iron and 16,000 FE. The full batch cost 24,000 FE. The generator showed 3,200 of 80,000 FE at 40 FE/t. The transmitter showed 640,000 of 1,000,000 FE.

The checker matches text pixels to the local game font. It checks white tooltip text on hover and requires that text to be absent in the unhovered view. The first new profile displayed a movement tutorial over the two tab hints at scale 3. The checker rejected the obscured text. A fresh test profile with the tutorial disabled before launch passed. Tutorial overlap can still occur in normal play. Other languages, fonts and window sizes were outside this run.

### Rainbow ownership across two clients

The same seven checks passed on the Windows launcher server and Linux dedicated server in WSL. Both used two Windows clients on loopback. Setup commands assigned the live players’ server identities to the generators. All nine source tiers were running. With the copper tier owned by the second player, the first player’s Rainbow generator supplied zero bonus FE. Returning copper to the first player yielded 150,000 FE over three ticks. A second Rainbow generator with the same owner suppressed the bonus. Changing that generator to the peer restored eligibility.

When the owner left and the peer stayed connected, the transmitter received zero bonus FE for eight measured ticks. The same owner rejoined, the test reopened the copper input and the transmitter received exactly 150,000 FE over three more ticks. This verifies bonus ownership. It does not test external land claims or a server permissions plugin.

Use `tools/test_hosted_player_menu.py --rainbow-owners` with the launcher or dedicated loopback fixture described below. It runs separately from the menu and atlas checks.

## Reproducing the checks

- For the scale test, run `python tools/test_menu_scales.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV5 --run-dir NEW_DIRECTORY` with the standalone dev.5 client. The test renders offscreen. From PowerShell 7 on Windows, run `./tools/check_menu_scales.ps1 -Run NEW_DIRECTORY -Resources RESOURCES` to verify the images. This also works on the extracted `menu-scales` evidence folder. Use the matching unmodified game font.
- For the separate settings and hopper tests, use the same five arguments with `tools/test_rendered_settings.py` and `tools/test_hopper_claims.py`, adding `--windowed --offscreen` and specifying a fresh directory for each.

To generate the 39-furnace wall, run `python tools/test_furnace_wall.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV5 --run-dir NEW_DIRECTORY --windowed --offscreen`. The test uses a new world. It applies both seasonal items manually. I inspected the unlit and lit frames. The top row shows the 13 tier designs, the middle row shows pumpkins and the bottom row shows the Christmas texture. All 39 fire openings changed, including the blue flame on netherite. The test checks the tier, skin and facing again after loading the save. It does not simulate changes to the system calendar.

Use Python 3.11 or newer and the pinned toolchain. Build with `python tools/package_v3.py` and compare the SHA-256 above. The Windows native client was built from the installed archive. The Linux server was exported from the identical extracted source using the launcher's native-build command. The resources came from a locally prepared Minecraft 26.3 installation. No game files, login information or worlds are supplied.

Set `HORIZON_PIN` to the full commit above. Every test needs a fresh run directory. Pass the disposable server's EULA flag only if you have accepted the Minecraft EULA. Run the tools with `--help` for paths and arguments.

- For the Windows loopback test, use `tools/test_hosted_player_menu.py` with `--launcher`, the installed native client, matching control tool and resources, `--require-gui-atlas --factory-auto-split`. The launcher starts the offline server from the native version in the isolated launcher home. The clients start directly with synthetic names. Use `--engine` instead for a standalone export, plus `--contested-restart --verify-recipe-awards` for the competition test.
- For the game mode change, repeat the Windows launcher test with `--spectator-menu` in place of `--factory-auto-split` in a fresh directory. The server checks both inventories, the recipe record and pending award fields. The test reports whether the client kept its menu open. This covers in-game spectator behavior on loopback only.
- Run `tools/test_recipe_awards.py` with `--windowed --offscreen --only recipe_award` to exercise a real output shift-click before a machine tick can repair sparse data. Other suites include `smoke.py`, `test_power.py`, `test_survival_drops.py`, `test_survival_upgrades.py` and `test_extras.py`.
- Run `tools/test_crafting_table.py` with `--windowed --offscreen --only crafting` and the extracted package as content. For the isolated provider test run `python tools/test_crafting_table.py stage-test-tags NEW_FOLDER` and select that folder as `--content` with `--only optional_crafting` on the same native client. Never install the synthetic provider in a normal instance.
- Run `tools/test_dedicated.py` and `tools/test_chunk_eviction.py` on the matching exported server. For each supported older archive, `tools/test_foundry_save_migration.py` checks both input archives and both native build records before staging the world.
- For JEI, the hosted gameplay workflow documents the separate source retarget and hitbox observer. For AE2, `tools/stage_ae2_preview.py` reproduces the separate QA source directory from a pinned checkout. The [license notes](../tools/ae2-licenses/README.md) cover the adapter. Build the pair with the launcher. Run `tools/test_ae2_processing_return.py` with the verified partner source digest once normally and separately with `--factory-only` and `--same-product-only`. Run `tools/test_me_terminal.py --native-pair` with both builds. Repeat with `--encode-pattern` for the single-player encoding test.
- For dispatch, run `tools/test_ae2_processing_return.py --timing-only` with the ordinary adapter as a control. Stage another source tree with `tools/stage_ae2_preview.py --foundry-timing`, rebuild the paired server and repeat with that source digest. The two expected AE2 digests are pinned in the staging tool. Neither change goes into the Foundry package.
- Repeat with `--factory-contention` in place of `--timing-only` for each build, using a fresh run directory each time. The final steps in the `dedicated-c666da0` job in `.github/workflows/hosted-gameplay.yml` include the full commands. They apply only to a manual dispatch on the existing dev.5 test branch. Local checks covered workflow parsing, shell syntax, pinned source staging and the gameplay runs above. No remote workflow ran as part of this test.

## Optional item guide

Install **one** JEI package in the same dedicated test instance as Foundry. The recommended local package `jei_hzn-0.10.12+foundry.5.2.hmod` includes the earlier generator viewer. Remove the previous JEI version from that instance before enabling the new one. Build the same native mod set on the client and server.

Open the furnace menu. Hover a Foundry item in JEI or your hotbar and press **W**. If you are typing in the search box, press **Enter** first. Use the left and right arrows, the mouse wheel or the on-screen buttons to browse. Press **Esc** to return to the menu. The shortcut is registered under **Foundry Guide** in Controls.

The guide covers 13 tiers, six augments, 16 upgrade paths and eight other items or blocks. Timing figures use a 200-tick recipe. Capacity, generation and costs describe the defaults. The English guide does not read live server overrides. The three generator categories still calculate per-use yields separately. I repeated all four fuel lookups on this build with the Windows launcher server and two offline clients. All 12 displayed values matched the table below.

The archive SHA-256 is `14d157958d26f1274f3d739b801bacc66bbdca804bc8e7ac8ca7d9ea992ab2da`. Windows and Linux built identical archives. The tested launcher source digest is `360e3fc5c9b81337c5bca1548b088ad52e98d2b359473344565a2fe3a52b65c0`.

To reproduce the package, run `python tools/stage_jei_generator.py PATH_TO_JEI_CHECKOUT NEW_DIRECTORY/jei --guide --sync-fuels` on the pinned checkout described below. Run `python tools/test_guide_content.py` for coverage, tier values and upgrade routes. Use `python tools/test_jei_handbook.py --game PAIRED_CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV5 --run-dir NEW_DIRECTORY --windowed --offscreen` for real input and screenshots. The Windows frame checker `tools/check_guide_frames.ps1 -Run NEW_DIRECTORY` verifies distinct page content and repeated navigation targets. It excludes the counter and the animated item from comparisons. The test uses 1280 × 720.

The downloadable `Foundry-screen-tests.zip` contains 121 game captures. These include 56 guide frames, four standard generator lookups, seven world fuel views, three transfer screens, 12 machine captures and 39 scale checks. The guide frame checker also accepts the extracted `item-guide` folder. For the separate machine test, run `tools/check_power_visual.py` with the standalone client, control, resources, extracted content and a new run directory.

### Recipe transfers and world fuel recipes

With the same arguments as the handbook test, run `tools/test_jei_packaged_transfer.py` and `tools/test_jei_custom_fuels.py` in separate fresh directories. The transfer test uses the rendered Uses tab and the plus button. Seven clicks per category test single-item creation and retry, filling from two matching sources, a full stack retry, Shift-click into an empty lane, a missing match and a retry after restocking. The block, menu, cursor and player inventory were checked after 40 game ticks per click. All inputs had a stack limit of 16. Seven items with a different batch marker stayed untouched. This test ran on the packaged viewer without a hitbox observer.

I found a discrepancy in .5.1. With a world data pack, the generator stored 9,980 FE for an iron ingot while the viewer showed 20,000 FE. Echo shards were missing from the generator tab. Version .5.2 asks the server to send `ironfurnaces:generator_blasting` recipes on join and reload. Both sides need the updated preview. The furnace archive is unchanged.

| World data pack | Recipe energy | Base FE | Speed FE | Fuel FE |
|---|---:|---:|---:|---:|
| New echo shard | 12,359 | 12,340 | 6,160 | 24,680 |
| Iron ingot override | 9,999 | 9,980 | 4,980 | 19,960 |
| Quartz disabled | 0 | 0 | 0 | 0 |
| Echo shard after `/reload` | 4,739 | 4,720 | 2,360 | 9,440 |

The machine rounds down to whole 20 FE units before applying the augment. I verified the stored energy and the zero remaining balance. Disabled quartz stayed in its slot and the generator tab disappeared for that item. On reload the original stored FE remained and each machine added the new yield. The replay of the earlier incorrect iron value failed the frame checker as expected.

For a separate server run, add `--jei --jei-world-fuels --require-gui-atlas` to the Windows launcher fixture. Only the server received the data pack. Two offline clients joined. I checked one rendered client and measured the three base yields on the server. The live reload and augmented output checks used the integrated world. Run `tools/check_world_fuel_frames.ps1 -Run DIRECTORY` for the integrated captures and add `-Hosted` for the server captures. The extracted `world-fuels` and `server-fuels` folders in the screen ZIP contain the required images and results.

## Optional generator recipe viewer

The generator viewer included in the item guide is a local adaptation of [Hippeds JEI](https://github.com/HippedPainter68/hippeds-jei/tree/4b0f4bb48744a7b2d01286e5781efd938858490d). The MIT license and upstream attribution are in the package. Use it alongside Foundry in a fresh instance on the pin above. Install only one build of `jei_hzn`. The core furnace mod also works on its own.

Open an inventory, search for a fuel and right-click it to see uses. Choose **Generator Fuel**, **Generator Blasting** or **Generator Food**. The three numbers are total FE per use for the default machine, the Speed augment and the Fuel augment. The pages are read-only. The current build reads synchronized blasting recipes. Food values use the default item components, so a customized food stack may differ. Rainbow Coal shows the yield of a single use.

| Sample | Base FE | Speed FE | Fuel FE |
| --- | ---: | ---: | ---: |
| Coal | 32,000 | 16,000 | 64,000 |
| Rainbow Coal | 4,000 | 2,000 | 8,000 |
| Iron ingot | 20,000 | 10,000 | 40,000 |
| Apple | 64,000 | 32,000 | 128,000 |

The instrumented client reported 348 ordinary fuels, 12 blasting fuels and 44 foods. All 12 sampled values matched the measured generator output. The viewer test recorded 20 checks including login and menu setup. An ordinary smelting rerun passed 27 checks with the additional pages active.

The launcher also built and started a loopback server with the packaged viewer and Foundry on Windows. An offline client replayed the recorded searches without instrumentation. I inspected four screenshots from that build and checked all 12 displayed values against the table. The command-line launcher started the server. The two clients used synthetic names.

The earlier generator-only build `0.10.12+foundry.5` has SHA-256 `6f62f095894545e97c58b9af7e30e772261f615f69bed51ea2e422b56d5b3c5b`. Windows and Linux both reproduced these bytes. It shares its mod ID with the item guide and lacks the fuel sync fix. Use .5.2 for gameplay.

To reproduce the historical generator-only package, run `python tools/stage_jei_generator.py PATH_TO_JEI_CHECKOUT NEW_DIRECTORY/jei`. The script reads pinned Git objects, verifies duplicate assets and stages the package beside the new folder. Use a separate new destination and `--observer` for the test variant. Build both sides with that tree and Foundry. Run `tools/test_hosted_player_menu.py --jei --jei-generator` with the usual engine, resources, client and control arguments. To visually inspect the ordinary build, pass `--viewer-replay PATH_TO/viewer-clicks.json` at the same GUI size. That run captures four screenshots for manual review.

## Legacy 0.3.2 project ID rehearsal

**Do not open an original 0.3.2 world directly in Foundry.** The old code mod ID is `ironfurnaces`. The new one is `ironfurnaces_foundry`, even though both register blocks under the same namespace. On a generated save, the ordinary server refused to open the copy because the saved code mod was missing. Keep this protection enabled.

The signed November 18 game index needed to build the original release was unavailable. The rehearsal started from the checksum-pinned 0.3.2 archive and changed only its manifest’s Horizon commit to November 22. This tests the old ID and mod source. It does not establish compatibility with a world saved by the original November 18 engine or any other Iron Furnaces port.

The source ZIP includes an opt-in **test bridge**. A temporary dedicated server build of Foundry resolves one mismatch via Horizon’s `mod_mismatch` hook, only for a missing `ironfurnaces` at exactly `0.3.2`. A matching name and version cannot identify an author, so the test uses only the generated world. The bridge saved a stopped copy once. The ordinary dev.5 server then reopened it with the bridge removed. Neither package in the main downloads includes the hook.

The rehearsal passed 16 checkpoints including all 13 tiers, a partially paid factory batch, wireless heating, remote chunks, input and output components, automatic input, Rainbow Coal and restart checks. The test copied the old configuration to the new filename in an empty directory and verified a nondefault silver generator rate of 137 FE/t. Automatic configuration migration is not included. The stopped original remained byte-identical. Four separate refusal checks confirmed ordinary Foundry declined the old ID and the bridge declined a different version, another ID and an extra missing mod.

**Reproduction on generated worlds only**

1. Run `python tools/stage_legacy_rehearsal.py ORIGINAL_032_ARCHIVE NEW_FIXTURE_DIR`. Build the staged source for the signed November 22 SDK at `f1bb66f353cf67f2aa4665293fc75c8d91186fc7`.
2. Run `python tools/stage_legacy_bridge.py DEV5_ARCHIVE NEW_BRIDGE_DIR`. Build the staged source as a separate dedicated export on the dev.5 SDK. Do not install it alongside ordinary Foundry.
3. Run the migration harness with `--from-version 0.3.2 --legacy-rehearsal`, the rehearsal ZIP and engine as the old inputs, and ordinary dev.5 as the new inputs. Add `--bridge-engine` and `--bridge-package` pointing at the temporary build. The harness generates its own world.
4. Use `tools/test_legacy_refusal.py` with the stopped rehearsal directory, matching server exports and resources. It only changes copies of the synthetic fixture. Use `--help` for the complete paths and options.

## Registry and partner checks

In an isolated Linux launcher window under WSL, **Works with my build** hid both Iron Furnaces listings on the December 20 Nightly. Clearing that filter showed the separate ports. I installed **Iron Furnaces: Foundry Edition** by **allenplay7**. Home showed 0.3.4 enabled and awaiting a native build. The only enabled mod ID was `ironfurnaces_foundry`. This listing targets December 13 (`7ec3f5b`). The launcher required sign-in for graphical Play. The four images in `Foundry-launcher-evidence.zip` document the search and installation. Offline gameplay used separate test instances.

The unmodified **Vast Ores 0.4.1** registry package supplied `#c:ingots/silver`. An iron furnace saved at tick 57, resumed at 57, produced its first silver ingot on tick 160 and still held one at tick 480. A fresh factory split two raw silver across two lanes, spent exactly 8,000 FE and held one ingot per lane at ticks 160 and 480. The survival crafting table produced both silver furnace recipes and all three silver-dependent upgrades. The six other optional recipes still have substitute coverage only.

To repeat the silver run, use the standalone dev.5 client and a fresh run directory. Run `python tools/test_registry_partners.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV5 --run-dir NEW_DIRECTORY --windowed --offscreen --only silver --partner VASTORES_HMOD`. The script checks the partner hash, tag, native source digest and output counts. Use the root of the extracted Foundry archive for `EXTRACTED_DEV5`.

The published **Jade for Horizon 0.1.3** was refused by this Nightly because its WASM transport was incompatible. The game could still cook items. The partner test now rejects that result using the client log. Repeat with `--only jade --partner JADE_HMOD` to reproduce the refusal.

A separate local rebuild of [Pierddev’s Jade for Horizon](https://playhorizon.dev/mods/jade_horizon) ([CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)) targeted the December 20 SDK and accepted Foundry’s `CookTotal` field. Two rendered runs showed the Iron Furnace, the mod name, 50% progress with two raw iron and then two iron ingots without the progress line. The launcher evidence ZIP includes the second pair of frames. The preview was tested on an ordinary iron furnace. Factory progress and other overlays remain unverified. No Jade source archive or binary is included.

For a private reproduction, run `python tools/stage_jade_preview.py JADE_HMOD NEW_DIRECTORY`, then run `cargo horizon-mod build --wasm` there with the pinned SDK and Rust 1.99.1 on Linux. Run the same client fixture with `--only jade-preview --partner NEW_DIRECTORY/target/horizon-mod/jade_horizon.hmod`. The script checks the exact tested hashes, a successful WASM load, the targeted block and server inventory. Inspect both images for the overlay before accepting a pass. A different build hash needs independent review.

## Review of the Windows and recipe changes

[Draft #14](https://github.com/allenplay7/iron-furnaces-horizon/pull/14) added a Windows client harness on the 0.3.4 line. Its last two commits came after the branch point of [draft #15](https://github.com/allenplay7/iron-furnaces-horizon/pull/15) at `6832d8e`. I compared the three files added or updated after that point. The historical 0.3.4 evidence and unmodified settings script from `c516795` are included in this checkout. Rerunning the script on dev.5 reproduced all 31 field values and the reset of all six faces. This comparison concerns controls only.

Draft #15 at `fa95b7f` is already an ancestor of this checkout. Its original implementation associated a click with a player ahead of settlement and tried to teach the recipe on the next tick. Two risks were a failed click followed by a hopper pull and a successful player disconnect before settlement. Later changes confirm that the output count decreased, filter the recipe IDs against live cooking recipes and teach the player before the packet returns. The XP still settles on the machine tick. Keep the later changes when reviewing the stack. Applying the original patch over the current version would lose these checks.

Two new tests cooked two gold ingots each. With all 36 player slots full, a rejected shift-click left the recipe bank intact through the hopper's first pull. Making room for one ingot and retrying in the same menu paid the full two XP. In the other case the first click filled a stack from 63 to 64, then the hopper took the remaining ingot on the first tick. Both cases yielded exactly one recipe unlock, with no repeat after 320 more ticks. The world stayed frozen from installing the hopper through the click. This establishes the order of events. It does not test arbitrary interleavings.

In the separate two-client test the player who took the result disconnected before the next world tick. The server consumed the pending bank while that player was offline. On reconnect, only the recipient had the cooking recipe. The stale crafting ID had not unlocked. The test verified recipe ownership and removal of pending markers. It did not measure pickup of XP orbs by the absent player.

## Release status

Local integration used the candidate at `8d7a827` and the main branch snapshot at `046c4ac`. The only conflict was in the README. The combined instructions retain the historical installation steps and separate the dev.5 build. Both earlier automation and JEI branches already had patch-equivalent changes in the candidate, including the furnace slot limit and SDK function index check. Applying them again would duplicate work. The Windows menu and AE2 processing harnesses were compared separately with `c516795` and `0eb722e`. Their older release pins should stay with their original evidence. No remote branch, release or pull request was changed.

The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) remains open. The signed SDK's direct `cargo horizon-mod build` command rejects game-modifying native mixins. Its diagnostic source archive passed `cargo horizon-mod check`. The direct build gate remains enforced. The Windows launcher server worked using its native client build. The signed SDK does not supply a standalone Windows GNU server export. The historical 0.3.2 package was available, but its original signed Nightly game index was unavailable, so exact-release migration is unverified. The separate ID rehearsal is described above.

Offline play and disposable saves were the requested scope. Graphical Play, account authentication, independent computers, the remaining material providers, unmodified JEI and AE2 releases and adoption of timing queries by upstream AE2 are outside the passing evidence. The local test package has not been independently reviewed, merged, published or submitted to the registry.

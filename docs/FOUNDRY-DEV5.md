# Iron Furnaces Foundry 0.3.5-dev.5

Local validation on December 22, 2026 | Experimental | Minecraft 26.3 | Mod API 0.2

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
| Source checks | 40 Rust tests standalone, 41 with the optional JEI feature, 15 content checks, six resource-fetch tests and 11 SDK hook targets passed. These suites overlap. |
| Windows integrated client | 45 named scenarios passed across the final runs, including crafting, all 13 tiers, 16 survival upgrade paths, power, automation, skin changes, config reload, heater item energy retention, and Rainbow Coal from an explosion. |
| Survival crafting table | 35 recipes with the ordinary package and 11 with a disposable tag-only provider. The latter uses vanilla substitutes. Actual external material mods were not installed. |
| Linux dedicated server | 60 recorded entries including diagnostic snapshots. The separate chunk test retained 57 paid ticks and 2,575 FE reserved, spent 4,000 FE overall, and produced one result. |
| Offline multiplayer | 15 checks on the Windows launcher server, including two players, settings, Auto Split and restart. Another 22 on Windows clients connecting to a Linux server in WSL, including contested output, partial inventory, stale recipes and reconnect. Both used loopback and synthetic names. |
| Migration | 14 checkpoints each from 0.3.3 and 0.3.4. Generated worlds were stopped, copied, compared by file hashes and then migrated. No personal saves were used. Fuel, partial progress, tier inventory, component barriers, remote chunks and exactly-once completion survived the tested restarts. |
| JEI | 27 smelting, 26 blasting and 26 smoking checks on retargeted, instrumented Hippeds JEI 0.10.12 source at `4b0f4bb48744a7b2d01286e5781efd938858490d`. Includes actual rendered searches and transfers, full-lane retries, component matching and peer isolation. |
| AE2 | 64 checks across two separate native adaptations of 0.8.6-preview.8 at `94a3b27debcfff2460dd68ed9f307c0c34e22d79`. The main suite recorded 26 checks. Four cover factory buses and component isolation, two cover shared-output contention and seven cover a rendered terminal with two players. Seven more cover graphical encoding and processing. The two dispatch tests add nine each. |
| Public catalog | In an isolated launcher home, Horizon's registry search and CLI install returned published 0.3.4 with SHA-256 `93f2a1abbf2695c84f9ddd043efd0ba15fd0bb7967b7398112502c8895d4a85c`. No dev.5 release was uploaded. |

The AE2 jobs included a seeded pending job and actual bus requests with command-configured patterns. Two CPUs waiting for the same product each received one ingot from a shared output stack. The two-lane powered factory used 8,000 FE. In a separate terminal test, the generator produced 6,400 FE, the network used 520 and the acceptor held 5,880. One player deposited an ingot, the server restarted, and two rendered clients attempted withdrawal. Exactly one player received it, including after retries. In another disposable world, a rendered player put a blank into the pattern encoding terminal, selected processing and used raw iron and an ingot as samples. The player installed the resulting pattern in a provider. Server checks verified the pattern components and that both samples stayed with the player. A configured export bus requested one ingot from one stored raw iron. The CPU waited through a restart with the item in the furnace. Opening the return face delivered one ingot. A second restart and 320 ticks produced no duplicate.

A second QA adapter consumes Foundry’s live `processing_time` for single-ingredient patterns. Without this change, AE2 sent the first job to the first eligible target, a gold furnace. With the adapter, it chose the faster diamond furnace. Gold with a speed augment then won. A tie kept the original order, and a closed fast input fell back to the slower machine. Each server delivered exactly four items and retained that count after restart. The estimate omits power, queued work and destination capacity. Actual insertion still uses AE2’s transaction.

The published WASM was built for another SDK. A separate local WASM rebuild failed on load. Only the native adaptation passed this test matrix.

## Reproducing the checks

Use Python 3.11 or newer and the pinned toolchain. Build with `python tools/package_v3.py` and compare the SHA-256 above. The Windows native client was built from the installed archive. The Linux server was exported from the identical extracted source using the launcher's native-build command. The resources came from a locally prepared Minecraft 26.3 installation. No game files, login information or worlds are supplied.

Set `HORIZON_PIN` to the full commit above. Every test needs a fresh run directory. Pass the disposable server's EULA flag only if you have accepted the Minecraft EULA. Run the tools with `--help` for paths and arguments.

- For the Windows loopback test, use `tools/test_hosted_player_menu.py` with `--launcher`, the installed native client, matching control tool and resources, `--require-gui-atlas --factory-auto-split`. The launcher starts the offline server from the native version in the isolated launcher home. The clients start directly with synthetic names. Use `--engine` instead for a standalone export, plus `--contested-restart --verify-recipe-awards` for the competition test.
- Run `tools/test_recipe_awards.py` with `--windowed --offscreen --only recipe_award` to exercise a real output shift-click before a machine tick can repair sparse data. Other suites include `smoke.py`, `test_power.py`, `test_survival_drops.py`, `test_survival_upgrades.py` and `test_extras.py`.
- Run `tools/test_crafting_table.py` with `--windowed --offscreen --only crafting` and the extracted package as content. For the isolated provider test run `python tools/test_crafting_table.py stage-test-tags NEW_FOLDER` and select that folder as `--content` with `--only optional_crafting` on the same native client. Never install the synthetic provider in a normal instance.
- Run `tools/test_dedicated.py` and `tools/test_chunk_eviction.py` on the matching exported server. For each supported older archive, `tools/test_foundry_save_migration.py` checks both input archives and both native build records before staging the world.
- For JEI, the hosted gameplay workflow documents the separate source retarget and hitbox observer. For AE2, `tools/stage_ae2_preview.py` reproduces the separate QA source directory from a pinned checkout. The [license notes](../tools/ae2-licenses/README.md) cover the adapter. Build the pair with the launcher. Run `tools/test_ae2_processing_return.py` with the verified partner source digest once normally and separately with `--factory-only` and `--same-product-only`. Run `tools/test_me_terminal.py --native-pair` with both builds. Repeat with `--encode-pattern` for the single-player encoding test.
- For dispatch, run `tools/test_ae2_processing_return.py --timing-only` with the ordinary adapter as a control. Stage another source tree with `tools/stage_ae2_preview.py --foundry-timing`, rebuild the paired server and repeat with that source digest. The two expected AE2 digests are pinned in the staging tool. Neither change goes into the Foundry package.

## Release status

The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) remains open. The signed SDK's direct `cargo horizon-mod build` command rejects game-modifying native mixins. Its diagnostic source archive passed `cargo horizon-mod check`. The direct build gate remains enforced. The Windows launcher server worked using its native client build. The signed SDK does not supply a standalone Windows GNU server export. The historical 0.3.2 package was available, but its original signed Nightly game index was unavailable, so migration across the old mod ID is unverified.

Offline play and disposable saves were the requested scope. Graphical Play, account authentication, independent computers, real material providers, unmodified partner releases, adoption of timing queries by upstream AE2, generator FE viewer pages and remaining optional overlays are outside the passing evidence. The local test package has not been independently reviewed, merged, published or submitted to the registry.

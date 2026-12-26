# Iron Furnaces for Horizon

> **Compatibility preview 0.3.5-dev.17** targets Horizon `nightly-2026-12-25-0342a42` for Minecraft Java 26.4.1. Run `python tools/package_v3.py` to create the native archive. The Windows launcher compiled this version alongside the other ports. Use a separate instance and a fresh world for testing. Earlier release downloads and gameplay results apply to their original builds.

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Earlier previews

[Standalone Foundry dev.16](docs/FOUNDRY-DEV16.md) targets Horizon Nightly `4d72ee1` and Minecraft Java 26.4.1. Run `python3 tools/package_v3.py`, review the native source and rebuild the archive with the launcher in a separate instance.

[Standalone dev.15](docs/FOUNDRY-DEV15.md) and the [three, five and seven-mod builds](docs/FOUNDRY-PACK15.md) use `fe2aeab`. Both Nightlies carry the December 23 date. Check the revision before selecting a package and keep each pack together.

For seven mods use **pack 15.1**. Its last three upgrade pages use the same furnace names as the item list. Rebuild from pack 15 with `python tools/package_guide15.py INPUT OUTPUT`. The [Windows pack 15 guide](docs/FOUNDRY-WINDOWS15.md) covers the launcher build, installed seven-mod tests, two offline players and the generated pack 14 upgrade.

[Windows Survival and machine tests](docs/FOUNDRY-SURVIVAL15.md) cover real crafting, all upgrade routes, fuel durability and seasonal changes in pack 15.1. The guide includes two offline multiplayer tests.

[Build a Windows dedicated server](docs/FOUNDRY-SERVER15.md) for standalone dev.15. The offline comparison covers 60 Linux and Windows records, two simultaneous players, factory restarts and synchronized block lighting.

For a seven-mod game, [build the pack 15.1 dedicated server](docs/FOUNDRY-DEPTHS-SERVER15.md) and use the same pack on each client. The guide includes two-player tests for AE2 withdrawals, spectator access and Rainbow ownership.

[Automated AE2 jobs in pack 15.1](docs/FOUNDRY-AUTOMATION15.md) covers player-encoded patterns, power recovery, component-sensitive inputs and three requests sharing two factory lanes.

## Previous builds for Minecraft 26.3

Use [Foundry 0.3.5-dev.14](docs/FOUNDRY-DEV14.md) or [five-mod pack 14](docs/FOUNDRY-PACK14.md) for Horizon Nightly 2026-12-20 and Minecraft Java 26.3. When you return to a furnace, its working slots appear first. Joining a player who is already managing augments keeps the shared tab open. Use matching AE2 +foundry.14 with this preview. Back up the entire stopped instance before testing on a copy.

For three extra Survival crafting tiers, use [Vast Depths and the optional recipes](docs/FOUNDRY-DEPTHS.md).

See the [draft comparison and review order](docs/FOUNDRY-REVIEW14.md), [save recovery checks](docs/FOUNDRY-MIGRATION14.md) and [Windows furnace walls](docs/FOUNDRY-WINDOWS14.md#render-all-13-tiers-in-three-cooking-modes).

## Previous local preview

Use [Foundry 0.3.5-dev.13](docs/FOUNDRY-DEV13.md) or [five-mod pack 13](docs/FOUNDRY-PACK13.md) for Horizon Nightly 2026-12-20 and Minecraft Java 26.3. Named furnaces use their stored item name as the menu title when no block name exists. The menu shortens long labels to leave room for the augment button. Use the matching AE2 +foundry.13 package with dev.13.

## Earlier preview versions

Use [Foundry 0.3.5-dev.12](docs/FOUNDRY-DEV12.md) or [five-mod pack 12](docs/FOUNDRY-PACK12.md) for Horizon Nightly 2026-12-20 and Minecraft 26.3. Replacing an augment in Creative now keeps the held item without spawning the old augment. Survival still returns the old one. Pack 12 requires the matching AE2 +foundry.12 archive. Use the linked build guide for source and migration checks.

An earlier preview was [pack 11.2](docs/FOUNDRY-PACK11-2.md) with Foundry 0.3.5-dev.11, AE2 +foundry.11 and JEI +foundry.11.2. It keeps the page number visible in the three-column JEI sidebar and includes the shorter transfer message from [pack 11.1](docs/FOUNDRY-PACK11-1.md). Use the installation check for the version you downloaded.

The [0.3.2 migration test](docs/FOUNDRY-LEGACY-DEV11.md) used a generated furnace wall on the original November 18 server runtime. Keep personal legacy saves closed. Read the [Windows reload timings](docs/FOUNDRY-RELOADS-DEV11.md) before changing data packs during play.

Pack 11.2 includes **0.3.5-dev.11** for the December 20 Nightly. The [standalone inventory update](docs/FOUNDRY-DEV11.md) shows furnace timings, batch sizes, upgrade routes, augment costs and remaining Rainbow Coal uses. It uses a clientbound message for server settings. The original [pack 11](docs/FOUNDRY-PACK11.md) used matching AE2 and JEI +foundry.11. See its [build and test steps](docs/FOUNDRY-PACK11-TESTS.md) for the earlier checks. Older pack 10.1 requires its original dev.10 furnace archive.

The previous standalone build is **0.3.5-dev.10** for the December 20 Nightly (`c666da0`). Burning furnaces emit level 14 light. The server can disable that light while keeping the flames visible. Read the [dev.10 settings and migration notes](docs/FOUNDRY-DEV10.md) before opening a disposable copy. See [dev.9 Rainbow ticket cleanup](docs/FOUNDRY-DEV9.md), [dev.8 Crystal Furnace waterlogging](docs/FOUNDRY-DEV8.md) and [dev.7 generator and fuel checks](docs/FOUNDRY-DEV7.md) for the earlier changes.

The [storage terminal update](docs/FOUNDRY-STOCK-MENU.md) pairs AE2 and JEI +foundry.10.1 with the unchanged dev.10 furnace archive. It prevents premature local inventory changes when two players try to take stock from one ME cell. Use matching client and server builds.

For a complete local setup, see [the five-mod pack](docs/FOUNDRY-FIVE-MODS.md). It combines dev.10, native AE2, JEI, Jade and Vast Ores. The [offline integration checks](docs/FOUNDRY-FIVE-MODS-TESTS.md) cover full inventories, fuel reloads and two players using a single ME cell.

The [optional native AE2 timing preview](docs/FOUNDRY-AE2-TIMING.md) works with dev.10. It chooses the faster eligible Foundry furnace for a supported single-input processing request. Install only one AE2 version in a separate instance.

The [optional mod setup](docs/FOUNDRY-DEV6.md#optional-mods-in-the-same-world) lists the exact JEI, Jade, AE2 and Vast Ores versions and installation folders for dev.6. The separate JEI .6 preview labels base recipe time and keeps its controls clear of the ME terminal at scale 3. Install only one JEI version. The [AE2 preview](docs/FOUNDRY-DEV6.md#optional-ae2-storage-and-processing) uses a separate WebAssembly mod. The published AE2 preview.8 package fails to load on this Nightly. Use a fresh test instance and keep your regular saves closed.

## Development and completion tracker

See [the master completion checklist (#6)](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) for feature parity, integration tests and upcoming releases. The current experimental [Foundry Edition 0.3.4 prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) is published separately from the original development candidate. [Parity PRs](https://github.com/allenplay7/iron-furnaces-horizon/pulls) remain drafts; their changes are not all released. Do not assume compatibility with a moving Nightly channel.

## Local Foundry 0.3.5-dev.5 candidate

Search the launcher for **Iron Furnaces: Foundry Edition** by **allenplay7** (`ironfurnaces_foundry`). The December 20 build’s compatibility filter can hide the published 0.3.4 listing, which targets December 13. Clearing **Works with my build** shows the listing. It does not change the required Nightly. The local dev.5 package installs separately. See the [registry and partner checks](docs/FOUNDRY-DEV5.md#registry-and-partner-checks) for tested versions and limitations.

This checkout targets the December 20 Nightly, Minecraft 26.3, and launcher 0.2.111. It corrects mixed factory Auto Split distribution and the extra item a player could see after opening a sparsely loaded furnace before its first tick. See [the test report and reproduction steps](docs/FOUNDRY-DEV5.md) for offline multiplayer, crafting, save migration and integration results. This build is experimental. Use a separate instance and a disposable world or a copy of a stopped save.

The optional [item guide and generator viewer](docs/FOUNDRY-DEV5.md#optional-item-guide) adds a **W** shortcut for all 43 Foundry items and shows per-use energy values for fuels and food. Install only one JEI version. Use `jei_hzn-0.10.12+foundry.5.2.hmod` for both features and synchronized generator blasting recipes. Earlier previews can display incorrect values for world data packs. The offline test report also covers Rainbow generator ownership, rendered AE2 pattern encoding and delivery after restart.

**Legacy saves** · The ordinary server refused to open a generated world saved under the original `ironfurnaces` project ID. Leave the missing-mod safeguard enabled. See the [one-time server migration rehearsal](docs/FOUNDRY-DEV5.md#legacy-032-project-id-rehearsal) for the retargeted test and its limitations.

## Historical December 20 Nightly retarget (dev.2)

The previous test branch targeted Foundry 0.3.5-dev.2 for official December 20 Nightly `c666da0ce8ba97d5542e9d321d40f9df10455e29` (Minecraft 26.3, Mod API 0.2, mixins `4b21053b491513f3991272cca1898e39889de06c`). The official latest launcher is 0.2.111. The previous signed-list blocker ([upstream #25626](https://github.com/horizon-rust/horizon/issues/25626)) is resolved; the exact package has now passed hosted Linux native server/client gameplay using signed launcher 0.2.111. Earlier 0.2.110 evidence remains historical.

**Unreleased Linux gameplay evidence (December 22):** [test commit `5099bb6481c0eb906b6f79f4bc9908e034aace65`](https://github.com/allenplay7/iron-furnaces-horizon/commit/5099bb6481c0eb906b6f79f4bc9908e034aace65), [successful dedicated/client gameplay job](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50948451538/job/157281640240), [tested package](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50948451538/artifacts/17501514417), SHA-256 `e3417f1d9eb1570b53e22ee170b2466a74bee36a132cc5154754accd2a508a04` (CI checked; not independently rehashed here). Singleton Auto Split preserves its occupied lane, produces exactly one output for 4,000 FE, and creates no duplicate over 20 further ticks. Existing simultaneous-completion, dedicated restart and rendered multiplayer regressions also passed. [Source CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50948451495) passed the three adapter configurations (38/39/38 executions), but remains red at the unsupported direct `cargo horizon-mod build` mixin gate; this is separate from launcher native compilation.

**Latest launcher validation (December 22):** [test commit `07523cddf92eb25add548f1c76471af459f3ccd1`](https://github.com/allenplay7/iron-furnaces-horizon/commit/07523cddf92eb25add548f1c76471af459f3ccd1), [successful hosted gameplay job](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50976167992/job/157373080367), [gameplay-tested package](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50976167992/artifacts/17513191995) and [evidence](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50976167992/artifacts/17512872738). The previously failed two-offline-client recipe-award reconnect and contested-output fixture passed on this attempt without changing gameplay assertions. The original reconnect failure's cause is still unconfirmed. Package SHA-256 remains `e3417f1d9eb1570b53e22ee170b2466a74bee36a132cc5154754accd2a508a04` (CI checked). [Source CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50976168012) remains red at the direct-native gate.

Hosted Linux rendered JEI smelting, blasting and smoking lookup/transfer (including rejection for blasting and smoking) passed in [job 157504109381](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/51016080459/job/157504109381) at Foundry source `a9a18472521319023e7cac3ac343549c0aac9fa0`; [separate compatibility evidence](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/51016080459/artifacts/17529477469). This uses disposable, retargeted and instrumented Hippeds JEI 0.10.12 source `4b0f4bb48744a7b2d01286e5781efd938858490d` on the exact SDK above, not the upstream published JEI binary. Windows gameplay for this exact package, published JEI binary compatibility, AE2 pattern completion and independent QA review remain unverified. The trusted Windows branch allowlist is unchanged. No new prerelease or merge is claimed. The existing 0.3.4 release instructions below remain historical exact-build instructions.

## Foundry 0.3.4 release status (17 December 2026)

Foundry 0.3.4 is a **published experimental prerelease**, not a stable or full-parity release. It targets Minecraft 26.3, Mod API 0.2, official December 13 Nightly [SDK `7ec3f5b46c2cd06bff377e8080bffef3e7edff19`](https://github.com/horizon-rust/horizon/releases/tag/sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19), mixins `e59da9094f0c2fdda6c627fe9eff22dec6a906f0`, and [launcher 0.2.110](https://github.com/horizon-rust/horizon/releases/tag/launcher%400.2.110). The [retarget draft #9](https://github.com/allenplay7/iron-furnaces-horizon/pull/9) and [follow-up draft #10](https://github.com/allenplay7/iron-furnaces-horizon/pull/10) remain unmerged. The earlier launcher 0.2.109 `calls` incompatibility is resolved.

Exact tested source: [`995647e75309a120018efa79efe939460aa51c56`](https://github.com/allenplay7/iron-furnaces-horizon/commit/995647e75309a120018efa79efe939460aa51c56). The [gameplay-tested candidate archive](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49442189618/artifacts/16835057227) is `ironfurnaces_foundry-0.3.4.hmod`, SHA-256 `93f2a1abbf2695c84f9ddd043efd0ba15fd0bb7967b7398112502c8895d4a85c`. The [published release asset](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) has the same digest, confirmed by the [release publishing job](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49668889192/job/152987376959).

| Verification | Status |
| --- | --- |
| [Source and SDK packaging CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49442189619) | Passed (not gameplay) |
| [Hosted Linux dedicated gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49442189618/job/152194170375) | Passed: 53 named furnace scenarios plus separate factory chunk regression; native client connection and rendered offline peer menu also passed |
| [Rendered JEI integration](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49442189618/artifacts/16833953320) | Passed: 24/23/23 named smelting/blasting/smoking checks, including all tier catalysts, both augment catalysts, empty-lane maximum transfer, component-aware rejection and duplicate prevention. Uses isolated retargeted Hippeds JEI source `4b0f4bb48744a7b2d01286e5781efd938858490d`, not the published JEI archive |
| [Flowberry Windows validation](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49730437734/job/153195005784) | 21 actual integrated gameplay regressions and offscreen rendered furnace menu passed at test commit `997cb424e3509ae8b2f379c8fbcf6fb4d90e62a2`; exact published package hash matched. Overall job failed only at Windows dedicated-server export; subsequent loopback/dedicated tests skipped. |
| [Expanded Windows matrix](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49738338173/job/153220752633) | All 29 cases passed at `38d1069331ba310491a052c077192ee5965c30cb`. The job failed at Windows dedicated export after gameplay passed. [Linux gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49738338173/job/153220752085) and [source CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49738337978) passed on that commit. |
| [Official registry update #2514](https://github.com/horizon-rust/horizon-mods/pull/2514) | Merged and published with matching SHA-256. Isolated launcher 0.2.110 installed the exact GitHub archive. The signed listing still showed 0.3.3 in the tested homes. See [Horizon #25056](https://github.com/horizon-rust/horizon/issues/25056). |
| [Windows client checks](https://github.com/allenplay7/iron-furnaces-horizon/pull/14) | 16 survival upgrade routes. Retargeted JEI passed in three cooking modes. Two returning offline players contested one output on Linux under WSL2. |
| [AE2 power](https://github.com/allenplay7/iron-furnaces-horizon/pull/13) and [manual storage](https://github.com/allenplay7/iron-furnaces-horizon/pull/14) | Energy passed on 0.8.0 and 0.8.2-preview.6. The preview also persisted and returned one ingot via a real ME terminal. Pattern execution remains open. |
| [Migration](https://github.com/allenplay7/iron-furnaces-horizon/pull/11) | Generated 0.3.3 save copied while stopped. Four 0.3.4 restarts passed. No personal saves were used. |
| Outstanding | Released JEI binary, automated ME jobs, signed-in independent hosts, 0.3.2 migration, graphical launcher Play and Windows dedicated export. |

See the [behavior matrix](docs/FOUNDRY-PARITY.md) and [per-item, recipe and configuration audit](docs/FOUNDRY-CONTENT.md).

The [master checklist #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6#issuecomment-7722750235) records independent archive and receipt checksum verification. The [alternate WASM JEI 0.4.8 audit](https://github.com/allenplay7/iron-furnaces-horizon/issues/6#issuecomment-7724027644) is source-only: its exact SDK pin does not provide Foundry's custom-machine integration. Do not install 0.3.3 on the December 13 Nightly or treat 0.3.4 as a fully validated build. Windows dedicated export remains blocked by missing official signed SDK slices; [upstream PR #22042](https://github.com/horizon-rust/horizon/pull/22042) is still open.

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **Foundry 0.3.5-dev.5 — local test** | Nightly `c666da0ce8ba97d5542e9d321d40f9df10455e29` (Minecraft 26.3, API 0.2, launcher 0.2.111) | `ironfurnaces_foundry-0.3.5-dev.5.hmod` | [Local build and checks](docs/FOUNDRY-DEV5.md) |
| **Foundry 0.3.4 — experimental, fresh worlds only** | Nightly `7ec3f5b46c2cd06bff377e8080bffef3e7edff19` (Minecraft 26.3, API 0.2, launcher 0.2.110) | `ironfurnaces_foundry-0.3.4.hmod` | [GitHub prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) |
| **Foundry 0.3.3 — experimental, fresh worlds only** | Nightly `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` (Minecraft 26.3, API 0.2) | `ironfurnaces_foundry-0.3.3.hmod` | [GitHub prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) |
| **0.3.2 — unified Mod API 0.2** | Nightly pinned to `0b14f8acfd97fa2c750e42795249dcc981178ca4` (Minecraft 26.3) | single `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |
| **0.2.0 — legacy API** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.2.0) |
| **0.3.1 — registry-compatible** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.1) |

## Install

### Local Foundry 0.3.5-dev.5

1. Select the December 20 Nightly listed above in a separate instance. If building the archive from this checkout, run `python tools/package_v3.py` and use the file in `dist`.
2. Put only this Foundry version in the instance's `horizon-native-mods` folder. Leave other Iron Furnaces ports disabled. Enable Foundry and build native mods in the launcher.
3. Start with a fresh world. Keep older worlds backed up. The [migration report](docs/FOUNDRY-DEV5.md#legacy-032-project-id-rehearsal) explains the extra risk for 0.3.2 saves.

### Foundry 0.3.4 experimental prerelease

1. Select the exact December 13 Nightly and launcher 0.2.110.
2. Install `ironfurnaces_foundry-0.3.4.hmod` through the launcher Mods page; verify SHA-256 `93f2a1abbf2695c84f9ddd043efd0ba15fd0bb7967b7398112502c8895d4a85c` if downloading manually.
3. Allow native compilation and use a fresh disposable world first. If the catalog lists only 0.3.3, use the exact GitHub release above. Do not disable launcher verification.
4. Keep only one Iron Furnaces port in the instance. Foundry uses project ID `ironfurnaces_foundry`, content namespace `ironfurnaces:` and configuration file `ironfurnaces_foundry.json`.

The [official registry entry](https://github.com/horizon-rust/horizon-mods/blob/main/mods/ironfurnaces_foundry.toml) retains both Foundry versions. For a 0.3.3 upgrade test, stop the game and server completely, back up the instance and configuration, and open only a separate copy. Keep the matching old launcher, SDK and package for rollback. Compare inventories, side settings, progress and FE before continuing. Never open the upgraded copy with the old runtime. Restore the untouched backup if necessary. The 0.3.2 project ID was ironfurnaces. Its namespace matches but project data and configuration may differ. Keep those worlds separate.

### Foundry 0.3.3 experimental prerelease

1. Create a fresh instance with the exact November 22 Nightly above (launcher 0.2.109 was used for the native build).
2. Download `ironfurnaces_foundry-0.3.3.hmod` and check SHA-256 `b396d519fbdb179133b48d03af39038ffae31bb91588469bae9327ac75719ad0`.
3. Install using the launcher Mods page and allow native compilation. Use a fresh world; migration from previous ports and versions is unverified.
4. Do not install another Iron Furnaces port alongside Foundry. The project ID is `ironfurnaces_foundry`, but both use `ironfurnaces:` content names. The server settings file is `ironfurnaces_foundry.json`.

The [official registry submission](https://github.com/horizon-rust/horizon-mods/pull/2057) was squash-merged on 13 December 2026 after maintainer review. See the [registry entry](https://github.com/horizon-rust/horizon-mods/blob/main/mods/ironfurnaces_foundry.toml). Registry acceptance is not a guarantee of full gameplay parity.

### 0.3.2 unified package

1. Select the exact compatible Horizon Nightly in the launcher.
2. Download `ironfurnaces-0.3.2.hmod` from its release page and install it using the launcher Mods page.
3. Enable the mod and allow the launcher to compile native code locally. No separate `.hnmod` is needed.
4. Test in a disposable world before migrating existing saves.

### 0.2.0 legacy API

1. Create a separate instance using the required November 13 Nightly.
2. Put `ironfurnaces-0.2.0.hmod` in `horizon-mods`.
3. Put `ironfurnaces-0.2.0.hnmod` in `horizon-native-mods`.
4. Enable both parts, build the native mods, and launch a disposable test world.

See [legacy instructions](LEGACY-0.2.md) for details.

### 0.3.1 registry-compatible

1. Create a separate instance using the required November 13 Nightly.
2. Put `ironfurnaces-0.3.1.hmod` in `horizon-mods`.
3. Put `ironfurnaces-0.3.1.hnmod` in `horizon-native-mods`.
4. Enable both parts, build the native mods, and test a disposable world first.

Back up worlds before migrating. Remove or disable the 0.2.0 pair in a 0.3.1 instance.

## Features

Thirteen furnace tiers, electric factories, generators, wireless heating, upgrades, augments, per-side automation, redstone controls, settings copying, seasonal skins and Rainbow Coal.

Factories and wireless transmitters accept energy through Horizon's shared `ENERGY` capability. Generators provide energy through the same API. Interoperability with other Horizon native mods using that API is possible but has not been tested with specific third-party mods; Forge Energy compatibility is not guaranteed.

Optional Silver and Allthemodium recipes require mods that provide those materials and tags.

## Validation and limits

- [0.3.1 validation](VALIDATION-0.3.md)
- [0.2.0 validation](VALIDATION.md)

Foundry 0.3.3 source is pinned to [`a4f7f64`](https://github.com/allenplay7/iron-furnaces-horizon/tree/a4f7f64fb1fb83bf5651259679ccc3cd2f361621). The [SDK package check](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49087182816), [exact archive Windows headless integrated and Linux dedicated gameplay steps](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088004327), [one offline Linux loopback client](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088412901), [two simultaneous offline Linux clients](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49095507799/job/151021486975) (distinct iron/gold hotbar synchronization, server-command transfer and no additional output over 320 ticks per recipe), and [published download checksum recheck](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088797060) provide separate evidence. The initial verification workflow was not entirely green: Windows dedicated SDK assets are absent and the initial Linux loopback fixture failed before its correction. A [rendered Linux client menu regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49106124516/job/151055022265) also passed player slot-click ingredient/fuel transfer and output extraction with a simultaneous offline peer and no duplicate output over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49106124516/artifacts/16672364014)). The initial menu snapshot was generic, and the client logged an unsupported GUI atlas source; this is not pixel-level visual verification. A [rendered JEI integration regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49130653543/job/151132698367) on the same SDK passed raw-iron recipe lookup, actual ingredient transfer via JEI's recipe-ID route, fuel insertion, ingot extraction, peer isolation and no duplication over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49130653543/artifacts/16683058936)). Smelting, blasting and smoking categories registered 73, 25 and 9 recipe entries respectively. This used an isolated, retargeted and instrumented Hippeds JEI 0.10.12 source build (`4b0f4bb48744a7b2d01286e5781efd938858490d`), not the published JEI package; the observer records hitboxes, not transfer logic. A [follow-up rendered JEI test](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49137047451/job/151153116349) also passed atomic rejection of a full incompatible raw-gold input: the actor and peer inventories and furnace slots remained unchanged for 42 server ticks; the same request succeeded after the lane was cleared, with no duplicate output over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49137047451/artifacts/16686151354)). The [blasting and smoking follow-up](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49143384495/job/151173265014) also passed actual JEI raw iron → iron ingot and beef → cooked beef transfers, incompatible-input conservation (47 and 44 server ticks), peer isolation and no extra output over 320 ticks per recipe ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49143384495/artifacts/16688284265)). The [maximum-quantity JEI follow-up](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49155915499/job/151213284943) passed actual shift-click transfers for smelting, blasting and smoking: the furnace input filled from 60 to 64, the actor retained three of seven ingredients, and the peer retained all four; a second request at capacity preserved both inventories for 41 server ticks in each mode ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49155915499/artifacts/16693863792)). The [component-aware maximum transfer regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49162252510/job/151233634391) passed in all three modes: an input with custom stack cap 16 filled from 13 to 16 using only matching actor stacks; the cap-32 variant and peer inventory remained intact. Full-lane retries preserved components and exact counts for 48/48/50 server ticks (smelting/blasting/smoking) ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49162252510/artifacts/16697120806)). The [unmatched-component regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49169092138/job/151255433502) also passed in all three modes: the actor held only three cap-32 ingredients, the peer held four cap-16 ingredients, and the furnace's cap-16 input remained at 13/16 for 51/49/52 server ticks respectively (smelting/blasting/smoking). Subsequent valid transfer and exactly one extracted result passed ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49169092138/artifacts/16700015246)). The [rendered iron furnace catalyst test](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49175208401/job/151275006097) passed in all three offline loopback worlds: right-clicking the Iron Furnace item exposed every recipe in the three machine categories (73 smelting, 25 blasting, 9 smoking), with the subsequent transfer and no-duplicate checks still passing ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49175208401/artifacts/16702465888)). The [expanded catalyst regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49181337441/job/151294699008) passed all 13 furnace tier catalyst lookups (three complete categories each) and blasting/smoking augment catalyst lookups in the rendered smelting world, followed by the existing three-mode transfer and output conservation checks ([CI evidence](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49181337441/artifacts/16704163896)). The [empty-input missing-source regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49187889404/job/151315823518) passed both ordinary and maximum requests in all three cooking modes: no actor ingredients were available, the unrelated actor stack and matching peer stack were preserved, and the furnace remained empty for 47–49 server ticks per request. Subsequent valid transfer and 320-tick duplicate prevention passed ([independently verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49187889404/artifacts/16707790480)). This remains the instrumented retargeted JEI source build on hosted Linux, not the published JEI archive. Graphical launcher Play, authenticated multiplayer, original-save migration, published JEI package compatibility, AE2 and full parity remain unverified.

Historical releases were validated within their documented scope. [PR #5](https://github.com/allenplay7/iron-furnaces-horizon/pull/5) and [issue #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) track development-only dedicated server tests on SDK `f1bb66f353cf67f2aa4665293fc75c8d91186fc7`. The [local dev.5 results](docs/FOUNDRY-DEV5.md) cover specific adapted JEI and AE2 builds. Published partner compatibility and independent multiplayer remain open.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

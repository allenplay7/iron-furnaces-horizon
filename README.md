# Iron Furnaces for Horizon

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Development and completion tracker

See [the master completion checklist (#6)](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) for feature parity, integration tests and upcoming releases. The current experimental [Foundry Edition 0.3.4 prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) is published separately from the original development candidate. [Parity PRs](https://github.com/allenplay7/iron-furnaces-horizon/pulls) remain drafts; their changes are not all released. Do not assume compatibility with a moving Nightly channel.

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

## Unreleased recipe-award fix (17 December 2026 UTC)

[Draft PR #16](https://github.com/allenplay7/iron-furnaces-horizon/pull/16) corrects recipe ownership when a player disconnects immediately after extracting furnace output. This correction is **not included in the published 0.3.4 package**. The development package `0.3.5-dev.1` targets the same SDK and launcher as 0.3.4; SHA-256 `4773aeb44981dfb6e6c5290c2d657edcda3ac474f3ba0bf7a4e541ce47d6713a`.

- [Flowberry Windows integrated gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50107270357/job/154494519999) passed on `38d595bc555161c293931ee196177bcc2c40df60`; the package was independently rehashed. This does not establish Windows JEI or dedicated multiplayer support.
- [Expanded Linux dedicated gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50132058938/job/154581750982) and [separate source CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50132059066) passed on test-only commit `5784d514d575334de8661e175d5d3e5060830990`. Two rendered offline clients verified recipient-only recipe ownership, pending XP-bank settlement after logout, cleared extraction markers and no recurrence after 320 ticks. Exact spawned XP-orb counts were not measured. Retargeted native JEI smelting, blasting and smoking lookup and transfer also passed.
- [Latest Windows attempt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/50132058938/job/154581749288) stopped before checkout because scratch had 12.2 GiB free versus the existing 15 GiB minimum. No new Windows gameplay result. See [checklist evidence](https://github.com/allenplay7/iron-furnaces-horizon/issues/6#issuecomment-7818970073).

Actual AE2 pattern execution and exactly-once job completion, unmodified native JEI, authenticated independent-host multiplayer, independent static review and release-specific installation remain outstanding. Do not treat the development artifact as a released build.

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **Foundry 0.3.4 — experimental, fresh worlds only** | Nightly `7ec3f5b46c2cd06bff377e8080bffef3e7edff19` (Minecraft 26.3, API 0.2, launcher 0.2.110) | `ironfurnaces_foundry-0.3.4.hmod` | [GitHub prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) |
| **Foundry 0.3.3 — experimental, fresh worlds only** | Nightly `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` (Minecraft 26.3, API 0.2) | `ironfurnaces_foundry-0.3.3.hmod` | [GitHub prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) |
| **0.3.2 — unified Mod API 0.2** | Nightly pinned to `0b14f8acfd97fa2c750e42795249dcc981178ca4` (Minecraft 26.3) | single `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |
| **0.2.0 — legacy API** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.2.0) |
| **0.3.1 — registry-compatible** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.1) |

## Install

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

Factories and wireless transmitters accept energy through Horizon's shared `ENERGY` capability. Generators provide energy through the same API. The [development AE2 power tests](https://github.com/allenplay7/iron-furnaces-horizon/pull/13) demonstrate actual energy interoperability with AE2 0.8.0 and 0.8.2-preview.6; [manual ME terminal storage](https://github.com/allenplay7/iron-furnaces-horizon/pull/14) passed with the preview. These are scoped development results, not validation of every published package or automated pattern execution. Forge Energy compatibility is not guaranteed.

Optional Silver and Allthemodium recipes require mods that provide those materials and tags.

## Validation and limits

- [0.3.1 validation](VALIDATION-0.3.md)
- [0.2.0 validation](VALIDATION.md)

Foundry 0.3.3 source is pinned to [`a4f7f64`](https://github.com/allenplay7/iron-furnaces-horizon/tree/a4f7f64fb1fb83bf5651259679ccc3cd2f361621). The [SDK package check](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49087182816), [exact archive Windows headless integrated and Linux dedicated gameplay steps](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088004327), [one offline Linux loopback client](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088412901), [two simultaneous offline Linux clients](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49095507799/job/151021486975) (distinct iron/gold hotbar synchronization, server-command transfer and no additional output over 320 ticks per recipe), and [published download checksum recheck](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49088797060) provide separate evidence. The initial verification workflow was not entirely green: Windows dedicated SDK assets are absent and the initial Linux loopback fixture failed before its correction. A [rendered Linux client menu regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49106124516/job/151055022265) also passed player slot-click ingredient/fuel transfer and output extraction with a simultaneous offline peer and no duplicate output over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49106124516/artifacts/16672364014)). The initial menu snapshot was generic, and the client logged an unsupported GUI atlas source; this is not pixel-level visual verification. A [rendered JEI integration regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49130653543/job/151132698367) on the same SDK passed raw-iron recipe lookup, actual ingredient transfer via JEI's recipe-ID route, fuel insertion, ingot extraction, peer isolation and no duplication over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49130653543/artifacts/16683058936)). Smelting, blasting and smoking categories registered 73, 25 and 9 recipe entries respectively. This used an isolated, retargeted and instrumented Hippeds JEI 0.10.12 source build (`4b0f4bb48744a7b2d01286e5781efd938858490d`), not the published JEI package; the observer records hitboxes, not transfer logic. A [follow-up rendered JEI test](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49137047451/job/151153116349) also passed atomic rejection of a full incompatible raw-gold input: the actor and peer inventories and furnace slots remained unchanged for 42 server ticks; the same request succeeded after the lane was cleared, with no duplicate output over 320 ticks ([receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49137047451/artifacts/16686151354)). The [blasting and smoking follow-up](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49143384495/job/151173265014) also passed actual JEI raw iron → iron ingot and beef → cooked beef transfers, incompatible-input conservation (47 and 44 server ticks), peer isolation and no extra output over 320 ticks per recipe ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49143384495/artifacts/16688284265)). The [maximum-quantity JEI follow-up](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49155915499/job/151213284943) passed actual shift-click transfers for smelting, blasting and smoking: the furnace input filled from 60 to 64, the actor retained three of seven ingredients, and the peer retained all four; a second request at capacity preserved both inventories for 41 server ticks in each mode ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49155915499/artifacts/16693863792)). The [component-aware maximum transfer regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49162252510/job/151233634391) passed in all three modes: an input with custom stack cap 16 filled from 13 to 16 using only matching actor stacks; the cap-32 variant and peer inventory remained intact. Full-lane retries preserved components and exact counts for 48/48/50 server ticks (smelting/blasting/smoking) ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49162252510/artifacts/16697120806)). The [unmatched-component regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49169092138/job/151255433502) also passed in all three modes: the actor held only three cap-32 ingredients, the peer held four cap-16 ingredients, and the furnace's cap-16 input remained at 13/16 for 51/49/52 server ticks respectively (smelting/blasting/smoking). Subsequent valid transfer and exactly one extracted result passed ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49169092138/artifacts/16700015246)). The [rendered iron furnace catalyst test](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49175208401/job/151275006097) passed in all three offline loopback worlds: right-clicking the Iron Furnace item exposed every recipe in the three machine categories (73 smelting, 25 blasting, 9 smoking), with the subsequent transfer and no-duplicate checks still passing ([verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49175208401/artifacts/16702465888)). The [expanded catalyst regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49181337441/job/151294699008) passed all 13 furnace tier catalyst lookups (three complete categories each) and blasting/smoking augment catalyst lookups in the rendered smelting world, followed by the existing three-mode transfer and output conservation checks ([CI evidence](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49181337441/artifacts/16704163896)). The [empty-input missing-source regression](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49187889404/job/151315823518) passed both ordinary and maximum requests in all three cooking modes: no actor ingredients were available, the unrelated actor stack and matching peer stack were preserved, and the furnace remained empty for 47–49 server ticks per request. Subsequent valid transfer and 320-tick duplicate prevention passed ([independently verified receipt](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49187889404/artifacts/16707790480)). This remains the instrumented retargeted JEI source build on hosted Linux, not the published JEI archive. Graphical launcher Play, authenticated multiplayer, original-save migration, published JEI package compatibility, AE2 and full parity remain unverified.

Historical releases were validated within their documented scope. Development-only dedicated-server test evidence on SDK `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` is tracked in [PR #5](https://github.com/allenplay7/iron-furnaces-horizon/pull/5) and [issue #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6); it does not retroactively validate published packages. Further JEI coverage, actual AE2 integration and independent multiplayer remain outstanding.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

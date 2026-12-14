# Iron Furnaces for Horizon

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Development and completion tracker

See [the master completion checklist (#6)](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) for feature parity, integration tests and upcoming releases. The experimental [Foundry Edition 0.3.3 prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) is published separately from the original development candidate. [Parity PRs](https://github.com/allenplay7/iron-furnaces-horizon/pulls) remain drafts; their changes are not all released. Do not assume compatibility with a moving Nightly channel.

## Foundry 0.3.4 development status (14 December 2026)

The December 13 official Nightly targets SDK [`7ec3f5b46c2cd06bff377e8080bffef3e7edff19`](https://github.com/horizon-rust/horizon/releases/tag/sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19), Minecraft 26.3 and Mod API 0.2. [Draft PR #9](https://github.com/allenplay7/iron-furnaces-horizon/pull/9) retargets Foundry to that SDK. It is **not a published release**.

- [Source and SDK packaging checks](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49201891099) passed. This is not gameplay evidence.
- [Windows client build](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49231098396/job/151454994194) and [Linux dedicated build](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49231098396/job/151454994699) at `63c95a45f9d88aebbc9edded988c0f00669f305d` failed before gameplay: launcher 0.2.109 rejects the new SDK asset kind `calls`. [Upstream issue #23622](https://github.com/horizon-rust/horizon/issues/23622#issuecomment-7699230273) confirms the fix is in current source, but a compatible official launcher is not yet published as of this check.
- The latest empty-lane maximum JEI transfer fixture on 0.3.3 ([test commit](https://github.com/allenplay7/iron-furnaces-horizon/commit/7b4e8383f161115333bd5fd0147248e247d50592)) is still unverified: [its run](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49194518658/job/151337218978) failed during Nightly preparation after the channel advanced. Earlier passed JEI receipts below apply only to the previous exact SDK.
- Do not install 0.3.3 on the December 13 Nightly or treat 0.3.4 packaging as a release recommendation. A compatible signed launcher, exact-package gameplay and a verified release digest are still required.

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **Foundry 0.3.3 — experimental, fresh worlds only** | Nightly `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` (Minecraft 26.3, API 0.2) | `ironfurnaces_foundry-0.3.3.hmod` | [GitHub prerelease](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) |
| **0.3.2 — unified Mod API 0.2** | Nightly pinned to `0b14f8acfd97fa2c750e42795249dcc981178ca4` (Minecraft 26.3) | single `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |
| **0.2.0 — legacy API** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.2.0) |
| **0.3.1 — registry-compatible** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.1) |

## Install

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

Historical releases were validated within their documented scope. Development-only dedicated-server test evidence on SDK `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` is tracked in [PR #5](https://github.com/allenplay7/iron-furnaces-horizon/pull/5) and [issue #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6); it does not retroactively validate published packages. Further JEI coverage, actual AE2 integration and independent multiplayer remain outstanding.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

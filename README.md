# Iron Furnaces for Horizon

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **0.2.0 — legacy API** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.2.0) |
| **0.3.1 — registry-compatible** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.1) |
| **0.3.2 — unified native package** | Nightly 2026-11-18, commit `0b14f8acfd97fa2c750e42795249dcc981178ca4`, Mod API 0.2 | One `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |

## Foundry releases and current candidate

[Foundry 0.3.3](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.3) is a published prerelease for the November 22 Nightly, `f1bb66f353cf67f2aa4665293fc75c8d91186fc7`. It is not compatible with a different native SDK by assumption.

The in-development **Foundry 0.3.4** targets Minecraft **26.3**, Horizon Mod API **0.2**, and the December 13 Nightly [SDK `7ec3f5b`](https://github.com/horizon-rust/horizon/releases/tag/sdk-7ec3f5b46c2cd06bff377e8080bffef3e7edff19). Packaging, native builds and gameplay on this new pin are pending. Launcher 0.2.109 is the test target. Do not install a candidate in a real save.

The GitHub workflow tests the adapter against the exact Horizon source and checks
the official SDK package. The earlier gameplay results do not validate this
candidate. Before release, test that same package and digest in the matching
launcher-built game using the [in-game regression suite](VALIDATION-0.3.md#reproduce),
including the dedicated server and a separate client.

## Install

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

## Optional JEI integration

With [Hippeds JEI](https://github.com/HippedPainter68/hippeds-jei) 0.10.12
or a compatible 0.10.x build, look up Iron Furnaces smelting, blasting and
smoking through their furnace and augment catalysts. The `+` button moves an
ingredient from your inventory into the open furnace or an active factory lane.
Shift-click fills one eligible input lane with matching items, respecting the
stack limit. Transfer does not change the machine's augment, clear an occupied
input, or load fuel.

The combined native build must compile both mods against the same Horizon SDK.
JEI's current public categories require item results, so generator fuel-to-FE
categories are not included. The older JEI `jei` port is not the same API.

See the [integration parity audit](docs/INTEGRATION-PARITY.md) for ME setup, known gaps and the multiplayer test checklist.

## Validation and limits

- [0.3.1 validation](VALIDATION-0.3.md)
- [0.2.0 validation](VALIDATION.md)

Foundry 0.3.3 has separate Windows headless integrated and hosted Linux dedicated/offline loopback gameplay evidence; rendered JEI checks used a retargeted source build. These results do not establish 0.3.4 compatibility. See [master checklist #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) for exact receipts and remaining gaps, including graphical Windows play, authenticated multiplayer, AE2 and original-save migration.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

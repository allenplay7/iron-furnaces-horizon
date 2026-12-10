# Iron Furnaces for Horizon

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **0.2.0 — legacy API** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.2.0) |
| **0.3.1 — registry-compatible** | Nightly 2026-11-13, commit `9f42064c11efe7ef3e5ed2baad7ddc2a3b36eea0` | `.hmod` + `.hnmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.1) |
| **0.3.2 — unified native package** | Nightly 2026-11-18, commit `0b14f8acfd97fa2c750e42795249dcc981178ca4`, Mod API 0.2 | One `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |

## November 22 Nightly candidate

The in-development **0.3.3** targets Minecraft **26.3**, Horizon Mod API
**0.2** and the published [Horizon SDK `f1bb66f`](https://github.com/horizon-rust/horizon/releases/tag/sdk-f1bb66f353cf67f2aa4665293fc75c8d91186fc7).
The newer launcher does not change the game/SDK pin. The candidate is one native
source `.hmod` and replaces both split packages in a test instance.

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

## Optional JEI integration (0.3.3 candidate)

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

The validated scope is Windows integrated-server play on the pinned Horizon builds. Dedicated servers, independent multiplayer, other operating systems and interoperability with other native mods remain unvalidated.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

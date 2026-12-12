# Iron Furnaces for Horizon

An unofficial Rust port of [Astryxion's Iron Furnaces](https://github.com/astryxion/Iron-Furnaces) for Horizon. It keeps the original textures, progression and credits. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [MODIFICATIONS.md](MODIFICATIONS.md).

## Development and completion tracker

See [the master completion checklist (#6)](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) for feature parity, integration tests and upcoming releases. The 0.3.3 development candidate and [draft PRs](https://github.com/allenplay7/iron-furnaces-horizon/pulls) are not published releases. Do not assume compatibility with a moving Nightly channel.

## Choose your version

Use the version that matches your Horizon installation. Do not install both versions in the same instance.

| Version | Horizon requirement | Files | Download |
| --- | --- | --- | --- |
| **0.3.2 — unified Mod API 0.2** | Nightly pinned to `0b14f8acfd97fa2c750e42795249dcc981178ca4` (Minecraft 26.3) | single `.hmod` | [GitHub release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) |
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

Historical releases were validated within their documented scope. Development-only dedicated-server test evidence on SDK `f1bb66f353cf67f2aa4665293fc75c8d91186fc7` is tracked in [PR #5](https://github.com/allenplay7/iron-furnaces-horizon/pull/5) and [issue #6](https://github.com/allenplay7/iron-furnaces-horizon/issues/6); it does not retroactively validate published packages. Actual JEI and AE2 integration and independent multiplayer remain outstanding.

## License

Distributed under Apache-2.0. Original Iron Furnaces credits and notices are retained. This is an unofficial port with no endorsement claimed by Astryxion, Horizon, Mojang or Microsoft.

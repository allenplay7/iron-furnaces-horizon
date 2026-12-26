# Iron Furnaces Foundry 0.3.5-dev.10

Offline preview for Minecraft 26.3 on Horizon Nightly 2026-12-20.

## Lighting

All 13 furnace tiers follow the Fabric 26.3 registration rule. A burning furnace emits block light level 14 by default. A cold one emits zero. The server controls light independently of the visible flames, so players can still tell which machines are active.

In `config/ironfurnaces_foundry.json`, change just the existing `misc.lightupdates` value. The original setting has an inverted meaning. Its default `false` enables light. Set it to `true` to suppress light. A world-specific file in `serverconfig` takes precedence. Both clients in the local multiplayer test followed the server setting without editing client files.

Earlier builds used the vanilla template's level 13. Horizon saves the actual light values in each chunk. The missing `light_mode` field on older saves defaults to `legacy`. The first server tick changes that state to `normal` or `off`. This transition gives the engine a real change in emission to process. A paused save can still show the old value before the first tick.

## Try the preview

1. Prepare a separate Horizon instance for Minecraft 26.3 on Nightly `c666da0`. Put only `ironfurnaces_foundry-0.3.5-dev.10.hmod` in its `horizon-native-mods` folder.
2. Enable Foundry and build the native mods in the launcher. Use packages you trust because native code runs with your account's permissions.
3. Start a generated world, or copy a stopped dev.9 save into this instance. Keep the original untouched. On the copy, check that **Changed mods** lists only Foundry moving from dev.9 to dev.10. Choose **Back Up and Open**. If blocks are missing or the changes differ, leave it closed. The older 0.3.2 port uses a different ID and needs a separate migration.

## Offline verification

| Check | Result |
| --- | --- |
| Windows and Linux lighting | The hot furnace and the next two air blocks measured 14, 13, 12. Disabling emission gave 0, 0, 0 through restart while cooking continued. Re-enabling it restored all three readings. |
| Generated wall | All 13 tiers in three skins emitted 14. The three Crystal Furnaces retained water. At tick 57 the world was saved. All 39 ingots were present at tick 180 and the count stayed at 39 through tick 500. |
| Migration on both platforms | The dev.9 wall contained 13 distinct tiers and a waterlogged Christmas Crystal Furnace at cooking tick 17. On a copy, the first tick corrected the old light, the ingot appeared at tick 40 and only one remained after another restart and 320 ticks. Each original stayed byte-identical and each backup ZIP passed its integrity check. |
| Local dedicated server | Both offline clients observed the same changes to lighting while the recipe produced one ingot. The 15 menu and factory checks, nine Rainbow ownership checks and unloaded factory test passed. |
| Gameplay | Tested all tier timings, fuel economy, augments, upgrades, hoppers, blocked output and batch capacity. |

## Build verification

| Item | Value |
| --- | --- |
| Horizon commit | `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Package SHA-256 | `4afaa6a617f84daca393276f3db3bc508994d3dffdd5a0d39d247c78cb29e4b0` |
| Launcher source digest | `d3ae13497d63c364698c06cb61abfc310512857bbaadeb6dbeb4942881687819` |

The Windows client (`native-c666da0-b6c7a57fce51`), Linux client (`native-c666da0-c9b83f48df18`) and Linux dedicated server used the same package. Of 584 entries, 18 changed from dev.9. These were the 13 furnace definitions, server tick logic, three version files and modification notice. The 31 source tests and 11 SDK hook checks passed. Use the launcher to compile native mixins. The direct Cargo build still declines them, and the diagnostic archive passes its registry check.

To reproduce the checks, run the commands below from this checkout with the matching launcher builds and fresh run directories.

```text
python tools/package_v3.py
python tools/check_ui_delta.py --light DEV9_ARCHIVE DEV10_ARCHIVE
python tools/test_furnace_light.py --game CLIENT10 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV10 --run-dir NEW_RUN
python tools/test_wet_wall.py --game CLIENT10 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV10 --windowed --offscreen --run-dir NEW_WALL
python tools/test_light_migration.py --old-client CLIENT9 --new-client CLIENT10 --old-package DEV9_ARCHIVE --new-package DEV10_ARCHIVE --ctl CONTROL --resources RESOURCES --run-dir NEW_MIGRATION
```

## Scope

These tests used disposable worlds and offline players on one computer. They do not establish compatibility with every player save or authenticated multiplayer across computers. Earlier integration results apply to the builds named in their reports. The [release checklist](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) still tracks partner versions, legacy support, the Windows server SDK, hosted checks, review and publication. No upload, release or remote workflow was triggered.

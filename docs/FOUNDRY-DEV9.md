# Iron Furnaces Foundry 0.3.5-dev.9

Local preview for Minecraft 26.3 on Horizon Nightly 2026-12-20. The tests use generated worlds and offline players.

## What changed

A Rainbow generator can keep distant chunks loaded while its owner is online. Dev.8 remembered furnace locations even after the furnace was removed or assigned to a different player. The server could then keep simulating an empty chunk after saving and restarting. This was invisible from the local player's view.

Dev.9 checks each online owner's recorded furnace locations every 20 game ticks. It removes a location when the loaded block is no longer a furnace or its recorded owner has changed. An unloaded location or an unavailable block entity stays on the list. The check preserves other dimensions and unrelated player data. A chunk stays loaded for the owner while another tracked furnace in that chunk still needs it.

The [Fabric 26.3 reference](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/tileentity/furnaces/BlockIronFurnaceTileBase.java) removes the location during block removal. The Horizon implementation reconciles the list after ticks so it can also repair old records and owner transfers. Actual chunk eviction may take longer, and players or other independent loading tickets can keep an area loaded.

## Installation

1. Use Horizon Nightly `c666da0` with prepared Minecraft 26.3 resources in a separate instance. The tested launcher version was 0.2.111.
2. Install only `ironfurnaces_foundry-0.3.5-dev.9.hmod` in that instance's `horizon-native-mods` folder. Keep this test instance separate from any other Iron Furnaces ports.
3. Enable the mod and build native mods using the matching SDK. Native code has your account’s permissions. Use trusted packages.
4. Start a fresh world, or copy a stopped dev.8 world into the separate instance. Confirm the **Changed mods** screen lists only `ironfurnaces_foundry` changing from dev.8 to dev.9. Choose **Back Up and Open** on that copy. If content is missing or other changes appear, keep the world closed.

Keep your original worlds untouched. The old 0.3.2 port uses a different project ID and requires a separate migration.

## Offline results

The Windows client placed four iron furnaces in three distant chunks and activated a Rainbow generator near the player. The test removed one furnace from a pair, cleared the only furnace in a second chunk and changed the owner of a fourth furnace using a controlled data edit. It checked both the server's loaded-chunk condition and the controller's saved records in `mod_chunk_tickets.dat`. The client's view alone could not establish server residency.

| Checkpoint | Saved Rainbow tickets | Distant chunks still loaded |
| --- | ---: | --- |
| Dev.8 before removal and transfer | 4 | All three |
| Dev.8 after removal and transfer and a restart | 4 | All three |
| Dev.9 after 40 ticks on the copied save | 2 | Only the chunk with the remaining owned furnace |
| Dev.9 after another restart | 2 | The same shared chunk |
| Last owned distant furnace removed | 1 | None |
| Rainbow changed to factory mode | 0 | None at the preceding checkpoint |

The counts include the local Rainbow's ticket. The shared chunk at X = −64 was on the negative side of the world. The obsolete tickets were at X = 64 and X = 128. A separate dev.8 run still had both after 1,240 ticks.

The migration used a generated world, a stopped copy and the game's **Back Up and Open** action. The backup ZIP passed validation and contained world metadata. All 46 files in the original world kept their hashes. A separate Linux run checked new placements on dev.9. The initial checker assumed the wrong folder for the ticket file. The corrected check requires exactly one ticket file in the single-dimension fixture and reads it even after its list empties.

Two local offline clients passed 15 dedicated-server checks for menus, output isolation, Auto Split and restart. Nine further ownership checks measured 150,000 FE over three ticks with the owner online, zero over eight ticks while only the peer remained and 150,000 FE over three ticks after the owner returned.

The Linux client also passed four power scenarios. The complete nine-tier network earned 500,000 FE, both generator and factory mode changes passed, and a heater 1,014 blocks away spent exactly 2,000 FE on a single smelt from an initially unloaded chunk. A separate factory eviction check retained the saved work for 200 unloaded ticks, then produced one output for 4,000 FE.

## Reproduction

Use Python 3.11 or newer. Use a new directory for every test. Set `HORIZON_PIN` to the full commit shown below. The migration script uses a rendered English client on a disposable save. It verifies both launcher builds against their respective archives.

```text
python tools/package_v3.py
python tools/check_ui_delta.py --tickets DEV8_ARCHIVE DEV9_ARCHIVE
python tools/test_rainbow_tickets.py --game CLIENT9 --resources RESOURCES --ctl CONTROL --content EXTRACTED_DEV9 --run-dir NEW_RUN
python tools/test_ticket_migration.py --old-client CLIENT8 --new-client CLIENT9 --old-package DEV8_ARCHIVE --new-package DEV9_ARCHIVE --resources RESOURCES --ctl CONTROL --run-dir NEW_MIGRATION
```

## Build verification

| Item | Value |
| --- | --- |
| Horizon commit | `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Package SHA-256 | `45465226d7f2c9fb441991e396aaf4cf575431c0f73028167dfdab2daa75804a` |
| Launcher source digest | `cbf8c6e9b01f0ba079b3c24534652fa2b0af3f241d7037ee926b0e4d825bc491` |
| Windows client | `native-c666da0-38aed57ac5dc` |
| Linux client | `native-c666da0-0b929d2d4fa1` |

The Horizon launcher built both clients and the Linux dedicated server. Among 584 files, only `src/network.rs`, the three version files and the modification notice changed from dev.8. All 31 source checks passed and the 11 mixin targets matched the pinned SDK. The direct Cargo build still refuses native mixins. Its diagnostic package passed the registry check.

## Release limits

This build has local evidence only. The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) also covers the missing material providers, compatible published integrations, signed Windows server export, review and release checks. No remote CI, upload or registry change was made. Offline clients on one machine and generated save copies do not establish authenticated play between independent computers or compatibility with player-owned worlds. Earlier results apply to the builds named in their reports.

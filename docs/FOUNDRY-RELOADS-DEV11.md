# Windows offline data pack reloads

On the same computer the three isolated launcher servers completed nine reloads. The table gives milliseconds from sending the reload command to seeing the following console marker. The test polls at 50 ms intervals. The times include command dispatch and polling. They do not measure a player's frame time.

| Server | First | Second | Third | Median |
| --- | ---: | ---: | ---: | ---: |
| December 20 base game | 1511 | 1614 | 1512 | 1512 |
| Foundry dev.11 | 2216 | 2063 | 2211 | 2211 |
| Five-mod pack 11 | 2465 | 2417 | 2367 | 2417 |

Every run used the same three test data files in a new loopback world. The base server skipped the three unregistered recipes. The other two servers each consumed one Echo Shard per reload and produced 4,720, 12,340 and 4,720 FE. Both reached 21,780 FE with no remaining generator balance. The baseline time query took 50–51 ms.

The modded servers reported falling behind by 2,117 and 2,360 ms on their first reload. The previous two-client logs recorded 39,635 ms during concurrent tests and 2,657 ms in the isolated repeat. The comparison used no players and ran the three versions in fixed order. These observations do not isolate the cause of the longest stall. Schedule reloads between play sessions when a pause would be disruptive.

## Reproduction

Use Python 3.11+ in a separate launcher test home. Select the prepared December 20 Nightly and the matching native builds for Foundry dev.11 and pack 11. BASE, FOUNDRY and PACK point to the corresponding horizon-client.exe files under that launcher's versions directory. PARTNERS holds the matching Jade and Vast Ores archives. Use a fresh result path and an existing scratch directory with room for the launcher's temporary game copies. Only pass the EULA flag if you accept the Minecraft EULA.

```text
python tools/test_launcher_reloads.py --launcher LAUNCHER --base BASE --foundry FOUNDRY --pack PACK --partners PARTNERS --package DEV11_HMOD --output NEW_RESULTS --scratch SCRATCH --accept-eula
```

Each server uses a generated world, tick freeze and the launcher's server command with offline mode on 127.0.0.1. The test checks the native source and library identities, verifies both WASM partners and exercises the generator after each reload. No accounts, player saves or connections are needed. Keep raw logs private because they may include local paths.

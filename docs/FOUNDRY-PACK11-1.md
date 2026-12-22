# Five-mod preview 11.1

Use Minecraft Java 26.3 and Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29`. Build all three native packages together in a fresh instance. Use the same five packages on the server. Native code runs with local permissions. Review the source and notices before enabling it.

Only the JEI package changes from [pack 11](FOUNDRY-PACK11.md). When you click the recipe's plus button, the viewer briefly shows **Transfer requested**. Check the furnace slots for the result. The server may decline a request, for example when the only remaining space belongs to a different batch. Shift-click requests a larger transfer. The viewer keeps the recipe identifier and quantity flag in the request. It shows errors in red and shortens long messages to fit the window.

## Check the installation

Run the read-only check from the source root in PowerShell. Give it the instance directory containing both mod folders. It compares filenames and SHA-256 values and lists extra top-level .hmod files. An extra package indicates a different configuration. The check does not inspect saves, contact the network, run mod code or check which mods are enabled.

```powershell
./tools/check_pack_install.ps1 -Instance 'C:\Games\Horizon\Furnace Test' -Build 11.1
```

Use `-Build 11` for the previous five-mod pack or `-Build Standalone` for dev.11 alone. To test the checker on disposable fixtures, run `python tools/test_pack_install.py Iron-Furnaces-five-mods-11.zip Iron-Furnaces-five-mods-11.1.zip`.

## Reproduce the pack

Start in the source root with Python 3.11 or newer, PowerShell 7, the previous five-mod ZIP and fresh output directories. See [pack 11 build notes](FOUNDRY-PACK11-TESTS.md) for the earlier inputs.

```powershell
Expand-Archive ./Iron-Furnaces-five-mods-11.zip -DestinationPath previous
$prev = './previous/horizon-native-mods'
python tools/package_transfer_notice.py "$prev/jei_hzn-0.10.12+foundry.11.hmod" native
Copy-Item "$prev/ae2*.hmod","$prev/iron*.hmod" -Destination native
python tools/package_five_mods.py native previous/horizon-mods Iron-Furnaces-five-mods-11.1.zip --notice
python tools/test_transfer_notice.py Iron-Furnaces-five-mods-11.zip Iron-Furnaces-five-mods-11.1.zip
```

| File | SHA-256 |
| --- | --- |
| Iron-Furnaces-five-mods-11.1.zip | `7df8eb987e387b74a7fad1deab57dbc9e2363790300473a0dbd251c19d71ecdf` |
| jei_hzn-0.10.12+foundry.11.1.hmod | `d135fe16d9c89a5478fa232a12d14809088bdcea50bc880907046c3f1b306fbf` |
| ironfurnaces_foundry-0.3.5-dev.11.hmod | `d016331583e21164d651d05cc8cc3c64d0ddb24187caee4061445bfe429b8fa3` |

## Offline checks

Use local launcher builds with prepared resources and an extracted copy of the dev.11 furnace package. CLIENT11 and CLIENT111 denote the two builds. PARTNERS is the horizon-mods folder containing Jade and Vast Ores. CTL is horizon-ctl. Use a new scratch folder for every run. The upgrade test creates its own 13-tier furnace wall and stored silver, stops the old game, opens a copy with **Back Up and Open** and compares the backup against the original.

```text
python tools/test_factory_transfer.py --game CLIENT111 --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --only smelting,blasting,smoking --run-dir FACTORY
python tools/test_factory_transfer.py --game CLIENT111 --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --only silver --run-dir SILVER_FACTORY
python tools/test_pack_crafting.py --game CLIENT111 --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --run-dir CRAFTS
python tools/test_pack_survival.py --game CLIENT111 --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --run-dir SURVIVAL
python tools/test_pack_drops.py --game CLIENT111 --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --run-dir DROPS
python tools/test_stock_upgrade.py --old-client CLIENT11 --new-client CLIENT111 --foundry DEV11_HMOD --ctl CTL --resources RESOURCES --partner PARTNERS --notice --run-dir UPGRADE
```

The factory tests read the recipe duration from the game or Vast Ores, seed custom stacks capped at 16, then perform real survival clicks. In the records, positive counts identify batch 1 and negative counts identify batch 2. Each step checks the actual component data. Check the text and color using the prepared bitmap font on Windows.

```powershell
./tools/check_transfer_notice.ps1 -Run FACTORY -Resources RESOURCES
./tools/check_transfer_notice.ps1 -Run SILVER_FACTORY -Resources RESOURCES -SilverOnly
```

For the dedicated server tests use an isolated loopback environment and only run after accepting the Minecraft EULA. SERVER is the matching dedicated export. Keep offline servers private. The first test uses server fixtures. The second uses two rendered clients.

```text
python tools/test_pack_automation.py --engine SERVER --resources RESOURCES --partner PARTNERS --accept-eula --run-dir AUTOMATION
python tools/test_hosted_player_menu.py --engine SERVER --resources RESOURCES --client CLIENT111 --ctl CTL --offscreen --accept-eula --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir PAIRED
```

Pack 11.1 is an unsigned local preview. It was built for Linux under WSL. The Windows factory comparison used pack 11. These tests cover generated saves and local offline players. They do not verify public hosting, unrelated player saves or later Nightlies.

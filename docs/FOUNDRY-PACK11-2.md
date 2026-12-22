# Five-mod preview 11.2

Use Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29` for Minecraft Java 26.3. Follow the [previous preview instructions](FOUNDRY-PACK11-1.md) for the three native builds, Jade and Vast Ores. Use a fresh instance with the same five packages on both sides. Keep offline tests on loopback.

The only new runtime change is in the JEI page row. The Iron Furnace leaves three columns for JEI at 1280 × 720 and GUI scale 3. The old arrows covered part of the page number. Each compact arrow now occupies ten logical pixels, leaving 34 pixels for the counter. A two-column panel shows just the current page if it fits. A one-column panel has room only for the arrows. The click rectangles track the visible buttons. Wider panels retain the previous button dimensions.

## Rebuild

Use Python 3.11 or newer. Run from the source root with the original ZIP and new output directories.

```powershell
Expand-Archive ./Iron-Furnaces-five-mods-11.1.zip -DestinationPath previous
$native = './previous/horizon-native-mods'
python tools/package_page_controls.py "$native/jei_hzn-0.10.12+foundry.11.1.hmod" updated
Copy-Item "$native/ae2*.hmod","$native/iron*.hmod" -Destination updated
python tools/package_five_mods.py updated previous/horizon-mods Iron-Furnaces-five-mods-11.2.zip --pages
python tools/test_page_package.py Iron-Furnaces-five-mods-11.1.zip Iron-Furnaces-five-mods-11.2.zip
```

| File | SHA-256 |
| --- | --- |
| Iron-Furnaces-five-mods-11.2.zip | `f15525aae24c8123dd464ddcbea7292c317167be64b309391d160bb2204c4693` |
| jei_hzn-0.10.12+foundry.11.2.hmod | `d0bfa782fc3c7353b6b909edb1db12056b87582e8f8435eeba40c48f8b29529f` |

To compare all three five-mod releases and standalone dev.11 in disposable folders, run the installation test. For a read-only comparison of a single extracted pack or instance, use the second command.

```powershell
python tools/test_pack_install.py Iron-Furnaces-five-mods-11.zip Iron-Furnaces-five-mods-11.1.zip --pages Iron-Furnaces-five-mods-11.2.zip
./tools/check_pack_install.ps1 -Instance 'C:\Games\Horizon\Furnace Test'
```

## Rendered checks

Use launcher-built clients for the named packs, prepared game resources and the same dev.11 archive on both sides. PARTNERS means the horizon-mods folder with Jade and Vast Ores. CTL is horizon-ctl. Each run uses its own generated world. The upgrade test creates the old save, copies it, clicks **Back Up and Open** and verifies the backup and original.

```text
python tools/test_page_controls.py --game CLIENT111 --resources RESOURCES --ctl CTL --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --run-dir BASELINE
python tools/test_page_controls.py --game CLIENT112 --resources RESOURCES --ctl CTL --content EXTRACTED_DEV11 --partner PARTNERS --windowed --offscreen --run-dir PAGES
python tools/test_stock_upgrade.py --old-client CLIENT111 --new-client CLIENT112 --foundry DEV11_HMOD --partner PARTNERS --ctl CTL --resources RESOURCES --pages --run-dir UPGRADE
```

On Windows, use PowerShell 7 to match the captured page numbers to the prepared bitmap font. This checks the first and last pages, wrapping, the second page, clicks just inside the old buttons and the return to page one. The three views of page one must be identical. Both clicks in the label must leave page two unchanged.

```powershell
./tools/check_page_controls.ps1 -Run PAGES -Baseline BASELINE -Resources RESOURCES
```

For the four factory cases, the ordinary JEI transfers and two offline players, use the corresponding commands in the [11.1](FOUNDRY-PACK11-1.md) and [11](FOUNDRY-PACK11-TESTS.md) notes with the 11.2 client and server. Use a matching 11.2 JEI package on the server. The automation-specific pack test in the 11.1 notes is pinned to the previous server.

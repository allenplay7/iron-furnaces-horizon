# Five-mod preview 11.2

See [additional offline tests](FOUNDRY-112-OFFLINE.md) for the six conditional recipes and running the installed Windows game in dedicated mode.

Use Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29` for Minecraft Java 26.3. Follow the [previous preview instructions](FOUNDRY-PACK11-1.md) for the three native builds, Jade and Vast Ores. Use a fresh instance with the same five packages on both sides. Keep offline tests on loopback.

The only new runtime change is in the JEI page row. The Iron Furnace leaves three columns for JEI at 1280 × 720 and GUI scale 3. The old arrows covered part of the page number. Each compact arrow now occupies ten logical pixels, leaving 34 pixels for the counter. With two columns, JEI shows the current page if it fits and hides the number if it would overlap the arrows. A single column has no page buttons. Scroll over the list to change pages. The click rectangles track the visible buttons. Wider panels retain the previous button dimensions.

## Rebuild from the archived 11.2 source

These commands use the 11.2 source at commit `279e8b1b57c0d2243a5245d53059c5215f739210`. The [new pack](FOUNDRY-PACK12.md) requires its own builder.

Use Git and Python 3.11 or newer. Run the following command from the extracted source root. It creates a new directory containing the three native source packages, the five-mod ZIP and a checksum file. It reads two local Git repositories and the two prebuilt partner files. It does not download dependencies, launch the game or modify an installed instance.

| Argument | Local input |
| --- | --- |
| `--ae2` | Git checkout of [gtlux34/ae2-horizon](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79) containing commit `94a3b27debcfff2460dd68ed9f307c0c34e22d79` |
| `--jei` | Git checkout of [HippedPainter68/hippeds-jei](https://github.com/HippedPainter68/hippeds-jei/tree/4b0f4bb48744a7b2d01286e5781efd938858490d) containing commit `4b0f4bb48744a7b2d01286e5781efd938858490d` |
| `--partners` | The extracted pack's `horizon-mods` directory containing `jade_horizon.hmod` 0.1.3+foundry.6 and `vastores.hmod` 0.4.1 |
| `--output` | A new directory outside the game installation |

```text
python tools/rebuild_pack_112.py --ae2 ../ae2-horizon --jei ../hippeds-jei --partners ../pack/horizon-mods --output ../rebuilt-112
```

Use `--native-only` in place of `--partners ../pack/horizon-mods` to build the native trio without either prebuilt archive. Source ZIPs for the two Git inputs do not contain the required Git objects. The builder reads the pinned commits even if another branch is checked out. It checks the archive hashes and launcher source identities before copying the results. It rejects changes to the tested release, including byte changes to the packaged notices. For new development, use the individual packaging tools and review new checksums separately.

The five-mod ZIP contains the same three native packages. Install only one copy of each mod. The packages still need launcher compilation on the pinned Nightly. The source workflow rebuilds the native trio, checks the packages with the SDK CLI and exercises the sidebar. The separate direct native linking gate still applies. The two prebuilt partner files and gameplay remain separate checks.

## Rebuild using pack 11.1

Use Python 3.11 or newer. Run from the source root with the original ZIP and new output directories.

```powershell
Expand-Archive ./Iron-Furnaces-five-mods-11.1.zip -DestinationPath previous
$native = './previous/horizon-native-mods'
python tools/package_page_controls.py "$native/jei_hzn-0.10.12+foundry.11.1.hmod" updated
Copy-Item "$native/ae2*.hmod","$native/iron*.hmod" -Destination updated
python tools/package_five_mods.py updated previous/horizon-mods Iron-Furnaces-five-mods-11.2.zip --pages
python tools/test_page_package.py Iron-Furnaces-five-mods-11.1.zip Iron-Furnaces-five-mods-11.2.zip
python tools/test_page_layout.py updated/jei_hzn-0.10.12+foundry.11.2.hmod
```

The last command needs Rust with 2024 edition support. It checks the archive hash before compiling the grid, page controls and mouse hit detection from that file. A recording context with six-pixel character widths checks one through nine columns. The game font and real clicks are checked separately below.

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
python tools/test_stock_upgrade.py --old-client CLIENT11 --new-client CLIENT112 --foundry DEV11_HMOD --partner PARTNERS --ctl CTL --resources RESOURCES --from-eleven --run-dir DIRECT
```

The last command goes straight from 11 to 11.2. To keep generated tables on another volume, add `--content-cache NEW_DIRECTORY` with directory symlink support. Keep saves and backups on a local drive with working file locks. The previous and updated games each get a separate cache.

On Windows, use PowerShell 7 to match the captured page numbers to the prepared bitmap font. This checks the first and last pages, wrapping, the second page, clicks just inside the old buttons and the return to page one. The three views of page one must be identical. Both clicks in the label must leave page two unchanged.

```powershell
./tools/check_page_controls.ps1 -Run PAGES -Baseline BASELINE -Resources RESOURCES
```

For the four factory cases, the ordinary JEI transfers and two offline players, use the corresponding commands in the [11.1](FOUNDRY-PACK11-1.md) and [11](FOUNDRY-PACK11-TESTS.md) notes with the 11.2 client and server. Use a matching 11.2 JEI package on the server. The automation-specific pack test in the 11.1 notes is pinned to the previous server.

### Windows clients with a local WSL server

After accepting the Minecraft EULA, use a fresh Linux launcher server export of the same native mods. Supply its horizon-engine path through the WSL network share. Both rendered clients use the Windows build. Keep the server on loopback with the two generated names on its allowlist.

```text
python tools/test_hosted_player_menu.py --accept-eula --engine WSL_ENGINE --wsl-distro DISTRO --client CLIENT112 --resources RESOURCES --ctl CTL --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir RUN --client-games GAMES --join-timeout 600
```

RUN and GAMES must be separate new directories outside the prepared resources. The test puts logs and Windows control endpoints in RUN and creates a private Linux world next to the server export. You can omit `--client-games GAMES` for local client files under RUN. The extended timeout applies only to the initial connection of each player.

After the server changes the echo shard recipe, each rendered client has up to 180 seconds to reply to a single wait command. Other control calls still have eight seconds. The recorded `post_reload_wait_seconds` includes 30 game ticks on the first client and one on the second. It measures the test driver's wait, so use the separate [reload timing procedure](FOUNDRY-RELOADS-DEV11.md) to measure the server. Run this additional check on the four captured fuel views.

```powershell
./tools/check_world_fuel_frames.ps1 -Run RUN -Hosted
```

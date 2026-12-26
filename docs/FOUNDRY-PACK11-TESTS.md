# Rebuild and check the dev.11 pack

The standalone Foundry archive is unchanged. Use the two pinned 10.1 native partner archives from the previous test pack as input and a new output directory. Jade and Vast Ores are the two files under horizon-mods in that pack.

```text
python tools/package_v3.py
python tools/package_ae2_hints.py PACK10_1/horizon-native-mods dist
python tools/package_five_mods.py dist PACK10_1/horizon-mods pack11.zip --hints
python tools/test_partner_loading.py
```

Check the source and notices in each archive before building all three native mods together in the launcher. The JEI sidebar uses the foreground hook, which draws before the inventory tooltip. The recipe, guide and settings windows retain the post-render hook. The earlier JEI sidebar covered text on the right side of the Wireless Heat Receiver at GUI scale 3.

## Rendered tests

Use prepared resources and the exact server and client builds from the same SDK. The paths in capitals represent the local launcher builds, an extracted copy of the standalone dev.11 mod, and fresh test directories. PARTNERS is the horizon-mods directory with the two ordinary mods.

```text
python tools/test_pack_hints.py --game CLIENT --resources RESOURCES --ctl CTL --content FOUNDRY --partner PARTNERS --windowed --offscreen --run-dir VIEWS
python tools/test_combined_partners.py --game CLIENT --resources RESOURCES --ctl CTL --content FOUNDRY --partner PARTNERS --windowed --offscreen --run-dir SILVER
python tools/test_stock_menu.py --game CLIENT --resources RESOURCES --ctl CTL --content FOUNDRY --partner PARTNERS --windowed --offscreen --run-dir TERMINALS
```

Use PowerShell 7 on Windows to compare the rendered English text with the prepared bitmap font.

```powershell
./tools/check_item_hints.ps1 -Run VIEWS -Resources RESOURCES -Case hints
./tools/check_item_hints.ps1 -Run VIEWS -Resources RESOURCES -Case dynamic
```

To check the item guide, repeat the test_pack_hints.py command with a new run directory and `--only guide`. Run `./tools/check_guide_frames.ps1 -Run GUIDE_RUN` on those captures. This checks the 43 pages, navigation, closed views and scale changes.

The two-player check starts a private offline loopback server and two rendered clients. Run only if you have accepted the Minecraft EULA. On Windows use `--launcher LAUNCHER` in place of `--engine SERVER` with an installed native client in an isolated launcher home.

```text
python tools/test_hosted_player_menu.py --accept-eula --engine SERVER --client CLIENT --resources RESOURCES --ctl CTL --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir PAIRED
```

The upgrade check creates a synthetic old world and only opens its copy in the new version. The two Foundry arguments are intact native archives. Use matching old and new native builds.

```text
python tools/test_stock_upgrade.py --old-client CLIENT10_1 --new-client CLIENT11 --foundry DEV10 --new-foundry DEV11 --resources RESOURCES --ctl CTL --partner PARTNERS --run-dir UPGRADE
```

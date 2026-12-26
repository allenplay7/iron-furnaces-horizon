# Pack 11.2 additional offline tests

These tests target the [five-mod preview](FOUNDRY-PACK11-2.md) on Minecraft Java 26.3 and Horizon Nightly 2026-12-20 at `c666da0ce8ba97d5542e9d321d40f9df10455e29`. Use the exact launcher-built client for the three native mods. Use the pack’s horizon-mods directory for PARTNERS. CTL is horizon-ctl and RESOURCES is the prepared 26.3 directory. Run from the checkout root with Python 3.11 or later.

## Allthemodium, Vibranium and Unobtainium

Use an unmodified checkout of [AllTheMods/AllTheModium](https://github.com/AllTheMods/AllTheModium/tree/b68d348df1efa129e8288eb170f04cc2543b7514) at `b68d348df1efa129e8288eb170f04cc2543b7514` for ATM_SOURCE. The test only reads 18 JSON definitions in src/generated/resources/data. The canonical SHA-256 over the file paths and parsed values must equal `1b85cd0a98f25a969dd1179e146ba9b66ea1265475a4d2fc17780e1cc5f56bd8`.

The script creates an isolated dev mod in each fresh run. **Never put either test folder in an instance.** The adapter registers the nine upstream item and block identities using Horizon’s templates, maps the old ingredient syntax to 26.3, and reads the original ingredient tags, compression, decompression and smelting definitions. It uses built-in gold, copper and iron models as visual placeholders. Inventory and container assertions compare fully qualified item IDs. The adapter provides no Java code, terrain generation, mining progression or original artwork.

```text
python tools/check_material_data.py ATM_SOURCE
python tools/test_material_recipes.py --game CLIENT112 --resources RESOURCES --ctl CTL --partner PARTNERS --content ATM_SOURCE --windowed --offscreen --only materials --run-dir MATERIALS
python tools/test_material_recipes.py --game CLIENT112 --resources RESOURCES --ctl CTL --partner PARTNERS --content ATM_SOURCE --windowed --offscreen --only gate --run-dir CONTROL
```

Use two distinct new run directories on a filesystem that supports game saves and locks. Keep them outside the source and prepared resources.

- The first command compares the two generated content trees, checks the translations and tests three deliberate changes to the upstream data.
- The materials run generates a survival world. Commands supply ingredients for each separate test. Players craft at a rendered table. The test checks all three smelts at ticks 159, 160 and 480, three storage blocks and their reverse conversions, three furnaces and three upgrades. Each Foundry recipe rejects a vanilla block and a mismatched ingot in separate trials. The player places the actual crafted furnaces and applies the actual upgrades to three loaded machines. A restart and 320 ticks check block identities, retained inputs and empty outputs.
- The control run uses the same content under the separate `material_test` mod ID. The manifest explicitly declares the original namespace so the tags and ingredient IDs are unchanged. All three storage blocks must craft. All six Foundry recipes must reject the otherwise correct inputs and return them intact. This distinguishes the mod-loaded condition from a missing ingredient.

Both runs need a fresh, isolated world. Their screenshots use vanilla item models and cannot be used to identify the materials by appearance. Inspect results.json for item IDs and inventory counts. A successful run verifies data compatibility only. A complete Horizon provider remains a separate integration.

## Windows native dedicated mode

After accepting the Minecraft EULA, set `HORIZON_PIN` to the full revision above and supply the installed client executable under the isolated launcher's versions directory. Use a new local RUN directory. The test starts this executable once with `--dedicated --nogui` and twice as a rendered client. It binds the server to 127.0.0.1 and writes an allowlist for two test identities. This mode avoids staging another copy of the program. It does not exercise launcher staging or build a standalone Windows server export.

```powershell
$env:HORIZON_PIN = 'c666da0ce8ba97d5542e9d321d40f9df10455e29'
python tools/test_installed_mode.py
python tools/test_hosted_player_menu.py --accept-eula --installed-server --client CLIENT112 --resources RESOURCES --ctl CTL --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir RUN --server-start-timeout 600 --join-timeout 600
./tools/check_world_fuel_frames.ps1 -Run RUN -Hosted
```

To put generated tables and client files on separate storage, add `--server-tables NEW_TABLES --client-games NEW_GAMES`. These directories must be new, separate and outside both the run and resource directories. The server tables option requires Windows directory symlinks. Keep the server world and its locks on a local drive. Prefer local storage where possible because network-backed caches can slow startup and reloads.

The initial startup limits do not extend normal inventory or crafting checks. The two dedicated reload waits use the limits documented in [the earlier tests](FOUNDRY-PACK11-2.md).

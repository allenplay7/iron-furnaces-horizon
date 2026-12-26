# Foundry 0.3.5-dev.11 · inventory tooltips

**Standalone preview for Minecraft Java 26.3 on Horizon Nightly 2026-12-20, c666da0.** Use an isolated instance and the matching native build on each side. Place the intact dev.11 archive in horizon-native-mods and enable it. Build native mods from the launcher after reviewing the source. Back up your worlds and test a copy of a stopped save.

The five-mod 10.1 preview still requires Foundry dev.10. Keep its instance intact. Do not place this standalone build alongside the pack or the old ironfurnaces project.

## In the game

Open a furnace and hover over items in your inventory. The hints are built into Foundry and work without a recipe viewer.

- A furnace shows the cook time for a standard 200-tick recipe before augments. On default settings an Iron Furnace takes 160 ticks. Actual time also depends on the recipe. A batch furnace lists its capacity.
- Upgrade items show the exact source and destination. The two Silver upgrades start with different blocks. Right-click the indicated furnace while holding the upgrade.
- Augments show their effect and the relevant cost. Factory mode needs power. Generator mode produces power and disables cooking.
- The seasonal items explain how to change the appearance and remove it again. To remove a skin, sneak and right-click with an empty hand.
- Rainbow Coal shows remaining uses. The Rainbow Furnace lists its generator bonus. For that bonus, stay online with one Rainbow generator and run the nine tiers from Copper through Netherite with buffer space available. Configure an output face with an accepting receiver.
- The settings linker now includes Auto Split when present in the copied data. The transmitter and receiver retain their charge and binding information.

With matching dev.11 builds, the server supplies the 13 base timings, 13 batch limits and Rainbow bonus when you join. A successful config reload refreshes those 27 numbers on the next server tick, even with the menu open. The client checks their count and allowed ranges, keeps them only for display and clears them on disconnect. Without a server snapshot, tooltips use local settings.

## Reproduction

Build the deterministic source archive with Python 3.11 or newer. Compare the dev.10 and dev.11 archives before compiling the new client and dedicated server through the launcher.

```text
python tools/package_v3.py
python tools/check_ui_delta.py --hints DEV10_HMOD DEV11_HMOD
python tools/test_item_hints.py --game CLIENT --ctl CTL --resources RESOURCES --content EXTRACTED_DEV11 --windowed --offscreen --run-dir NEW_RUN
```

The inventory test uses the rendered 1280 by 720 client and a generated survival fixture. It first captures the inventory under the default English settings. It then restarts with custom values, checks a real 23-tick iron recipe, captures the custom tooltips and restores the generated configuration. The output JSON records image hashes. Verify the actual glyphs separately using PowerShell 7 on Windows with the same game's local bitmap font.

```powershell
./tools/check_item_hints.ps1 -Run NEW_RUN -Resources RESOURCES -Case hints
./tools/check_item_hints.ps1 -Run NEW_RUN -Resources RESOURCES -Case dynamic
```

Use `--only sample` with the Python script and `-Case sample` with the verifier for the eight-view comparison. The old dev.10 client should fail that comparison. The English checks cover the default font and three GUI scales. Custom fonts and other languages require separate review.

For the offline multiplayer test, use disposable local fixtures with the same dev.11 package in both exports. The server runs on loopback. Only use the EULA flag if you have accepted the Minecraft EULA.

```text
python tools/test_hosted_player_menu.py --accept-eula --engine SERVER --client CLIENT --ctl CTL --resources RESOURCES --offscreen --furnace-light --server-hints --run-dir NEW_SERVER_RUN
```

The rendered player keeps a menu open while the server changes the Gold Furnace timing from 41 to 23 and back to 41 ticks. A second furnace checks actual completion at each setting. The observer is a separate headless client. Check the three tooltip images with `./tools/check_item_hints.ps1 -Run NEW_SERVER_RUN -Resources RESOURCES -Case server` on Windows.

Use `tools/test_foundry_save_migration.py --from-version 0.3.5-dev.10` with the matching old and new dedicated exports to check a stopped synthetic save. Only the harness should create the original fixture.

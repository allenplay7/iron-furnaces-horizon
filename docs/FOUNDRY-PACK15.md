# Foundry dev.15 mod packs

Select Horizon Nightly 2026-12-23, revision `fe2aeab55844548807f4d4569ef6d4eae54906b1`, for Minecraft Java 26.4.1. These unsigned previews include the same [standalone furnace](FOUNDRY-DEV15.md). Install only one set in a fresh test instance. Keep earlier builds on the version they were made for.

| Mods | Included |
| --- | --- |
| 3 | Foundry 0.3.5-dev.15, AE2 0.8.6-preview.8+foundry.15 and JEI 0.10.12+foundry.15 |
| 5 | All three native mods plus Jade 0.1.3+foundry.6 and Vast Ores 0.4.1 |
| 7 | All five plus Vast Depths 0.4.2 and [optional furnace and upgrade recipes](FOUNDRY-DEPTHS15.md) 0.1.0 |

The native mods run with your permissions. Review the embedded source, extract the ZIP into a new instance, leave the .hmod archives intact and enable all mods. Build the native trio together with the launcher. Use identical versions on a server and build the server target separately. Keep backups of stopped worlds and settings outside the instance. Test in a new world for ore generation. Keep original 0.3.2 worlds closed.

## Quick checks

- In JEI look up raw iron, view its uses and transfer it to an Iron Furnace. Add coal. A default Iron Furnace should produce one ingot after 160 ticks.
- To try AE2, connect a furnace with a Generator augment to an Energy Acceptor, Drive and Terminal. Enable output on the connected face, fuel the generator and put an item cell in the Drive. Deposit the ingot. When the network loses power the terminal hides stock. Reconnect power to see stored items again.
- In the larger packs, search for raw silver, transfer it and look at the furnace to see Jade's progress indicator. The seven-mod pack also has three ore tiers with both crafting and in-place upgrades.

## Reproducible build

Build the historical native inputs using the pack 14 recipe and checkout `6e7d4bf4decb0481e8eb0ba41997f442e1c061b5`. The historical source step in `.github/workflows/check.yml` includes the pinned AE2 and JEI checkouts. With Python 3.11 or later, run the following from the current repository. Use a new destination for each build.

```sh
python3 tools/package_v3.py
python3 tools/build_trio15.py .build/pack-14 dist/ironfurnaces_foundry-0.3.5-dev.15.hmod .build/trio15
python3 tools/package_pack15.py 3 .build --native .build/trio15
python3 tools/package_pack15.py 5 .build --native .build/trio15 --partner .build/horizon-mods
python3 tools/package_pack15.py 7 .build --native .build/trio15 --partner .build/horizon-mods
python3 tools/test_pack15.py
```

The ordinary mods in `.build/horizon-mods` are the unchanged archives from the seven-mod pack 14 ZIP. Only the last two packaging commands need partner inputs. Omit the options after the output directory to verify an existing ZIP. All seven archives have pinned SHA-256 values. The verifier also checks the file list, inner licenses and complete ZIP hash. To verify an installed Windows native source tree, use `tools/check_windows_pack.py VERSION_FOLDER ZIP`. This is a read-only comparison and does not establish runtime compatibility.

For seven mods use **pack 15.1**. Its last three upgrade pages use the same furnace names as the item list. Rebuild from pack 15 with `python tools/package_guide15.py INPUT OUTPUT`. The [Windows pack 15 guide](FOUNDRY-WINDOWS15.md) covers the launcher build, installed seven-mod tests, two offline players and the generated pack 14 upgrade.

## Offline test profile

Use a dedicated development installation with prepared 26.4.1 resources. Set `HORIZON_PIN` to the full revision above. Use the launcher to compile the same native sources for both targets. Verify the two manifests with `build_trio15.check_build`. The CLI registry check only validates the package format. These builds require the exact Nightly.

- Run `test_ae2_processing_return.py` with `--trio15-native` and the native archive directory. Run the default case and each of the eight individual scenarios on separate fresh worlds.
- Run `test_me_terminal.py` with the same option, once normally and once with `--encode-pattern`. Run `test_jei_packaged_transfer.py` with each supported recipe group.
- Run `test_combined_partners.py` and the `guide` case of `test_pack_hints.py` with the two ordinary partners. Check captures with `check_guide_frames.ps1`.
- Use `test_depths.py` with `--partner` pointing at the ordinary archives and `--content` pointing at a directory with the furnace archive, Vast Depths and its recipe add-on. Run each case in its own world. Use `test_depths_terrain.py` for natural ore and `check_wall_frames.py --pack15` for the smelting, blasting and smoking folders.
- For two rendered clients, use `test_hosted_player_menu.py --jei --jei-world-fuels --stack-partners PARTNER_DIR --depths PARTNER_DIR`. Check the screenshots with `check_world_fuel_frames.ps1 -Hosted`.

Use the scripts' help for client, engine, controller, resources and scratch paths. Use local loopback only with the generated allowlist. No authentication tokens, public servers or player saves are needed for these tests. The test client runs from a copy of the launcher-built runtime, separate from the managed installation.

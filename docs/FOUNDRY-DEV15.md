# Standalone Foundry 0.3.5-dev.15

For standalone `4d72ee1`, see [Foundry dev.16](FOUNDRY-DEV16.md). To reproduce dev.15, use source commit `0c4d6409a3289f75e47a19e2b7067aad2fd2ea84` and Nightly `fe2aeab`.

Use Horizon Nightly 2026-12-23, commit `fe2aeab55844548807f4d4569ef6d4eae54906b1`, Minecraft Java 26.4.1 and the native build route. Local tests used Linux x86-64 under WSL, launcher 0.2.117, Rust 1.99.1 and JDK 25. This unsigned development build retains the Foundry project ID and ironfurnaces namespace. [Dev.14 and the partner packs](FOUNDRY-DEV14.md) remain on December 20.

The [Windows dedicated server guide](FOUNDRY-SERVER15.md) covers the signed Windows runtime, the launcher export and the offline comparison with these Linux tests.

## Port

The new SDK supplies screen positions directly. Hidden slots are still absent from the active layout. The screen hook now receives the complete signed 32-bit data value. Container side controls remain world-relative. Both item and energy providers use the discoverable offer API before the game's fallback handlers. The tests exercise these changes with operating machines and player menus.

Use [pack 15](FOUNDRY-PACK15.md) for the matching AE2 and JEI builds and optional content. Keep pack 14 on its original pin. Never replace only Foundry in that pack. To reproduce pack 14, use the matching source at `6e7d4bf4decb0481e8eb0ba41997f442e1c061b5`.

## Reproduce the standalone tests

Review the native code first. Use the preparation and native build commands in `.github/workflows/check.yml`. The source archive includes no game, SDK, previously compiled libraries or saves. The historical comparison steps require the Git history. Signed inputs must still match their exact pins. The launcher downloads the matching source and tools when needed.

The following commands assume two Linux launcher exports built from the same dev.15 archive. Set CLIENT and SERVER to their directories, SDK to the verified release directory, CTL to the matching horizon-ctl, RES to the prepared 26.4.1 resource directory and RUN to an empty directory. Use a disposable exported copy of the client outside the managed installation, with its original native-mods.json and libraries. The dedicated commands assume that you have accepted the Minecraft EULA. Connections stay on loopback.

```bash
set -euo pipefail
export HORIZON_PIN=fe2aeab55844548807f4d4569ef6d4eae54906b1
python3 tools/package_v3.py
pkg=dist/ironfurnaces_foundry-0.3.5-dev.15.hmod
echo "1cd33ac0a8872fd64c697471338d7bfb4dc73ba941e2218c0147332a5670ef4c  $pkg" | sha256sum -c -
python3 tools/check_mixins.py --sdk "$SDK/sdk.json" --build-data "$SDK/build-data.tar.xz"
python3 tools/check_native_build.py client "$CLIENT" "$pkg" "$HORIZON_PIN" 0.3.5-dev.15
python3 tools/check_native_build.py server "$SERVER" "$pkg" "$HORIZON_PIN" 0.3.5-dev.15
python3 tools/check_server_runtime.py --target client "$SDK" "$HORIZON_PIN" "$CLIENT"
python3 tools/check_server_runtime.py "$SDK" "$HORIZON_PIN" "$SERVER"
python3 tools/test_dedicated.py --offline --accept-eula --engine "$SERVER/horizon-engine" --resources "$RES" --run-dir "$RUN/dedicated"
python3 tools/test_hosted_player_menu.py --offscreen --accept-eula --client "$CLIENT/horizon-client" --engine "$SERVER/horizon-engine" --ctl "$CTL" --resources "$RES" --run-dir "$RUN/multi" --contested-restart --verify-recipe-awards --require-gui-atlas
python3 -m zipfile -e "$pkg" "$RUN/content"
opts=(--game "$CLIENT/horizon-client" --resources "$RES" --ctl "$CTL" --content "$RUN/content" --windowed --offscreen)
python3 tools/test_menu_reopen.py "${opts[@]}" --run-dir "$RUN/menus"
for name in stock foundry; do
  python3 tools/test_inventory_sync.py "${opts[@]}" --only "$name" --run-dir "$RUN/$name"
done
python3 tools/test_recipe_awards.py "${opts[@]}" --only recipe_award --run-dir "$RUN/recipe"
for name in smelting smoking blasting; do
  python3 tools/test_furnace_wall.py "${opts[@]}" --only "wall_$name" --run-dir "$RUN/$name"
done
python3 tools/check_wall_frames.py --standalone "$RUN" "$pkg" --output "$RUN/faces.json"
python3 tools/test_wall_frames.py --standalone "$RUN" "$pkg"
```

The two image checks need Pillow and NumPy. They assume 1280 × 720 at 70 degrees vertical field of view. The standalone comparison checks results and captures against the dev.15 package. Use the separate native build and signed runtime checks above to establish provenance. Omitting `--standalone` selects the installed seven-mod pack 14 checks.

## Converting a test world

Use `tools/test_foundry_save_migration.py` on newly generated fixtures. Select the original version with `--from-version` and `--to-version 0.3.5-dev.15`. The old server needs its own 26.3 resources and original archive. Supply 26.4.1 resources for the new server. Run `tools/test_foundry_rollback.py` and `tools/test_rollback_guards.py` against that fixture with the original inputs. Recovery checks the hashes of the stopped worlds and settings from the migration. The backup ZIP covers the world alone. Keep a separate backup of the entire stopped instance, including settings. The 0.3.2 bridge is specific to the older SDK. Keep personal 0.3.2 worlds closed.

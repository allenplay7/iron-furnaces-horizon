# Legacy 0.3.2 to Foundry dev.11 on a generated offline world

**Keep original 0.3.2 saves closed in ordinary Foundry.** The two packages register the same block namespace, but the loader tracks different code mod IDs. The temporary bridge can only recognize an ID and version. Those values cannot establish the provenance of an arbitrary save. Use the generated test only. The standard preview contains no migration hook.

## What changed since the November 22 rehearsal

The test now starts the [released 0.3.2 archive](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/v0.3.2) on its original [November 18 SDK](https://github.com/horizon-rust/horizon/releases/tag/sdk-0b14f8acfd97fa2c750e42795249dcc981178ca4). The test preserves the original Cargo manifest, mod ID, game revision and mixins revision. The earlier rehearsal replaced the Horizon pin with November 22. That path remains available as a separate test using `--legacy-rehearsal`.

The old signed Nightly game index was unavailable. The old server used a **local developer installation** at the clean [Horizon source revision](https://github.com/horizon-rust/horizon/tree/0b14f8acfd97fa2c750e42795249dcc981178ca4). Its server engine and eight runtime libraries came from the signed SDK, verified again after export. The associated developer installation and compiled mod libraries are local builds. The exact-release field in the results describes the input mod archive and original SDK pin. It makes no claim about an installed Nightly client.

## Reproduce with isolated local inputs

Use Linux x86-64 with Python 3.11+, OpenSSL 3 and game resources prepared from your own Minecraft Java 26.3 installation. Keep all exports, launcher state and test directories outside ordinary instances. Review all native code before running it. The commands below assume the Minecraft EULA has been accepted.

1. Verify the published SHA-256 for `ironfurnaces-0.3.2.hmod` and extract it unchanged. Use the [0.2.108 Linux launcher](https://github.com/horizon-rust/horizon/releases/tag/launcher%400.2.108) for this historical export only. Check the launcher archive and SDK against their signed checksum lists with the release public key at the pinned commit. The newer launcher rejected a development dependency in the original archive.
2. On the clean November 18 checkout, build the matching prepare, server and control tools, generate the Wasm standard library and compile both sets of exporters with JDK 25. Use the matching SDK client program with those companions for the launcher's `developer-install` command. This requires trusting the local build. Prepare server resources with that revision of Horizon Prepare. Use the installed developer tag for `native-build` with the original extracted mod and a new `--server-output` directory. The launcher reads the signed SDK through its local release mirror.
3. Build the bridge from the checksum-pinned dev.5 archive with `python3 tools/stage_legacy_bridge.py DEV5_ARCHIVE NEW_BRIDGE_DIR`. Export that staged source and the unchanged dev.11 package separately on the [December 20 SDK](https://github.com/horizon-rust/horizon/releases/tag/sdk-c666da0ce8ba97d5542e9d321d40f9df10455e29). Keep the bridge out of the normal install.
4. Set the path variables below. SDK folders contain the original signed sums, signature, SDK JSON and Linux server runtime archive. Export folders contain the engine and launcher manifest. Use new sibling directories for the two tests.

```sh
set -eu
old_pin=0b14f8acfd97fa2c750e42795249dcc981178ca4
new_pin=c666da0ce8ba97d5542e9d321d40f9df10455e29
python3 tools/check_server_runtime.py "$OLD_SDK" "$old_pin" "$OLD"
python3 tools/check_server_runtime.py "$NEW_SDK" "$new_pin" "$BRIDGE" "$NEW"
python3 tools/test_foundry_save_migration.py --from-version 0.3.2 --accept-eula \
  --old-engine "$OLD/horizon-engine" --old-package "$OLD_HMOD" \
  --old-resources "$OLD/.local/horizon-client/26.3" \
  --bridge-engine "$BRIDGE/horizon-engine" --bridge-package "$BRIDGE_HMOD" \
  --new-engine "$NEW/horizon-engine" --new-package "$NEW_HMOD" \
  --new-resources "$NEW_RESOURCES" --run-dir "$MIGRATION"
python3 tools/test_legacy_refusal.py --accept-eula --fixture "$MIGRATION" \
  --ordinary "$NEW/horizon-engine" --bridge "$BRIDGE/horizon-engine" \
  --resources "$NEW_RESOURCES" --run-dir "$REFUSALS"
```

The migration script constructs a new world, stops the server, checks a restart and copies the save. It copies the settings file under the new project ID only in an empty configuration directory. Ordinary Foundry does not rename this file automatically. Refusal checks use separate disposable copies of the stopped fixture. Keep worlds, prepared resources and native exports private.

## Observed result

All 16 checkpoints passed with one restart in 0.3.2, one bridge start and four ordinary dev.11 restarts. The 25 original save files were unchanged. Each of the 13 tiers completed at its expected tick and retained its output after restarting and running another 320 ticks. A factory resumed at 57 paid ticks and 2,575 FE reserved, completed after 103 more ticks and delivered one ingot. The copied configuration applied the selected 137 FE/t Silver Furnace rate.

The original and final `level.dat` files recorded exactly one code mod each, respectively `ironfurnaces 0.3.2` and `ironfurnaces_foundry 0.3.5-dev.11`. Both retained the `ironfurnaces` block namespace. Ordinary Foundry refused the original ID. The bridge refused a different version, a different project ID and an extra missing mod. Each refusal left every file of that copy unchanged.

These results cover offline loopback server simulation only. No old graphical client, account, multiplayer connection or personal save was used. The historical client resource check still reported absent fonts, sounds, language files, built-in packs and panorama assets.

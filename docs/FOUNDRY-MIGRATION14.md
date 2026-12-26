# Test an offline upgrade and recovery on dev.14

Keep a full backup of the stopped instance outside the game directory. **Keep personal 0.3.2 worlds closed.** The normal mod cannot load the old project ID. The test bridge can match a saved version number but cannot establish that an arbitrary world is safe. It is absent from dev.14 and both packs.

These commands create a fresh single-mod test world under Linux and use loopback only. They do not import an existing world. The ZIP contains the generated world files. The test keeps the configuration separately in the stopped old server folder. Retain that whole test folder for recovery. Never use these commands to downgrade a converted world.

## Prepare separate server exports

Use Python 3.11 or later. Choose the old version, its matching SDK and prepared Minecraft Java 26.3 resources. Use Horizon Nightly 2026-12-20 for the new server. Export each package separately with the launcher. Set OLD and NEW to the export directories, OLD_PACKAGE and NEW_PACKAGE to the intact archives, and OLD_RES and NEW_RES to their respective prepared resource directories. Set TEST to a fresh directory path outside both exports. The examples assume you have accepted the Minecraft EULA.

Verify each runtime using `python3 tools/check_server_runtime.py SDK_DIRECTORY SDK_COMMIT EXPORT_DIRECTORY`. The migration also checks the input archive digest, source digest, native library hashes and launcher manifest. Signed runtime checks do not authenticate locally compiled mods.

For 0.3.3, 0.3.4 and recent previews use the regular builds. For 0.3.2 only, follow the [historical export and bridge preparation](FOUNDRY-LEGACY-DEV11.md#reproduce-with-isolated-local-inputs), substituting dev.14 for the destination. Keep dev.5 as the input for staging the temporary bridge. Set BRIDGE to that export and BRIDGE_PACKAGE to its separate archive.

## Generate, upgrade, verify and recover

Run in Bash. Set VERSION to the old release number, for example `0.3.4` or `0.3.5-dev.13`. The default destination remains dev.11 for compatibility with the earlier instructions. Use the explicit target here.

```bash
set -euo pipefail
mkdir "$TEST"
old=(--old-engine "$OLD/horizon-engine" --old-resources "$OLD_RES" --old-package "$OLD_PACKAGE")
extra=()
if [[ $VERSION == 0.3.2 ]]; then
  extra=(--bridge-engine "$BRIDGE/horizon-engine" --bridge-package "$BRIDGE_PACKAGE")
fi
python3 tools/test_foundry_save_migration.py --accept-eula \
  --from-version "$VERSION" --to-version 0.3.5-dev.14 "${old[@]}" "${extra[@]}" \
  --new-engine "$NEW/horizon-engine" --new-resources "$NEW_RES" \
  --new-package "$NEW_PACKAGE" --run-dir "$TEST/migration"
if [[ $VERSION == 0.3.2 ]]; then
  python3 tools/test_legacy_refusal.py --accept-eula --fixture "$TEST/migration" \
    --ordinary "$NEW/horizon-engine" --bridge "$BRIDGE/horizon-engine" \
    --resources "$NEW_RES" --run-dir "$TEST/refusal"
fi
python3 tools/test_foundry_rollback.py --accept-eula "${old[@]}" \
  --fixture "$TEST/migration" --run-dir "$TEST/recovery"
```

Each command writes its own `results.json`. Use a fresh migration for the refusal and recovery commands. Older receipts that lack either settings hash cannot establish what the server was using at migration time. Recreate the disposable test fixture if either field is missing. A retargeted rehearsal is ineligible for the recovery test.

The upgrade must start from a byte-identical ZIP restoration. It checks the paid recipe boundary, all 13 tiers, sided automation, ingredient components, the wet sponge fuel remainder, wireless and generator state, Rainbow Coal and a distant unloaded furnace. The 0.3.2 bridge runs once before five ordinary starts. Refusal checks compare the saved project and version, the retained block namespace and all files of four refused copies.

The world ZIP contains the world only. The migration copies the stopped server configuration separately and records both the original and converted file digests. For the 0.3.2 bridge and dev.11 through dev.13, it sets Silver Furnace generation to 137 FE/t in the test configuration and checks that the candidate actually uses that rate.

Recovery uses the original server with a second fresh restoration and the old settings. It verifies the unfinished work, advances from tick 57 to 159, then checks the output on tick 160. A restart and 320 further ticks check for duplication. The stopped original, converted world and backup must still match their recorded hashes.

Run `python3 tools/test_legacy_receipt.py` for the small tests without launching Minecraft. They include a valid ZIP with altered contents and an unexpected path.

## Check damaged copies

Run the following after a successful migration. The first command runs synthetic tests. The second uses the completed fixture, including the two world trees, settings and backup. It creates a fresh temporary copy for each fault. It requires a failure before a recovery directory or server is created and confirms that the source files did not change.

```bash
python3 tools/test_migration_provenance.py
python3 tools/test_rollback_guards.py "${old[@]}" --fixture "$TEST/migration" --output "$TEST/guards.json"
```

| Change in test copy | Expected diagnostic |
| --- | --- |
| Append data to stopped-world.zip | Backup changed |
| Change the original project settings | Original config changed |
| Change the converted project settings | Converted config changed |
| Change an original region | Original changed |
| Change a converted region | Converted save changed |
| Remove the original settings digest from the report | Missing migration-time configuration checksums |

These checks detect accidental changes against a trusted local record. Store the original configuration separately with the world backup. Never try to recover a personal save with this fixture harness.

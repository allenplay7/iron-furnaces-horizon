# Dev.14 candidate validation

The hosted gameplay job for `fix/foundry-reopen-c666da0` runs on Ubuntu when that exact branch receives a push in the source repository. The default branch needs the workflow file for [manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow). The dev.14 branch is outside the self-hosted Windows allowlist. The Linux job keeps the standalone client for the old inventory regression. The native partner tests use a separate build of the three pack 14 archives. Jade and Vast Ores are outside those native builds. [Full five-mod and seven-mod tests](FOUNDRY-WINDOWS14.md) use separate installations.

## What the candidate requires

- A vanilla furnace with Foundry loaded and an ordinary Iron Furnace each transfer stacks of eight iron, eight gold and one gold. The open inventory, closed inventory and authoritative count must agree.
- A third world cooks one gold item. The fixture adds a stale crafting recipe and a missing ID. The block initially has three slots because the empty trailing entries were omitted. Opening it must restore 19 slots before the server calculates player inventory offsets. A single shift-click must leave exactly one ingot in hotbar slot 8. Check the authoritative count after closing, after 40 ticks and after saving and reopening. Check the single XP payout, real recipe unlock and absence of a stale or repeated reward.
- The AE2 tests run all three native archives with the pinned server. They exercise dispatch between two machines, component-bearing inputs and three simultaneous requests through two factory lanes. Test server starts use loopback offline mode.
- The generator tests compare idle networks with one and five coal and run a separate outage test. A single coal must account for 32,000 FE over three restarts. At the final checkpoint the network must retain 27,630 FE after consuming 4,370 FE. The command-visible terminal powered flag is reported separately. Its value alone cannot prove that the terminal screen works.
- The JEI client exercises 15 actual transfers per category. The final check compares each screenshot with its recorded digest.

The package upload follows the selected gameplay tests. A failed, skipped or cancelled required result cannot satisfy the dev.14 checks. Earlier failures stay failures even when independent inventory diagnostics succeed. The hosted runner does not upload worlds, prepared Minecraft resources, server logs or native game binaries in the new evidence steps. The separate source workflow records the direct-link result and requires a verified launcher build. A passing local run cannot establish the status of a hosted job.

## Reproduce offline

Use Python 3.11+, set `HORIZON_PIN=c666da0ce8ba97d5542e9d321d40f9df10455e29` in the environment and use prepared Java 26.3 resources. Use disposable game folders. The server commands below assume you have accepted the Minecraft EULA. Review all native code before building. Use the [pack build instructions](FOUNDRY-DEV14.md) with `--native-only` and the original partner checkouts to create the three archives. Use the launcher to build a client and server with just those native archives. Use a separate standalone client built from the same dev.14 archive.

The exact commands are in the last steps of `dedicated-c666da0` in `.github/workflows/hosted-gameplay.yml`. Use a new TEST_ROOT holding the three archives in `pack14-archives`, the dedicated export in `pack14-server`, and the prepared game data in `resources`.

| Variable | Input |
| --- | --- |
| FOUNDRY | Intact dev.14 archive |
| CONTENT | Extracted dev.14 archive |
| SOLO | Standalone client binary |
| TRIO | Client binary built with Foundry, AE2 and JEI |
| CTL | Matching Horizon control binary |

```bash
set -euo pipefail
export HORIZON_PIN=c666da0ce8ba97d5542e9d321d40f9df10455e29
client_args=(--windowed --offscreen --content "$CONTENT" --ctl "$CTL" --resources "$TEST_ROOT/resources")
for name in stock foundry recipe_award; do
  script=tools/test_inventory_sync.py
  if [[ $name == recipe_award ]]; then script=tools/test_recipe_awards.py; fi
  python3 "$script" "${client_args[@]}" --game "$SOLO" --only "$name" --run-dir "$TEST_ROOT/inventory-sync-$name"
done
for test in timing-only component-lots factory-contention terminal-power generator-recovery; do
  python3 tools/test_ae2_processing_return.py --accept-eula "--$test" \
    --pack14-native "$TEST_ROOT/pack14-archives" --foundry "$FOUNDRY" \
    --engine "$TEST_ROOT/pack14-server/horizon-engine" --resources "$TEST_ROOT/resources" \
    --run-dir "$TEST_ROOT/pack14-$test"
done
python3 tools/check_pack14_build.py client "$TEST_ROOT/pack14-archives" "$TRIO" "$FOUNDRY"
python3 tools/test_jei_packaged_transfer.py "${client_args[@]}" --game "$TRIO" --run-dir "$TEST_ROOT/pack14-viewer"
python3 tools/check_pack14_results.py "$TEST_ROOT"
python3 tools/test_pack14_results.py "$TEST_ROOT"
```

Keep the logs, screenshots and exports in place until the two final checks finish. The second test alters 14 reports in memory and verifies that all variants fail. It leaves each original file intact.

For the separate installed Windows checks, run `tools/test_windows_gameplay.py` with the arguments in [Windows verification](FOUNDRY-WINDOWS14.md), selecting `--only stock`, `--only foundry` and `--only recipe_award` in fresh directories.

## Standalone source workflow

The [pinned SDK documentation](https://github.com/horizon-rust/horizon/blob/c666da0ce8ba97d5542e9d321d40f9df10455e29/docs/modding/src/reference/sdk/05-commands.md#L21-L22) directs native mixin builds through the launcher. The command `cargo horizon-mod build` still runs. The source job accepts exit 1 only with the exact four lines emitted by this SDK for the unsupported mixin case. An unrelated error stops the job. Both this case and direct success require the signed launcher build.

The SDK writes a diagnostic source archive with a larger Cargo.lock. Its other 584 members must match the deterministic package byte for byte. The check also requires every registry dependency from the shipped lock in the SDK lock. Only the deterministic dev.14 archive, its validation record and checksums reach the source artifact. Neither the SDK archive nor the compiled libraries go into that artifact. Gameplay evidence belongs to the separate manual workflow.

Use a fresh directory for each build. Native Rust and build scripts run with your permissions. Review the code first. With Linux x86-64, Python 3.12+, OpenSSL 3, JDK 25 and the dependencies in `.github/workflows/check.yml`, run from the repository root. Set HORIZON_SOURCE to the exact Horizon checkout, JAVA_HOME to the JDK and TEMP_BUILD to a new absolute path outside this repository.

```bash
set -euo pipefail
python3 tools/test_verified_candidate.py
python3 tools/package_v3.py
python3 tools/fetch_ci_minecraft.py "$HORIZON_SOURCE/research-lock.json" "$TEMP_BUILD/minecraft"
python3 tools/build_launcher_client.py dist/ironfurnaces_foundry-0.3.5-dev.14.hmod \
  "$TEMP_BUILD/client" --trust-native-code --minecraft "$TEMP_BUILD/minecraft"
```

This downloads signed launcher 0.2.111, Nightly c666da0 and the matching SDK. The rolling Nightly URL must still serve that exact build. For an offline rerun, use `--cache` with signed release folders named `launcher@0.2.111`, `nightly-2026-12-20-c666da0` and `sdk-c666da0ce8ba97d5542e9d321d40f9df10455e29`. Pass `--tools-home` for a trusted test profile containing cached Rust and native build tools. To reuse prepared resources, replace `--minecraft` with `--prepared-home` pointing to that test profile. The launcher still compiles the mod and patch in a new installation. No account, player save or installed native build is required.

The verification step compares both local libraries with the launcher record and the runtime with the signed SDK. It writes `verified-client.json` under the new build directory. The final step in the workflow repeats those checks and verifies the direct compiler log and both archives before staging. Rerun all three steps whenever the package, native SDK or launcher changes.

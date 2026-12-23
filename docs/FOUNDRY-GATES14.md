# Dev.14 candidate validation

The manual hosted gameplay job for `fix/foundry-reopen-c666da0` runs on Ubuntu. It keeps the standalone client for the old inventory regression. The native partner tests use a separate build of the three pack 14 archives. Jade and Vast Ores are outside those native builds. [Full five-mod and seven-mod tests](FOUNDRY-WINDOWS14.md) use separate installations.

## What the candidate requires

- A vanilla furnace with Foundry loaded and an ordinary Iron Furnace each transfer stacks of eight iron, eight gold and one gold. The open inventory, closed inventory and authoritative count must agree.
- A third world cooks one gold item. The fixture adds a stale crafting recipe and a missing ID. The block initially has three slots because the empty trailing entries were omitted. Opening it must restore 19 slots before the server calculates player inventory offsets. A single shift-click must leave exactly one ingot in hotbar slot 8. Check the authoritative count after closing, after 40 ticks and after saving and reopening. Check the single XP payout, real recipe unlock and absence of a stale or repeated reward.
- The AE2 tests run all three native archives with the pinned server. They exercise dispatch between two machines, component-bearing inputs and three simultaneous requests through two factory lanes. Test server starts use loopback offline mode.
- The JEI client exercises 15 actual transfers per category. The final check compares each screenshot with its recorded digest.

The package upload follows the selected gameplay tests. A failed, skipped or cancelled required result cannot satisfy the dev.14 checks. Earlier failures stay failures even when independent inventory diagnostics succeed. The hosted runner does not upload worlds, prepared Minecraft resources, server logs or native game binaries in the new evidence steps. The separate source workflow retains its direct-link check. A passing local run cannot establish the status of a hosted job.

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
for test in timing-only component-lots factory-contention; do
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

Keep the logs, screenshots and exports in place until the two final checks finish. The second test alters 11 reports in memory and verifies that all variants fail. It leaves each original file intact.

For the separate installed Windows checks, run `tools/test_windows_gameplay.py` with the arguments in [Windows verification](FOUNDRY-WINDOWS14.md), selecting `--only stock`, `--only foundry` and `--only recipe_award` in fresh directories.

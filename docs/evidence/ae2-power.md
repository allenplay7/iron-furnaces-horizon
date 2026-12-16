# Foundry 0.3.4 and AE2 0.8.0

[Local dedicated receipt](ae2-power.json) from test harness 5d8a7762979dea9bc6321374447d92159be0efce on Linux x86-64 under WSL2. The [Foundry release](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) was built into the signed SDK export described in [migration notes](migration-033-034.md). The server loaded the unchanged [AE2 WASM release](https://github.com/gtlux34/ae2-horizon/releases/tag/v0.8.0) from the disposable world. The harness checks both archive digests, the native source record and AE2's module SHA-512.

Run python tools/test_ae2_power.py with --engine, --resources, --package, --ae2 and --run-dir pointing to the Foundry Linux export executable, prepared 26.3 resource directory, two release archives and a new directory respectively. Add --accept-eula only if accepted. No player, terminal clicks or account data are involved.

## Measured energy

Placed an iron generator, acceptor, drive with a 1k item cell and terminal in a line. A single coal paid 32,000 FE. At each checkpoint the drive still contained the cell and the fuel slot was empty.

| Step | Stored in Foundry | Remaining fuel energy | Acceptor FE |
| --- | ---: | ---: | ---: |
| All faces disabled for 20 ticks | 800 | 31,200 | field absent |
| East output enabled for 40 ticks | 0 | 29,600 | 2,280 |
| Server restart and 20 ticks | 0 | 28,800 | 3,020 |
| Output disabled for 2,400 ticks | 28,800 | 0 | 0 |
| Reconnected for 40 ticks | 0 | 0 | 28,680 |

The difference during powered intervals matches 3 FE/t idle demand. Reconnecting resumed supply with no second fuel. This establishes energy transfer and demand after restart. It does not establish ME item routing.

## Compatibility issue for gtlux34/ae2-horizon

At [2ba351a](https://github.com/gtlux34/ae2-horizon/blob/2ba351acbc6664796cd514602addcf73edb8234d/src/power.rs#L252-L275) power calculation updates the terminal block property and an internal set. The dedicated command predicate for ae2:terminal[powered=true] returned false at all five checkpoints, including during measured demand. The complementary predicate succeeded. Reproduce with the fixture above, compare the server property to the internal terminal state, then attempt a terminal deposit and extraction with a real player. The cause and UI behavior are unresolved.

[Runtime registration](https://github.com/gtlux34/ae2-horizon/blob/2ba351acbc6664796cd514602addcf73edb8234d/src/lib.rs#L15-L20) gates crafting and execution behind cfg(test). A provider and buses need runtime registration, tick execution, transactional sided item insertion and extraction, persistent job and outstanding output records, and restart reconciliation with cell capacity. A retry must retain components and return only the outstanding count. A processing duration callback must include the actual recipe, lane, batch and Auto Split state. Foundry exports sided ITEMS and a native automation::processing_time helper. That Rust function is not a WASM callback. A shared query contract would allow the scheduler to use it.

Acceptance requires a real processing pattern, an interrupted or full destination, a saved pending request, network reconstruction and one credited output per requested batch after restart. Repeat with component variants, factory lanes, unloading and power loss. Furnace-side chest tests cannot establish those properties.

## Preview follow-up

The later [0.8.2-preview.6 release](https://github.com/gtlux34/ae2-horizon/releases/tag/v0.8.2-preview.6) targets the same Nightly and changes the project ID to ae2_horizon while retaining the ae2 namespace. Test ae990834d579a1fb82a020d6de4bc21bf89ec2ad checked the new release digest and project separately. [All five energy checkpoints](ae2-preview-power.json) matched, including the command-visible terminal discrepancy. [Crafting and execution](https://github.com/gtlux34/ae2-horizon/blob/37f2aab3eed759a1912c6bbc0acc8d2206e85734/src/lib.rs#L18-L21) remain test-only. The new drive visuals, charger and crystal processing do not expose pattern jobs.

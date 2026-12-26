# Automated AE2 processing in seven-mod pack 15.1

Use [the Windows dedicated build](FOUNDRY-DEPTHS-SERVER15.md) and the matching [client](FOUNDRY-WINDOWS15.md) for Minecraft Java 26.4.1. Both sides need the native Foundry dev.15, AE2 +foundry.15 and JEI +foundry.15.1 builds. The tests install the four content archives from the original ZIP into disposable game directories. Launcher compilation and package verification are separate steps.

## Try a processing job

Place an Iron Furnace beside an ME Pattern Provider. Make the face touching the provider accept inputs. Fuel the furnace. Connect the provider to a powered network with a drive, an item cell, crafting storage and a pattern encoding terminal.

1. Use a blank pattern in processing mode. Set the input to one raw iron and the output to one iron ingot. Encode it and put it in the provider. The two samples stay in the player inventory.
2. Put a raw iron in the network. Point an export bus with a crafting card at an empty chest. Filter it to one iron ingot and enable crafting only.
3. Leave the furnace return path closed until the furnace finishes. The crafting CPU waits for the product. Save and restart the server. The pending job and cooked output should both remain.
4. Enable output to the provider. One ingot should reach the chest. Leave the network running with no more raw iron. A second restart should leave the chest at one.

## Reproduce the checks

Use Python 3.11+ and PowerShell 7.3+ from this checkout. Set `$server` to the pack builder output and `$client` to the matching installed horizon-client.exe. Place the intact pack ZIP and standalone dev.15 archive in `$downloads`. The commands assume you have accepted the Minecraft EULA. Choose a fresh short local path for `$runs`. The test clients render offscreen. The servers are offline and restricted to localhost. Keep old saves closed.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:HORIZON_PIN = 'fe2aeab55844548807f4d4569ef6d4eae54906b1'
$engine = Join-Path $server 'engine\horizon-engine.exe'
$resources = Join-Path $server 'engine\.local\horizon-client\26.4.1'
$ctl = Join-Path (Split-Path $client) 'horizon-ctl.exe'
$pack = Join-Path $downloads 'Iron-Furnaces-Vast-Depths-15.1.zip'
$foundry = Join-Path $downloads 'ironfurnaces_foundry-0.3.5-dev.15.hmod'
$common = @('--engine', $engine, '--resources', $resources, '--depths15-pack', $pack, '--accept-eula')
$render = @('--client', $client, '--ctl', $ctl, '--offscreen')
python -B tools/test_me_terminal.py @common @render --run-dir "$runs\pattern" --encode-pattern
python -B tools/test_me_terminal.py @common @render --run-dir "$runs\power"
$cases = 'full','timing-only','factory-only','component-lots','same-product-only','factory-contention','generator-recovery','terminal-power','provider-ports'
foreach ($case in $cases) {
    $flags = @()
    if ($case -ne 'full') { $flags += "--$case" }
    python -B tools/test_ae2_processing_return.py @common --foundry $foundry --run-dir "$runs\$case" @flags
}
```

The scripts preserve each fixture. Allow space for the generated resource caches, especially when retaining all 11 folders. The tests use commands to place infrastructure, supply stock and control time. The pattern case encodes the recipe through a real client. The longer processing case includes a command-seeded pending job as well as requests planned and dispatched by working buses.

## Reading the power indicators

The commanded block flags depend on when the test freezes the server. On the restored idle network, after the third restart, the terminal and drive reported off at game tick 1,692 while the acceptor held 27,630 FE. Four five-tick sprints produced on, on, on and off. The stored energy continued to fall by 13 FE every four ticks. During normal ticks, one conditional command required terminal power, an active channel and drive power together. It succeeded on 16 distinct ticks, four at each offset in the billing cycle.

In the separate player test, the same blocks reported power before a player joined and after logout. With the terminal open, the rendered client and server agreed both during the outage and after restoration. For an actual outage check, use the acceptor energy, stored inventory, terminal view and ability to withdraw. A frozen block flag alone can be misleading. The origin of this paused-state behavior in the game or partner implementation is unresolved.

## Evidence

The Windows runs cover nine dedicated scenarios, the rendered pattern scenario and a two-player terminal outage. The 94 checks match the earlier Linux pack 15 scenario lists. The installed packages differ in the corrected guide and the four additional partners. The comparison checks exact item lots, delivery order, energy samples and server-start counts. Login timing can vary, so the outage check validates calculated drain duration and positive restored power. Screenshots and measurements refer to these local preview builds.

To verify the saved evidence, put the original 15.1 pack, Foundry-Automation15.1-results.json, Foundry-Automation15.1-screens.zip, Foundry-pack15-results.json and Foundry-DepthsServer15.1-results.json together in `$downloads`. Check their published local hashes first.

```powershell
python -B tools/check_automation15_results.py $downloads
python -B tools/test_automation15_results.py $downloads
```

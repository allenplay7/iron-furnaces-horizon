# Pack 15.1 on a Windows dedicated server

Use the complete [seven-mod 15.1 pack](FOUNDRY-WINDOWS15.md) on both clients and the server. The test version is Minecraft Java 26.4.1, Horizon Nightly 2026-12-23 at `fe2aeab55844548807f4d4569ef6d4eae54906b1`. For a Foundry-only game use the [standalone server guide](FOUNDRY-SERVER15.md).

## Prepare an export

Start in the source folder with Python 3.11+ and PowerShell 7.3+. Review the unsigned native code before compiling. Prepare a separate instance with the official Windows x64 launcher 0.2.117, the exact Nightly and your game data. Leave several GB for the launcher and temporary files. Use a new short path on a local drive. Set `$downloads` and `$launcher` to the directory containing the pack and the launcher executable respectively.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$pack = Join-Path $downloads 'Iron-Furnaces-Vast-Depths-15.1.zip'
$server = 'C:\Horizon\Depths151'
python -B tools/windows_depths15.py --pack $pack --build $server --launcher $launcher --trust-native-code
python -B tools/windows_depths15.py --pack $pack --verify $server
```

For a portable version use `python -B tools/package_windows_server15.py --depths Foundry-Windows-Depths15.1.pyz`. The portable version accepts the same options. If the ZIP is beside the utility, omit `--pack`.

* `engine` contains the exported runtime, resources, native mods and patch library. Set the host's `engine.path` to the absolute path of `engine\horizon-engine.exe` in server.toml.
* `instance` is the game directory. Keep `horizon-mods` and `horizon-mods.txt` together there. They supply Jade, Vast Ores, Vast Depths and the recipe bridge. The utility does not run a server, create a world, replace an existing export or accept a license.
* Verify the freshly built export before launch. The checker compares all 2,200 native source files, four content archives and enabled flags, verifies the local DLLs against the manifest and checks the nine runtime files against pinned digests. Pass `--sdk PATH` for the [additional OpenSSL signature check](FOUNDRY-SERVER15.md). The resource checks cover version and required files. Local library manifests are unsigned. Use only a clean, trusted export.

## Offline tests with two players

Use `$client` and `$ctl` from the optimized Windows native pack 15.1 client build. Run in an isolated launcher profile. The following commands create disposable worlds bound only to localhost with a two-player allowlist. They assume acceptance of the Minecraft EULA. Never expose an offline server to the network. Use a fresh directory for each run and leave personal saves closed.

```powershell
$engine = Join-Path $server 'engine\horizon-engine.exe'
$res = Join-Path $server 'engine\.local\horizon-client\26.4.1'
$partners = Join-Path $server 'instance\horizon-mods'
$common = @('--engine', $engine, '--client', $client, '--ctl', $ctl, '--resources', $res, '--accept-eula', '--offscreen', '--join-timeout', '450', '--depths', $partners, '--stack-partners', $partners)
python -B tools/test_hosted_player_menu.py @common --jei --jei-world-fuels --require-gui-atlas --run-dir RUN/withdrawals
python -B tools/test_hosted_player_menu.py @common --spectator-menu --require-gui-atlas --run-dir RUN/spectator
python -B tools/test_hosted_player_menu.py @common --rainbow-owners --run-dir RUN/owners
```

The first run checks recipes, fuel synchronization, shared menu state, three optional upgrades and competing AE2 terminal withdrawals. The second switches a player to spectator mode with the menu open. The last assigns the two real test identities to the machines and checks the Rainbow bonus through logout and reconnect.

See [automated ME processing](FOUNDRY-AUTOMATION15.md) for the additional crafting CPU, terminal, provider and bus tests.

## Recheck the recorded results

Put the 15.1 ZIP, Foundry-DepthsServer15.1-results.json, Foundry-DepthsServer15.1-screens.zip, Foundry-Windows15.1-results.json and Foundry-Survival15-results.json in the same directory. Verify the download hashes first.

```powershell
python -B tools/check_depths_server15_results.py $downloads
python -B tools/test_depths_server15_results.py $downloads
```

These commands compare the two Windows server modes and check the recorded images. The runs allow different players to win concurrent withdrawals. Every attempt must have one recipient and matching server and client counts.

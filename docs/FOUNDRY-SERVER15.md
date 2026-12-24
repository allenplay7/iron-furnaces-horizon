# Foundry dev.15 Windows dedicated server

The tested standalone target is Minecraft Java 26.4.1, Horizon Nightly `nightly-2026-12-23-fe2aeab` and the Windows x64 launcher 0.2.117. The Windows SDK has distinct server slices for the API, engine and runtime. They are signed under `sdk-fe2aeab55844548807f4d4569ef6d4eae54906b1`. Native Foundry code is unsigned and runs with local permissions. Review the source first. Keep old instances and saves intact.

For a seven-mod game, [build the pack 15.1 dedicated server](FOUNDRY-DEPTHS-SERVER15.md) and use the same pack on each client. The guide includes two-player tests for AE2 withdrawals, spectator access and Rainbow ownership.

## Build and verify

Use a separate launcher installation with the matching Nightly and prepared game resources. Use short local paths with enough space for compiler and server copies. The commands below use PowerShell 7.3+, Python 3.11+ and a new output path. They start in the extracted source. Set `$launcher` to the official Windows x64 executable and `$downloads` to the directory containing the dev.15 mod. Set `$server` to a new folder. The launcher may need to fetch build inputs on its first use.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:HORIZON_PIN = 'fe2aeab55844548807f4d4569ef6d4eae54906b1'
$mod = Join-Path $downloads 'ironfurnaces_foundry-0.3.5-dev.15.hmod'
python -B tools/windows_server15.py --package $mod --build $server --launcher $launcher --trust-native-code
python -B tools/windows_server15.py --package $mod --verify $server
```

The same commands work with `Foundry-Windows-Server15.pyz` in place of `tools/windows_server15.py`. The portable tool defaults to the archive beside it. Reproduce the tool with `python tools/package_windows_server15.py Foundry-Windows-Server15.pyz`.

The build verifies the exact input package and launcher, then asks Horizon for a fresh optimized server export. The offline verification compares all 585 exported mod files, checks the local mod and patch DLLs against native-mods.json and verifies the nine runtime files against the measured signed server release. The export must have a server manifest and a `horizon-engine.exe` file. The SDK calls the binary `bin/horizon-client.exe` on both targets. The launcher renames the dedicated one.

The tool also checks the game version and five required resource files. It cannot authenticate arbitrary additions to an export or prove the origin of a locally unsigned library from its own manifest. Only build from trusted input in a clean folder. To revalidate the SDK signature directly, pass `--sdk PATH` to the tool with OpenSSL 3 available. PATH must contain the release's sdk.json, SHA256SUMS, SHA256SUMS.sig and runtime-x86_64-pc-windows-gnu-server.tar.xz. The mod, Windows launcher, SDK archives and prepared Minecraft files are separate from the portable tool.

## Run offline

The export includes the executable, libraries, mod content and resources. Keep the entire folder. A dedicated host can point its `engine.path` to `horizon-engine.exe`. The tests use loopback only. Do not expose an offline server to a network. The following tests assume you have accepted the Minecraft EULA and create new worlds. Replace RUN with a short, disposable local path. To reproduce the multiplayer checks, set `$client` and `$ctl` to the optimized Windows Foundry-only client and control program built for the same Nightly. Use the identical standalone package on both sides.

```powershell
$engine = Join-Path $server 'horizon-engine.exe'
$res = Join-Path $server '.local/horizon-client/26.4.1'
python -B tools/test_dedicated.py --engine $engine --resources $res --offline --accept-eula --run-dir RUN/dedicated
$shared = @('--engine', $engine, '--client', $client, '--ctl', $ctl, '--resources', $res, '--accept-eula', '--offscreen', '--join-timeout', '360')
python -B tools/test_hosted_player_menu.py @shared --contested-restart --verify-recipe-awards --require-gui-atlas --run-dir RUN/duo
python -B tools/test_hosted_player_menu.py @shared --factory-auto-split --require-gui-atlas --run-dir RUN/factory
python -B tools/test_hosted_player_menu.py @shared --furnace-light --server-hints --run-dir RUN/lighting
./tools/check_item_hints.ps1 -Run RUN/lighting -Resources $res -Case server
```

The automated server run used a separate copy of the same 23,650 preparation files. The name and byte hashes match the embedded directory after excluding the launcher's .last-used marker. The three multiplayer runs used the exported resources directly. The standalone run has no silver provider. Its repeated missing ingredient messages name the optional `#c:ingots/silver` tag. For optional materials and JEI see [the separate installation guide](FOUNDRY-WINDOWS15.md).

## Verify the saved runs

```powershell
$files = @((Join-Path $downloads 'Foundry-Server15-results.json'), $mod, (Join-Path $downloads 'Foundry-Server15-checks.zip'), (Join-Path $downloads 'Foundry-dev15-results.json'))
python -B tools/check_dedicated15_results.py @files
python -B tools/test_dedicated15_results.py @files
```

Compare downloaded hashes with SHA256SUMS.txt first. These checks verify the recorded observations. The runtime signature check and game tests above are separate. For the comparison with the earlier Linux run, the checker removes the log envelope and per-command barrier ID from four inventory snapshots. All item and slot data remains in the comparison.

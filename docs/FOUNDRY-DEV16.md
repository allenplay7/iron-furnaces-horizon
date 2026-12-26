# Standalone Foundry 0.3.5-dev.16

Use Minecraft Java 26.4.1 and Horizon Nightly `nightly-2026-12-23-4d72ee1` at `4d72ee15124290ff73153c4e6ae696e730b69484`. Two tested builds carry the December 23 date. The seven-character revision is essential. Keep [packs 15 and 15.1](FOUNDRY-PACK15.md) and standalone dev.15 on `fe2aeab`. Their last matching source is `0c4d6409a3289f75e47a19e2b7067aad2fd2ea84`.

The furnace logic and content are unchanged from dev.15. This preview updates the SDK and package version, checks the installed source files, and adds a dedicated server build to source CI. The file is unsigned native code. Review it before trusting it. Start in a separate instance with a fresh world and keep backup copies of older installations.

## Build and install

Run `python3 tools/package_v3.py` with Python 3.11 or newer. The expected SHA-256 of `dist/ironfurnaces_foundry-0.3.5-dev.16.hmod` is `c5508282f212ab1241a062a53fec468518cf1a1edcd2d163497f511990e72c7b`. Put that file intact in the instance's `horizon-native-mods` directory. Enable it and rebuild with Horizon Launcher. Use identical game and mod versions for all clients and the server.

The official CLI assembled a source archive. All 584 files outside Cargo.lock matched, and the SDK lock preserved the locked registry dependencies. The direct SDK build cannot link native mixins. Launcher 0.2.117 built the optimized mod and patch for the Linux client and server and the Windows x64 server using Rust 1.99.1. The release checks verify signatures on the inputs. They do not sign the mod.

## Repeat the Linux checks

Use JDK 25, OpenSSL 3 and the dependencies in [.github/workflows/check.yml](../.github/workflows/check.yml). Set HORIZON_SOURCE to the exact Horizon checkout and RUN to a new private scratch directory. Review the native code and accept the Minecraft EULA before using the respective options. The build downloads inputs. Gameplay uses offline loopback.

```bash
set -euo pipefail
export HORIZON_PIN=4d72ee15124290ff73153c4e6ae696e730b69484
pkg=dist/ironfurnaces_foundry-0.3.5-dev.16.hmod
python3 tools/package_v3.py
python3 tools/fetch_ci_minecraft.py "$HORIZON_SOURCE/research-lock.json" "$RUN/minecraft"
python3 tools/build_launcher_client.py "$pkg" "$RUN/client" --trust-native-code --minecraft "$RUN/minecraft"
python3 tools/build_launcher_server.py "$pkg" "$RUN/client" "$RUN/dedicated" --trust-native-code
python3 tools/verify_hosted16.py "$pkg" "$RUN/client" "$RUN/dedicated" "$RUN/world" "$RUN/proof.json" --accept-eula
```

The rolling Nightly URL can change. If the requested build has moved, the client tool tries the dated archive. Both routes require the original full tag signature, pinned SDK and matching signed asset checksums. A local signed cache stays offline. An unavailable release stops the build.

For rendered tests, use disposable copies of the exported client and prepared 26.4.1 resources outside the managed installation. Run [the prior standalone test commands](FOUNDRY-DEV15.md) using the dev.16 archive, current SDK, and matching exports. For the migration run use `--from-version 0.3.5-dev.15 --to-version 0.3.5-dev.16` with both standalone server exports. Keep personal saves out of the test harness. The legacy 0.3.2 bridge needs a separate 26.3 intermediate step.

## Windows dedicated server

Build the Python tool with `python tools/package_windows_server15.py Foundry-Windows-Server16.pyz --dev16`. Place it beside the dev.16 archive. Use Python 3.11 or newer on Windows x64. Install and prepare the exact Nightly first. Set $Launcher to the absolute path of the tested Horizon Launcher 0.2.117 executable, then choose a fresh export directory.

```powershell
python -I .\Foundry-Windows-Server16.pyz --build .\Foundry16Server --launcher "$Launcher" --trust-native-code
python -I .\Foundry-Windows-Server16.pyz --verify .\Foundry16Server
```

The tool checks the installed source tree, compiler identity, libraries and nine runtime files. For an additional OpenSSL 3 signature check, use `--sdk` with a directory containing the signed SDK file list, signature, sdk.json and Windows server runtime archive. No server is started by verification. The launcher export includes local game resources and must stay private.

## Local evidence

* Both Linux client and server used the same native source. The server matched all 60 reviewed cases across 30 starts. Two-player tests passed 22 inventory and recipe checks, 15 factory checks and two lighting checks. Both players rendered the contested extraction. Other phases included a headless peer.
* Three generated walls contained 39 furnaces each. After restarting, outputs remained at 39 from tick 180 through tick 500. The six captures matched all 234 expected faces. Wrong comparisons failed in 42 negative controls.
* The Windows migration restored 25 generated world files, exercised all 13 tiers, and completed four candidate restarts. The original stopped fixture stayed byte-identical. A copied custom Silver generator setting still delivered 137 FE per tick.
* Run `python tools/check_standalone16_results.py DOWNLOADS` with the matching archive, results JSON and screenshot ZIP together. This checks stored evidence. Only a live run tests the game itself.

The local Linux run used verified prepared inputs and a cached compiler. The Windows server tool verified a separate launcher export. These results cover offline play and synthetic saves. They do not establish authenticated networking, a player's save, dev.16 partner compatibility, graphical launcher installation, a hosted CI result, or a published release.

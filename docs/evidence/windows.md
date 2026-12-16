# Windows clients on a Linux dedicated server

Local checks on Windows x86-64 and Ubuntu 22.04 under WSL2. Each used a new allowlisted world on 127.0.0.1 and two synthetic players in separate game directories. The renderer ran offscreen, with actual control clicks. The server inspected inventory and arranged fixtures. This is offline multiplayer on one host. Graphical launcher Play, signed-in play, independent hosts and a Windows server remain separate checks.

The inputs were Minecraft 26.3, launcher 0.2.110, signed SDK 7ec3f5b46c2cd06bff377e8080bffef3e7edff19 and [Foundry 0.3.4](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) at 995647e75309a120018efa79efe939460aa51c56. The JSON files include test revisions, binary hashes and the paired source hashes from both launcher manifests. The engine executable hashes alone do not identify native modules. The receipts omit the initial menu dump.

| Run | Observed |
| --- | --- |
| [Smelting](windows-smelting.json) | 27 checks. All 13 tier catalysts returned full tabs of 73 smelting, 25 blasting and 9 smoking recipes. Both augment catalysts returned their full respective tabs. |
| [Blasting](windows-blasting.json) | 26 checks. Raw iron to iron ingot with the blasting augment. |
| [Smoking](windows-smoking.json) | 26 checks. Beef to steak with the smoking augment. |
| [Contested output](windows-restart.json) | 11 checks without JEI. The actor kept one cooked ingot through disconnect. Two gold recipes saved at tick 57 with 1,224 burn remaining, restarted and completed in 103 ticks. Both returning rendered clients opened one machine and sent concurrent shift-clicks. One got one ingot, the other zero. The adjacent furnace retained its own ingot after 320 ticks. |

Every JEI mode checks result and ingredient lookup, normal and maximum transfer, multiple sources, partial and full inputs, incompatible and missing stacks, custom components and limits, repeat clicks and player isolation. The actor supplies fuel, cooks, extracts and keeps one output. The peer is headless for JEI. These checks exercise the server inventory path. They do not exhaust adversarial packets or establish visual fidelity.

## Reproduction

1. Use verified launcher builds for Windows client and Linux dedicated server with matching manifests. Supply the verified portable Java 25 home explicitly to preparation. Keep both installations disposable. Keep Linux export and its .local/horizon-client/26.3 tree together in an isolated writable WSL workspace.
2. For JEI follow the paired preparation in [hosted-gameplay.yml](../../.github/workflows/hosted-gameplay.yml). Preserve the MIT license at Hippeds source 4b0f4bb48744a7b2d01286e5781efd938858490d. The only direct dependency is the local Horizon API. Retarget the manifest from 2b77287de099c9316278ba7ac4d83590fdb7ef30. Verify all 103 duplicate assets against originals before omitting the redundant tree. Apply tools/instrument_jei_hitboxes.py to the isolated copy. The observer records geometry and routes. The public JEI binary was not tested.
3. Run python tools/test_hosted_player_menu.py with --client, --ctl and --resources pointing to Windows paths, --engine pointing to the WSL UNC path of horizon-engine, --wsl-distro naming that distribution, --require-gui-atlas and a fresh short --run-dir. Include --accept-eula only if accepted. Add --jei --jei-mode smelting, blasting or smoking in separate runs. With Foundry alone add --contested-restart. Each run creates a fresh foundry-fixture-UUID directory next to the export directory. Retain only the specific test directories needed.
4. The first smelting attempt encountered a Windows file sharing violation. A bounded read retry handles an exclusive writer without accepting stale clicks. The first race fixture obstructed one player's view. The revised start positions give the two players unobstructed opposite faces.

## ME terminal follow-up

[Test revision aee70e8](https://github.com/allenplay7/iron-furnaces-horizon/commit/aee70e870a7e2e2245882c4ba1d1e2e55e677d8a) and [local receipt](windows-me-terminal.json). Use the same Windows and Linux Foundry-only exports as the restart test. Run tools/test_me_terminal.py with the same binary, WSL, resources, fresh run directory and EULA arguments, without --require-gui-atlas or --contested-restart. Supply --ae2 pointing to the unchanged [0.8.2-preview.6 WASM release](https://github.com/gtlux34/ae2-horizon/releases/tag/v0.8.2-preview.6) from 37f2aab3eed759a1912c6bbc0acc8d2206e85734. The harness checks its digest, WASM hash and both Foundry source records.

One rendered player took a cooked ingot and shift-clicked it into a terminal powered by a separate Foundry generator. The drive's 1k cell recorded one ingot and the player held zero, both before and after stopping the server and reconnecting. Withdrawing and retrying left the cell empty of iron, the player with one ingot and the furnace output empty. This verifies manual ME storage and network recovery despite the [command property discrepancy](https://github.com/allenplay7/iron-furnaces-horizon/pull/13). No bus or processing pattern was involved.

## Survival upgrades

[All 16 routes](windows-upgrades.json) passed in one separate integrated Windows offscreen session at 0928c94037d43af2bd314abff8b1f221c1e64376. Use the Foundry-only client above with python tools/test_survival_upgrades.py --windowed --offscreen and the same --game, --ctl, --resources, --content and fresh --run-dir arguments used for the Windows smoke job. Each case seeds seven raw iron without fuel, interacts with one upgrade in survival, checks its consumption and target identity, then tries the same upgrade against the new tier. The invalid repeat must leave the upgrade in the player's inventory, the block unchanged and all seven inputs in the machine. This checks use, independently of crafting.

## Rendered settings follow-up

This later run updates the control rows marked U in the earlier matrix. [31 clicks and returned values](windows-settings.json) at d0e924ab1087c09ec95a4cc0f61063c84414e9c1 passed on the released 0.3.4 Windows client. Run tools/test_rendered_settings.py with the same integrated smoke arguments as the survival upgrades, including --windowed --offscreen. The local run invoked its controls case in an already started disposable Session after inspecting the initial furnace UI. The case replaces that test block before starting. The GUI hotbar widget anchors the clicks. Each action must change or retain the expected server-side block field after a tick.

The checks cover the augment tab both ways, forward and reverse cycling for all six faces, both automatic I/O switches, all five redstone modes, both subtraction buttons and bounds, a six-face reset and both factory Auto Split controls. A separate controlled data merge sets subtraction to 14 before testing the upper bound. Persistence across reopening, localization, other scales and pixel matching remain distinct tests.

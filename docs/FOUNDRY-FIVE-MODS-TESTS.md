# Offline integration checks for Foundry dev.10

Use the [five-mod setup](FOUNDRY-FIVE-MODS.md) with launcher 0.2.111 and Nightly c666da0. Build the three native archives together for each target. Keep the launcher receipt and libraries beside each binary. Use the versioned native filenames in NATIVE and place jade_horizon.hmod and vastores.hmod in PARTNERS. CONTENT is the extracted dev.10 archive. All run directories must be new. Set the HORIZON_PIN environment variable to c666da0ce8ba97d5542e9d321d40f9df10455e29 for the hosted harness. These commands require Python 3.11 or newer, prepared game resources and a working renderer. Only use the server commands after accepting the Minecraft EULA.

```text
python tools/package_five_mods.py NATIVE PARTNERS NEW.zip
python tools/test_combined_partners.py --game CLIENT --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir NEW_RUN
python tools/test_hosted_player_menu.py --engine ENGINE --client CLIENT --ctl CTL --resources RESOURCES --accept-eula --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir NEW_SERVER_RUN
python tools/test_hosted_player_menu.py --launcher LAUNCHER --client CLIENT --ctl CTL --resources RESOURCES --accept-eula --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir NEW_LAUNCHER_RUN
```

Choose the server route that matches your platform. The engine command uses a Linux native server export. On Windows use the launcher command with an installed native client in an isolated launcher home. This starts the server from the native client version. It does not create a Windows dedicated export. The fixture writes a two-name allowlist, uses offline test identities and binds to 127.0.0.1. Keep the offline server private.

## What to check

- Inspect the three native source hashes and the patch and mod libraries. One WebAssembly module should load in each process. AE2 runs natively in this pack. Do not add a second copy in horizon-mods.
- Each integrated run exercises 15 JEI transfers per recipe mode. Check menu and authoritative slots, stack limits, custom batch data and unused inventory. A full inventory includes 35 stacks of cobblestone and one ingredient slot.
- Inspect the raw silver recipe, Jade's progress and output, one item in the terminal and the empty terminal after withdrawal. The iron-only filter must leave silver in the furnace. The silver filter must collect exactly one ingot.
- On the dedicated server, use a server-only data pack. Compare JEI pages with the measured base, speed and fuel generator budgets before and after reload. Zero-energy quartz must have no generator entry.
- The dedicated scenario uses a rendered JEI transfer and survival fuel click, then two rendered players at one ME terminal. Check the authoritative owners after every simultaneous shift-click and require the two clients to agree. A client's first local reading can precede server reconciliation. Recheck the empty cell and player inventories after retries and 320 more ticks.

Keep the gameplay screenshots with results.json. The tests use disposable worlds, loopback connections, offline identities and command-built fixtures. The hosted script's name does not imply a hosted CI run.

## Optional stock menu update

The previous pack is still buildable. Use the following commands for the paired 10.1 previews. BASE contains the prior AE2 +foundry.10 and JEI +foundry.6 hmods. Put the unchanged dev.10 furnace archive in STOCK alongside the two generated packages. Build them together with the same Nightly and use the same Jade and Vast Ores packages as before.

```text
python tools/package_stock_terminal.py BASE STOCK
python tools/package_five_mods.py STOCK PARTNERS STOCK.zip --stock
python tools/test_stock_menu.py --game CLIENT --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir NEW_STOCK_RUN
python tools/test_stock_upgrade.py --old-client PREVIOUS_CLIENT --new-client CLIENT --foundry DEV10_HMOD --ctl CTL --resources RESOURCES --partner PARTNERS --run-dir NEW_UPGRADE_RUN
python tools/test_me_terminal.py --stock-package AE2_STOCK_HMOD --engine ENGINE --client CLIENT --ctl CTL --resources RESOURCES --accept-eula --offscreen --run-dir NEW_RESTART_RUN
python tools/test_me_terminal.py --stock-package AE2_STOCK_HMOD --engine ENGINE --client CLIENT --ctl CTL --resources RESOURCES --accept-eula --offscreen --encode-pattern --run-dir NEW_PATTERN_RUN
```

The restart and pattern tests use the three native packages. The five-mod server commands above add both ordinary packages. For the 10.1 pair, a race must leave both initial counts at zero or show the sole server recipient. An initial claim by the losing player fails the test. Alternate the click submission order, then withdraw once with each player acting alone. Require both clients to agree with the server after each transaction and after an empty retry.

The single-player size test runs the network at ordinary speed while the menu is open. Compare the screenshots for the standard, compact and restored views. Each should display the same seven ingots. Check the ordinary chest in the same world. Use the migration test on a generated save only. It checks all 13 furnace tiers, the server's storage cell, Horizon's backup prompt and the unchanged original after the test.

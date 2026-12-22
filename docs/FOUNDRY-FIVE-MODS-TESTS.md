# Offline integration checks for Foundry dev.10

Use the [five-mod setup](FOUNDRY-FIVE-MODS.md) with launcher 0.2.111 and Nightly c666da0. Build the three native archives together for each target. Keep the launcher receipt and libraries beside each binary. Use the versioned native filenames in NATIVE and place jade_horizon.hmod and vastores.hmod in PARTNERS. CONTENT is the extracted dev.10 archive. All run directories must be new. These commands require Python 3.11 or newer, prepared game resources and a working renderer. Only use the dedicated command after accepting the Minecraft EULA.

```text
python tools/package_five_mods.py NATIVE PARTNERS NEW.zip
python tools/test_combined_partners.py --game CLIENT --ctl CTL --resources RESOURCES --content CONTENT --partner PARTNERS --windowed --offscreen --run-dir NEW_RUN
python tools/test_hosted_player_menu.py --engine ENGINE --client CLIENT --ctl CTL --resources RESOURCES --accept-eula --offscreen --require-gui-atlas --jei --jei-world-fuels --stack-partners PARTNERS --run-dir NEW_SERVER_RUN
```

## What to check

- Inspect the three native source hashes and the patch and mod libraries. One WebAssembly module should load in each process. AE2 runs natively in this pack. Do not add a second copy in horizon-mods.
- Each integrated run exercises 15 JEI transfers per recipe mode. Check menu and authoritative slots, stack limits, custom batch data and unused inventory. A full inventory includes 35 stacks of cobblestone and one ingredient slot.
- Inspect the raw silver recipe, Jade's progress and output, one item in the terminal and the empty terminal after withdrawal. The iron-only filter must leave silver in the furnace. The silver filter must collect exactly one ingot.
- On the dedicated server, use a server-only data pack. Compare JEI pages with the measured base, speed and fuel generator budgets before and after reload. Zero-energy quartz must have no generator entry.
- The dedicated scenario uses a rendered JEI transfer and survival fuel click, then two rendered players at one ME terminal. Check the authoritative owners after every simultaneous shift-click and require the two clients to agree. A client's first local reading can precede server reconciliation. Recheck the empty cell and player inventories after retries and 320 more ticks.

Keep the gameplay screenshots with results.json. The tests use disposable worlds, loopback connections, offline identities and command-built fixtures. The hosted script's name does not imply a hosted CI run.

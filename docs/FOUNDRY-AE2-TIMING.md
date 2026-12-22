# Iron Furnaces Foundry dev.10 with AE2

This optional local preview lets an AE2 Pattern Provider use the recipe times of adjacent Iron Furnaces. Foundry dev.10 still runs by itself. Use a new Horizon instance for this pair.

## Installation

1. Select Horizon Nightly 2026-12-20, commit `c666da0ce8ba97d5542e9d321d40f9df10455e29`, with prepared Minecraft 26.3 resources.
2. Put both files below in the instance's `horizon-native-mods` folder. Keep other AE2 and Iron Furnaces versions out of this instance, including the older AE2 WebAssembly preview in `horizon-mods`.
3. Enable both mods, build the native mods with the matching SDK and start a fresh world. Use the same pair on the server and every client. Only install native code you trust. It runs with your account's permissions.
4. Place a gold furnace above a Pattern Provider and a diamond furnace to its west. Open the input on each face touching the provider. With both available, a one-item raw iron processing job should go to diamond. A speed augment in gold makes it the faster choice. The provider can try another side if the preferred input is closed.

| Package | SHA-256 |
| --- | --- |
| `ironfurnaces_foundry-0.3.5-dev.10.hmod` | `4afaa6a617f84daca393276f3db3bc508994d3dffdd5a0d39d247c78cb29e4b0` |
| `ae2_horizon-0.8.6-preview.8+foundry.10.hmod` | `79112d3706dafcd03c8db15d749647a153bf47252da54b8cc5f503b194265597` |

## What the provider considers

For a processing pattern with one input type, the native AE2 preview asks Foundry for the nominal processing time at each adjacent machine. It orders the eligible Foundry positions by that time, preserving the order of equal times. Other targets keep their positions. AE2 still performs its normal insertion and transaction checks. A machine's nominal time does not predict delays from occupied slots, missing fuel or insufficient power. Multi-input patterns retain their original dispatch behavior.

This is a separate adaptation of [AE2 Horizon preview.8](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79). It includes the adapted source, credits, license texts and original assets. Its code uses LGPL-3.0-or-later. Models and textures carry the upstream CC BY-NC-SA 3.0 terms. See the included NOTICE for the full credits and exceptions. Foundry itself is unchanged and retains its own license.

## Offline results

| Scenario | Observed behavior |
| --- | --- |
| Timing comparison | The earlier AE2 WebAssembly preview used the first side and selected gold. The native preview selected diamond, then gold with a speed augment. It preserved order on equal times and fell back when the first input was closed. All four ingots returned once and the count held through a restart and 320 ticks. |
| Distinct components | AE2 imported three pieces of raw iron marked 11, two marked 22 and one unmarked piece from a chest. A precise filter sent the first batch into two lanes as 2+1. The second batch waited through a restart for space, then filled the vacated lane. Both reservations survived another restart at tick 57. The final cell contained five ordinary ingots and one untouched raw control after 20,000 FE and three restarts. |
| Same output | Three real requests for iron shared two factory lanes with full export destinations. The last job waited at 3,999 FE and ran at 4,000 FE. Opening destinations out of order delivered one ingot each for 12,000 FE total. Three restarts and a further 400 ticks produced no extra output. |
| Pattern terminal | The player encoded and installed a processing pattern through the UI and kept both sample items. A crafting export bus used that pattern. The pending job survived restart, returned one ingot and stayed settled through another restart. |
| Shared storage | Two rendered offline clients tried to withdraw a single deposited ingot after restart. Exactly one player got it. A retry created no duplicate. |
| Other checks | Both AE2 versions passed 26 processing and network checks, including a remote chunk unloaded for 320 ticks. Additional tests covered two same-product requests, stock export and return, generator power, charger and accelerator faces, inscriber ports and idle energy use through tick 10,944. |

The Windows launcher built the two actual archives in an isolated instance. Windows integrated gameplay covered the timing and marked-input scenarios. Linux dedicated gameplay used the exact extracted archive contents. Rendered multiplayer used offline players on the same computer. Test commands set up networks, filters, inventories and power. Some of the 26 processing checks seed a pending CPU job. The pattern and three-request tests use actual processing requests.

The tests used generated worlds. They do not verify migration between the two AE2 implementations, independent computers, authenticated accounts or a hosted release. This unsigned local build is specific to the pinned Nightly. No upstream package was replaced.

## Reproduction

The source archive includes the build and verification scripts. Run `tools/package_ae2_timing.py` with the AE2 Horizon checkout and a new output directory. It uses pinned Git objects from upstream commit `94a3b27debcfff2460dd68ed9f307c0c34e22d79`. The native libraries, both source identities and the archive hash are checked before each paired gameplay run.

Use `tools/test_ae2_local.py` for integrated testing, `tools/test_ae2_processing_return.py` for dedicated gameplay and `tools/test_me_terminal.py` for rendered terminal tests. Each takes a fresh run directory. See each script's help for the paths and scenario switches. The standalone controls are in `tools/test_ae2_pair_build.py`.

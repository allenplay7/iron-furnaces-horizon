# Iron Furnaces Foundry 0.3.5-dev.6

**Local preview for Minecraft 26.3 and Horizon Nightly 2026-12-20 (`c666da0`).** Tested on December 23, 2026, using isolated Windows and Linux launcher installations and generated worlds. No account, private save or public server was used.

## Install in an isolated instance

1. Select the December 20 Nightly in a new instance. Keep existing worlds backed up and closed.
2. Put just `ironfurnaces_foundry-0.3.5-dev.6.hmod` in that instance's `horizon-native-mods` directory. Do not combine two Foundry versions or the other Iron Furnaces port. They share block names.
3. Enable Foundry and build native mods. The launcher needs the matching SDK and prepared game resources. Only accept native code you trust. The tests used launcher 0.2.111.
4. Try a fresh world. Hover **+** in the furnace to see **Augments** and select it to open the three augment slots. Hover **<** to see **Furnace** and select it to return.

Do not open a legacy 0.3.2 save with this preview. It has a different project ID. No migration hook is included.

## What changed since dev.5

The two localized page hints now appear just below the button. They use the game's tooltip drawing API and leave the movement tutorial enabled. Auto Out is wider so its text clears the border. Each button uses one rectangle for drawing, hit testing and hints.

Only five of the 584 package entries changed. The implementation change is confined to `src/ui.rs`. Three files record the version bump and the modification notice describes the work. Recipes, models, textures, machine logic, networking and saved state code match dev.5 byte for byte.

## Offline evidence

| Test | Result for dev.6 |
| --- | --- |
| First-run tutorial | Both tab names were readable with the tutorial visible at scale 3. The checker rejected the original obscured dev.5 capture and the separate dev.5 capture made with the tutorial disabled. |
| Scales 1, 2 and 3 | 39 frames at 1280 × 720 with the standard English font. Verified 24 labels, 12 Auto In / Auto Out labels and 36 tooltip lines. Hover text was absent in the corresponding base images. |
| Controls and slots | At each scale, 12 factory slots switched to three augment slots and back. Clicking the widened area of Auto Out worked. A click in the gap changed neither switch. A separate 31-click sequence matched the earlier settings values and reset all six sides. |
| Energy | Six iron ingots cost 24,000 FE. The generator stored 3,200 FE after 80 ticks. The transmitter retained 640,000 FE. |
| Furnace wall | The ordinary, Halloween and Christmas rows each covered all 13 tiers. All 39 lit. After saving at tick 57 and reopening, every furnace kept its orientation and skin and held one iron ingot at both tick 180 and tick 500. |
| Survival | Placement and drops passed for all 13 tiers. Each of 16 upgrade routes retained seven input items. Repeating the invalid upgrade consumed nothing. The standard crafting table produced all 35 expected recipes. |
| Optional material tags | A disposable test provider supplied seven substitute tags. All 11 optional recipes crafted. This establishes recipe wiring only. The Allthemodium family still needs its actual material provider. |
| Factory and power | All 23 scenarios passed, including mixed inputs, lane reservations, processing retries, directional hoppers and wireless transfer. The nine-tier Rainbow network produced 500,000 bonus FE and disabled the bonus when one tier stopped. |
| VastOres 0.4.1 | A real silver ore input resumed at tick 57 and produced one ingot at tick 160. Two factory lanes used 8,000 FE for two ingots. Both counts held through tick 480. Five recipes crafted with VastOres silver. |
| Linux server | The 60 results comprise 56 gameplay cases and four inventory snapshots. They cover all tier timings and batch sizes, hopper filters, backpressure, power, ingredient changes and restarts. The server ran without clients. |
| Distant factory | In a separate eviction test, the chunk stayed unloaded for 200 ticks. Reload preserved 57 paid ticks and 2,575 FE of reserved energy. The factory used 4,000 FE total and produced one item. |
| Inventory synchronization | One new world per control. A stock furnace with Foundry loaded and a Foundry iron furnace each produced stacks of eight iron ingots, eight gold ingots and one gold ingot. All six shift-clicks gave the same counts in the open client, closed client and authoritative inventory. Counts remained correct after settlement. |
| Sparse inventory | Restoring a three-slot machine expanded it to 19 slots before extraction. One gold ingot and one XP arrived, with no duplicate after 320 ticks. The stale crafting ID did not unlock. |
| Hopper interaction | In both the full and partially full inventory cases, one player and one hopper each took one of two gold ingots. Only the player unlocked the recipe and collected the two XP. The first pull occurred on the first world tick after the click. |
| Windows launcher server | All 15 offline checks passed with two simultaneous clients on one computer. The player who took the output received one ingot. The peer received none. The server retained Auto Split and a 3+2 input distribution through restart and reconnect. With splitting disabled the two lanes stayed at 1+6 for 320 ticks. With splitting enabled, two occupied lanes also stayed at 1+6 for 20 idle ticks without power. |
| Source | 40 Rust tests standalone and 41 with the optional JEI .5.2 source, 15 content checks, six resource staging tests, four partner-load checks, three guide checks and 11 hook targets passed. The suites overlap. |

The inventory controls use the original script from [draft #20 at 9e375a4](https://github.com/allenplay7/iron-furnaces-horizon/commit/9e375a46ae15b03e5ae5dd4f97c4c016741a1eb3). The mixed-bank test also checks the backing slot count before and after opening. These are local Windows results. The remote jobs and older packages have their own status.

## Optional JEI guide and transfers

The launcher built dev.6 together with the separate **JEI 0.10.12+foundry.5.2** preview. The Windows test matched both archives to the source digests in the launcher's build record and verified all recorded native libraries. The client used the packaged mods without click instrumentation.

To try the guide in a fresh instance, put `jei_hzn-0.10.12+foundry.5.2.hmod` beside Foundry in `horizon-native-mods`. Enable both and rebuild the native client. Open a furnace, hover over a Foundry item in JEI or the hotbar and press **W**. If search has focus, press **Enter** first. Use the arrow keys or mouse wheel to browse and **Esc** to return to the furnace.

The guide displayed 43 distinct item pages at scale 3. All 43 page bodies and seven repeat views matched the corresponding dev.5 captures. Opening, closing, search focus, wraparound, scrolling, hotbar lookup and scales 1–3 passed. The inventory stayed unchanged.

Smelting, blasting and smoking each passed 11 transfer checks, including single clicks, Shift-clicks and retries. With 11 of 16 items in the furnace, a stack limited to eight with the same item ID and batch could not top it up. A later compatible stack filled it to 16 and left the smaller stack untouched. Two six-item stacks limited to eight filled an empty furnace to eight and left four. A second Shift-click moved nothing.

For generator recipes, the JEI values matched the energy stored in game. The three columns cover the base machine and the two augments. A world data pack supplied the test recipes. Reloading changed the echo shard values in the open world.

| Test fuel | Base FE | Speed FE | Fuel FE |
| --- | ---: | ---: | ---: |
| Echo shard | 12,340 | 6,160 | 24,680 |
| Echo shard after reload | 4,720 | 2,360 | 9,440 |
| Iron ingot override | 9,980 | 4,980 | 19,960 |
| Disabled quartz | 0 | 0 | 0 |

Quartz stayed in the machine and the generator recipe was absent from its JEI uses. The paired checks use `tools/test_jei_handbook.py`, `tools/test_jei_packaged_transfer.py` and `tools/test_jei_custom_fuels.py` with the wall test arguments and the paired client. For pixel verification, use `./tools/check_guide_frames.ps1 -Run NEW_DIRECTORY` on the handbook results or the extracted `jei/handbook` evidence directory.

## Optional Jade progress display

The earlier Jade preview showed the factory inventory but omitted lane progress. The separate **Jade for Horizon 0.1.3+foundry.6** preview shows active lane percentages in slot order. Ordinary furnaces still show a single cooking percentage. The adapter reads up to six progress counters, leaves locked containers out of the lane display and includes English and French labels.

The rendered Windows tests used English. Two jobs starting together showed **50% / 50%**. Starting gold 40 ticks after iron showed **75% / 50%**. The server recorded 121 and 81 ticks out of 160. Iron finished with 40 ticks left for gold. After both finished, the progress line disappeared and the overlay showed both ingots. Each pair used 8,000 FE. Separate-host Jade play, French rendering and the six-lane layout remain unverified.

To try it, place just one `jade_horizon-0.1.3+foundry.6.hmod` in the isolated instance's `horizon-mods` directory and enable it. Keep Foundry in `horizon-native-mods`. Use the same Jade variant on both ends because its block messages have distinct IDs. This optional preview adapts Pierddev's Horizon port of Jade by Snownee and contributors. The package contains source, NOTICE and the [CC BY-NC-SA 4.0 license](https://creativecommons.org/licenses/by-nc-sa/4.0/). It is separate from Foundry.

Reproduce the adapter using `python tools/stage_jade_preview.py ORIGINAL_JADE_0.1.3 NEW_DIRECTORY --factory` and `cargo horizon-mod build --wasm` inside that directory on the pinned SDK. Two builds yielded SHA-256 `38b9db2fd6b120b09cd1dc7b0c583e4bcbb203369a05c689ec1f6c49f1fd6593`. The local SDK check passed. Use the wall test's client arguments with `tools/test_registry_partners.py --only jade-factory --partner JADE_ARCHIVE` for the staggered test. Inspect the screenshots alongside the recorded counters.

## Generated save upgrades

The test created a world on each earlier build, restarted that build, then copied the stopped save. It compared file hashes before opening the copy in dev.6 and checked the original again at the end. Every original remained byte-identical.

| Starting build | Result on the disposable copy |
| --- | --- |
| Published Foundry 0.3.3 | 14 checkpoints passed |
| Published Foundry 0.3.4 | 14 checkpoints passed |
| Local Foundry dev.5 | 14 checkpoints passed |
| Retargeted 0.3.2 source | 16 rehearsal checkpoints passed with a separate bridge used for one start |

Each path covered all 13 tiers. The checks included partially paid recipes, a wet sponge and bucket, Rainbow Coal durability, reserved energy, blocked output, a remote gold recipe and exactly one delivery to a vanilla chest. Each copy went through four dev.6 restarts.

The exact November 18 SDK for 0.3.2 was unavailable. The rehearsal used the November 22 SDK and a temporary dev.5 bridge. Ordinary dev.6 refused the old ID. The bridge refused an unexpected version, a different ID and an extra missing mod. No bridge is in the preview. This rehearsal cannot establish compatibility with an original 0.3.2 world.

## Identity and verification

| Component | Value |
| --- | --- |
| Horizon | `c666da0ce8ba97d5542e9d321d40f9df10455e29` |
| Mixins | `4b21053b491513f3991272cca1898e39889de06c` |
| Package SHA-256 | `9385cdb3405404e0a470375417122993633ab158c888f48224d2dec94487e25c` |
| Launcher source digest | `c6037d279bf953bc961ee322687c9f20aa18290bbaef1d97e72de0602e69a01b` |
| Isolated native client | `native-c666da0-3722737dc686` |

Build the archive with `python tools/package_v3.py`. Run `python tools/check_ui_delta.py DEV5_ARCHIVE DEV6_ARCHIVE` to compare the two packages. The dev.5 baseline used local commit `98b00c493088c2cfeb829fc516908603b6182a43`.

Run `python tools/check_native_build.py TARGET BUILD_DIRECTORY PACKAGE HORIZON_COMMIT 0.3.5-dev.6` with target `client` or `server`. The build directory holds the launcher's `native-mods.json`. The check matches the standalone mod inventory and source digest to the archive, then hashes the installed mod and patch libraries against that record. The Windows client and Linux server passed. Seven automated controls passed on both systems. The hosted package label now uses the version from the checksum-verified filename. Local checks covered dev.2, dev.5 and dev.6.

For the wall, use `python tools/test_furnace_wall.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV6 --windowed --offscreen --run-dir NEW_DIRECTORY`. For server checks, use `tools/test_dedicated.py` and `tools/test_chunk_eviction.py` with separate fresh directories. The migration harness is `tools/test_foundry_save_migration.py`. It requires the matching old and new archives, exports and prepared resources and creates its own synthetic save.

For the screen test, use `python tools/test_menu_scales.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV6 --run-dir NEW_DIRECTORY`. It renders offscreen. The test expects the normal first-run English tutorial. With PowerShell 7 on Windows, run `./tools/check_menu_scales.ps1 -Run NEW_DIRECTORY -Resources RESOURCES`. The extracted screen evidence works as the run directory.

For the four separate integrated tests use the same five paths, always choosing a new run directory, and add `--windowed --offscreen`. Run `tools/test_inventory_sync.py` once with `--only stock` and once with `--only foundry`. Run `tools/test_recipe_awards.py --only recipe_award` and `tools/test_hopper_claims.py --only hopper_claims`.

For local multiplayer, use the client installed by the isolated launcher's native build. Run `python tools/test_hosted_player_menu.py --launcher LAUNCHER --client CLIENT --ctl CONTROL --resources RESOURCES --run-dir NEW_DIRECTORY --offscreen --require-gui-atlas --factory-auto-split --accept-eula` after accepting the game EULA. The launcher starts the server. The test starts a rendered client and a headless peer with synthetic names, then reconnects them after a restart. This does not establish graphical Play, account authentication or independent-host compatibility.

## Release limits

The Windows launcher built and ran this exact package. The pinned direct SDK command `cargo horizon-mod build` still rejects native mixins. Its diagnostic archive passed `cargo horizon-mod check`. Direct linking remains a failed release gate. The hosted workflow changes were checked locally only. No remote workflow, merge, publication or registry submission was requested.

The JEI and Jade checks used local previews. Dev.5 retains its separate AE2 gameplay evidence. Published partner compatibility, unmodified AE2, the remaining external materials, signed Windows dedicated export and independent release review are still outstanding. The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) covers those requirements. The requested offline and generated-world tests leave independent computers, authenticated play and original player worlds untested.

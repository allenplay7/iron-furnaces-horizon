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
| Rendered furnace fronts | All 78 lit and unlit views matched the expected texture. Swapping the two screenshots made all 78 checks fail. The test covers north-facing fronts in standard cooking mode. |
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
| Source | 40 Rust tests standalone and 41 with the optional JEI .5.2 source, 15 content checks, six resource staging tests, seven partner-loading checks, three guide checks and 11 hook targets passed. The suites overlap. |

The inventory controls use the original script from [draft #20 at 9e375a4](https://github.com/allenplay7/iron-furnaces-horizon/commit/9e375a46ae15b03e5ae5dd4f97c4c016741a1eb3). The mixed-bank test also checks the backing slot count before and after opening. Windows and Linux passed these controls locally. The remote jobs and older packages have their own status.

### Offline Linux reconnects

The [earlier hosted job](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/51088806196/job/157753058977) failed when the player returned after collecting gold. The client log in [its saved evidence](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/51088806196/artifacts/17560861806) reported a Unix socket length error. The final path was 90 bytes, but Horizon first binds in a private subdirectory. With a five-digit process ID, the temporary path reached 108 bytes.

The test driver now creates one short, private directory per Unix client. Its automated test exercises the old 108-byte failure, checks access permissions and verifies that stopping one client leaves the other socket available. A separate run reproduced the error in the actual Linux client, adding one byte to compensate for a four-digit local process ID.

The launcher built dev.6 for Linux client and server. On Ubuntu 22.04 under WSL, the client used X11 and software Vulkan rendering offscreen. The reconnect test used the hosted job's original directory length. All 22 player and recipe checks passed. Two players competed for one output after restart. A full inventory preserved the item. A player who collected gold and disconnected before the next tick retained the ingot and the recipe on return. A partial shift-click took one of two ingots and left the second for the other player. A further 320 ticks produced no duplicate award. The separate 15-check Auto Split test also passed on Linux.

To repeat the reconnect on Linux, set `HORIZON_PIN` to the full commit in the identity table and use `python3 tools/test_hosted_player_menu.py --client CLIENT --engine SERVER --ctl CONTROL --resources RESOURCES --run-dir NEW_DIRECTORY --accept-eula --offscreen --require-gui-atlas --contested-restart --verify-recipe-awards` after accepting the EULA. For the factory test, replace the last two switches with `--factory-auto-split`. Each run needs its own directory and a working display server.

### Permissions, ownership and fuel timing

In a seven-check spectator test, the player switched from survival to spectator while the furnace menu remained open. Shift-clicking left the gold ingot and recipe credit in the machine. The survival player collected the only ingot and learned the recipe. Neither player received another after 320 ticks. To reproduce it, use `--spectator-menu` in place of the two recipe switches.

Two independent nine-check Rainbow runs used real offline player identities and assigned the owner fields by command. A generator belonging to the peer could not complete the owner's nine tiers. A second Rainbow generator suppressed the bonus only when both belonged to the same owner. With one eligible Rainbow, the receiver gained 150,000 FE over three ticks before logout, zero over eight ticks offline and 150,000 FE over three ticks after reconnect.

The first test left eight generators consuming fuel during login. The check coincided with the emerald generator exhausting a piece of coal. The [Fabric reference](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/tileentity/furnaces/BlockIronFurnaceTileBase.java) requires positive burn remaining for every tier. The revised test pauses all nine generators during login and checks their exact remaining fuel. It then tests the boundary separately. At 320 FE per tick the emerald generator spends 32,000 FE in 100 ticks. Both runs measured 50,000, 0, 50,000 and 50,000 FE across the transition to the next coal. The bonus resumed without intervention. The machine code is unchanged. To repeat this test, replace `--require-gui-atlas --contested-restart --verify-recipe-awards` with `--rainbow-owners`.

### Independent inventory checks

The Linux workflow records the original client only after a successful connection. It verifies the executable and package checksums, source identity and native libraries again before the stock, Foundry and mixed-recipe checks. These checks can run after a later failure without clearing that failure. The local replay passed all three without a JEI client path and rejected a deliberately mismatched checksum. It used the available X11 display in place of the hosted Xvfb wrapper. Remote CI remains unverified.

Separate Linux worlds also passed factory, hopper and automation award checks. The two factory lanes cost 8,000 FE in total and paid out two XP once. In the hopper tests a full inventory and a partially filled inventory each left one item for the player and one for the hopper. The player received the recipe and two XP. Run `tools/test_recipe_awards.py` separately with `--only factory_awards` and `--only automation_awards` using the integrated arguments below.

### Checking the wall screenshots

The `linux` folder in the screen archive contains a second set of 39 menu captures, a settings record and two wall images. Its labels and hints passed the same checks as the Windows set. All 31 settings clicks matched. All 78 furnace fronts matched, with minimum similarity 0.986848 on Linux. The 39 furnaces still held exactly one iron ingot each at tick 500.

With PowerShell 7 on Windows, run `./tools/check_wall_textures.ps1 -Run WALL_DIRECTORY -Archive FOUNDRY_ARCHIVE` on the original 1280 × 720 captures from `tools/test_furnace_wall.py`. The script projects the centre of each texel using the fixture camera. It compares RGB values with the 30 packaged front textures, including all animation frames of the rainbow tier. Transparent texels reveal the background and are excluded from the corresponding comparison. The expected texture must score at least 0.98 on cosine similarity and outrank every other texture. The lowest observed score was 0.986839.

The holiday skins follow the [Fabric interaction rules](https://github.com/astryxion/Iron-Furnaces/blob/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3/src/main/java/ironfurnaces/blocks/furnaces/BlockIronFurnaceBase.java#L108-L124). Use the Halloween or Christmas item on the furnace. Crouch and interact with an empty hand to reset the skin. The reference uses a saved skin selection with no calendar check.

## Optional mods in the same world

For a fresh Minecraft 26.3 test instance on `c666da0`, enable the following five packages. Build the two native mods together with the launcher. Enable the remaining packages in the regular mod folder. Keep just one copy of each mod ID.

| Folder | Mod | Tested version |
| --- | --- | --- |
| `horizon-native-mods` | Iron Furnaces Foundry | `0.3.5-dev.6` |
| `horizon-native-mods` | JEI | `0.10.12+foundry.6` |
| `horizon-mods` | Jade | `0.1.3+foundry.6` |
| `horizon-mods` | AE2 | `0.8.6-preview.8+foundry.6` |
| `horizon-mods` | [Vast Ores by voltzz900](https://playhorizon.dev/mods/vastores) | `0.4.1` |

Install Vast Ores separately through the launcher. It supplies the raw silver and ingot for this test. The three `+foundry` packages are local previews. The Foundry archive also works on its own.

All five packages ran together in a generated offline Windows world. The updated JEI preview passed 33 transfer checks across smelting, blasting and smoking. Selecting **Raw Silver** in JEI moved the one item from the player's inventory into the iron furnace. In an earlier control run with JEI .5.2, selecting **Block of Raw Silver** opened a crafting recipe and the test rejected the empty furnace input. Jade showed 50% while cooking and then displayed the ingot. The result slot was empty at tick 159 and held one ingot at tick 160.

An AE2 import bus with an iron filter left the silver in the furnace. Switching to silver transferred exactly one ingot to the storage cell. The player withdrew it through the ME terminal. A second click and 320 more ticks left the cell and furnace empty with one ingot in the player's inventory. At scale 3 the .5.2 viewer covered part of the terminal's upper-right corner. In .6 the page arrow moved 54 pixels to the right and the terminal border remained visible before and after withdrawal.

JEI .6 shows **Base 10s** on the four tested recipes. The raw iron smelting and blasting recipes, beef smoking recipe and raw silver smelting recipe each specify 200 ticks. Tiers and augments change the actual time. The iron furnace smelted raw silver in **8s** at 20 ticks per second.

To repeat the combined test, use the client built with Foundry and JEI. Copy the three regular test packages to a separate input folder under the names `jade_horizon.hmod`, `ae2_horizon.hmod` and `vastores.hmod`. Run `python tools/test_combined_partners.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV6 --partner INPUT_FOLDER --windowed --offscreen --run-dir NEW_DIRECTORY`. The harness checks the installed native libraries and all three package digests before starting a disposable world.

## Optional JEI guide and transfers

The Windows launcher built dev.6 twice, once with JEI **0.10.12+foundry.5.2** and once with **0.10.12+foundry.6**. The checks matched the mod source digests and verified all native libraries against the launcher records. The clients used the packaged mods without click instrumentation.

To rebuild the viewer, run `python tools/stage_jei_display.py PATH_TO_JEI_5.2_ARCHIVE NEW_DIRECTORY`. This requires the original .5.2 preview included with the local test files. Only the manifest, modification notice and `src/render.rs` changed. The .6 package reproduced on Windows and Linux, and its 35 Rust tests passed.

To try the guide in a fresh instance, put `jei_hzn-0.10.12+foundry.6.hmod` beside Foundry in `horizon-native-mods`. Enable both and rebuild the native client. Open a furnace, hover over a Foundry item in JEI or the hotbar and press **W**. If search has focus, press **Enter** first. Use the arrow keys or mouse wheel to browse and **Esc** to return to the furnace.

The guide displayed 43 distinct item pages at scale 3. All 43 page bodies and seven repeat views matched the corresponding dev.5 captures. Opening, closing, search focus, wraparound, scrolling, hotbar lookup and scales 1–3 passed. The inventory stayed unchanged.

Smelting, blasting and smoking each passed 11 transfer checks, including single clicks, Shift-clicks and retries. With 11 of 16 items in the furnace, a stack limited to eight with the same item ID and batch could not top it up. A later compatible stack filled it to 16 and left the smaller stack untouched. Two six-item stacks limited to eight filled an empty furnace to eight and left four. A second Shift-click moved nothing.

For generator recipes, the JEI values matched the energy stored in game. The three columns cover the base machine and the two augments. A world data pack supplied the test recipes. Reloading changed the echo shard values in the open world.

| Test fuel | Base FE | Speed FE | Fuel FE |
| --- | ---: | ---: | ---: |
| Echo shard | 12,340 | 6,160 | 24,680 |
| Echo shard after reload | 4,720 | 2,360 | 9,440 |
| Iron ingot override | 9,980 | 4,980 | 19,960 |
| Disabled quartz | 0 | 0 | 0 |

Quartz stayed in the machine and the generator recipe was absent from its JEI uses. The paired checks use `tools/test_jei_handbook.py`, `tools/test_jei_packaged_transfer.py` and `tools/test_jei_custom_fuels.py` with the wall test arguments and the paired client. For pixel verification, use `./tools/check_guide_frames.ps1 -Run NEW_DIRECTORY` on the handbook results or the extracted `jei-display/guide` evidence directory. Keep the cache on a local drive. On Windows, a cache linked to a Linux RAM disk caused the reload command to fail with error 183. The fuel test caught the stale generator value. A fresh run with a normal local cache passed.

From the source checkout in PowerShell 7, set `$screens` to the extracted screenshots directory and `$resources` to the prepared game resources. The first command compares all 43 page bodies and seven repeat views with the .5.2 baseline. The second reads four time labels, two terminal borders and nine energy values from the .6 captures.

```powershell
./tools/check_guide_frames.ps1 -Run "$screens/jei-display/guide" -Baseline "$screens/jei/handbook"
./tools/check_jei_display.ps1 -Run "$screens/jei-display/combined" -Fuels "$screens/jei-display/guide" -Resources $resources
```

### Two-player recipe reload

The Windows launcher started an offline server with Foundry dev.6 and JEI .6. Only the server received the custom fuel pack. Both players remained connected when the server reloaded it. All 16 checks passed, including twelve generator measurements and the inventory checks after reload. The four rendered views showed the original echo shard values, the iron override, the absence of a generator tab for quartz and the updated echo shard values. Each generator retained its previous charge when the new recipe ran.

For a fresh run, set `HORIZON_PIN` to the full commit and use the paired client with `python tools/test_hosted_player_menu.py --launcher LAUNCHER --client CLIENT --ctl CONTROL --resources RESOURCES --run-dir NEW_DIRECTORY --offscreen --accept-eula --require-gui-atlas --jei --jei-world-fuels` after accepting the EULA. Run `./tools/check_world_fuel_frames.ps1 -Hosted -Run NEW_DIRECTORY` on the result or the extracted `jei-display/hosted` directory.

## Optional Jade progress display

The earlier Jade preview showed the factory inventory but omitted lane progress. The separate **Jade for Horizon 0.1.3+foundry.6** preview shows active lane percentages in slot order. Ordinary furnaces still show a single cooking percentage. The adapter reads up to six progress counters, leaves locked containers out of the lane display and includes English and French labels.

The two-lane iron furnace showed **50% / 50%** with simultaneous inputs. Starting gold 40 ticks after iron showed **75% / 50%**. The server recorded 121 and 81 ticks out of 160. Iron finished with 40 ticks left for gold. After both finished, the progress line disappeared and the overlay showed both ingots. Each pair used 8,000 FE.

For six lanes, a diamond factory received one raw iron per lane at ten-tick intervals in the order 2, 5, 1, 6, 3, 4. Redstone mode paused the machine during each observation so the world could keep sending block updates. Each job takes 80 ticks. The display lists active jobs in slot order and omits finished slots. It does not label individual slot numbers.

| Checkpoint | Ticks in slots 1 through 6 | Jade percentages | Energy left | Ingots |
| --- | --- | --- | ---: | ---: |
| All six running before pause | 40, 60, 20, 10, 50, 30 | 50 / 75 / 25 / 12 / 62 / 37 | 13,500 FE | 0 |
| 30 more ticks | 70, 0, 50, 40, 0, 60 | 87 / 62 / 50 / 75 | 5,000 FE | 2 |
| 40 more ticks | 0, 0, 0, 0, 0, 0 | Progress line gone | 0 FE | 6 |

An extra 320 ticks left six ingots and zero FE. The Windows integrated test checked both languages at GUI scales 1, 2 and 3. The Linux dedicated test restarted the server at the first checkpoint and connected two rendered offline clients to the same loopback server. The players looked at opposite faces at scale 3. Jade localized the progress label to **Active lanes** and **Voies actives**. The Foundry block title stayed in English.

The first Linux capture had a chat warning over the second player's progress. A repeat failed when the platform crossed into an unloaded chunk and a player fell. The test now waits for the warning to clear, builds within the forced chunk and verifies the ground under each player. Two fresh worlds passed. The checks matched 18 Windows and 12 Linux frames using the game font at 1280×720. Controls rejected a swapped pair of counters, a stale progress display with a recomputed checksum, and an incorrect checksum. This covers separate processes on one machine. Independent computers remain untested.

For integrated reproduction, use `tools/test_jade_factory.py --only jade-factory --partner JADE_ARCHIVE` with the wall test's client arguments. For Linux, set `HORIZON_PIN=c666da0ce8ba97d5542e9d321d40f9df10455e29`. After accepting the game EULA, run `python tools/test_hosted_jade.py --engine ENGINE --client CLIENT --ctl CONTROL --resources RESOURCES --partner JADE_ARCHIVE --run-dir NEW_DIRECTORY --accept-eula` using matching standalone Foundry builds. Run `./tools/check_jade_frames.ps1 -Run NEW_DIRECTORY -Resources RESOURCES` in PowerShell 7 on Windows. Add `-Hosted` for the dedicated results. The evidence ZIP contains the runs under `jade-six/windows`, `jade-six/linux` and `jade-six/linux-repeat`.

To try it, place just one `jade_horizon-0.1.3+foundry.6.hmod` in the isolated instance's `horizon-mods` directory and enable it. Keep Foundry in `horizon-native-mods`. Use the same Jade variant on both ends because its block messages have distinct IDs. This optional preview adapts Pierddev's Horizon port of Jade by Snownee and contributors. The package contains source, NOTICE and the [CC BY-NC-SA 4.0 license](https://creativecommons.org/licenses/by-nc-sa/4.0/). It is separate from Foundry.

Reproduce the adapter using `python tools/stage_jade_preview.py ORIGINAL_JADE_0.1.3 NEW_DIRECTORY --factory` and `cargo horizon-mod build --wasm` inside that directory on the pinned SDK. Two builds yielded SHA-256 `38b9db2fd6b120b09cd1dc7b0c583e4bcbb203369a05c689ec1f6c49f1fd6593`. The local SDK check passed. Use the wall test's client arguments with `tools/test_registry_partners.py --only jade-factory --partner JADE_ARCHIVE` for the staggered test. Inspect the screenshots alongside the recorded counters.

## Optional AE2 storage and processing

For the isolated AE2 tests, use a new instance and enable **only Foundry** as a native mod. Place `ae2_horizon-0.8.6-preview.8+foundry.6.hmod` in `horizon-mods` and enable it as a WebAssembly mod. For local multiplayer, use the same packages on the server and each client. Keep other AE2 versions out of the instance.

This is a local compatibility preview derived from [AE2 Horizon preview.8](https://github.com/gtlux34/ae2-horizon/tree/94a3b27debcfff2460dd68ed9f307c0c34e22d79). The separate AE2 package includes its Rust source, credits, notices and licenses. The code is LGPL-3.0-or-later. The textures and models have CC BY-NC-SA 3.0 terms. No AE2 files were added to the Foundry package.

The published AE2 build failed the API transport check. Rebuilding with the original registration path reached module loading, then stopped with `Decode(Eof)`. The local preview registers the charger, accelerator and inscriber handlers directly with the server. The checks require a successful load and fail if the group stops during play or shutdown.

| Test | Observed result |
| --- | --- |
| Windows integrated world | One iron ingot after 160 ticks beside a loaded AE2 energy acceptor. |
| Linux dedicated server | 26 checks covered real import and export buses, filters, blocked outputs, stock replenishment, distinct simultaneous jobs, restarts and unloading a remote chunk for 320 ticks. Some fixtures seeded CPU state. Others used actual processing requests. |
| Two factory lanes | Two items cooked for 8,000 FE. The filter collected both once. Export preserved distinct components on a separate input. Two requests for the same product also settled once each. |
| Three competing requests | Three CPUs shared two lanes with all destinations full. The final job waited at 3,999 FE and started with one more FE. Three inputs yielded three ingots for 12,000 FE. No replay or stuck job remained after three restarts and 400 more ticks. |
| Machine ports | Six checks verified charger input limits, extraction of a completed meteorite compass, charger and accelerator power faces, and separate inscriber inputs for the press and diamond. |
| Inventory discovery | A separate observer queried six faces and the unsided view of each block. A chest, charger, inscriber and Foundry furnace reported inventories in all seven queries. Stone and air reported none. These 42 observations test the host's inventory lookup. They do not establish support for separate custom discovery callbacks. |
| Rendered pattern terminal | The player encoded and installed a pattern, retained both sample items, requested a job and received one cooked iron ingot. The pending job survived a restart. A second restart produced no duplicate. |
| Two offline players | After deposit and restart, the drive held one ingot. Both players tried to take it at the same time. One received it and the other received nothing. Retrying left the drive and furnace empty and the inventories unchanged. |

The first two-player attempt reached the saved deposit but neither player received the ingot. Power at withdrawal was unrecorded. The passing run kept the same initial power check of 6,400 FE generated, 520 consumed and 5,880 stored. It then supplied four extra coal for the cold client launches and allowed time for the inventories to update. At tick 10,943 the acceptor had 124,443 FE immediately before the competing clicks. A separate idle test compared two identical networks without players. At 8,000 ticks one coal left 6,000 FE and five coal left 134,000 FE. At 10,944 ticks those readings were 0 and 124,432 FE. This shows how a long wait can exhaust the original supply. The first failure's exact cause remains unconfirmed.

### Which furnace gets the job

The installable AE2 preview checks neighbors in direction order. With a gold furnace above the provider and a faster diamond furnace to the west, it sent the work to gold. A separate native test build queried Foundry’s `processing_time` for single-ingredient patterns. That build selected diamond, switched back to gold when a speed augment made it faster, kept the first machine on an equal-time tie and fell back to another machine when the first input was closed. The test withheld fuel until the receiving slot was verified. All four products survived restart without replay.

The timing consumer is a test-only change to AE2. The standalone Foundry archive and the separate WASM preview do not include it.

### Reproducing the AE2 checks

The standalone Foundry server and client use the builds in the identity table below. Start each scenario in a new directory. The local server tests use generated saves, loopback connections and accepted game terms.

1. Use `python tools/stage_ae2_wasm.py AE2_CHECKOUT NEW_DIRECTORY` on the pinned checkout. In the new directory run `cargo horizon-mod build --wasm` with the pinned SDK, then `cargo horizon-mod check target/horizon-mod/ae2_horizon.hmod`. Two builds produced archive SHA-256 `50dfb3d36969c7f63434b5cd040f20cfa98027ea6e8cb021536dd3fb566d2401`.
2. Use `python tools/test_ae2_processing_return.py --engine SERVER --resources RESOURCES --foundry FOUNDRY_ARCHIVE --ae2 AE2_ARCHIVE --ae2-rebuilt-sha256 AE2_SHA256 --run-dir NEW_DIRECTORY --accept-eula`. Run once without a scenario flag and again separately with `--factory-only`, `--same-product-only`, `--factory-contention`, `--provider-ports`, `--timing-only` and `--terminal-power`.
3. For the read-only probe use `python tools/test_ae2_presence.py stage NEW_DIRECTORY`. Build this separate test project as WASM. Use the previous server, resource and archive paths with `python tools/test_ae2_presence.py run`, replacing `--ae2-rebuilt-sha256 AE2_SHA256` with `--observer OBSERVER_ARCHIVE`. Keep the observer in disposable worlds only.
4. For offline Windows clients use `python tools/test_me_terminal.py --client CLIENT --ctl CONTROL --engine SERVER --resources RESOURCES --ae2 AE2_ARCHIVE --wsl-distro DISTRO --run-dir NEW_DIRECTORY --accept-eula`. Run again with `--encode-pattern`. For integrated play, use `tools/test_registry_partners.py --only ae2 --partner AE2_ARCHIVE` with the standard windowed test paths.
5. For the timing experiment run `python tools/stage_ae2_preview.py AE2_CHECKOUT MODS/ae2 --foundry-version 0.3.5-dev.6`. Repeat in another new directory with `--foundry-timing`. Extract the exact Foundry archive into each sibling `MODS/foundry` folder, then use the launcher to build each pair as a dedicated server. Run step 2 with `--timing-only` and `--factory-contention`, replacing both AE2 archive arguments with `--ae2-native-source-sha256 DIGEST` from the corresponding staging output. The Linux job in `.github/workflows/hosted-gameplay.yml` records the commands.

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
| Native client with JEI .6 | `native-c666da0-09ce8bd01226` |
| JEI .6 package SHA-256 | `18fc8ef122e4ea077e44ab7852a6f0d78a23d1a935403e9388940fcce2a54e28` |

Build the archive with `python tools/package_v3.py`. Run `python tools/check_ui_delta.py DEV5_ARCHIVE DEV6_ARCHIVE` to compare the two packages. The dev.5 baseline used local commit `98b00c493088c2cfeb829fc516908603b6182a43`.

Run `python tools/check_native_build.py TARGET BUILD_DIRECTORY PACKAGE HORIZON_COMMIT 0.3.5-dev.6` with target `client` or `server`. The build directory holds the launcher's `native-mods.json`. The check matches the standalone mod inventory and source digest to the archive, then hashes the installed mod and patch libraries against that record. The Windows client and Linux server passed. Seven automated controls passed on both systems. The hosted package label now uses the version from the checksum-verified filename. Local checks covered dev.2, dev.5 and dev.6.

For the wall, use `python tools/test_furnace_wall.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV6 --windowed --offscreen --run-dir NEW_DIRECTORY`. For server checks, use `tools/test_dedicated.py` and `tools/test_chunk_eviction.py` with separate fresh directories. The migration harness is `tools/test_foundry_save_migration.py`. It requires the matching old and new archives, exports and prepared resources and creates its own synthetic save.

For the screen test, use `python tools/test_menu_scales.py --game CLIENT --ctl CONTROL --resources RESOURCES --content EXTRACTED_DEV6 --run-dir NEW_DIRECTORY`. It renders offscreen. The test expects the normal first-run English tutorial. With PowerShell 7 on Windows, run `./tools/check_menu_scales.ps1 -Run NEW_DIRECTORY -Resources RESOURCES`. The extracted screen evidence works as the run directory.

For the four separate integrated tests use the same five paths, always choosing a new run directory, and add `--windowed --offscreen`. Run `tools/test_inventory_sync.py` once with `--only stock` and once with `--only foundry`. Run `tools/test_recipe_awards.py --only recipe_award` and `tools/test_hopper_claims.py --only hopper_claims`.

For local multiplayer, use the client installed by the isolated launcher's native build. Run `python tools/test_hosted_player_menu.py --launcher LAUNCHER --client CLIENT --ctl CONTROL --resources RESOURCES --run-dir NEW_DIRECTORY --offscreen --require-gui-atlas --factory-auto-split --accept-eula` after accepting the game EULA. The launcher starts the server. The test starts a rendered client and a headless peer with synthetic names, then reconnects them after a restart. This does not establish graphical Play, account authentication or independent-host compatibility.

## Release limits

The Windows launcher built and ran this exact package. The pinned direct SDK command `cargo horizon-mod build` still rejects native mixins. Its diagnostic archive passed `cargo horizon-mod check`. Direct linking remains a failed release gate. The hosted workflow changes were checked locally only. No remote workflow, merge, publication or registry submission was requested.

JEI, Jade and AE2 used local previews. Published partner compatibility, the remaining external materials, signed Windows dedicated export and independent release review are still outstanding. The [project tracker](https://github.com/allenplay7/iron-furnaces-horizon/issues/6) covers those requirements. The requested offline and generated-world tests leave independent computers, authenticated play and original player worlds untested.

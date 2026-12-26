# Foundry 0.3.4 parity and evidence

For standalone `4d72ee1`, see [Foundry dev.16](FOUNDRY-DEV16.md). To reproduce dev.15, use source commit `0c4d6409a3289f75e47a19e2b7067aad2fd2ea84` and Nightly `fe2aeab`.

For dev.15 on Minecraft 26.4.1, see the [Windows run](FOUNDRY-WINDOWS15.md) and [Survival and machine checks](FOUNDRY-SURVIVAL15.md).

For the seven-mod 15.1 preview, see [automated processing and terminal recovery](FOUNDRY-AUTOMATION15.md). Those results use the native AE2 preview and a corrected JEI guide. The published packages below retain their historical status.

This page records the published 0.3.4 baseline. See [dev.9 Rainbow chunk loading](FOUNDRY-DEV9.md), [dev.8 Crystal Furnace waterlogging](FOUNDRY-DEV8.md), [dev.7 gameplay and migration results](FOUNDRY-DEV7.md), [dev.6 gameplay checks](FOUNDRY-DEV6.md#offline-evidence) and [compatible test packages](FOUNDRY-DEV6.md#optional-mods-in-the-same-world) for subsequent work. Results on the December 20 Nightly apply to that exact build.

This audit covers the experimental [published archive](https://github.com/allenplay7/iron-furnaces-horizon/releases/tag/foundry-v0.3.4) at [995647e](https://github.com/allenplay7/iron-furnaces-horizon/tree/995647e75309a120018efa79efe939460aa51c56). The [content tables](FOUNDRY-CONTENT.md) enumerate the 14 blocks, 29 other items, 58 shipped recipes and configuration options. A successful fixture covers only the behavior named. No completion percentage or approved exclusions are implied.

## Reference scope

* [Fabric 26.3](https://github.com/astryxion/Iron-Furnaces/tree/e1fabfe21abf5b11de1efb2b2f773d5561539d4c/Fabric%2026.3) is the primary behavior reference. [NeoForge 4.4.2](https://github.com/Qelifern/IronFurnacesNeoForge/tree/73d9a3fbb42556c9672cbe9a329ba8148e60939a) uses alternative tags for 12 blasting fuels and the corners in three optional furnaces and three upgrades. Its plating includes silver. The shipped Fabric profile omits silver for plating. Equal energy values do not guarantee equal accepted items.
* [voltzz900](https://github.com/voltzz900/IronFurnaces-Horizon/tree/22abcec28d167e413f6b56516aac3baa0447d7cc) describes JEI energy pages, W guide, Jade and private native AE2 integration on an older SDK. [AdLf0208](https://github.com/AdLf0208/iron_furnaces/tree/cac30dff60502a09f8be089027f158d9beda97ad) documents eight fuel tiers and a three-slot panel. These are source comparisons. Neither competitor was installed. All four reference repositories carry Apache 2.0 license files. No competitor code or assets were incorporated.
* The observations refer to [Linux dedicated gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49738338173/artifacts/16971317576), [Windows integrated gameplay](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49738338173/job/153220752633), [Windows clients and upgrades](https://github.com/allenplay7/iron-furnaces-horizon/pull/14), [stopped migration](https://github.com/allenplay7/iron-furnaces-horizon/pull/11) and [AE2 power](https://github.com/allenplay7/iron-furnaces-horizon/pull/13). [Source CI](https://github.com/allenplay7/iron-furnaces-horizon/actions/runs/49926999905) is separate.

V means implemented and gameplay-verified for the stated case. U means implemented but unverified in gameplay. P means partial. M means missing. E means blocked by an external mod. H would mean a demonstrated Horizon API limitation. A missing integration alone does not demonstrate an engine defect.

## Machines and player behavior

| Behavior | State | Evidence and remaining boundary |
| --- | --- | --- |
| 13 named furnace tiers and timing | V | Timings, tier migration and exact completion boundaries. Copper through unobtainium use 180, 160, 140, 120, 80, 40, 40, 20, 5, 20, 5, 3 and 1 ticks in the order in rules.rs. |
| All 16 upgrade inputs, including alternate paths | V | Survival checks consumption, seven retained inputs and invalid repeats. Separate partial-progress iron-to-gold and vanilla upgrade cases passed. |
| Smoking, blasting, speed, fuel, factory and generator augments | V | Windows augments, augment_swap, factory_recipe_modes and generator_economics. |
| Ordinary coal economics, buckets, wet sponge and Rainbow Coal | V | Fuel and remainder fixtures, final ignition across restart, two outputs and no third. |
| Factory power, lane limits and reservations | V | 2, 4 and 6 lanes at 80k, 200k and 1M FE. Factory tier batches, mixed recipes, split/replacement and blocked lanes exercised. |
| Auto Input, Auto Output and hopper sided I/O | V | External transport, failed destinations and saved disabled input enabled later. Includes component and partial capacity cases. |
| Generator regular, food and blast fuels | V | Sampled generation and actual energy transfer. Individual entries were unverified in 0.3.4. [Dev.7 covers all 12 blasting fuels](FOUNDRY-DEV7.md#blasting-generator-fuels). |
| Wireless heater, receiver binding, remote reload, rainbow activation | V | Windows wireless, wireless_unloaded and rainbow_network. Saved power machine states checked separately. |
| Redstone, comparator subtraction, settings copier | V | Windows redstone and copy_reload plus dedicated comparator checks. All GUI transitions remain a separate question. |
| Halloween and Christmas items, rainbow visual state | P | Model states exercised. Calendar transitions and a full rendered texture comparison remain open. |
| XP accumulation and collection | P | cooking.rs records RecipesUsed. runtime.rs awards XP when pending outputs decrease. Player-only attribution, hopper extraction and fractional XP need direct checks. |
| Recipe unlock on taking output | M | Both Java output slots invoke unlockRecipes and awardRecipes. No equivalent player award in the released adapter. A menu recipe-book registration alone cannot prove a player unlock. |
| Crafting, optional tag providers and translations | P | All default Fabric recipe fields compared. Test crafting and search with real silver and Allthemodium-family providers. English keys are listed in the content audit. |
| Placement, break drops and ownership | P | Static loot and registrations plus upgrade interaction. Full survival break and drop matrix remains open. |
| PMMO and update checker | M | Both Java handleSmeltedPMMO bodies contain a commented call. No working PMMO contract or independent Foundry version checker verified. Use the launcher to check availability. |

## Screens and controls

| Control in native-v3/src/ui.rs | State | Scope |
| --- | --- | --- |
| Furnace input, fuel, result, inventory and shift-click | V | Actual rendered clicks, server state and duplicate guard. |
| Furnace / augment tab, ID 0 | U | Tab state in AugmentTab. No complete rendered navigation trace. |
| Auto Input and Auto Output, IDs 1 and 2 | U | Network behavior verified separately from button clicks. |
| Auto Split, ID 3 | U | Factory guard and lane behavior exist. Rendered control still needs checking. |
| Subtract and add, IDs 10 and 11 | U | Clamped to 0 through 15. |
| Reset, ID 12 | U | Clears all six faces. Verify expected reset against Java in a player session. |
| Ignored, high, low, comparator, subtraction, IDs 20 through 24 | U | Five server values. Behavior evidence above covers selected modes. |
| Down, up, north, south, west and east, IDs 40 through 45 and 50 through 55 | U | Forward and reverse through disabled, input, output, combined and fuel. |
| Factory lanes, generator fuel, heat link, bars and labels | P | Machine behavior exists. Layout, hover regions and scale coverage remain incomplete. |
| Tooltips, skin overlays and atlas | P | Tooltips and English assets exist. Renderer reported no atlas rejection in the tested menus. Pixel and localization comparisons are outstanding. |

## Integrations

| Feature | State | Findings |
| --- | --- | --- |
| JEI three cooking categories, 13 catalysts, two augments and recipe transfer | V | Retargeted MIT Hippeds source 4b0f4bb48744a7b2d01286e5781efd938858490d only. Output and input lookup, normal and max transfer, multi-source filling, component-aware rejection, inventory isolation, cooking and extraction on Windows. |
| Published Hippeds binary | E | 0.10.12 targets SDK 2b77287. A signed-SDK-compatible build and clean package test remain necessary. |
| Generator FE pages and custom fuel values | E | MachineCategory uses item-result recipes. Extend the viewer with a result-less display entry, ingredient or tag enumeration, numeric FE and FE/t, and an explicit nontransferable action. Include smoking nutrition and blasting overrides. Do not issue synthetic item outputs. |
| W guide, alternate viewer and Jade | M | A viewer can expose a namespaced guide page and hotkey registration. A probe needs read-only synchronized machine state for inventory, progress, mode and FE with visibility rules. The [alternate viewer audit](https://github.com/allenplay7/iron-furnaces-horizon/issues/6#issuecomment-7724027644) found no equivalent adapter. No working tooltips claimed. |
| Native processing_time query | U | automation.rs returns exact nominal batch time, eligible lane count and paid progress. Unit coverage includes blocked outputs, components and augment changes. No live scheduler consumer. |
| AE2 energy, manual terminal deposit, persisted cell and withdrawal | V | Both released WASM builds drew FE and resumed after loss. Preview.6 stored and returned one cooked ingot across restart. The command-visible terminal property stayed false even with a working UI. |
| Pattern providers, buses, ME automation and exactly-once jobs | E | [Preview runtime](https://github.com/gtlux34/ae2-horizon/blob/37f2aab3eed759a1912c6bbc0acc8d2206e85734/src/lib.rs#L18-L21) gates crafting and execution behind cfg(test). See #13 for runtime callbacks and acceptance criteria. Chest fixtures do not verify ME jobs. |
| Independent-host authenticated multiplayer | P | Two local offline clients can reconnect and compete for one result. Signed-in accounts and separate hosts remain untested. |

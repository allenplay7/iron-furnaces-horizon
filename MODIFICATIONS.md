# Attribution and changes

This is an unofficial port of [Iron Furnaces by Astryxion](https://github.com/astryxion/Iron-Furnaces), based on its **Fabric 26.3** source at `e1fabfe21abf5b11de1efb2b2f773d5561539d4c`. The original project credits **Astryxion, pizzatime and XenoMustache**. The original Apache-2.0 license and copyright notice are retained in `LICENSE`; `NOTICE` accompanies both source and mod packages.

The Horizon port contributors made the following changes in 2026:

- Reimplemented the Java machines in Rust, including fuel furnaces, electric factories, generators, wireless heating, upgrades, augments, redstone, automation and saved state.
- Added Horizon block, item and menu registrations, material tags and settings labels. Adapted recipe loader conditions and loot definitions. Changed upstream JSON files carry a `_comment` change notice. Original textures, models and unmodified resources retain their original bytes.
- Expanded the original NeoForge-only GUI atlas into explicit vanilla single sprite sources for the Horizon SDK, preserving the original namespace, sprite IDs and PNG bytes.
- Added automated rule, resource, gameplay and interface checks, packaging helpers and compatibility documentation.
- Migrated the native implementation from the old paired content/native packages to Horizon's typed mod API, transaction-aware item and energy capabilities, chunk tickets and unified source `.hmod` packaging. Narrow function-replacement hooks provide menu layout, redstone and removal behavior not exposed by the typed events used here.

This repository does not contain the Java mod's compiled JAR, Horizon's game/SDK binaries, or Minecraft game files. Horizon is an independent LGPL-3.0-or-later project at the new API revision. Its license applies to its separately obtained sources and binaries. No endorsement by Astryxion, the other original contributors, Horizon, Mojang or Microsoft is claimed.

The original mod's optional Silver and Allthemodium recipes still need their corresponding material mods/tags; this port does not replace those projects or their assets.

## Foundry 0.3.5-dev.3

Adjusted mixed factory Auto Split scheduling using the Fabric 26.3 reference. One donor fills empty lanes per pass. The last occupied input selects the balancing group, with distinct component variants kept separate. Added mixed-input regression tests.

## Foundry 0.3.5-dev.5

Restore empty trailing inventory slots before the server opens a sparsely loaded machine. This keeps player inventory offsets aligned with the client even before the next machine tick.

## Foundry 0.3.5-dev.6

Draw the two localized page hints below the furnace tab to avoid the movement tutorial. Widen Auto Out to keep its label inside the button. Use shared rectangles for painting, hovering and clicking.

## Foundry 0.3.5-dev.7

Clear stale generator output, Rainbow activity and factory activity after a machine changes mode. Repair stale indicators in loaded worlds on the next machine tick. Preserve stored energy.

- Added the Crystal Furnace waterlogged state for source water, bucket use and water retention when mined.

- Reconcile saved furnace ownership with loaded blocks and release obsolete Rainbow chunk tickets without dropping live or unloaded locations.

- Match Fabric furnace light level 14 and honor the server lightupdates setting independently of flame models.

- Add localized inventory hints for furnace timing, batch capacity, upgrade paths, augments, decoration and Rainbow materials. Show saved Auto Split on the settings linker. Synchronize bounded display values on join and config reload.

## Foundry 0.3.5-dev.12

Match the Fabric augment replacement rules. A Creative swap keeps the held item and discards the replaced augment. A Survival swap consumes one item and returns the replaced augment as a drop.

## Foundry 0.3.5-dev.13

Use the name on a placed furnace item for its menu title when no block name was set. Preserve the original item component and keep long titles clear of the augment tab.

## Foundry 0.3.5-dev.14

Reopen the main machine page after leaving the augment tab. Keep the active page when another player is using the furnace. Refused opens leave the tab unchanged.

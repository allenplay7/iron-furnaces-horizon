# Foundry 0.3.4 content comparison

[Scope, evidence and status key](FOUNDRY-PARITY.md). Read-only comparison of the released archive against the pinned Java source trees. U means implemented but unverified in gameplay. A recipe match covers type, pattern, keys, ingredients, energy and result. Loader conditions, tag providers and successful crafting need separate checks.

## Recipes

The shipped profile uses Fabric rainbow_plating_no_silver under the name rainbow_plating. The alternative silver recipe remains a build option. No second plating recipe is loaded.

| Path without .json | Output or fuel energy | Fabric | NeoForge | Status |
| --- | --- | --- | --- | --- |
| augments/augment_blasting | augment_blasting x1 | match | match | U |
| augments/augment_factory | augment_factory x1 | match | match | U |
| augments/augment_fuel | augment_fuel x1 | match | match | U |
| augments/augment_generator | augment_generator x1 | match | match | U |
| augments/augment_smoking | augment_smoking x1 | match | match | U |
| augments/augment_speed | augment_speed x1 | match | match | U |
| furnaces/allthemodium_furnace | allthemodium_furnace x1 | match | key | U |
| furnaces/copper_furnace | copper_furnace x1 | match | match | U |
| furnaces/crystal_furnace | crystal_furnace x1 | match | match | U |
| furnaces/diamond_furnace | diamond_furnace x1 | match | match | U |
| furnaces/emerald_furnace | emerald_furnace x1 | match | match | U |
| furnaces/gold_furnace | gold_furnace x1 | match | match | U |
| furnaces/gold_furnace2 | gold_furnace x1 | match | match | U |
| furnaces/iron_furnace | iron_furnace x1 | match | match | U |
| furnaces/iron_furnace2 | iron_furnace x1 | match | match | U |
| furnaces/million_furnace | million_furnace x1 | match | match | U |
| furnaces/netherite_furnace | netherite_furnace x1 | match | match | U |
| furnaces/obsidian_furnace | obsidian_furnace x1 | match | match | U |
| furnaces/obsidian_furnace2 | obsidian_furnace x1 | match | match | U |
| furnaces/silver_furnace | silver_furnace x1 | match | match | U |
| furnaces/silver_furnace2 | silver_furnace x1 | match | match | U |
| furnaces/unobtainium_furnace | unobtainium_furnace x1 | match | key | U |
| furnaces/vibranium_furnace | vibranium_furnace x1 | match | key | U |
| generator_blasting/amethyst | 40000 energy | match | ingredient | U |
| generator_blasting/copper_ingot | 10000 energy | match | ingredient | U |
| generator_blasting/diamond | 500000 energy | match | ingredient | U |
| generator_blasting/emerald | 125000 energy | match | ingredient | U |
| generator_blasting/gold_ingot | 40000 energy | match | ingredient | U |
| generator_blasting/iron_ingot | 20000 energy | match | ingredient | U |
| generator_blasting/lapis_lazuli | 40000 energy | match | ingredient | U |
| generator_blasting/nether_star | 1000000 energy | match | ingredient | U |
| generator_blasting/netherite_ingot | 750000 energy | match | ingredient | U |
| generator_blasting/prismarine | 40000 energy | match | ingredient | U |
| generator_blasting/quartz | 40000 energy | match | ingredient | U |
| generator_blasting/redstone | 10000 energy | match | ingredient | U |
| heater | heater x1 | match | match | U |
| item_copy | item_copy x1 | match | match | U |
| item_heater | item_heater x1 | match | match | U |
| item_spooky | item_spooky x1 | match | match | U |
| item_xmas | item_xmas x1 | match | match | U |
| rainbow_core | rainbow_core x1 | match | match | U |
| rainbow_plating | rainbow_plating x8 | match | ingredients | U |
| upgrades/upgrade_allthemodium | upgrade_allthemodium x1 | match | key | U |
| upgrades/upgrade_copper | upgrade_copper x1 | match | match | U |
| upgrades/upgrade_crystal | upgrade_crystal x1 | match | match | U |
| upgrades/upgrade_diamond | upgrade_diamond x1 | match | match | U |
| upgrades/upgrade_emerald | upgrade_emerald x1 | match | match | U |
| upgrades/upgrade_gold | upgrade_gold x1 | match | match | U |
| upgrades/upgrade_gold2 | upgrade_gold2 x1 | match | match | U |
| upgrades/upgrade_iron | upgrade_iron x1 | match | match | U |
| upgrades/upgrade_iron2 | upgrade_iron2 x1 | match | match | U |
| upgrades/upgrade_netherite | upgrade_netherite x1 | match | match | U |
| upgrades/upgrade_obsidian | upgrade_obsidian x1 | match | match | U |
| upgrades/upgrade_obsidian2 | upgrade_obsidian2 x1 | match | match | U |
| upgrades/upgrade_silver | upgrade_silver x1 | match | match | U |
| upgrades/upgrade_silver2 | upgrade_silver2 x1 | match | match | U |
| upgrades/upgrade_unobtainium | upgrade_unobtainium x1 | match | key | U |
| upgrades/upgrade_vibranium | upgrade_vibranium x1 | match | key | U |

## Registrations

All 43 item definitions, including 14 placeable blocks, are present under the same paths in 0.3.2 and 0.3.4. This checks identity only. It cannot verify save data or migrated configuration. The status below applies to the indicated behavior, independently of crafting.

| ID in ironfurnaces | Type | Checked behavior | Status |
| --- | --- | --- | --- |
| allthemodium_furnace | block | stopped-save timing and block identity | V |
| copper_furnace | block | stopped-save timing and block identity | V |
| crystal_furnace | block | stopped-save timing and block identity | V |
| diamond_furnace | block | stopped-save timing and block identity | V |
| emerald_furnace | block | stopped-save timing and block identity | V |
| gold_furnace | block | stopped-save timing and block identity | V |
| heater | block | wireless heating | V |
| iron_furnace | block | stopped-save timing and block identity | V |
| million_furnace | block | stopped-save timing and block identity | V |
| netherite_furnace | block | stopped-save timing and block identity | V |
| obsidian_furnace | block | stopped-save timing and block identity | V |
| silver_furnace | block | stopped-save timing and block identity | V |
| unobtainium_furnace | block | stopped-save timing and block identity | V |
| vibranium_furnace | block | stopped-save timing and block identity | V |
| augment_blasting | item | machine or recipe behavior | V |
| augment_factory | item | machine or recipe behavior | V |
| augment_fuel | item | machine or recipe behavior | V |
| augment_generator | item | machine or recipe behavior | V |
| augment_smoking | item | machine or recipe behavior | V |
| augment_speed | item | machine or recipe behavior | V |
| item_copy | item | settings copy and reload | V |
| item_heater | item | wireless link | V |
| item_spooky | item | seasonal state | V |
| item_xmas | item | seasonal state | V |
| rainbow_coal | item | durability and paid burn | V |
| rainbow_core | item | crafting component | U |
| rainbow_plating | item | crafting component | U |
| upgrade_allthemodium | item | ironfurnaces:netherite_furnace to ironfurnaces:allthemodium_furnace, invalid retry | V |
| upgrade_copper | item | minecraft:furnace to ironfurnaces:copper_furnace, invalid retry | V |
| upgrade_crystal | item | ironfurnaces:diamond_furnace to ironfurnaces:crystal_furnace, invalid retry | V |
| upgrade_diamond | item | ironfurnaces:gold_furnace to ironfurnaces:diamond_furnace, invalid retry | V |
| upgrade_emerald | item | ironfurnaces:diamond_furnace to ironfurnaces:emerald_furnace, invalid retry | V |
| upgrade_gold | item | iron to gold, inventory and progress | V |
| upgrade_gold2 | item | ironfurnaces:silver_furnace to ironfurnaces:gold_furnace, invalid retry | V |
| upgrade_iron | item | minecraft:furnace to ironfurnaces:iron_furnace, invalid retry | V |
| upgrade_iron2 | item | ironfurnaces:copper_furnace to ironfurnaces:iron_furnace, invalid retry | V |
| upgrade_netherite | item | ironfurnaces:obsidian_furnace to ironfurnaces:netherite_furnace, invalid retry | V |
| upgrade_obsidian | item | ironfurnaces:emerald_furnace to ironfurnaces:obsidian_furnace, invalid retry | V |
| upgrade_obsidian2 | item | ironfurnaces:crystal_furnace to ironfurnaces:obsidian_furnace, invalid retry | V |
| upgrade_silver | item | ironfurnaces:copper_furnace to ironfurnaces:silver_furnace, invalid retry | V |
| upgrade_silver2 | item | ironfurnaces:iron_furnace to ironfurnaces:silver_furnace, invalid retry | V |
| upgrade_unobtainium | item | ironfurnaces:vibranium_furnace to ironfurnaces:unobtainium_furnace, invalid retry | V |
| upgrade_vibranium | item | ironfurnaces:allthemodium_furnace to ironfurnaces:vibranium_furnace, invalid retry | V |

## Settings and defaults

One row per Fabric numeric setting. Values were read from Config.java and compared with the NeoForge builder and Foundry rules, energy_rules and config modules. The status concerns overrides rather than default gameplay. JSON field names follow Fabric. NeoForge uses its own configuration format.

| Fabric option | Default | Range | NeoForge numeric default | Status |
| --- | --- | --- | --- | --- |
| furnaces.iron_furnace.speed | 160 | 2 to 72000 | 160 | U |
| furnaces.gold_furnace.speed | 120 | 2 to 72000 | 120 | U |
| furnaces.diamond_furnace.speed | 80 | 2 to 72000 | 80 | U |
| furnaces.emerald_furnace.speed | 40 | 2 to 72000 | 40 | U |
| furnaces.obsidian_furnace.speed | 20 | 2 to 72000 | 20 | U |
| furnaces.crystal_furnace.speed | 40 | 2 to 72000 | 40 | U |
| furnaces.netherite_furnace.speed | 5 | 2 to 72000 | 5 | U |
| furnaces.copper_furnace.speed | 180 | 2 to 72000 | 180 | U |
| furnaces.silver_furnace.speed | 140 | 2 to 72000 | 140 | U |
| furnaces.rainbow_furnace.speed | 20 | 2 to 72000 | 20 | U |
| furnaces.rainbow_furnace.rainbow_generation | 50000 | 1 to 100000000 | 50000 | U |
| furnaces.iron_furnace.generation | 40 | 1 to 100000 | 40 | U |
| furnaces.gold_furnace.generation | 160 | 1 to 100000 | 160 | U |
| furnaces.diamond_furnace.generation | 240 | 1 to 100000 | 240 | U |
| furnaces.emerald_furnace.generation | 320 | 1 to 100000 | 320 | U |
| furnaces.obsidian_furnace.generation | 500 | 1 to 100000 | 500 | U |
| furnaces.crystal_furnace.generation | 360 | 1 to 100000 | 360 | U |
| furnaces.netherite_furnace.generation | 1000 | 1 to 100000 | 1000 | U |
| furnaces.copper_furnace.generation | 40 | 1 to 100000 | 40 | U |
| furnaces.silver_furnace.generation | 100 | 1 to 100000 | 100 | U |
| furnaces.rainbow_furnace.generation | 2000 | 1 to 100000 | 2000 | U |
| furnaces.energy.tier_0 | 80000 | 4000 to Integer.MAX_VALUE | 80000 | U |
| furnaces.energy.tier_1 | 200000 | 4000 to Integer.MAX_VALUE | 200000 | U |
| furnaces.energy.tier_2 | 1000000 | 4000 to Integer.MAX_VALUE | 1000000 | U |
| furnaces.iron_furnace.tier | 0 | 0 to 2 | 0 | U |
| furnaces.gold_furnace.tier | 1 | 0 to 2 | 1 | U |
| furnaces.diamond_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.emerald_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.obsidian_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.crystal_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.netherite_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.copper_furnace.tier | 0 | 0 to 2 | 0 | U |
| furnaces.silver_furnace.tier | 1 | 0 to 2 | 1 | U |
| furnaces.million_furnace.tier | 2 | 0 to 2 | 2 | U |
| furnaces.recipeMaxXPLevel | 100 | 1 to 1000 | 100 | P |
| modded_furnaces.vibranium_furnace.speed | 3 | 1 to 72000 | 3 | U |
| modded_furnaces.unobtainium_furnace.speed | 1 | 1 to 72000 | 1 | U |
| modded_furnaces.allthemodium_furnace.speed | 5 | 1 to 72000 | 5 | U |
| modded_furnaces.vibranium_furnace.mult | 32 | 1 to 64 | 32 | U |
| modded_furnaces.unobtainium_furnace.mult | 64 | 1 to 64 | 64 | U |
| modded_furnaces.allthemodium_furnace.mult | 16 | 1 to 64 | 16 | U |
| modded_furnaces.allthemodium_furnace.generation | 2000 | 1 to 100000 | 2000 | U |
| modded_furnaces.vibranium_furnace.generation | 3000 | 1 to 100000 | 3000 | U |
| modded_furnaces.unobtainium_furnace.generation | 5000 | 1 to 100000 | 5000 | U |
| modded_furnaces.allthemodium_furnace.tier | 2 | 0 to 2 | 2 | U |
| modded_furnaces.vibranium_furnace.tier | 2 | 0 to 2 | 2 | U |
| modded_furnaces.unobtainium_furnace.tier | 2 | 0 to 2 | 2 | U |
| general.show_errors | true | boolean | see Config.java | P |
| misc.lightupdates | false | boolean | false | U |

The light flag is inverted. True disables light updates. show_errors and recipeMaxXPLevel appear in default JSON but have no corresponding runtime reads in the released adapter. Fabric uses showErrors in FurnaceSettings. Neither Java tree showed a recipeMaxXPLevel consumer outside Config.java. Do not impose a new XP cap without a behavioral reference.

Fabric has 156 English keys. Foundry has 181 entries. Missing keys are none.

NeoForge has 157 English keys. Foundry has 181 entries. Missing keys are item.ironfurnaces.heater.

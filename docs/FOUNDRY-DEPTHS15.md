# Optional progression with Vast Depths

This seven-mod setup adds the published [Vast Depths 0.4.2](https://github.com/voltzz900/vast-ores/releases/tag/v0.4.2) by voltzz900 and six optional recipes to Foundry pack 15. It uses the existing Vast Ores 0.4.1 dependency. The original five archives stay unchanged. The two new content packages add no native code. The first three rows below use the same furnace and upgrade IDs as the corresponding optional Java tiers.

| Vast Depths metal | Starting furnace | Furnace produced | Center of upgrade recipe | Pickaxe |
| --- | --- | --- | --- | --- |
| Stellarite | Netherite | Allthemodium | Netherite scrap or ingot | Netherite |
| Infernium | Allthemodium | Vibranium | Stellarite ingot | Stellarite |
| Voidium | Vibranium | Unobtainium | Infernium ingot | Infernium |

Names can vary with language and resource order. For example, Vast Depths supplies the names Stellarite Furnace, Infernium Furnace and Voidium Furnace. The metal is the ingredient to search for. The output block IDs remain `ironfurnaces:allthemodium_furnace`, `ironfurnaces:vibranium_furnace` and `ironfurnaces:unobtainium_furnace`.

## Install

Use a new instance on Horizon Nightly 2026-12-23 (`fe2aeab55844548807f4d4569ef6d4eae54906b1`) for Minecraft Java 26.4.1. Extract both folders into the instance. Keep each .hmod intact. Enable all seven mods and rebuild the three native mods together using the launcher. Use the same packages on a server. Use `python3 tools/package_pack15.py 7 <directory>` from the matching source to verify the ZIP.

Start a new world for ore generation. The provider places Stellarite deep in the Overworld, Infernium in the Nether and Voidium in the End. The Survival tests use placed ore samples. Existing terrain, frequency of natural veins and a full playthrough from spawn have separate requirements. Back up a stopped instance outside the game folder before changing mods. Avoid removing content from a world that already uses it.

## Crafting

Smelt the raw material in an Iron Furnace. Compress nine matching ingots into a storage block. Use this pattern in a crafting table for each of the three metals.

```text
Block   Ingot   Block
Ingot   Center  Ingot
Block   Ingot   Block
```

- For a new furnace put the starting furnace in the center.
- For an upgrade put the ingredient in the fourth column of the table in the center. Right-click the starting furnace with the upgrade to change it in place.
- Use four storage blocks and four loose ingots of the same metal. That costs 40 ingots plus the center item per recipe.

These recipes use the tags published by Vast Depths and are conditional on Foundry, Vast Ores and Vast Depths. They do not impersonate the Allthemodium project, add substitute tags to its namespace or change the original recipes. The archive includes the original licenses. Vast Depths is distributed unchanged with its MIT notice. The separate Foundry recipe add-on uses the repository's Apache 2.0 license and includes attribution.

# Recipe discovery regression

[Machine-readable results](recipe-awards.json) for the **unreleased 0.3.5-dev.1** source package. Minecraft 26.3, Horizon API 0.2, signed SDK 7ec3f5b46c2cd06bff377e8080bffef3e7edff19, launcher 0.2.110. Two local package builds yielded SHA-256 4f806ba647ce03d19451d5642fb0a6ab4f87b2dc9d85a7bdeabd6a6c4a677b89. All 581 extracted files used for the Windows build matched. The same package supplied the Linux export. Compared to 0.3.4, differences are confined to the two edited Rust files, two manifests and the lockfile.

## Reproduction and result

Start with the [Windows and WSL setup](windows.md), using only the named Foundry version. The integrated player world and dedicated world are separate. Each run needs a fresh path and the matching native modules.

1. Run tools/test_recipe_awards.py with the Windows smoke arguments --game, --ctl, --resources, --content, --run-dir, --windowed, --offscreen and --only recipe_award. On 0.3.4 giving and taking the exact iron smelting recipe worked. A second removal reported that no recipe could be forgotten. The player shift-clicked eight cooked ingots and got XP. Trying to remove the recipe still found nothing. This is the expected failure saved as the negative control.
2. On d429bfa79882deabdb00735521744ec8b5c9a427 the identical interaction unlocked the recipe. XP rose from zero to five. Removing the recipe once succeeded. No second award appeared after 40 more ticks.
3. With --only factory_awards at 0ca44c9d2c8f39f36327d3b8d3704972f6aca505 the iron factory spent 4,000 FE over 160 ticks for each of blasting and smoking. Clicking empty lane 16 taught nothing. Taking the result in slot 15 awarded only the tested recipe in each fresh machine. No repeated award was seen.
4. In tools/test_hosted_player_menu.py add --verify-recipe-awards to the Foundry-only --contested-restart setup. At 1b1b124aefb5cd8532082370b8f5cb261798acf5 both offline clients received positive and negative controls before cooking. Only the iron recipient learned the recipe. After two in-flight furnaces were saved, the dedicated server restarted. Both rendered players returned. Neither knew the gold recipe before extraction. Only the winning player learned it and got the one contested ingot. The other furnace retained its own ingot through 320 additional ticks.

## Boundary

The existing XP path compares the output count at the start of a menu click with the next machine tick. The change retains the player from the click, protects a pending decrease against a later click and teaches only positive, known cooking entries from RecipesUsed. Offline loopback is not a test of authentication. Rapid disconnect inside one tick and a failed click coinciding with independent automation still need coverage. Do not publish this package as stable or use it in a personal save.

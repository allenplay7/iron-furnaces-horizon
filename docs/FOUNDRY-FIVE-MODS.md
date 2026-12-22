# Iron Furnaces Foundry with JEI, AE2, Jade and Vast Ores

A local test pack for Minecraft Java 26.3 on Horizon Nightly **2026-12-20 c666da0**. These native mods depend on that exact build. The pack includes no game files, launcher, accounts or saved worlds.

## Install in a fresh instance

1. Choose the December 20 Nightly in a separate Horizon instance. Close the game and keep your existing saves backed up.
2. Extract the ZIP. Copy both mod folders into that instance, keeping the five .hmod files intact. Avoid duplicate versions of Iron Furnaces, JEI, AE2 or Jade.
3. Enable the five mods. Build the native mods together through the launcher. Native mods run local code with your permissions. Review the sources in the archives before trusting them.
4. Start a new world. The first build may need internet access to fetch the SDK and pinned dependencies. Offline play was tested with prepared resources on one machine.
5. For a dedicated setup, build the server with the same three native packages. Put the same two ordinary packages in the server's horizon-mods folder and enable them. Keep the server private for offline testing.

| Folder | Package | Version |
|---|---|---|
| horizon-native-mods | Iron Furnaces Foundry | 0.3.5-dev.10 |
| horizon-native-mods | AE2 with Foundry timing | 0.8.6-preview.8+foundry.10 |
| horizon-native-mods | JEI | 0.10.12+foundry.6 |
| horizon-mods | Jade | 0.1.3+foundry.6 |
| horizon-mods | Vast Ores | 0.4.1 |

## Try the silver recipe

Open an Iron Furnace with raw silver and coal in your inventory. Search JEI for raw silver, right-click the item, select Iron Furnaces Smelting and click **+**. Add coal. This tier finishes one silver ingot in 160 game ticks. JEI shows the base recipe time before tier adjustments. Point at the furnace to see Jade's progress and output.

To collect the ingot in AE2, set one furnace face to output and point an import bus at that face. Attach it to a powered ME network with a drive, storage cell and terminal. Set the filter to silver ingots. Check the terminal and shift-click the ingot to withdraw it.

## Package credits

Foundry adapts Astryxion's Iron Furnaces. JEI credits mezz, DeportedToHell and Horizon JEI contributors. The AE2 preview adapts the Horizon port of Applied Energistics 2. Jade adapts Pierddev's port of Jade by Snownee and contributors. Vast Ores 0.4.1 by voltzz900 is included unchanged. Each archive retains its own license and notices. Keep this pack for noncommercial use. See the individual licenses for terms covering AE2 assets and Jade.

This is a local compatibility preview. Use a disposable world or a copy when testing migration. Multiplayer checks used offline identities on a single host.

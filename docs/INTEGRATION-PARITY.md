# Horizon 0.3.3 integration parity

Java references: [Astryxion Fabric 26.3](https://github.com/astryxion/Iron-Furnaces/tree/e1fabfe21abf5b11de1efb2b2f773d5561539d4c)
(existing port baseline) and [Iron Furnaces NeoForge 4.4.2](https://github.com/Qelifern/IronFurnacesNeoForge/tree/4.4.2).
The Horizon comparison ports are [voltzz900's port](https://github.com/voltzz900/IronFurnaces-Horizon/tree/22abcec)
and [AdLf0208's 0.2.9](https://github.com/AdLf0208/iron_furnaces/tree/cac30df).
All are behaviour references. No code or assets from the competing Horizon ports or AE2 are bundled.

| Feature | Candidate status |
| --- | --- |
| Thirteen tiers, upgrades, six augments, multi-lane factories, generators, wireless heat, redstone, linker, seasonal skins and Rainbow Coal | Kept from the existing port. Regressions on the new native build need gameplay tests. |
| Pattern provider, storage/import/export buses and result return | Furnace side uses standard transactional Horizon `ITEMS`. Input/fuel/output use configured sides and factories only accept inputs in active lanes. Network-side behaviour needs a compatible AE2 build. |
| AE2 crafting time | A native network can query `iron_furnaces_horizon::automation::processing_time` for the live recipe, tier, augment, batch size and Auto Split lane time. This API does not register with Joeypc6's old private mixin interface. |
| JEI cooking catalysts and ingredient transfer | Optional Hippeds JEI adapter covers those features for smelting, blasting and smoking. See the JEI PR for its tests and limits. |
| JEI generators | Java and voltzz900 show fuel-to-FE recipes, including normal fuel, food and custom blast fuel. Hippeds JEI currently skips recipes with no item result. Needs a recipe-viewer extension for energy output. |
| JEI W guide, Jade info | Present in voltzz900. Not ported to the typed integration in this candidate. |
| Java recipe unlocks, PMMO, update checker | Not validated as parity in this candidate. |
| External material recipes | Still depend on material mods for Silver, Allthemodium, Vibranium and Unobtainium. |

## AE2 test setup

The original [AE2 port used by the competitor](https://github.com/Joeypc6/AE2-Horizon)
was not accessible for this audit. Its old `port_ae2_me` module is not a
published typed SDK contract. The furnace-side hooks are independent of AE2
and do not require a second mod at compile time. They do not prove end-to-end
ME pattern execution or compatibility with old native bundles.

On a shared SDK build with a compatible AE2 port, attach a pattern provider to
an Input face (up by default). Return the result through an Output face and an
import bus, or use Input/Output and Auto Output into a provider that accepts it.
Fuel can be supplied from a Fuel face. Factories instead need a power source.
Check a blocked output, retries, split lanes, component-bearing stacks,
chunk unload, save/reopen and a separate multiplayer client. Confirm the
requested output returns to ME storage and the job completes exactly once.

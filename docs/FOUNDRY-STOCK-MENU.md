## Storage terminal update 10.1

This pack pairs AE2 0.8.6-preview.8+foundry.10.1 with JEI 0.10.12+foundry.10.1. Install these two together on the client and server. Use the included Foundry dev.10 archive. The furnace block IDs and furnace save format have not changed.

The previous terminal used a chest window. If two players tried to take the last ingot together, each client could show a local copy until the server replied. The storage terminal now waits for the server before changing shared stock. A slow connection may therefore delay the visible response to a click. The server still checks power, available items and inventory capacity.

The six-row and three-row terminals use separate AE2 menu types. Use the height button to the left of the item grid to switch between them. JEI leaves room for the terminal controls. The update does not register any slot rules for ordinary chests.

### Updating the previous five-mod preview

1. Close the game and server. Make a backup of any test save you want to keep.
2. Create a fresh instance on the same Nightly. Copy the two mod folders from this ZIP and enable all five packages. Leave the old preview in its own instance.
3. Rebuild the three native packages together on each side. Test a new world first. Use a stopped copy of a save for any migration check.

These are local compatibility previews derived from the AE2 and JEI sources credited in the archives. The pack contains the source changes and original notices. Keep each mod's license with it.

# Iron Furnaces: Foundry Edition

This branch prepares Foundry 0.3.4 (`ironfurnaces_foundry`) for the December 13 Nightly `7ec3f5b46c2cd06bff377e8080bffef3e7edff19`. No 0.3.4 release is implied by this branch. The public Foundry 0.3.3 prerelease remains pinned to the November 22 Nightly; the original public 0.3.2 download still uses `ironfurnaces`. Do not submit that file under the new ID.

Install only one port. Existing block, item, menu and recipe identifiers remain under `ironfurnaces:` to preserve references. The launcher conflict is deliberate. A world from another author's port may contain different data under the same identifiers.

Foundry registers its server settings under its own ID and reads `ironfurnaces_foundry.json`. Compare your old settings manually. Keep your original world and configuration untouched.

Before publishing, test a fresh world and a stopped copy of a 0.3.2 world. Compare inventories, energy, paid progress, wireless links, chunk tickets and configuration across restart. The change of mod ID can affect host-owned persistent state even when block identifiers are unchanged. Verify both client and dedicated builds against the exact release archive. Do not claim migration support until that test passes.

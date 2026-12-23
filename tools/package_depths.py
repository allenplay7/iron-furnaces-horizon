"""Build a separate data-only recipe add-on. Requires an unchanged Vast Depths archive."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from check_native_build import digest
from smoke import ROOT, require


DEPTHS = "295bdcfe744f61acbabcdae483f4faa9dab7115b3f8f19f04bba00f740ce0d02"
METALS = ("stellarite", "infernium", "voidium")
TIERS = ("allthemodium", "vibranium", "unobtainium")
MOD = "foundry_depths"
VERSION = "0.1.0"
ARCHIVE = f"{MOD}-{VERSION}.hmod"
MANIFEST = f'''id = "{MOD}"
name = "Foundry recipes for Vast Depths"
version = "{VERSION}"
description = "Optional furnace and upgrade recipes for Foundry with Vast Ores and Vast Depths."
api = "0.2"
side = "both"
capabilities = ["registries"]
'''
NOTICE = b"""Additional recipes for Foundry and Vast Depths, 2026.
These six alternate recipes use the three Vast Depths metals in the matching
Fabric 26.3 furnace and upgrade patterns. The original recipes remain intact.
Vast Depths is a separate work by voltzz900. No metal assets are included.
"""


def definitions(provider):
    require(digest(provider) == DEPTHS, "Expected published Vast Depths 0.4.2")
    with ZipFile(provider) as z:
        require(z.testzip() is None and len(set(z.namelist())) == len(z.namelist()),
                "Invalid provider archive")
        for metal in METALS:
            for group, form in (("ingots", "ingot"), ("storage_blocks", "block")):
                values = json.loads(z.read(f"data/c/tags/item/{group}/{metal}.json"))["values"]
                require(values == [f"vastdepths:{metal}_{form}"], values)
    recipes = {}
    for index, (tier, metal) in enumerate(zip(TIERS, METALS)):
        for upgrade in (False, True):
            base = ("netherite", *TIERS)[index]
            center = f"#c:furnaces/{base}"
            if upgrade:
                center = (f"#c:ingots/{METALS[index - 1]}" if index else
                          "#ironfurnaces:netherite_upgrade_crafting")
            output = "upgrade_" + tier if upgrade else tier + "_furnace"
            recipes[output] = {
                "_comment": "Alternate Vast Depths recipe for Iron Furnaces. See NOTICE.",
                "type": "minecraft:crafting_shaped",
                "pattern": ["BIB", "IXI", "BIB"],
                "key": {"B": f"#c:storage_blocks/{metal}", "I": f"#c:ingots/{metal}", "X": center},
                "result": {"id": "ironfurnaces:" + output},
                "neoforge:conditions": [
                    {"type": "neoforge:mod_loaded", "modid": mod}
                    for mod in ("ironfurnaces_foundry", "vastores", "vastdepths")],
            }
    return recipes


def build(provider, output):
    entries = {"horizon-mod.toml": MANIFEST.encode(), "LICENSE": (ROOT / "LICENSE").read_bytes(),
               "NOTICE": (ROOT / "NOTICE").read_bytes() + b"\n" + NOTICE}
    for name, recipe in definitions(provider).items():
        entries[f"data/{MOD}/recipe/{name}.json"] = (json.dumps(recipe, indent=2) + "\n").encode()
    with ZipFile(output, "x") as package:
        for name, blob in sorted(entries.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, blob)
    print(output.name, digest(output))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.provider, args.output)

"""Craft Foundry items using a rendered table in a disposable survival world."""
import argparse
import json
from pathlib import Path
import sys
import time

from build_content import EXTERNAL_TAGS
from smoke import ROOT, CASES, main, require


VANILLA = {
    "#minecraft:stone_tool_materials": "minecraft:cobblestone",
    "#minecraft:soul_fire_base_blocks": "minecraft:soul_sand",
}
OPTIONAL = {"#" + tag for tag in EXTERNAL_TAGS}


def material_fixture(destination):
    """Create a separate dummy content provider with seven material tags."""
    destination = destination.resolve()
    aliases = {
        "ingots/silver": "quartz",
        "ingots/allthemodium": "brick",
        "ingots/vibranium": "prismarine_shard",
        "ingots/unobtainium": "amethyst_shard",
        "storage_blocks/allthemodium": "bricks",
        "storage_blocks/vibranium": "prismarine",
        "storage_blocks/unobtainium": "amethyst_block",
    }
    require(set(EXTERNAL_TAGS) == {"c:" + tag for tag in aliases}, "Material tag list changed")
    destination.mkdir(parents=True, exist_ok=False)
    # The recipes use a mod_loaded condition as well as ingredient tags.
    # This fixture must never be installed in a normal game or distributed.
    (destination / "horizon-mod.toml").write_text(
        'id = "allthemodium"\nname = "Disposable recipe test tags"\n'
        'version = "0.0.0"\napi = "0.2"\nside = "both"\ncapabilities = ["registries"]\n',
        encoding="utf-8", newline="\n")
    for tag, item in aliases.items():
        path = destination / "data/c/tags/item" / (tag + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            json.dump({"values": ["minecraft:" + item]}, stream)


def ingredients(recipe):
    if "pattern" in recipe:
        return {3 * row + col: recipe["key"][symbol]
                for row, line in enumerate(recipe["pattern"])
                for col, symbol in enumerate(line) if symbol != " "}
    return dict(enumerate(recipe["ingredients"]))


def exercise(session, optional=False, silver=False):
    require(session.args.windowed, "Use --windowed for crafting table clicks")
    data = (ROOT / "content/ironfurnaces" if optional and not silver else session.args.content) / "data"
    root = data / "ironfurnaces/recipe"
    recipes = {}
    for path in sorted(root.rglob("*.json")):
        recipe = json.loads(path.read_text(encoding="utf-8"))
        if recipe["type"] not in ("minecraft:crafting_shaped", "minecraft:crafting_shapeless"):
            continue
        grid = ingredients(recipe)
        if silver and "#c:ingots/silver" not in grid.values():
            continue
        if bool(set(grid.values()) & OPTIONAL) == optional:
            recipes[path.stem] = (grid, recipe["result"])
    if silver:
        require(set(recipes) == {"silver_furnace", "silver_furnace2", "upgrade_silver",
                                 "upgrade_silver2", "upgrade_gold2"}, sorted(recipes))
    else:
        require(len(recipes) == (11 if optional else 35), ("Unexpected recipe matrix", sorted(recipes)))

    def resolve(item):
        if not item.startswith("#"):
            return item
        if item in VANILLA:
            return VANILLA[item]
        if silver and item == "#c:ingots/silver":
            return "vastores:silver_ingot"
        namespace, tag = item[1:].split(":")
        base = session.args.content / "data" if item in OPTIONAL else data
        file = base / namespace / "tags/item" / (tag + ".json")
        return json.loads(file.read_text(encoding="utf-8"))["values"][0]

    pos = (4, 200, 2)
    session.setblock(pos, "minecraft:crafting_table")
    session.command("gamemode survival")
    results = {}
    for name, (grid, output) in recipes.items():
        session.call("close")
        session.held(None)
        session.call("tp", 4.5, 200, 0.5)
        for slot, ingredient in grid.items():
            item = resolve(ingredient)
            session.command(f"item replace entity @s hotbar.{slot} with {item} 1")
        session.call("interact", *pos, "north")
        session.call("wait", 4)
        for slot in grid:
            session.call("click-slot", slot)
            session.call("click-slot", 100 + slot)
        session.call("click-slot", 200, "shift")
        session.call("wait", 4)
        session.call("close")
        expected = {output["id"]: output.get("count", 1)}
        for _ in range(20):
            actual = session.call("inventory")["counts"]
            if actual == expected:
                break
            time.sleep(.15)
        require(actual == expected, (name, "crafting output or leftover ingredients", expected, actual))
        results[name] = expected
        print("Crafted", name, flush=True)
    return results


if __name__ == "__main__":
    if sys.argv[1:2] == ["stage-test-tags"]:
        parser = argparse.ArgumentParser(description=material_fixture.__doc__)
        parser.add_argument("destination", type=Path)
        args = parser.parse_args(sys.argv[2:])
        material_fixture(args.destination)
    else:
        CASES.clear()
        CASES["crafting"] = exercise
        CASES["optional_crafting"] = lambda s: exercise(s, optional=True)
        if "--only" not in sys.argv:
            sys.argv.extend(["--only", "crafting"])
        main()

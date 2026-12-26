"""Exercise the six conditional recipes with pinned upstream material data.

The generated dev mod is a disposable data adapter, not a port of the Java mod.
No upstream code, textures or replacement ingredients are installed in the pack.
"""
from collections import Counter
import hashlib
import json
import sys

from check_native_build import digest
from smoke import CASES, ROOT, main, require
from test_combined_partners import PAGES, SWAPS, NAMES, REOPEN, prepare, validate
from test_crafting_table import ingredients
from test_pack_hints import checked


SOURCE = "b68d348df1efa129e8288eb170f04cc2543b7514"
IDENTITY = "1b85cd0a98f25a969dd1179e146ba9b66ea1265475a4d2fc17780e1cc5f56bd8"
METALS = ("allthemodium", "vibranium", "unobtainium")
TAGS = ("ingots", "raw_materials", "storage_blocks")
RECIPES = ("_block", "_ingot_from_block", "_ingot_from_raw_smelting")
DATA = "src/generated/resources/data/"


def read_materials(source):
    paths = []
    for name in METALS:
        paths.extend(f"c/tags/item/{tag}/{name}.json" for tag in TAGS)
        paths.extend(f"allthemodium/recipe/{name}{suffix}.json" for suffix in RECIPES)
    items = {DATA + path: json.loads((source / DATA / path).read_bytes()) for path in paths}
    canonical = json.dumps(items, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(canonical).hexdigest() == IDENTITY, "Wrong upstream material data")
    return {path: items[DATA + path] for path in paths}


def stage(source, dest, *, provider=True):
    items = read_materials(source)
    dest.mkdir()
    mod_id = "allthemodium" if provider else "material_test"
    # The control still supplies the exact same nine material IDs. Horizon
    # requires a declaration for their namespace when it differs from the mod ID.
    extra = "" if provider else 'namespaces = ["allthemodium"]\n'
    (dest / "horizon-mod.toml").write_text(
        f'id = "{mod_id}"\nname = "Disposable material data test"\n'
        'version = "0.0.0"\napi = "0.2"\nside = "both"\ncapabilities = ["registries"]\n' + extra,
        encoding="utf-8")

    def put(key, value):
        path = dest / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            json.dump(value, stream)

    mapping = {}
    labels = {}
    for metal, base in zip(METALS, ("gold", "copper", "iron")):
        for tag, template in zip(TAGS, (base + "_ingot", "raw_" + base, base + "_block")):
            obj = items[f"c/tags/item/{tag}/{metal}.json"]
            item, = obj["values"]
            mapping[f"#c:{tag}/{metal}"] = item
            namespace, path = item.split(":")
            require(namespace == "allthemodium", item)
            kind = "block" if tag == "storage_blocks" else "item"
            labels[f"{kind}.allthemodium.{path}"] = path.replace("_", " ").title()
            spec = {"template": "minecraft:" + template}
            if kind == "block":
                spec["item"] = True
                put(f"assets/allthemodium/blockstates/{path}.json",
                    {"variants": {"": {"model": "minecraft:block/" + template}}})
            put(f"data/allthemodium/horizon/{kind}/{path}.json", spec)
            put(f"assets/allthemodium/items/{path}.json",
                {"model": {"type": "minecraft:model", "model": f"minecraft:{kind}/{template}"}})
    put("assets/allthemodium/lang/en_us.json", labels)
    # Translate only the old ingredient object syntax. Preserve the upstream
    # tag membership, raw cooking costs, grid shapes, result IDs and amounts.
    def tag_ref(value):
        key = "#" + value["tag"]
        require(key in mapping and set(value) == {"tag"}, value)
        return key
    for path, obj in items.items():
        if "ingredient" in obj:
            obj["ingredient"] = tag_ref(obj["ingredient"])
        if "ingredients" in obj:
            obj["ingredients"] = [tag_ref(v) for v in obj["ingredients"]]
        if "key" in obj:
            obj["key"] = {k: tag_ref(v) for k, v in obj["key"].items()}
        put("data/" + path, obj)
    return mapping


def setup(s):
    prepare(s)
    require(validate(s) in (PAGES, SWAPS, NAMES, REOPEN), "Use the 11.2, 12, 13 or 14 native trio and matching partners")
    adapter = s.run / "material-test"
    require(s.args.only in ("materials", "gate"), "Run the two identities in separate new worlds")
    s.materials = stage(s.args.content, adapter, provider=s.args.only == "materials")
    s.args.content = adapter


def exercise(s):
    pos = (4, 200, 2)
    data = ROOT / "content/ironfurnaces/data"
    checks = {}
    frames = {}

    def inventory(expected):
        for _ in range(25):
            s.call("wait", 2)
            got = s.call("inventory")["counts"]
            if got == expected:
                return
        raise AssertionError(("Inventory", expected, got))

    def resolve(value):
        if value in s.materials:
            return s.materials[value]
        if not value.startswith("#"):
            return value
        namespace, key = value[1:].split(":")
        return json.loads((data / namespace / "tags/item" / (key + ".json")).read_bytes())["values"][0]

    def approach(x, y, z):
        # Synchronize the server position before a survival interaction.
        s.command(f"tp @s {x + 0.5} {y} {z - 1.5}")
        s.call("wait", 6)

    def craft(label, recipe, reject=False, capture=False, wrong_metal=None, disabled=False):
        grid = {slot: resolve(key) for slot, key in ingredients(recipe).items()}
        if wrong_metal:
            grid[1] = s.materials["#c:ingots/" + wrong_metal]
        elif reject:
            grid[0] = "minecraft:iron_block"
        s.call("close")
        s.held(None)
        approach(*pos)
        for slot, item in grid.items():
            s.command(f"item replace entity @s hotbar.{slot} with {item} 1")
        inventory(dict(Counter(grid.values())))
        s.call("interact", *pos, "north")
        s.call("wait", 4)
        for slot in grid:
            s.call("click-slot", slot)
            s.call("click-slot", 100 + slot)
        s.call("wait", 5)
        if capture:
            path = s.run / (label + ".png")
            s.call("screenshot", str(path))
            frames[path.name] = digest(path)
        if capture:
            # Use the real output without clearing, replacing or re-granting it.
            s.call("click-slot", 200)
            s.call("click-slot", 0)
        else:
            s.call("click-slot", 200, "shift")
        s.call("wait", 4)
        s.call("close")
        result = recipe["result"]
        expected = dict(Counter(grid.values())) if reject or disabled else {result["id"]: result.get("count", 1)}
        inventory(expected)
        checks[label] = dict(inputs=list(grid.values()), rejected=reject or disabled, inventory=expected)
        print("Passed", label, flush=True)

    s.command("gamemode survival")
    s.setblock(pos, "minecraft:crafting_table")
    if s.args.only == "gate":
        # Supply all nine items and tags under a different mod ID. The
        # ordinary compression recipes must work, but Foundry must respect
        # the additional neoforge:mod_loaded condition on its six recipes.
        for metal in METALS:
            pack = s.args.content / "data/allthemodium/recipe" / (metal + "_block.json")
            craft(metal + "_block", json.loads(pack.read_bytes()))
            for kind, name in (("furnaces", metal + "_furnace"), ("upgrades", "upgrade_" + metal)):
                recipe = json.loads((data / "ironfurnaces/recipe" / kind / (name + ".json")).read_bytes())
                craft(name, recipe, disabled=True)
        require(len(checks) == 9, "Missing condition check")
        return dict(upstream=SOURCE, data_sha256=IDENTITY, checks=checks, mod_id="material_test")
    placed = {}
    for index, metal in enumerate(METALS):
        raw = s.materials["#c:raw_materials/" + metal]
        ingot = s.materials["#c:ingots/" + metal]
        burner = (6 + index, 200, 2)
        s.setblock(burner, "ironfurnaces:iron_furnace")
        s.command(f"item replace block {6 + index} 200 2 container.0 with {raw}")
        s.command(f"item replace block {6 + index} 200 2 container.1 with minecraft:coal")
        s.expect_slot(burner, 0, raw, 1)
        s.sprint(159)
        s.expect_slot(burner, 2, ingot, 0)
        s.sprint(1)
        s.expect_slot(burner, 0, raw, 0)
        s.expect_slot(burner, 2, ingot, 1)
        s.sprint(320)
        s.expect_slot(burner, 2, ingot, 1)
        checks["smelt_" + metal] = dict(raw=raw, output=ingot, tick=160, count_at_480=1)
        for suffix in ("_block", "_ingot_from_block"):
            recipe = s.args.content / "data/allthemodium/recipe" / (metal + suffix + ".json")
            craft(metal + suffix, json.loads(recipe.read_bytes()))
        for kind, name in (("furnaces", metal + "_furnace"), ("upgrades", "upgrade_" + metal)):
            recipe = json.loads((data / "ironfurnaces/recipe" / kind / (name + ".json")).read_bytes())
            require(recipe["result"] == {"id": "ironfurnaces:" + name}, name)
            craft("reject_" + name, recipe, reject=True)
            craft("mixed_" + name, recipe, reject=True, wrong_metal=METALS[index - 1])
            craft(name, recipe, capture=True)
            expected = f"ironfurnaces:{metal}_furnace"
            station = (10 + 2 * index, 200, 2 if kind == "furnaces" else 6)
            x, y, z = station
            if kind == "upgrades":
                prior = ("netherite", *METALS)[index]
                s.setblock(station, f"ironfurnaces:{prior}_furnace")
                s.command(f"item replace block {x} {y} {z} container.0 with {raw} 7")
                s.expect_slot(station, 0, raw, 7)
            approach(*station)
            s.call("select", 1)
            held = s.call("state")["held"]
            require(held["item"] == recipe["result"]["id"], ("Crafted item not selected", held))
            if kind == "furnaces":
                s.call("place", *station)
            else:
                s.call("interact", *station, "north")
                s.call("close")
            s.sprint(2)
            require(s.call("block", *station)["block"] == expected, ("Use crafted item", name))
            inventory({})
            if kind == "upgrades":
                s.expect_slot(station, 0, raw, 7)
            placed[name] = (station, expected, raw if kind == "upgrades" else None)
            print("Used", name, flush=True)
    s.call("save")
    s.stop()
    s.start()
    s.sprint(320)
    for name, (station, expected, raw) in placed.items():
        require(s.call("block", *station)["block"] == expected, ("After restart", name))
        if raw:
            s.expect_slot(station, 0, raw, 7)
        s.expect_slot(station, 2, "minecraft:iron_ingot", 0)
    inventory({})
    require(len(checks) == 27 and len(frames) == len(placed) == 6, "Incomplete coverage")
    return dict(upstream=SOURCE, data_sha256=IDENTITY, materials=s.materials,
                scope="Isolated upstream data adapter, no Java runtime or provider code",
                sources=validate(s), checks=checks, frames=frames, placed=placed, restart_ticks=320)


if __name__ == "__main__":
    CASES.clear()
    CASES["materials"] = lambda s: checked(s, exercise)
    CASES["gate"] = CASES["materials"]
    if not any(arg == "--only" or arg.startswith("--only=") for arg in sys.argv):
        sys.argv.extend(["--only", "materials"])
    main(setup, partner=True)

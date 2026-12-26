"""Check optional Vast Depths recipes with installed release packages, in fresh worlds."""
from collections import Counter
import shutil
from zipfile import ZipFile

from check_native_build import digest
from check_ui_delta import REOPEN as FURNACE
from package_depths import ARCHIVE, DEPTHS, METALS, TIERS, definitions
from smoke import CASES, main, require
from test_combined_partners import REOPEN, TRIO15, prepare, validate
from trio15_pins import PACKAGE as FURNACE15
from test_crafting_table import ingredients
from test_pack_hints import checked

from package_depths_pack import LINK


INVENTORY = ("stock", "foundry", "recipe_award", "factory_awards", "automation_awards")
WALLS = ("wall_smelting", "wall_blasting", "wall_smoking")


def setup(s):
    prepare(s)
    trio = validate(s)
    require(trio in (REOPEN, TRIO15), "Expected pack 14 or 15")
    require(s.args.only in ("depths", "control", "mining", "terrain", *WALLS, *INVENTORY), "Run each case in a separate new world")
    root = s.args.content
    provider = root / "vastdepths-0.4.2.hmod"
    version = trio["ironfurnaces_foundry"][0]
    furnace = root / f"ironfurnaces_foundry-{version}.hmod"
    require(digest(furnace) == (FURNACE15 if trio == TRIO15 else FURNACE), "Unexpected furnace archive")
    s.recipes = definitions(provider)
    s.args.content = s.run / "foundry"
    with ZipFile(furnace) as z:
        z.extractall(s.args.content)
    files = [(provider, "vastdepths", DEPTHS)]
    if s.args.only != "control":
        files.append((root / ARCHIVE, "foundry_depths", LINK))
    s.receipt = {}
    for path, mod, checksum in files:
        target = s.game_dir / "horizon-mods" / path.name
        require(digest(path) == checksum, path.name)
        shutil.copyfile(path, target)
        require(digest(target) == checksum, target.name)
        s.receipt[mod] = checksum
        with (s.game_dir / "horizon-mods.txt").open("a", encoding="ascii") as f:
            f.write(f"mod.{mod}:true\n")


def exercise(s):
    enabled = s.args.only == "depths"
    table = (4, 200, 2)
    s.command("gamemode survival")
    s.setblock(table, "minecraft:crafting_table")
    frames, checks, stations = {}, {}, {}
    ids = {"#ironfurnaces:netherite_upgrade_crafting": "minecraft:netherite_scrap"}
    for tier in ("netherite", *TIERS):
        ids["#c:furnaces/" + tier] = "ironfurnaces:" + tier + "_furnace"
    for metal in METALS:
        ids["#c:ingots/" + metal] = "vastdepths:" + metal + "_ingot"
        ids["#c:storage_blocks/" + metal] = "vastdepths:" + metal + "_block"

    def inventory(expected):
        for _ in range(25):
            s.call("wait", 2)
            got = s.call("inventory")["counts"]
            if got == expected:
                return
        raise AssertionError(("Inventory", expected, got))

    def approach(x, y, z):
        s.command(f"tp @s {x + .5} {y} {z - 1.5}")
        s.call("wait", 7)

    def craft(label, grid, result):
        s.call("close")
        s.held(None)
        approach(*table)
        for i, item in grid.items():
            s.command(f"item replace entity @s hotbar.{i} with {item} 1")
        original = dict(Counter(grid.values()))
        inventory(original)
        s.call("interact", *table, "north")
        s.call("wait", 6)
        for i in grid:
            s.call("click-slot", i)
            s.call("click-slot", 100 + i)
        s.call("wait", 6)
        if result:
            path = s.run / (label + ".png")
            s.call("screenshot", str(path))
            frames[label] = digest(path)
            s.call("click-slot", 200)
            s.call("click-slot", 0)
        else:
            s.call("click-slot", 200, "shift")
        s.call("wait", 6)
        s.call("close")
        inventory({result: 1} if result else original)
        checks[label] = dict(inputs=original, result=result)
        print("Passed", label, flush=True)

    for i, (metal, tier) in enumerate(zip(METALS, TIERS)):
        raw = "vastdepths:raw_" + metal
        pos = (6 + i, 200, 2)
        s.setblock(pos, "ironfurnaces:iron_furnace")
        s.command(f"item replace block {6+i} 200 2 container.0 with {raw}")
        s.command(f"item replace block {6+i} 200 2 container.1 with minecraft:coal")
        ingot = ids["#c:ingots/" + metal]
        s.expect_slot(pos, 0, raw, 1)
        s.sprint(159)
        s.expect_slot(pos, 2, ingot, 0)
        s.sprint(1)
        s.expect_slot(pos, 0, raw, 0)
        s.expect_slot(pos, 2, ingot, 1)
        s.sprint(320)
        s.expect_slot(pos, 2, ingot, 1)
        checks["smelt_" + metal] = dict(input=raw, output=ingot, tick=160, count_at_480=1)
        craft("compress_" + metal, dict.fromkeys(range(9), ingot), ids["#c:storage_blocks/" + metal])
        for upgrade in (False, True):
            name = "upgrade_" + tier if upgrade else tier + "_furnace"
            grid = {slot: ids[key] for slot, key in ingredients(s.recipes[name]).items()}
            require(len(grid) == 9 and grid[1] == ingot and grid[0] == ids["#c:storage_blocks/" + metal],
                    ("Unexpected recipe", name))
            if enabled:
                craft("wrong_" + name, {**grid, 0: "minecraft:iron_block"}, None)
                craft("mixed_" + name, {**grid, 1: ids["#c:ingots/" + METALS[i-1]]}, None)
            craft(name, grid, "ironfurnaces:" + name if enabled else None)
            if not enabled:
                continue
            station = (10 + 2*i, 200, 6 if upgrade else 2)
            target = "ironfurnaces:" + tier + "_furnace"
            if upgrade:
                s.setblock(station, "ironfurnaces:" + ("netherite", *TIERS)[i] + "_furnace")
                s.command(f"item replace block {station[0]} 200 6 container.0 with {raw} 7")
                s.expect_slot(station, 0, raw, 7)
            approach(*station)
            s.call("select", 1)
            require(s.call("state")["held"]["item"] == "ironfurnaces:" + name, "Lost crafted item")
            if upgrade:
                s.call("interact", *station, "north")
                s.call("close")
            else:
                s.call("place", *station)
            s.sprint(2)
            require(s.call("block", *station)["block"] == target, ("Wrong placed tier", name))
            inventory({})
            stations[name] = (station, target, raw if upgrade else None)
    if enabled:
        s.call("save")
        s.stop()
        s.start()
        s.sprint(320)
        for name, (pos, target, raw) in stations.items():
            require(s.call("block", *pos)["block"] == target, ("After restart", name))
            if raw:
                s.expect_slot(pos, 0, raw, 7)
        inventory({})
    require(len(checks) == (24 if enabled else 12) and len(stations) == (6 if enabled else 0),
            "Incomplete recipe matrix")
    return dict(packages=s.receipt, checks=checks, frames=frames, stations=stations,
                restart_ticks=320 if enabled else 0, sources=validate(s))


def mining(s):
    """Use seeded ore blocks and actual player pickup, transfer and extraction."""
    s.command("gamemode survival")
    ore, furnace = (4, 200, 2), (6, 200, 2)
    checks, frames = {}, {}
    for metal, tool in zip(METALS, ("minecraft:netherite_pickaxe", "vastdepths:stellarite_pickaxe",
                                   "vastdepths:infernium_pickaxe")):
        raw, ingot = "vastdepths:raw_" + metal, "vastdepths:" + metal + "_ingot"
        s.setblock(furnace, "minecraft:air")
        s.setblock(furnace, "ironfurnaces:iron_furnace")
        s.setblock(ore, "vastdepths:" + metal + "_ore")
        s.command("tick unfreeze")
        s.command("tp @s 4.5 200 .5")
        s.held(tool)
        s.call("wait", 12)
        require(s.call("inventory")["counts"] == {tool: 1}, "Wrong pickaxe")
        s.call("break", *ore, "--timeout", 30, timeout=35)
        s.command("tp @s 4.5 200 2.5")
        s.call("wait", 35)
        bag = s.call("inventory")
        require(bag["counts"] == {tool: 1, raw: 1}, (metal, "ore drop", bag["counts"]))
        slot, = [i for i, stack in enumerate(bag["hotbar"]) if stack and stack.get("item") == raw]
        s.command("tp @s 6.5 200 .5")
        s.call("wait", 8)
        s.command("tick freeze")
        s.command("item replace block 6 200 2 container.1 with minecraft:coal")
        s.call("interact", *furnace, "north")
        s.call("wait", 8)
        s.call("click-slot", slot)
        s.call("click-slot", 300)
        s.call("wait", 6)
        s.expect_slot(furnace, 0, raw, 1)
        s.sprint(159)
        s.expect_slot(furnace, 2, ingot, 0)
        s.sprint(1)
        s.expect_slot(furnace, 0, raw, 0)
        s.expect_slot(furnace, 2, ingot, 1)
        s.call("wait", 8)
        path = s.run / (metal + ".png")
        s.call("screenshot", str(path))
        frames[metal] = digest(path)
        s.call("click-slot", 302, "shift")
        s.call("wait", 8)
        s.call("close")
        s.sprint(320)
        s.expect_slot(furnace, 2, ingot, 0)
        bag = s.call("inventory")["counts"]
        require(bag == {tool: 1, ingot: 1}, (metal, "pickup", bag))
        checks[metal] = dict(tool=tool, drop=raw, ingot=ingot, count=1, tick=160, extra_ticks=320)
        print("Mined and smelted", metal, flush=True)
    return dict(packages=s.receipt, frames=frames, checks=checks, sources=validate(s))


def pack_gameplay(s):
    from test_furnace_wall import wall
    from test_inventory_sync import repeated_extraction
    from test_recipe_awards import award, automation_awards, factory_awards
    from test_combined_partners import partners
    sources = validate(s)
    require(sources == TRIO15, "Expected the 26.4.1 native trio")
    key = s.args.only
    if key in WALLS:
        details = wall(s, mode=key.removeprefix("wall_"), straight=True)
    elif key in ("stock", "foundry"):
        details = repeated_extraction(s, key == "stock")
    else:
        details = {"recipe_award": award, "automation_awards": automation_awards,
                   "factory_awards": factory_awards}[key](s)
    details.update(sources=sources, packages=s.receipt, partners=partners(sources))
    return details


if __name__ == "__main__":
    CASES.clear()
    CASES["depths"] = CASES["control"] = lambda s: checked(s, exercise)
    CASES["mining"] = lambda s: checked(s, mining)
    for key in (*WALLS, *INVENTORY):
        CASES[key] = lambda s: checked(s, pack_gameplay)
    main(setup, partner=True)

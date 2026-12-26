"""Find naturally generated ores on seed 5 and mine a sample from each dimension."""
from smoke import require
from test_depths import setup, checked, main, CASES, METALS, digest


def veins(s):
    checks, frames = {}, {}
    s.command("tick unfreeze")
    tools = ("minecraft:netherite_pickaxe", "vastdepths:stellarite_pickaxe", "vastdepths:infernium_pickaxe")
    for metal, dimension, y, tool in zip(METALS, ("overworld", "the_nether", "the_end"), (-45, 26, 52), tools):
        ore = "vastdepths:" + metal + "_ore"
        raw = "vastdepths:raw_" + metal
        s.command("gamemode spectator")
        s.command(f"execute in minecraft:{dimension} run tp @s 1 {y} 1")
        s.call("wait", 85)
        require(s.call("state")["dimension"] == "minecraft:" + dimension, dimension)
        found = s.call("find-block", ore, 48)
        require(found["block"] == ore and found["count"] > 0, found)
        pos = found["nearest"][0]["pos"]
        x, height, z = pos
        require(s.call("block", *pos)["block"] == ore, pos)
        print(metal, dimension, found["count"], pos, flush=True)
        # Expose the ore's north face in the disposable world without touching the target.
        for dz in (-1, -2, -3):
            for dy in (0, 1, 2):
                s.setblock((x, height + dy, z + dz), "minecraft:air")
            s.setblock((x, height - 1, z + dz), "minecraft:stone")
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                s.setblock((x + dx, height - 1, z + dz), "minecraft:stone")
        s.setblock((x, height + 1, z), "minecraft:air")
        s.command("clear @s")
        s.command(f"tp @s {x+.5} {height} {z-1.5}")
        s.command("gamemode survival")
        s.command("effect give @s minecraft:night_vision 60 0 true")
        s.held(tool)
        s.call("wait", 12)
        require(s.call("inventory")["counts"] == {tool: 1}, "Wrong initial inventory")
        s.call("look-at-block", *pos, "north")
        s.call("wait", 10)
        path = s.run / ("natural-" + metal + ".png")
        s.call("screenshot", str(path))
        frames[metal] = digest(path)
        require(s.call("block", *pos)["block"] == ore, "Lost natural ore")
        s.call("break", *pos, "--timeout", 30, timeout=35)
        s.command(f"tp @s {x+.5} {height} {z+.5}")
        s.call("wait", 35)
        bag = s.call("inventory")["counts"]
        require(bag == {tool: 1, raw: 1}, (metal, bag))
        checks[metal] = dict(dimension=dimension, sample=pos, ore=ore, tool=tool, inventory=bag,
                             loaded_count=found["count"])
    return dict(checks=checks, packages=s.receipt, frames=frames, seed=5, search_radius=48)


if __name__ == "__main__":
    CASES.clear()
    CASES["terrain"] = lambda s: checked(s, veins)
    main(setup, partner=True)

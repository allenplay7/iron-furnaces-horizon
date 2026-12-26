"""Place renamed furnace items, read actual menus, upgrade and recover drops in Survival."""
from check_native_build import digest
from smoke import CASES, main, require
from test_jei_handbook import prepare

POS = (4, 200, 2)
IRON = "ironfurnaces:iron_furnace"
COPPER = "ironfurnaces:copper_furnace"
LONG = "W" * 40


def names(s):
    require(s.args.windowed, "Use a rendered client")
    frames = {}
    checks = []

    def survival():
        s.command("gamemode survival")
        s.command("tick unfreeze")

    def equip(item, spec=""):
        s.held(item + spec)
        for _ in range(20):
            s.call("wait", 2)
            if s.call("inventory")["counts"].get(item) == 1:
                return
        raise AssertionError(("Held item not synchronized", item))

    def place(item, value):
        s.call("tp", 4.5, 200, .5)
        equip(item, "[minecraft:custom_name=" + value + "]" if value else "")
        require(s.call("block", *POS)["block"] == "minecraft:air", "Occupied position")
        s.call("place", *POS)
        s.call("wait", 6)
        require(s.call("block", *POS)["block"] == item, ("Placement failed", item))
        require(not s.call("inventory")["counts"].get(item), "Failed to spend block")

    def show(label, expected, *, key=None):
        s.interact(POS, key, close=False)
        s.call("wait", 8)
        require(s.call("screen")["screen"] == "container", ("No menu", label))
        path = s.run / (label + ".png")
        s.call("screenshot", str(path))
        frames[label] = digest(path)
        s.call("close")
        title = s.command("data get block 4 200 2 CustomName").get("chat", [])
        if expected is not None:
            require(any("has the following block data:" in line and f'"{expected}"' in line
                        for line in title), ("Wrong container name", label, title))
        else:
            require(any("Found no elements matching CustomName" in line for line in title),
                    ("Unexpected container name", title))
        print("Captured", label, flush=True)

    def mine(item, label, color=None):
        equip("minecraft:netherite_pickaxe")
        s.call("break", *POS, "--timeout", 30, timeout=35)
        require(s.call("block", *POS)["block"] == "minecraft:air", "Failed to mine")
        s.call("tp", 4.5, 200, 2.5)
        s.call("wait", 40)
        require(s.call("inventory")["counts"].get(item) == 1, ("Wrong drop", item))
        response = s.command('data get entity @s Inventory[{id:"' + item + '"}]')
        lines = [l for l in response.get("chat", []) if "has the following entity data:" in l]
        require(len(lines) == 1 and item in lines[0], ("Missing drop", response))
        if label:
            require('"minecraft:custom_name"' in lines[0] and '"' + label + '"' in lines[0],
                    ("Lost name", item, lines))
        else:
            require('"minecraft:custom_name"' not in lines[0], ("Stale name", lines))
        if color:
            require('color: "' + color + '"' in lines[0], ("Lost color", lines))
        require("Test failed" in s.command("execute if entity @e[type=minecraft:item,distance=..8]")["chat"],
                "Extra drop")
        checks.append(dict(block=item, name=label, color=color, recovered=1))

    survival()
    try:
        place(COPPER, '{text:"Forge A",color:"red"}')
        show("copper", "Forge A")
        s.interact(POS, "ironfurnaces:upgrade_iron2")
        s.call("wait", 8)
        require(s.call("block", *POS)["block"] == IRON, "Upgrade failed")
        require(not s.call("inventory")["counts"].get("ironfurnaces:upgrade_iron2"), "Unspent upgrade")
        show("upgraded", "Forge A")
        s.call("save")
        s.stop()
        s.start()
        survival()
        show("reopened", "Forge A")
        mine(IRON, "Forge A", "red")
        place(IRON, '"Forge B"')
        show("plain", "Forge B")
        mine(IRON, "Forge B")
        place(IRON, '"' + LONG + '"')
        show("long", LONG)
        mine(IRON, LONG)
        place(IRON, None)
        show("unnamed", None)
        mine(IRON, None)
        place(IRON, '"Original"')
        s.command('data merge block 4 200 2 {CustomName:"Priority",lock:{items:"minecraft:stick"}}')
        s.interact(POS, close=False)
        s.call("wait", 8)
        require(s.call("screen")["screen"] == "playing", "Opened locked furnace without key")
        show("locked", "Priority", key="minecraft:stick")
        mine(IRON, "Priority")
    finally:
        s.command("tick freeze")
    return dict(frames=frames, drops=checks, lock="checked both ways", restart=True)


if __name__ == "__main__":
    CASES.clear()
    CASES["names"] = names
    main(prepare=prepare)

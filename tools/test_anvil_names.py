"""Rename a normal furnace through the actual survival anvil with the pack installed."""
from check_native_build import digest
from smoke import CASES, main, require
from test_furnace_names import IRON, POS
from test_pack_hints import checked
from test_pack_names import setup


def anvil(s):
    s.command("gamemode survival")
    s.command("experience set @s 10 levels")
    s.command("tick unfreeze")
    frames = {}

    def capture(key):
        s.call("wait", 12)
        path = s.run / (key + ".png")
        s.call("screenshot", str(path))
        frames[key] = digest(path)

    def level():
        lines = s.command("data get entity @s XpLevel")["chat"]
        for line in reversed(lines):
            _, match, value = line.partition("has the following entity data: ")
            if match and value.isdecimal():
                return int(value)
        raise AssertionError(("Expected experience level", lines))

    try:
        s.setblock(POS, "minecraft:anvil")
        before = level()
        s.interact(POS, IRON, close=False)
        s.call("wait", 10)
        require(before == 10, ("Failed to seed levels", before))
        s.call("click-slot", 0)
        s.call("click-slot", 600)
        s.call("wait", 12)
        # The anvil starts with the current English item label. The control
        # command's --replace flag only applies to world creation fields.
        for _ in "Iron Furnace":
            s.call("type-back")
        s.call("type", "Silver Works")
        capture("anvil")
        s.call("click-slot", 650)
        s.call("click-slot", 0)
        s.call("wait", 10)
        s.call("close")
        after = level()
        require(after == before - 1, ("Unexpected rename cost", before, after))
        require(s.call("inventory")["counts"] == {IRON: 1}, "Wrong anvil result count")
        item = s.command("data get entity @s SelectedItem")["chat"]
        require(any(IRON in line and '"minecraft:custom_name": "Silver Works"' in line
                    for line in item), ("Wrong anvil result", item))
        target = (5, 200, 2)
        s.call("tp", 5.5, 200, .5)
        s.call("place", *target)
        s.call("wait", 8)
        require(s.call("block", *target)["block"] == IRON, "Failed to place anvil output")
        require(not s.call("inventory")["counts"], "Anvil output not spent")
        s.call("interact", *target, "north")
        capture("placed")
        require(s.call("screen")["screen"] == "container", "No menu")
        s.call("close")
        title = s.command("data get block 5 200 2 CustomName")["chat"]
        require(any(line.endswith('"Silver Works"') for line in title), ("Wrong title", title))
        return dict(levels_spent=before - after, item=IRON, title="Silver Works", frames=frames)
    finally:
        s.command("tick freeze")


if __name__ == "__main__":
    CASES.clear()
    CASES["anvil"] = lambda session: checked(session, anvil)
    main(setup, partner=True)

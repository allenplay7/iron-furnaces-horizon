"""Exercise Foundry settings via rendered clicks and verify the saved block fields."""
from smoke import CASES, main, require


def controls(s):
    require(s.args.windowed, "Settings need a renderer")
    pos = (4, 200, 2)
    s.call("close")
    s.setblock(pos, "minecraft:air")
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.interact(pos, close=False)
    checked = []

    def anchor():
        s.call("wait", 6)
        ui = s.call("ui")
        require(ui["screen"] == "container", ui["screen"])
        slots = {w["id"]: w["bounds"] for w in ui["widgets"] if w["kind"] == "slot"}
        # The player's first hotbar slot is fixed relative to the machine.
        x, y, w, h = slots["slot-0"]
        require((w, h) == (16, 16), slots["slot-0"])
        return int(x - 8), int(y - 142)

    def click(x, y, field, value, right=False):
        left, top = anchor()
        s.call("click-at", left + x, top + y, *(["right"] if right else []))
        s.call("wait", 4)
        s.sprint(1)
        actual = s.integer(pos, field)
        require(actual == value, (field, value, actual, x, y, right))
        checked.append(dict(field=field, expected=value, actual=actual, right=right))

    click(166, 9, "AugmentTab", 1)
    click(166, 9, "AugmentTab", 0)
    for i, initial in enumerate([2, 1, 4, 4, 4, 4]):
        key = "Side" + str(i)
        x, y = 198 + i % 3 * 30, 29 + i // 3 * 18
        require(s.integer(pos, key) == initial, key)
        click(x, y, key, (initial + 1) % 5)
        click(x, y, key, initial, right=True)
    for x, field in [(205, "AutoInput"), (251, "AutoOutput")]:
        for state in (1, 0):
            click(x, 67, field, state)
    for mode in (1, 2, 3, 4, 0):
        click(192 + 18 * mode, 97, "RedstoneMode", mode)
    click(263, 116, "RedstoneValue", 1)
    click(193, 116, "RedstoneValue", 0)
    click(193, 116, "RedstoneValue", 0)
    s.command("data merge block 4 200 2 {RedstoneValue:14}")
    s.sprint(1)
    click(263, 116, "RedstoneValue", 15)
    click(263, 116, "RedstoneValue", 15)
    click(228, 136, "Side0", 0)
    for i in range(6):
        require(s.integer(pos, "Side" + str(i)) == 0, ("reset", i))
    s.call("close")
    s.interact(pos, "ironfurnaces:augment_factory")
    s.sprint(1)
    s.expect_slot(pos, 5, "ironfurnaces:augment_factory", 1)
    s.interact(pos, close=False)
    click(228, 154, "AutoSplit", 1)
    click(16, 63, "AutoSplit", 0)
    s.call("close")
    return dict(clicks=checked, reset_faces=6)


if __name__ == "__main__":
    CASES.clear()
    CASES["settings"] = controls
    main()

"""Opt-in survival upgrade matrix using the disposable integrated smoke harness."""
from smoke import CASES, main, require

# Item suffix, required source tier, resulting tier. Both branches into
# silver, gold and obsidian must respect their own item and source.
ROUTES = (
    ("copper", None, "copper"), ("iron", None, "iron"),
    ("iron2", "copper", "iron"), ("silver", "copper", "silver"),
    ("silver2", "iron", "silver"), ("gold", "iron", "gold"),
    ("gold2", "silver", "gold"), ("diamond", "gold", "diamond"),
    ("emerald", "diamond", "emerald"), ("crystal", "diamond", "crystal"),
    ("obsidian", "emerald", "obsidian"), ("obsidian2", "crystal", "obsidian"),
    ("netherite", "obsidian", "netherite"), ("allthemodium", "netherite", "allthemodium"),
    ("vibranium", "allthemodium", "vibranium"), ("unobtainium", "vibranium", "unobtainium"),
)


def routes(s):
    pos = (4, 200, 2)
    checked = {}
    s.command("gamemode survival")
    for suffix, source, target in ROUTES:
        item = "ironfurnaces:upgrade_" + suffix
        block = f"ironfurnaces:{source}_furnace" if source else "minecraft:furnace"
        expected = f"ironfurnaces:{target}_furnace"
        s.setblock(pos, "minecraft:air")
        s.setblock(pos, block)
        s.command("item replace block 4 200 2 container.0 with minecraft:raw_iron 7")
        s.sprint(1)
        s.expect_slot(pos, 0, "minecraft:raw_iron", 7)
        s.interact(pos, item)
        require(s.call("block", *pos)["block"] == expected, (item, block, expected))
        require(s.call("inventory")["counts"].get(item, 0) == 0, (item, "unspent"))
        s.sprint(1)
        s.expect_slot(pos, 0, "minecraft:raw_iron", 7)
        s.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
        s.interact(pos, item)
        require(s.call("block", *pos)["block"] == expected, (item, "repeat changed block"))
        require(s.call("inventory")["counts"].get(item, 0) == 1, (item, "invalid repeat spent"))
        s.expect_slot(pos, 0, "minecraft:raw_iron", 7)
        checked[item] = dict(source=block, target=expected, retained_input=7, invalid_repeat_spent=0)
    return checked


if __name__ == "__main__":
    CASES.clear()
    CASES["survival_upgrade_routes"] = routes
    main()

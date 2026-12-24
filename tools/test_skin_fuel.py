"""Manual seasonal item transitions and the last two Rainbow Coal ignitions."""
from check_native_build import digest
from smoke import TIERS, require
from test_furnace_wall import equip_wall_cell

RAW = "minecraft:raw_iron"
PRODUCT = "minecraft:iron_ingot"
FUEL = "ironfurnaces:rainbow_coal"
SKINS = {1: "ironfurnaces:item_spooky", 2: "ironfurnaces:item_xmas"}


def inventory(s, pos):
    # Frozen saves can omit trailing empty slots until the next machine tick.
    slots = s.slots(pos)
    require(len(slots) <= 19, (pos, slots))
    return slots + [None] * (19 - len(slots))


def seasonal(s):
    """Change a paid, active row without resetting fuel or recipe progress."""
    require(s.args.windowed, "Use the rendered client")
    cells = [((12-i, 201, 8), tier) for i, (tier, _, _) in enumerate(TIERS)]
    frames, stages = {}, {}
    s.command("time set noon")
    s.call("fill", -5, 199, -5, 21, 199, 16, "minecraft:polished_deepslate")
    s.call("fill", -4, 200, 9, 16, 206, 9, "minecraft:deepslate_tiles")
    s.call("fill", 0, 200, 8, 12, 200, 8, "minecraft:polished_blackstone_bricks")
    s.call("fill", 0, 202, 8, 12, 202, 8, "minecraft:polished_blackstone_bricks")
    for x in (-1, 13):
        s.call("fill", x, 200, 8, x, 202, 8, "minecraft:polished_basalt")
        s.setblock((x, 201, 8), "minecraft:sea_lantern")
    for pos, tier in cells:
        s.call("setblock", *pos, "ironfurnaces:" + tier + "_furnace")
    s.sprint(1)
    for pos, _ in cells:
        s.replace(pos, 0, RAW)
        s.replace(pos, 1, "minecraft:coal")
    s.sprint(1)
    s.command("gamemode survival")
    s.call("wait", 10)
    clock = s.numeric("time query gametime")

    def inspect(stage, skin):
        s.held(None)
        s.call("tp", 6.5, 200, 1.35)
        s.call("look", 0, 0)
        s.call("wait", 14)
        rows = {}
        for pos, tier in cells:
            state = s.call("block", *pos)["state"]
            require(f"jovial={skin}" in state and "lit=true" in state, (stage, tier, state))
            if skin:
                require(s.integer(pos, "Skin") == skin, (stage, tier))
            slots = inventory(s, pos)
            row = dict(burn=s.integer(pos, "BurnTime"), cook=s.integer(pos, "CookTime"),
                       input=slots[0], output=slots[2])
            require(row["burn"] > 0, (stage, tier, row))
            if stages:
                require(row == stages["original"][tier], (stage, tier, row))
            rows[tier] = row
        stages[stage] = rows
        require(s.numeric("time query gametime") == clock, "Unexpected simulation step")
        path = s.run / (stage + ".png")
        s.call("key", "f1", "tap")
        s.call("wait", 8)
        s.call("screenshot", str(path))
        s.call("key", "f1", "tap")
        frames[path.name] = digest(path)
        print("Verified", stage, len(rows), flush=True)

    def apply(skin):
        item = SKINS[skin]
        for pos, tier in cells:
            equip_wall_cell(s, pos, item)
            require(s.call("inventory")["counts"] == {item: 1}, ("Consumed skin", tier))

    inspect("original", 0)
    apply(1)
    inspect("pumpkin", 1)
    apply(2)
    inspect("gift", 2)
    s.call("save")
    s.stop()
    s.start()
    s.command("gamemode survival")
    inspect("reloaded", 2)
    for pos, tier in cells:
        s.interact(pos, sneak=True)
        require(s.integer(pos, "Skin") == 0, ("Reset", tier))
    inspect("reset", 0)
    s.sprint(179)
    for pos, tier in cells:
        s.expect_slot(pos, 0, RAW, 0)
        s.expect_slot(pos, 2, PRODUCT, 1)
    s.sprint(320)
    for pos, tier in cells:
        s.expect_slot(pos, 2, PRODUCT, 1)
        require("jovial=0" in s.call("block", *pos)["state"], ("Skin returned", tier))
    return dict(stages=stages, frames=frames, retained_uses=26, resets=13,
                outputs_at_180=13, outputs_at_500=13)


def rainbow_coal(s):
    pos = (4, 200, 2)
    s.machine(pos)
    s.replace(pos, 0, RAW, 3)
    s.replace(pos, 1, FUEL + "[minecraft:damage=5118]")
    steps = {}

    def checkpoint(name, damage, cook, burn, outputs):
        slots = inventory(s, pos)
        expected = [dict(item=RAW, count=3 - outputs),
                    None if damage is None else dict(item=FUEL, count=1),
                    dict(item=PRODUCT, count=outputs) if outputs else None]
        require(slots == expected + [None] * 16, (name, slots))
        if damage is not None:
            actual = s.integer(pos, 'Items[{Slot:1b}].components."minecraft:damage"')
            require(actual == damage, (name, actual, damage))
        actual = s.integer(pos, "CookTime"), s.integer(pos, "BurnTime")
        require(actual == (cook, burn), (name, actual))
        steps[name] = dict(damage=damage, progress=cook, remaining=burn, output=outputs)
        print("Verified", name, flush=True)

    checkpoint("loaded", 5118, 0, 0, 0)
    s.sprint(57)
    checkpoint("first", 5119, 57, 104, 0)
    s.stop()
    s.start()
    checkpoint("first_restart", 5119, 57, 104, 0)
    s.sprint(103)
    checkpoint("first_complete", 5119, 0, 1, 1)
    s.sprint(1)
    checkpoint("last", None, 1, 160, 1)
    s.stop()
    s.start()
    checkpoint("last_restart", None, 1, 160, 1)
    s.sprint(159)
    checkpoint("last_complete", None, 0, 1, 2)
    s.sprint(320)
    checkpoint("idle", None, 0, 0, 2)
    return steps

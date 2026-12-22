"""Test waterlogged Crystal Furnaces in a fresh offline game."""
from smoke import CASES, main, require


def crystal(s):
    pos = (4, 200, 2)
    front = (4, 200, 1)
    block = "ironfurnaces:crystal_furnace"
    history = {}

    def state(name, wet, lit=None):
        value = s.call("block", *pos)["state"]
        require(value.startswith(block + "[") and "facing=north" in value and
                "waterlogged=" + str(wet).lower() in value and
                (lit is None or "lit=" + str(lit).lower() in value), (name, value))
        require(s.call("block", *front)["block"] == "minecraft:air", "Water escaped into the front")
        history[name] = value
        print(name, value, flush=True)

    s.call("tp", 4.5, 200, 0.5)
    s.command("gamemode survival")
    s.call("look", 0, 0)
    s.held(block)
    s.call("place", *pos)
    state("dry", False, False)
    s.setblock(pos, "minecraft:air")
    s.setblock(pos, "minecraft:water")
    s.call("look", 0, 0)
    s.held(block)
    placed = s.call("place", *pos)
    require(placed["block_before"] == "minecraft:water[level=0]" and
            placed["inventory_change"] == {block: -1}, placed)
    state("placed_in_water", True, False)
    s.sprint(1)
    s.interact(pos, "minecraft:bucket", sneak=True)
    state("drained", False, False)
    require(s.call("inventory")["counts"] == {"minecraft:water_bucket": 1}, "Wrong pickup")
    # A sneaking player pours beside a block in 26.3. Use a dispenser
    # facing into the machine to check a direct refill.
    s.held(None)
    s.setblock((4, 200, 3), "minecraft:dispenser[facing=north]")
    s.command("item replace block 4 200 3 container.0 with minecraft:water_bucket")
    s.setblock((4, 200, 4), "minecraft:redstone_block")
    s.sprint(10)
    state("dispenser", True, False)
    s.expect_slot((4, 200, 3), 0, "minecraft:bucket", 1)
    s.setblock((4, 200, 4), "minecraft:air")
    s.call("container", *pos, "minecraft:raw_iron", 1)
    s.call("container", *pos, "minecraft:coal", 1)
    s.sprint(17)
    state("burning", True, True)
    require(s.integer(pos, "CookTime") == 17, "Expected 17 paid ticks")
    s.stop()
    s.start()
    state("reopened", True, True)
    require(s.integer(pos, "CookTime") == 17, "Progress changed during restart")
    s.sprint(22)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
    s.sprint(1)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 1)
    s.sprint(320)
    s.expect_slot(pos, 2, "minecraft:iron_ingot", 1)
    state("cooled", True, False)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.held("minecraft:netherite_pickaxe")
    s.command("tick unfreeze")
    try:
        mined = s.call("break", *pos, "--timeout", 30, timeout=35)
    finally:
        s.command("tick freeze")
    require(mined["drops"] == {block: 1, "minecraft:iron_ingot": 1}, mined)
    after = s.call("block", *pos)["state"]
    require(after == "minecraft:water[level=0]", after)
    s.sprint(40)
    require(s.call("block", *pos)["state"] == after, "Water source lost")
    return dict(states=history, water_after_mining=after, drops=mined["drops"],
                reload_tick=17, output_tick=40, guard_ticks=320)


if __name__ == "__main__":
    CASES.clear()
    CASES["crystal_water"] = crystal
    main()

"""Render a generated wall and verify all 39 furnaces through a save and reload."""
import hashlib
import sys

from smoke import CASES, TIERS, main, require


def equip_wall_cell(s, pos, item):
    """Wait for the rendered client to observe both setup commands before one use."""
    # Stand on the floor within reach of all three rows. Gravity still moves
    # the local player between frames when simulation ticks are frozen.
    x, _, z = pos
    y = 200
    s.call("close")
    s.command(f"tp @s {x + .5} {y} {z - 2}")
    s.held(item)
    for _ in range(20):
        state = s.call("state")
        held = state.get("held") or {}
        if (state["player"]["block_pos"] == [x, y, z - 2]
                and held.get("item") == item and held.get("count") == 1):
            break
        s.call("wait", 2)
    else:
        raise AssertionError(("Wall setup did not synchronize", pos, item,
                              state["player"]["block_pos"], held))
    # Point at the installed block and let the client acknowledge the
    # server teleport before sending a single interaction, even on row one.
    s.call("look-at-block", *pos, "north")
    s.call("wait", 3)
    reply = s.call("interact", *pos, "north")
    s.call("close")
    if item.startswith("ironfurnaces:augment_"):
        # The machine sets its type property on the next simulation tick.
        # Before that tick, check the actual item in the recipe augment slot.
        s.expect_slot(pos, 3, item, 1)
        return
    expected = {"item_spooky": "jovial=1", "item_xmas": "jovial=2"}[item.split(":")[1]]
    for _ in range(20):
        s.call("wait", 2)
        block = s.call("block", *pos)["state"]
        if expected in block:
            return
    raise AssertionError(("Wall interaction did not apply", pos, item, reply, block,
                          s.call("state").get("held"), s.slots(pos)))


def wall(s, wet=False, mode="smelting", *, straight=False):
    recipe_type, ingredient, result = {
        "smelting": (0, "raw_iron", "iron_ingot"),
        "smoking": (1, "beef", "cooked_beef"),
        "blasting": (2, "raw_iron", "iron_ingot"),
    }[mode]
    ingredient, result = "minecraft:" + ingredient, "minecraft:" + result
    require(s.args.windowed, "Use --windowed for screenshots")
    cells = [((12-i, 202-skin, 8), tier, skin) for skin in range(3)
             for i, (tier, _, _) in enumerate(TIERS)]
    s.command("time set noon")
    s.call("fill", -5, 199, -5, 21, 199, 16, "minecraft:polished_deepslate")
    s.call("fill", -4, 200, 9, 16, 206, 9, "minecraft:deepslate_tiles")
    for x in (-1, 13):
        s.call("fill", x, 200, 8, x, 203, 8, "minecraft:polished_basalt")
        s.setblock((x, 203, 8), "minecraft:sea_lantern")
    s.call("fill", 0, 203, 8, 12, 203, 8, "minecraft:polished_blackstone_bricks")
    for pos, tier, skin in cells:
        if wet and tier == "crystal":
            s.command("setblock " + " ".join(map(str, pos)) +
                      " ironfurnaces:crystal_furnace[waterlogged=true,facing=north]")
        else:
            s.call("setblock", *pos, f"ironfurnaces:{tier}_furnace")
    s.sprint(1)
    for pos, tier, skin in cells:
        if recipe_type:
            equip_wall_cell(s, pos, "ironfurnaces:augment_" + mode)
        if skin:
            equip_wall_cell(s, pos, ("", "ironfurnaces:item_spooky", "ironfurnaces:item_xmas")[skin])
    s.held(None)
    s.sprint(1)
    # Synchronize block state packets while empty. Keep all measured recipe
    # ticks and client checks below unchanged.
    s.call("wait", 14)
    frames = {}

    def render(label):
        s.call("tp", 6.5, 200, 1.35)
        s.call("look", 0, 0 if straight else -3)
        s.call("wait", 14)
        image = s.run / f"wall-{label}.png"
        s.call("screenshot", str(image))
        frames[image.name] = hashlib.sha256(image.read_bytes()).hexdigest()

    def verify(pos, tier, skin):
        state = s.call("block", *pos)["state"]
        require(f"ironfurnaces:{tier}_furnace" in state and f"jovial={skin}" in state
                and "facing=north" in state, (pos, tier, skin, state))
        require(f"type={recipe_type}" in state, (mode, pos, state))
        if tier == "crystal":
            require("waterlogged=" + str(wet).lower() in state, (pos, skin, state))
        return state

    for pos, tier, skin in cells:
        require("lit=false" in verify(pos, tier, skin), pos)
        s.call("container", *pos, ingredient, 1)
        s.call("container", *pos, "minecraft:coal", 1)
    s.call("key", "f1", "tap")
    render("cold")
    s.sprint(1)
    # A completed server sprint does not mean that the rendered client has
    # received its block updates yet. Check the first copper recipe on the
    # server, then let client frames advance while game time stays frozen.
    first = cells[0][0]
    progress = s.integer(first, "CookTime")
    require(progress == 1, ("first copper tick", progress, s.slots(first)))
    s.call("wait", 10)
    for pos, tier, skin in cells:
        state = verify(pos, tier, skin)
        require("lit=true" in state, (pos, state, s.slots(pos)))
    require(s.integer(first, "CookTime") == 1, "World advanced during the frame wait")
    # ctl returns one hexadecimal digit per cell, x fastest then y.
    # Check every tier and skin, including the wet Crystal row variants.
    levels = s.call("light", 0, 200, 8, 12, 202, 8)["block"]
    require(levels == "e" * len(cells), ("expected block light 14 throughout", levels))
    render("hot")
    s.sprint(56)
    s.stop()
    s.start()
    s.sprint(123)
    for pos, tier, skin in cells:
        verify(pos, tier, skin)
        s.expect_slot(pos, 0, ingredient, 0)
        if recipe_type:
            s.expect_slot(pos, 3, "ironfurnaces:augment_" + mode, 1)
        s.expect_slot(pos, 2, result, 1)
    s.sprint(320)
    for pos, tier, skin in cells:
        verify(pos, tier, skin)
        s.expect_slot(pos, 2, result, 1)
    detail = dict(columns=[tier for tier, _, _ in TIERS], rows=["ordinary", "spooky", "xmas"],
                hot_light=[int(v, 16) for v in levels],
                waterlogged_crystals=3 if wet else 0,
                saved_tick=57, recipe=mode, output=result,
                outputs_at_180=len(cells), outputs_at_500=len(cells), screenshots=frames)
    if result == "minecraft:iron_ingot":
        detail.update(ingots_at_180=len(cells), ingots_at_500=len(cells))
    return detail


if __name__ == "__main__":
    CASES.clear()
    # Keep the historical one-wall invocation. Select an explicit straight-on
    # variant per world when comparing all six captures.
    CASES["wall"] = wall
    if any(arg == "--only" or arg.startswith("--only=") for arg in sys.argv):
        for mode in ("smelting", "smoking", "blasting"):
            CASES["wall_" + mode] = lambda s, mode=mode: wall(s, mode=mode, straight=True)

    def setup(session):
        require("," not in session.args.only, "Run each wall in its own world")

    main(setup)

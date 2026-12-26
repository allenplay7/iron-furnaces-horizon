"""Rendered pack 11 JEI factory transfer, component conservation and restart."""
import json
from zipfile import ZipFile

from check_native_build import digest
from smoke import CASES, main, require
from test_combined_partners import RAW, PRODUCT, prepare, validate
from test_jei_packaged_transfer import MODES, BLOCK, POS
from test_pack_hints import checked


def exercise(s, category):
    mode = "smelting" if category == "silver" else category
    if category == "silver":
        raw, product, query, x, tab = RAW, PRODUCT, "raw silver", 376, 222
        recipe_id = "smelting/silver_ingot_from_raw_silver"
        with ZipFile(s.args.partner / "vastores.hmod") as z:
            recipe = json.loads(z.read(f"data/vastores/recipe/{recipe_id}.json"))
    else:
        ingredient, query, x, tab = MODES[mode]
        raw = "minecraft:" + ingredient
        product = "minecraft:cooked_beef" if mode == "smoking" else "minecraft:iron_ingot"
        recipe_id = "cooked_beef_from_smoking" if mode == "smoking" else f"iron_ingot_from_{mode}_raw_iron"
        recipe = json.loads((s.args.resources / "data/minecraft/recipe" / f"{recipe_id}.json").read_bytes())
    require(recipe["type"] == "minecraft:" + mode and recipe["ingredient"] == raw
            and recipe["result"]["id"] == product and recipe["cookingtime"] == 200, recipe_id)
    ticks = 160
    frames = {}
    steps = []

    def snap(label):
        s.call("wait", 8)
        path = s.run / f"{category}-{label}.png"
        s.call("screenshot", str(path))
        frames[label] = digest(path)

    def seed(slot, batch, count):
        where = f"{BLOCK} container.{slot}" if slot >= 9 else f"entity @s hotbar.{slot}"
        stack = f"{raw}[minecraft:max_stack_size=16,minecraft:custom_data={{batch:{batch}}}]"
        s.command(f"item replace {where} with {stack} {count}")

    def check(label, left, right, stock, energy=0, outputs=0):
        # A signed count encodes the batch in the fixture only. Positive is
        # batch 1, negative is batch 2. Both have the same item and size cap.
        slots = s.slots(POS)
        expected = {5: ("ironfurnaces:augment_factory", 1)}
        if mode != "smelting":
            expected[3] = ("ironfurnaces:augment_" + mode, 1)
        if outputs:
            expected.update({15: (product, outputs), 16: (product, outputs)})
        for index, n in ((9, left), (10, right), *enumerate(stock)):
            if not n:
                continue
            if index >= 9:
                expected[index] = (raw, abs(n))
            path = f"{BLOCK} Items" if index >= 9 else "entity @s Inventory"
            tag = (f'{{Slot:{index}b,id:"{raw}",count:{abs(n)},components:{{'
                   f'"minecraft:max_stack_size":16,"minecraft:custom_data":{{batch:{1 if n > 0 else 2}}}}}}}')
            reply = s.command(f"execute if data {path}[{tag}]")
            require("Test passed. Count: 1" in reply.get("chat", []), (label, tag, reply))
        # The first read of a frozen save omits trailing empty slots until
        # the first tick. Still compare every occupied slot and require the
        # full live container as soon as the server ticks again.
        valid_size = len(slots) == 19 or (label == "reopened" and len(slots) == max(expected) + 1)
        require(valid_size and {
            i: (v["item"], v["count"]) for i, v in enumerate(slots) if v
        } == expected, (label, slots, expected))
        inventory = s.call("inventory")["counts"]
        require(inventory.get(raw, 0) == sum(abs(n) for n in stock)
                and not inventory.get(product), (label, inventory))
        require(s.integer(POS, "energy") == energy, (label, "energy", energy))
        progress = ticks - energy // 50 if energy else 0
        for lane in (2, 3):
            require(s.integer(POS, f"LaneProgress{lane}") == progress, (label, "progress", lane))
            require(s.integer(POS, f"LaneReserved{lane}") == energy // 2, (label, "reserved", lane))
        steps.append(dict(label=label, lanes=[left, right], hotbar=stock,
                          progress_per_lane=progress, reserved_per_lane=energy // 2,
                          energy=energy, outputs_per_lane=outputs))
        print(category, label, flush=True)

    def move(shift=True):
        if shift:
            s.call("key", "shift", "down")
        try:
            s.call("click-at", 266, 95)
        finally:
            if shift:
                s.call("key", "shift", "up")
        s.call("wait", 6)
        s.sprint(40)
        require(s.call("menu")["carried"] is None, "Items left on cursor")

    s.command("gamemode creative")
    s.setblock(POS, "minecraft:air")
    s.setblock(POS, "ironfurnaces:iron_furnace")
    s.command(f"item replace {BLOCK} container.5 with ironfurnaces:augment_factory")
    if mode != "smelting":
        s.command(f"item replace {BLOCK} container.3 with ironfurnaces:augment_{mode}")
    s.sprint(1)
    s.command(f"data merge {BLOCK} {{AutoSplit:0,AutoInput:0,AutoOutput:0,energy:0}}")
    s.held(raw)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *POS, "north")
    s.call("wait", 30)
    require(s.call("ui")["gui_size"] in ([426, 240], [427, 240]), "Unexpected GUI scale")
    s.call("click-at", 384, 224)
    s.call("type", query)
    s.call("key", "enter", "tap")
    s.call("wait", 8)
    s.call("click-at", x, 35, "right")
    s.call("wait", 8)
    s.call("click-at", tab, 16)
    s.call("scroll-at", 50, 40, 0)
    snap("recipe")
    seed(10, 1, 13)
    seed(0, 1, 3)
    seed(1, 2, 7)
    seed(2, 1, 10)
    s.call("wait", 8)
    s.sprint(1)
    check("initial", 0, 13, [3, -7, 10])
    move()
    check("occupied_before_empty", 0, 16, [0, -7, 10])
    move()
    check("other_batch_in_empty_lane", -7, 16, [0, 0, 10])
    move()
    check("incompatible_retry", -7, 16, [0, 0, 10])
    move(False)
    check("single_retry", -7, 16, [0, 0, 10])
    s.call("key", "escape", "tap")
    s.call("scroll-at", 50, 40, 0)
    s.call("wait", 6)
    snap("filled")
    s.call("close")
    s.command(f"data merge {BLOCK} {{AutoSplit:1,energy:{ticks * 50}}}")
    s.sprint(17)
    check("saved_partial", -7, 16, [0, 0, 10], (ticks - 17) * 50)
    s.stop()
    s.start()
    s.command("gamemode survival")
    check("reopened", -7, 16, [0, 0, 10], (ticks - 17) * 50)
    s.sprint(ticks - 18)
    check("before_completion", -7, 16, [0, 0, 10], 50)
    s.sprint(1)
    check("completed", -6, 15, [0, 0, 10], outputs=1)
    s.sprint(320)
    check("no_duplicate", -6, 15, [0, 0, 10], outputs=1)
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *POS, "north")
    s.call("wait", 30)
    snap("completed")
    s.call("close")
    return dict(sources=validate(s), recipe=recipe_id, base_ticks=recipe['cookingtime'], ticks=ticks, recipe_cost_fe=ticks*25,
                steps=steps, frames=frames)


if __name__ == "__main__":
    CASES.clear()
    for category in (*MODES, "silver"):
        CASES[category] = lambda s, name=category: checked(s, lambda session: exercise(session, name))
    main(prepare, partner=True)

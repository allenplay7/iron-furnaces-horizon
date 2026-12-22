"""Capture live inventory tooltips, with an unmodified vanilla control."""
from check_native_build import digest
from smoke import CASES, main, require
from jei_handbook import pages


def hints(s, full=True):
    require(s.args.windowed, "Use --windowed")
    pos = (4, 200, 2)
    s.call("options-set", "chatVisibility", 2)
    s.setblock(pos, "ironfurnaces:iron_furnace")
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, .5)
    s.call("select", 9)
    frames = {}
    keys = list(pages()) if full else ["iron_furnace", "augment_speed", "upgrade_silver2",
                                       "item_xmas", "million_furnace", "item_heater", "rainbow_coal"]
    items = ["ironfurnaces:" + key for key in keys] + ["minecraft:coal"]
    for offset in range(0, len(items), 8):
        s.call("close")
        s.command("clear @s")
        row = items[offset:offset + 8]
        for slot, item in enumerate(row):
            s.command(f"item replace entity @s hotbar.{slot} with {item} 1")
        s.call("interact", *pos, "north")
        s.call("wait", 15)
        before = s.call("menu")
        held = {entry["slot"]: entry["stack"]["item"] for entry in before["slots"] if entry["slot"] < 36}
        require(held == dict(enumerate(row)), (row, held))
        for scale in ([3, 2, 1] if full else [3]):
            s.call("options-set", "guiScale", scale)
            s.call("wait", 9)
            ui = s.call("ui")
            slots = {w["id"]: w["bounds"] for w in ui["widgets"] if w["kind"] == "slot"}
            for slot, item in enumerate(row):
                x, y, w, h = slots["slot-" + str(slot)]
                require(w == h == 16, (item, w, h))
                s.call("scroll-at", x + 8, y + 8, 0)
                s.call("wait", 6)
                name = f"{scale}-" + item.split(":")[1]
                path = s.run / (name + ".png")
                s.call("screenshot", str(path))
                frames[name] = digest(path)
        after = s.call("menu")
        require(before["carried"] == after["carried"] is None and before["slots"] == after["slots"],
                "Hovering changed the inventory")
        print("Captured", len(frames), flush=True)
    return dict(frames=frames, inventory_unchanged=True, pixel_review_required=True)


def dynamic(s):
    import json
    require(s.args.windowed, "Use --windowed")
    file = s.game_dir / "config/ironfurnaces_foundry.json"
    original = file.read_bytes()
    settings = json.loads(original)
    settings["furnaces"]["iron_furnace"]["speed"] = 23
    settings["furnaces"]["rainbow_furnace"]["rainbow_generation"] = 75000
    settings["modded_furnaces"]["allthemodium_furnace"]["mult"] = 11
    frames = {}
    pos = (4, 200, 2)
    s.stop()
    try:
        file.write_text(json.dumps(settings), encoding="utf-8")
        s.start()
        s.call("options-set", "chatVisibility", 2)
        s.call("options-set", "guiScale", 3)
        s.seed(pos, count=1)
        s.sprint(22)
        s.expect_slot(pos, 2, "minecraft:iron_ingot", 0)
        require(s.integer(pos, "CookTime") == 22 and s.integer(pos, "CookTotal") == 23,
                "Configured cook time did not take effect")
        s.sprint(1)
        s.expect_slot(pos, 2, "minecraft:iron_ingot", 1)
        s.command("gamemode survival")
        s.command("data merge block 4 200 2 {AutoSplit:1}")
        s.interact(pos, "ironfurnaces:item_copy")
        s.call("select", 9)
        row = ["item_copy", "iron_furnace", "million_furnace", "allthemodium_furnace", "rainbow_coal"]
        for slot, item in enumerate(row[1:], 1):
            damage = "[minecraft:damage=5119]" if item == "rainbow_coal" else ""
            s.command(f"item replace entity @s hotbar.{slot} with ironfurnaces:{item}{damage} 1")
        s.call("interact", *pos, "north")
        s.call("wait", 20)
        before = s.call("menu")
        held = {e["slot"]: e["stack"]["item"] for e in before["slots"] if e["slot"] < 36}
        require(held == {i: "ironfurnaces:" + name for i, name in enumerate(row)}, held)
        slots = {w["id"]: w["bounds"] for w in s.call("ui")["widgets"] if w["kind"] == "slot"}
        for slot, item in enumerate(row):
            x, y, _, _ = slots[f"slot-{slot}"]
            s.call("scroll-at", x + 8, y + 8, 0)
            s.call("wait", 6)
            name = "changed-" + item
            path = s.run / (name + ".png")
            s.call("screenshot", str(path))
            frames[name] = digest(path)
        after = s.call("menu")
        require(before["slots"] == after["slots"] and before["carried"] == after["carried"] is None,
                "Inspecting settings changed inventory")
        return dict(frames=frames, inventory_unchanged=True, measured_iron_ticks=23, pixel_review_required=True)
    finally:
        s.stop()
        file.write_bytes(original)
        s.start()


if __name__ == "__main__":
    import sys
    CASES.clear()
    CASES["hints"] = hints
    CASES["dynamic"] = dynamic
    CASES["sample"] = lambda s: hints(s, False)
    if "--only" not in sys.argv:
        sys.argv.extend(["--only", "hints,dynamic"])
    main()

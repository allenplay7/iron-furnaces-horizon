"""Exercise the distributed JEI preview via real clicks in a fresh offline world."""
import hashlib
import json

from smoke import CASES, main, require
from test_jei_handbook import paired_sources, prepare

POS = (4, 200, 2)
BLOCK = "block 4 200 2"
TRANSFER_COUNT = 15
# Rendered Uses result, then the Foundry category, at 1280x720 and scale 3.
MODES = {
    "smelting": ("raw_iron", "raw iron", 394, 222),
    "blasting": ("raw_iron", "raw iron", 394, 198),
    "smoking": ("beef", "raw beef", 376, 222),
}


def transfer(s, mode):
    manifest = json.loads(s.args.game.with_name("native-mods.json").read_text(encoding="utf-8"))
    sources = paired_sources(manifest, allow_timing=True)
    require(s.args.windowed, "Use --windowed")
    ingredient, query, x, tab = MODES[mode]
    item = "minecraft:" + ingredient
    s.call("options-set", "chatVisibility", 2)
    s.command("gamemode creative")
    s.setblock(POS, "minecraft:air")
    s.setblock(POS, "ironfurnaces:iron_furnace")
    if mode != "smelting":
        s.command(f"item replace {BLOCK} container.3 with ironfurnaces:augment_{mode}")
    s.held(item)
    s.command("gamemode survival")
    s.call("tp", 4.5, 200, 0.5)
    s.call("interact", *POS, "north")
    s.call("wait", 30)
    size = s.call("ui")["gui_size"]
    require(size in ([427, 240], [426, 240]), size)
    s.call("click-at", 384, 224)
    s.call("type", query)
    s.call("key", "enter", "tap")
    s.call("wait", 8)
    s.call("click-at", x, 35, "right")
    s.call("wait", 8)
    s.call("click-at", tab, 16)
    s.call("scroll-at", 50, 40, 0)
    s.call("wait", 8)
    frame = s.run / (mode + ".png")
    s.call("screenshot", str(frame))
    checks = {}

    caps = {}
    filler = {}

    def seed(slot, count, batch=1, cap=16):
        location = f"entity @s hotbar.{slot}" if slot >= 0 else f"{BLOCK} container.0"
        caps[slot] = cap
        value = (f"{item}[minecraft:max_stack_size={cap},minecraft:custom_data={{batch:{batch}}}] {count}"
                 if count else "minecraft:air")
        s.command(f"item replace {location} with {value}")

    def state(lane, hotbar):
        expected = {i: n for i, n in enumerate(hotbar) if n}
        menu = s.call("menu")
        require(menu["carried"] is None, menu)
        actual = {p["slot"]: p["stack"]["count"] for p in menu["slots"]}
        visible = {**expected, **filler}
        if filler:
            inventory = s.call("inventory")["counts"]
            require(inventory.get("minecraft:cobblestone") == sum(filler.values()), inventory)
            require(inventory.get(item, 0) == sum(expected.values()), inventory)
        if lane:
            visible[300] = lane
        # With the augment panel collapsed its slot is hidden. Check the
        # installed item directly in the container below.
        if mode != "smelting" and 303 in actual:
            visible[303] = 1
        require(actual == visible, (visible, actual))
        slots = s.slots(POS)
        require([i for i, stack in enumerate(slots) if stack] ==
                ([0] if lane else []) + ([3] if mode != "smelting" else []), slots)
        if mode != "smelting":
            s.expect_slot(POS, 3, "ironfurnaces:augment_" + mode, 1)
        for i, n in [(-1, lane), *expected.items()]:
            if not n:
                continue
            path = f"{BLOCK} Items" if i < 0 else "entity @s Inventory"
            batch = 2 if i == 1 else 1
            match = (f'{{Slot:{max(i, 0)}b,id:"{item}",count:{n},components:{{'
                     f'"minecraft:max_stack_size":{caps[i]},"minecraft:custom_data":{{batch:{batch}}}}}}}')
            result = s.command(f"execute if data {path}[{match}]")
            require("Test passed. Count: 1" in result.get("chat", []), (path, match, result))

    def click(label, lane, hotbar, maximum=True):
        if maximum:
            s.call("key", "shift", "down")
        try:
            s.call("click-at", 266, 95)
        finally:
            if maximum:
                s.call("key", "shift", "up")
        s.call("wait", 5)
        s.sprint(40)
        state(lane, hotbar)
        checks[label] = dict(lane=lane, hotbar=hotbar, shift=maximum, lane_limit=caps[-1])
        print(mode, label, flush=True)

    # Same recipe and stack cap, distinct custom data in the middle slot.
    caps[-1] = 16
    for i, n in enumerate((6, 7, 13)):
        seed(i, n, 2 if i == 1 else 1)
    s.call("wait", 6)
    state(0, [6, 7, 13])
    click("single_into_empty", 1, [5, 7, 13], False)
    click("single_retry", 1, [5, 7, 13], False)
    click("fill_skips_other_batch", 16, [0, 7, 3])
    click("full_retry", 16, [0, 7, 3])
    seed(-1, 0)
    seed(0, 6)
    seed(2, 13)
    s.call("wait", 6)
    state(0, [6, 7, 13])
    click("max_into_empty", 16, [0, 7, 3])
    seed(-1, 11)
    seed(2, 0)
    s.call("wait", 6)
    state(11, [0, 7, 0])
    click("no_matching_batch", 11, [0, 7, 0])
    seed(2, 9)
    s.call("wait", 6)
    state(11, [0, 7, 9])
    click("retry_with_matching_stock", 16, [0, 7, 4])

    # Identical item and custom data, different stack-size component. An
    # incompatible stack cannot top up a partial lane or be silently relabeled.
    seed(-1, 11)
    seed(0, 6, cap=8)
    seed(2, 0)
    s.call("wait", 6)
    state(11, [6, 7, 0])
    click("different_limit_only", 11, [6, 7, 0])
    seed(2, 9)
    s.call("wait", 6)
    state(11, [6, 7, 9])
    click("skip_short_stack", 16, [6, 7, 4])
    seed(-1, 0, cap=8)
    seed(2, 6, cap=8)
    s.call("wait", 6)
    state(0, [6, 7, 6])
    click("short_stack_into_empty", 8, [0, 7, 4])
    click("short_stack_full_retry", 8, [0, 7, 4])

    # One non-stackable ingredient in a completely occupied inventory.
    # A full lane and a later mismatch must not evict, relabel or drop items.
    seed(-1, 0, cap=1)
    seed(0, 1, cap=1)
    seed(1, 0)
    seed(2, 0)
    s.command("give @s minecraft:cobblestone 2240")
    filler.update({i: 64 for i in range(1, 36)})
    s.call("wait", 6)
    state(0, [1])
    click("cap_one_full_inventory", 1, [0])
    seed(0, 1, cap=1)
    s.call("wait", 6)
    state(1, [1])
    click("cap_one_full_retry", 1, [1])
    seed(-1, 3, cap=8)
    s.call("wait", 6)
    state(3, [1])
    click("full_inventory_wrong_limit", 3, [1])
    seed(0, 8, cap=8)
    s.call("wait", 6)
    state(3, [8])
    click("full_inventory_partial_debit", 8, [3])
    require(len(checks) == TRANSFER_COUNT, checks)
    s.call("key", "escape", "tap")
    s.call("wait", 5)
    s.call("click-at", 384, 224)
    for _ in query:
        s.call("key", "backspace", "tap")
    s.call("key", "enter", "tap")
    s.call("close")
    s.call("wait", 5)
    return dict(sdk=manifest["horizon"], sources=sources, ingredient=item, checks=checks,
                ticks_per_click=40, gui=size, frame=hashlib.sha256(frame.read_bytes()).hexdigest())


if __name__ == "__main__":
    CASES.clear()
    for category in MODES:
        CASES[category] = lambda s, name=category: transfer(s, name)
    main(prepare=prepare)

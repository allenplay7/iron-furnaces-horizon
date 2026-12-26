"""Compare real Creative and Survival augment swaps in a disposable game."""
import re

from smoke import CASES, main, require


POS = (4, 200, 2)
CHANNELS = ((3, "smoking", "blasting"), (4, "fuel", "speed"), (5, "factory", "generator"))


def count(s, query):
    chat = s.command("execute if " + query)["chat"]
    for line in reversed(chat):
        if line == "Test failed":
            return 0
        match = re.fullmatch(r"Test passed(?:, count|\. Count): (\d+)", line)
        if match:
            return int(match[1])
    raise AssertionError((query, chat))


def loose(s):
    return count(s, "entity @e[type=minecraft:item,distance=..8]")


def held(s, item, expected):
    for _ in range(20):
        s.call("wait", 2)
        inventory = s.call("inventory")["counts"]
        if inventory.get(item, 0) == expected:
            break
    require(inventory.get(item, 0) == expected, (item, inventory, expected))
    require(count(s, "items entity @s container.* " + item) == expected,
            ("Server and player disagree", item, expected))


def exercise(s, mode):
    s.command("gamemode " + mode)
    results = {}
    for slot, first, second in CHANNELS:
        a, b = ("ironfurnaces:augment_" + name for name in (first, second))
        s.setblock(POS, "minecraft:air")
        s.setblock(POS, "ironfurnaces:iron_furnace")
        s.sprint(1)
        s.command("kill @e[type=minecraft:item]")
        s.interact(POS, a)
        s.expect_slot(POS, slot, a, 1)
        held(s, a, int(mode == "creative"))
        require(loose(s) == 0, (mode, first, "unexpected initial drop"))
        s.interact(POS, b)
        s.expect_slot(POS, slot, b, 1)
        held(s, b, int(mode == "creative"))
        drops = loose(s)
        print(mode, first, "to", second, "dropped", drops, flush=True)
        require(drops == int(mode == "survival"), (mode, first, second, "wrong drops", drops))
        if drops:
            # Move the real dropped stack to the player before allowing pickup.
            # Random ejection can otherwise put the item out of reach.
            s.command("tp @e[type=minecraft:item,distance=..8] @s")
        s.sprint(40)
        held(s, a, int(mode == "survival"))
        held(s, b, int(mode == "creative"))
        require(loose(s) == 0, "Unexpected uncollected drop")
        s.expect_slot(POS, slot, b, 1)
        s.sprint(320)
        held(s, a, int(mode == "survival"))
        held(s, b, int(mode == "creative"))
        require(loose(s) == 0, "Late duplicate drop")
        s.expect_slot(POS, slot, b, 1)
        results[first + "_to_" + second] = dict(slot=slot, dropped=drops,
                                                inventory=s.call("inventory")["counts"])
        # Remove only the tested augment before replacing the empty fixture.
        s.command(f"item replace block 4 200 2 container.{slot} with minecraft:air")
        s.expect_slot(POS, slot, b, 0)
    return results


def crouch(s):
    s.command("gamemode survival")
    s.setblock(POS, "minecraft:air")
    s.setblock(POS, "ironfurnaces:iron_furnace")
    s.sprint(1)
    s.interact(POS, "ironfurnaces:item_spooky")
    require(s.integer(POS, "Skin") == 1, "Normal skin application failed")
    for name in ("item_xmas", "augment_speed"):
        item = "ironfurnaces:" + name
        s.interact(POS, item, sneak=True)
        s.sprint(1)
        held(s, item, 1)
        require(s.integer(POS, "Skin") == 1, "Changed skin while crouching")
        s.expect_slot(POS, 4, "ironfurnaces:augment_speed", 0)
    s.interact(POS, None, sneak=True)
    require(s.integer(POS, "Skin") == 0, "Empty-hand crouch failed to reset skin")
    return dict(occupied_hand="preserved", empty_hand="reset")


if __name__ == "__main__":
    CASES.clear()
    CASES["crouch"] = crouch
    for mode in ("survival", "creative"):
        CASES[mode] = lambda s, mode=mode: exercise(s, mode)
    main()

"""Place and mine every registered furnace in an isolated survival game."""
from smoke import CASES, TIERS, main, require


def survival_drops(s):
    pos = (4, 200, 2)
    raw = "minecraft:raw_iron"
    results = {}
    s.command("gamemode survival")
    s.command("tick unfreeze")
    try:
        for tier, _, _ in TIERS:
            furnace = f"ironfurnaces:{tier}_furnace"
            s.call("tp", 4.5, 200, 0.5)
            s.held(furnace)
            s.call("place", *pos)
            require(s.call("block", *pos)["block"] == furnace, (tier, "place"))
            require(s.call("inventory")["counts"].get(furnace, 0) == 0, (tier, "unspent"))
            s.command(f"item replace block 4 200 2 container.0 with {raw} 7")
            s.expect_slot(pos, 0, raw, 7)
            s.held("minecraft:netherite_pickaxe")
            mined = s.call("break", *pos, "--timeout", 30, timeout=35)
            require(s.call("block", *pos)["block"] == "minecraft:air", (tier, mined))
            s.call("tp", 4.5, 200, 2.5)
            s.call("wait", 30)
            inventory = s.call("inventory")["counts"]
            require(inventory.get(furnace) == 1 and inventory.get(raw) == 7,
                    (tier, "drops", mined, inventory))
            loose = s.command("execute if entity @e[type=minecraft:item,distance=..4]")
            require("Test failed" in loose.get("chat", []), (tier, "uncollected items", loose))
            results[tier] = {"placed": 1, "picked_up": 1, "raw_iron": 7}
            print("Placement and drops passed", tier, flush=True)
    finally:
        s.command("tick freeze")
    return results


if __name__ == "__main__":
    CASES.clear()
    CASES["survival_drops"] = survival_drops
    main()
